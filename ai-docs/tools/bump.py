"""Set the version everywhere it stands: python ai-docs/tools/bump.py 1.41.0   (the CHANGELOG entry stays yours to write)"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PLACES = (("plugin.json", r'("version": ")[\d.]+(")'), (".claude-plugin/plugin.json", r'("version": ")[\d.]+(")'),
          ("scripts/mpw.py", r'(?m)(^VERSION = ")[\d.]+(")'), ("skills/mapwright/SKILL.md", r"(?m)(^\s+version: )[\d.]+()"))


def main():
    if len(sys.argv) != 2 or not re.fullmatch(r"\d+\.\d+\.\d+", sys.argv[1]):
        sys.exit("usage: bump.py X.Y.Z")
    new = []
    for path, pat in PLACES:                    # all are read before any is written
        with open(os.path.join(ROOT, path), encoding="utf-8", newline="") as f:
            text, n = re.subn(pat, lambda m: m.group(1) + sys.argv[1] + m.group(2), f.read())
        if n != 1:
            sys.exit("%s: the version stands there %d times, not once; nothing was changed" % (path, n))
        new.append((path, text))
    for path, text in new:
        with open(os.path.join(ROOT, path), "w", encoding="utf-8", newline="") as f:
            f.write(text)
    print("version %s in %s" % (sys.argv[1], ", ".join(p for p, _ in PLACES)))


if __name__ == "__main__":
    main()
