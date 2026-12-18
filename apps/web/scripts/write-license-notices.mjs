import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const lock = JSON.parse(fs.readFileSync(path.join(root, 'package-lock.json'), 'utf8'));
function licenseFiles(directory) {
  const result = [];
  for (const item of fs.readdirSync(directory, { withFileTypes: true })) {
    const full = path.join(directory, item.name);
    if (item.isFile() && /^(licen[cs]e|copying)([.-].*)?$/i.test(item.name)) result.push(full);
    else if (item.isDirectory() && item.name !== 'node_modules') result.push(...licenseFiles(full));
  }
  return result;
}

const sections = ['IndicSetu third-party license notices', 'Generated from the installed dependencies and committed lockfile.'];
for (const [location, entry] of Object.entries(lock.packages).sort(([a], [b]) => a.localeCompare(b))) {
  if (!location || (entry.dev && !['node_modules/vite', 'node_modules/rolldown'].includes(location))) continue;
  const directory = path.join(root, location);
  if (!fs.existsSync(directory)) {
    if (entry.optional) continue;
    throw new Error(`Missing installed dependency: ${location}`);
  }
  const licenses = licenseFiles(directory);
  if (location === 'node_modules/victory-vendor') {
    if (entry.version !== '37.3.6') throw new Error('Review the supplemental Victory license for this new version');
    licenses.push(path.join(root, 'licenses', 'victory-vendor-LICENSE.txt'));
  }
  if (!licenses.length) throw new Error(`Missing license text for ${location}; review it before distribution`);
  sections.push(`\n${'='.repeat(72)}\n${location.replace(/^node_modules\//, '')} ${entry.version}\nDeclared license: ${entry.license || 'see text'}\n`);
  for (const file of licenses.sort()) sections.push(fs.readFileSync(file, 'utf8').trim());
}
fs.writeFileSync(path.join(root, 'public', 'THIRD_PARTY_LICENSES.txt'), sections.join('\n\n') + '\n');
console.log('Wrote distributable third-party license texts.');
