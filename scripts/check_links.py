"""Check that every relative link/image in a Markdown file resolves. Usage: check_links.py FILE..."""
import re
import sys
from pathlib import Path

bad = 0
for f in map(Path, sys.argv[1:]):
    for m in re.finditer(r"!?\[[^\]]*\]\(([^)\s]+)\)", f.read_text()):
        target = m.group(1).split("#")[0]
        if not target or re.match(r"[a-z]+://", target):
            continue
        if not (f.parent / target).exists():
            bad += 1
            print(f"✗ {f}: {m.group(1)}")
print("✓ all links resolve" if not bad else f"{bad} broken")
sys.exit(1 if bad else 0)
