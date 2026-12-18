"""Export a reviewable source tree without Git history, runtime data or business notes.

Usage: python3 scripts/prepare_public_source.py /absolute/path/to/new-directory
This does not modify the checkout, remotes or repository visibility.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
import shutil
import subprocess


EXCLUDED_FILES = {
    'docs/business_roadmap.md', 'docs/cost_breakdown.md',
    'docs/marketing_plan.md', 'docs/first_revenue.md',
}
PUBLIC_RELEASE_EXCLUSIONS = {
    '.gitleaksignore', 'docs/open-source-readiness.md', 'docs/publication-status-2026-12-18.md',
    'docs/publication-audit-2026-12-17.md', 'docs/github_remote.md',
    'docs/archive_remotes.md', 'docs/implementation_plan.md',
    'docs/local-test-2026-10-16.md', 'docs/deployment_guide.md', 'docs/deploy_checklist.md',
}
PRIVATE_COMPONENTS = {
    '.git', '.secrets', 'node_modules', 'venv', '__pycache__', '.cache',
    'backups', 'uploads', 'exports', 'local_models', 'onnx', 'dist', 'dist-ssr',
    '.ssh', '.aws', '.azure', '.gnupg',
}
PRIVATE_SUFFIXES = {'.pem', '.key', '.p8', '.p12', '.pfx', '.jks', '.keystore', '.db', '.sqlite', '.sqlite3', '.dump', '.log'}
PRIVATE_NAMES = {'.npmrc', '.pypirc', '.netrc', 'id_rsa', 'id_ed25519'}


def publication_path(path: Path) -> bool:
    return not (
        path.as_posix() in EXCLUDED_FILES
        or path.parts[0] == 'output'
        or any(part in PRIVATE_COMPONENTS for part in path.parts)
        or any(part.startswith('.env') and part != '.env.example' for part in path.parts)
        or path.suffix.lower() in PRIVATE_SUFFIXES
        or path.name in PRIVATE_NAMES
        or path.name.startswith('backup_')
    )


def public_release_text(path: Path, content: str, repository: str) -> str:
    if path.as_posix() == 'README.md':
        content = re.sub(r'## Archive remotes\n.*?(?=\n## |\Z)', '', content, flags=re.S)
        content = re.sub(r'## Contributing and security\n.*?(?=\n## |\Z)',
                         '## Contributing and security\n\nSee [CONTRIBUTING.md](CONTRIBUTING.md), '
                         '[SECURITY.md](SECURITY.md), and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).\n',
                         content, flags=re.S)
    if path.as_posix() == 'SECURITY.md':
        content = re.sub(r'Do not put credentials.*?(?=\n## Operator)',
                         'Report security vulnerabilities privately through '
                         f'[GitHub private vulnerability reporting](https://github.com/{repository}/security/advisories/new).\n'
                         'Do not put credentials, production data or exploitable details in public issues.\n',
                         content, flags=re.S)
        content = re.sub(r'See \[publication readiness\].*?remaining work\.\n', '', content, flags=re.S)
    if path.as_posix() == 'docs/transformers5-migration.md':
        content = re.sub(r'Hosted CI passed for code commit.*?\[the CI run\]\([^)]+\)\.',
                         'The included CI workflow verifies the model adapter, privacy/PostgreSQL behavior, '
                         'frontend build and secrets on Linux.', content, flags=re.S)
        content = re.sub(r'Owner-dependent credential/artifact.*?\[publication audit\]\([^)]+\)\.',
                         'Operators must configure their own credentials and security-reporting arrangements before deployment.',
                         content, flags=re.S)
    # Rewrite clone instructions, never fabricate public URLs for private PR/run IDs.
    for prefix in ('https://github.com/', 'git@github.com:'):
        content = content.replace(prefix + 'krishnavmk/indicsetu.git', prefix + repository + '.git')
    content = content.replace('cd indicsetu\n', 'cd ' + repository.split('/')[1] + '\n')
    return content


def export_source(root: Path, destination: Path, public_repo: str | None = None) -> int:
    if public_repo and (not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]{1,100}', public_repo) or public_repo.split('/')[1] in {'.', '..'}):
        raise ValueError('Public repository must be owner/name')
    root = root.resolve()
    if destination.is_symlink():
        raise ValueError('Export destination must not be a symlink')
    destination = destination.resolve()
    if destination == root or root in destination.parents:
        raise ValueError('Export destination must be outside the source checkout')
    if destination.exists():
        raise ValueError('Export destination must not already exist')
    raw = subprocess.check_output(
        ['git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z'], cwd=root
    )
    paths = sorted({Path(item.decode()) for item in raw.split(b'\0') if item})
    eligible = [p for p in paths if publication_path(p) and (root / p).is_file()
                and not (public_repo and p.as_posix() in PUBLIC_RELEASE_EXCLUSIONS)]
    for path in eligible:
        if (root / path).is_symlink() or not (root / path).resolve().is_relative_to(root):
            raise ValueError('Review symlinks manually before exporting')
    destination.mkdir(parents=True)
    manifest = []
    for path in eligible:
        target = destination / path
        target.parent.mkdir(parents=True, exist_ok=True)
        if public_repo and path.suffix == '.md':
            target.write_text(public_release_text(path, (root / path).read_text(), public_repo))
        else:
            shutil.copyfile(root / path, target)
        manifest.append({'path': path.as_posix(), 'sha256': hashlib.sha256(target.read_bytes()).hexdigest()})
    (destination / 'PUBLIC_SOURCE_MANIFEST.json').write_text(
        json.dumps({'public_repository': public_repo, 'history_included': False, 'excluded_business_files': sorted(EXCLUDED_FILES),
                    'files': manifest}, indent=2) + '\n'
    )
    return len(manifest)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--public-repo', help='owner/name for a clean public release with public clone/reporting links')
    args = parser.parse_args()
    count = export_source(Path(__file__).resolve().parents[1], args.destination, args.public_repo)
    print(f'Exported {count} files. Run a secret scan and review the manifest before publishing.')


if __name__ == '__main__':
    main()
