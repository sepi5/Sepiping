#!/usr/bin/env python3
"""Apply SepiPing display branding to a checked-out v2rayNG source tree."""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

root = Path(sys.argv[1])
if not root.is_dir():
    raise SystemExit(f"Source directory not found: {root}")

changed = []
for path in root.rglob("strings.xml"):
    try:
        tree = ET.parse(path)
    except (ET.ParseError, OSError):
        continue
    touched = False
    for node in tree.iter("string"):
        if node.attrib.get("name") in {"app_name", "app_name_full", "app_name_short"}:
            node.text = "SepiPing"
            touched = True
    if touched:
        tree.write(path, encoding="utf-8", xml_declaration=True)
        changed.append(str(path))

if not changed:
    raise SystemExit("Could not find app_name string resource; refusing to build an unbranded APK.")

print("Updated app name in:")
for item in changed:
    print(" -", item)
print("Note: upstream VPN engine and protocol support are retained; visual theme/icon customization is a separate next step.")
