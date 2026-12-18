import tempfile
from pathlib import Path
import subprocess
import unittest

from prepare_public_source import export_source


class PublicSourceExportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base / 'source'
        self.root.mkdir()
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)

    def write(self, name, text='synthetic test data'):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def test_even_tracked_runtime_secrets_and_business_notes_are_excluded(self):
        for name in ['.env', 'apps/api/.env.production', 'private.key', 'customer.sqlite3',
                     'output/report.json', 'docs/marketing_plan.md', '.secrets/token',
                     '.env.example', 'README.md', 'apps/api/service.py']:
            self.write(name)
        subprocess.run(['git', 'add', '.'], cwd=self.root, check=True)
        destination = self.base / 'public'
        self.assertEqual(export_source(self.root, destination), 3)
        self.assertTrue((destination / '.env.example').exists())
        self.assertFalse((destination / '.git').exists())
        self.assertFalse((destination / '.env').exists())
        self.assertFalse((destination / 'docs/marketing_plan.md').exists())
        self.assertTrue((self.root / '.env').exists())

    def test_existing_destination_is_not_overwritten(self):
        destination = self.base / 'existing'
        destination.mkdir()
        with self.assertRaises(ValueError):
            export_source(self.root, destination)

    def test_nested_destination_is_refused(self):
        with self.assertRaises(ValueError):
            export_source(self.root, self.root / 'public')

    def test_symlink_cannot_export_files_outside_repository(self):
        private = self.base / 'outside.txt'
        private.write_text('synthetic private data')
        (self.root / 'symlink.txt').symlink_to(private)
        with self.assertRaises(ValueError):
            export_source(self.root, self.base / 'public')
        self.assertFalse((self.base / 'public').exists())

    def test_public_release_omits_private_audits_and_fixes_onboarding_links(self):
        self.write('README.md', '# Example\n## Archive remotes\nPrivate history instructions\n\n## Contributing and security\nPrivate audit link\n\n## License\nApache-2.0\n')
        self.write('SECURITY.md', '# Security\n\nDo not put credentials in issues. Private contact pending.\n\n## Operator requirements\nUse secrets.\n')
        self.write('DEPLOYMENT.md', 'git clone https://github.com/krishnavmk/indicsetu.git\ncd indicsetu\n')
        self.write('docs/open-source-readiness.md')
        self.write('docs/implementation_plan.md')
        self.write('.gitleaksignore')
        destination = self.base / 'public'
        export_source(self.root, destination, 'krishnavmk/indicsetu-translator')
        self.assertFalse((destination / 'docs/open-source-readiness.md').exists())
        self.assertFalse((destination / 'docs/implementation_plan.md').exists())
        self.assertFalse((destination / '.gitleaksignore').exists())
        self.assertNotIn('Private history', (destination / 'README.md').read_text())
        self.assertIn('indicsetu-translator.git', (destination / 'DEPLOYMENT.md').read_text())
        self.assertIn('/indicsetu-translator/security/advisories/new', (destination / 'SECURITY.md').read_text())
        self.assertIn('Private audit link', (self.root / 'README.md').read_text())

    def test_public_repository_argument_cannot_inject_links_or_paths(self):
        for name in ['../outside', 'owner/name?query=secret', 'https://github.com/owner/name']:
            with self.subTest(name=name), self.assertRaises(ValueError):
                export_source(self.root, self.base / 'public', name)

    def test_parent_directory_symlink_cannot_export_external_files(self):
        self.write('module/config.txt')
        subprocess.run(['git', 'add', '.'], cwd=self.root, check=True)
        (self.root / 'module/config.txt').unlink()
        (self.root / 'module').rmdir()
        outside = self.base / 'outside'
        outside.mkdir()
        (outside / 'config.txt').write_text('synthetic private configuration')
        (self.root / 'module').symlink_to(outside, target_is_directory=True)
        with self.assertRaises(ValueError):
            export_source(self.root, self.base / 'public')

    def test_common_auth_files_are_not_exported(self):
        for name in ['.npmrc', '.pypirc', '.netrc', '.aws/credentials', 'id_ed25519', 'private.p8', 'README.md']:
            self.write(name)
        destination = self.base / 'public'
        self.assertEqual(export_source(self.root, destination), 1)
        self.assertTrue((destination / 'README.md').exists())

    def test_dangling_destination_symlink_is_refused(self):
        (self.base / 'public').symlink_to(self.base / 'unexpected')
        with self.assertRaises(ValueError):
            export_source(self.root, self.base / 'public')
        self.assertFalse((self.base / 'unexpected').exists())
