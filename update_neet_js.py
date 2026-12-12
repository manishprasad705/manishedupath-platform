from pathlib import Path

p = Path(r"static\js\neet.js")
txt = p.read_text(encoding="utf-8", errors="replace")

old_subj = 'const subjects = ["Physics", "Chemistry", "Math"];'
new_subj = 'const subjects = ["Physics", "Chemistry", "Biology"];'
if old_subj in txt:
    txt = txt.replace(old_subj, new_subj, 1)

old_keys = 'if ((e.ctrlKey || e.metaKey) && ["c", "x", "u", "a", "s"].includes(key)) {'
new_keys = '''if (key === "printscreen" || e.keyCode === 44) {
          e.preventDefault();
          try { navigator.clipboard && navigator.clipboard.writeText && navigator.clipboard.writeText(""); } catch (_) {}
          this.triggerViolation("print_screen_attempt");
          return;
        }
        if ((e.ctrlKey || e.metaKey) && ["c", "x", "u", "a", "s", "p"].includes(key)) {'''

if old_keys in txt and "print_screen_attempt" not in txt:
    txt = txt.replace(old_keys, new_keys, 1)

p.write_text(txt, encoding="utf-8")
print("DONE: static\\js\\neet.js updated")