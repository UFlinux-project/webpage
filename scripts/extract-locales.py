"""Extract the website's source messages into its gettext template.

Every Python source under scripts/ is scanned, so a new module needs no change here. The
catalogues are pruned in the same pass: an entry whose msgid the sources no longer contain
is obsolete, and msgmerge only ever marks those with a leading "#~", which no reader sees
and no build reads. tests/test_site.py checks the same two properties, so a catalogue that
drifts from the template fails the suite rather than the next translator's patience.
"""
import ast
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
KEYWORDS = {"t", "tr"}  # the two translation lookups the build defines


def source_messages():
    """Every literal the sources ask a catalogue to translate."""
    messages = set()
    for path in sorted((root / "scripts").glob("*.py")):
        for node in ast.walk(ast.parse(path.read_text())):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                    and node.func.id in KEYWORDS and node.args
                    and isinstance(node.args[0], ast.Constant)
                    and isinstance(node.args[0].value, str)):
                messages.add(node.args[0].value)
    return messages


def write_template(messages):
    entries = ['msgid ""', 'msgstr ""', '"Project-Id-Version: uflinux-webpage\\n"',
               '"Content-Type: text/plain; charset=UTF-8\\n"',
               '"Content-Transfer-Encoding: 8bit\\n"']
    for message in sorted(messages):
        entries.extend(["", "msgid " + json.dumps(message, ensure_ascii=False), 'msgstr ""'])
    (root / "po/uflinux-webpage.pot").write_text("\n".join(entries) + "\n")


def entry_message(lines):
    """The msgid of a catalogue entry, or None for a block that is not one."""
    message, collecting = None, False
    for line in lines:
        if line.startswith("msgid "):
            message, collecting = json.loads(line[6:]), True
        elif collecting and line.startswith('"'):
            message += json.loads(line)
        elif line.startswith("msgstr"):
            collecting = False
    return message


def po_entries(text):
    """The file as (msgid, block) pairs; obsolete blocks are not entries and do not appear."""
    for block in text.split("\n\n"):
        lines = [line for line in block.split("\n") if not line.startswith("#~")]
        message = entry_message(lines)
        if message is not None:
            yield message, "\n".join(line for line in lines if line.strip())


def po_msgids(text):
    return {message for message, _ in po_entries(text)}


def pruned_text(text, messages):
    """The same catalogue without its obsolete entries, every remaining entry verbatim."""
    kept, removed = [], 0
    for block in text.split("\n\n"):
        lines = []
        for line in block.split("\n"):
            if line.startswith("#~"):
                removed += 1
            else:
                lines.append(line)
        while lines and not lines[0].strip():
            lines.pop(0)
        while lines and not lines[-1].strip():
            lines.pop()
        message = entry_message(lines)
        if not lines or (message and message not in messages):
            removed += 1
            continue
        kept.append("\n".join(lines))
    return "\n\n".join(kept) + "\n", removed


def prune_catalogues(messages):
    """Drop obsolete and unknown entries from every catalogue; report what each lost."""
    removed = {}
    for path in sorted((root / "po").glob("*.po")):
        text = path.read_text()
        pruned, count = pruned_text(text, messages)
        if pruned != text:
            path.write_text(pruned)
            removed[path.name] = count
    return removed


if __name__ == "__main__":
    messages = source_messages()
    write_template(messages)
    removed = prune_catalogues(messages)
    print(f'{len(messages)} messages in po/uflinux-webpage.pot'
          + ('; pruned ' + ', '.join(f'{name} ({count})'
                                     for name, count in sorted(removed.items()))
             if removed else '; every catalogue already matches'))
