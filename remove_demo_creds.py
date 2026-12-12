import re
from pathlib import Path

targets = [
    Path(r"templates\index.html"),
    Path(r"templates\local_check.html"),
    Path(r"static\js\app.js"),
    Path(r"static\js\admin.js"),
]

patterns = [
    r"Quick Local Test Accounts",
    r"Manishprasad705",
    r"student123",
    r"employer123",
]

changed = []
for f in targets:
    if not f.exists():
        continue
    raw = f.read_text(encoding="utf-8", errors="replace")
    if not any(re.search(p, raw, flags=re.IGNORECASE) for p in patterns):
        continue
    lines = raw.splitlines(keepends=True)
    filtered = [
        ln for ln in lines
        if not any(re.search(p, ln, flags=re.IGNORECASE) for p in patterns)
    ]
    new_txt = "".join(filtered)
    if new_txt != raw:
        f.write_text(new_txt, encoding="utf-8")
        changed.append(str(f))

print("UPDATED FILES:", changed if changed else "None matched in top files")