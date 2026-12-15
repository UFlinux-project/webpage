"""Extract the website's source messages into its gettext template."""
import ast
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sources = [ast.parse((root / "scripts" / name).read_text())
           for name in ("build.py", "showcase.py", "language_picker.py")]
messages = {
    node.args[0].value for source in sources for node in ast.walk(source)
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
        and node.func.id in {"t", "tr"} and node.args
        and isinstance(node.args[0], ast.Constant)
        and isinstance(node.args[0].value, str))
}
entries = ['msgid ""', 'msgstr ""', '"Project-Id-Version: uflinux-webpage\\n"',
           '"Content-Type: text/plain; charset=UTF-8\\n"', '"Content-Transfer-Encoding: 8bit\\n"']
for message in sorted(messages):
    entries.extend(["", "msgid " + json.dumps(message, ensure_ascii=False), 'msgstr ""'])
(root / "po/uflinux-webpage.pot").write_text("\n".join(entries) + "\n")
