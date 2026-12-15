import { readFileSync, readdirSync } from 'node:fs';
import gettext from 'gettext-parser';

const directory = new URL('../po/', import.meta.url);
const result = {};
for (const filename of readdirSync(directory).filter(name => name.endsWith('.po')).sort()) {
  const { translations } = gettext.po.parse(readFileSync(new URL(filename, directory)));
  result[filename.slice(0, -3)] = Object.fromEntries(
    Object.values(translations[''] ?? {})
      .filter(entry => entry.msgid && entry.msgstr[0] && !entry.comments?.flag?.includes('fuzzy'))
      .map(entry => [entry.msgid, entry.msgstr[0]])
  );
}
process.stdout.write(JSON.stringify(result));
