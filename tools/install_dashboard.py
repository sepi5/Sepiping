#!/usr/bin/env python3
"""Install SepiPing's custom dashboard component into upstream v2rayNG."""
from pathlib import Path
import shutil
import sys

repo = Path(sys.argv[1])
source = repo / "custom-ui/SepiPingHero.kt"
target = repo / "V2rayNG/app/src/main/java/com/v2ray/ang/ui/mobile/main/component/SepiPingHero.kt"
main = repo / "V2rayNG/app/src/main/java/com/v2ray/ang/ui/mobile/main/component/MainScreen.kt"

if not source.is_file() or not main.is_file():
    raise SystemExit("Required SepiPing UI source or upstream MainScreen is missing.")

target.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile(source, target)

text = main.read_text(encoding="utf-8")
anchor = "                        if (groups.size > 1) {"
insertion = """                        SepiPingHero(
                            groupCount = groups.size,
                            isConnected = isRunning,
                            modifier = Modifier.padding(horizontal = 16.dp, vertical = 10.dp)
                        )

                        if (groups.size > 1) {"""
if "SepiPingHero(" not in text:
    if anchor not in text:
        raise SystemExit("MainScreen insertion point changed; refusing a partial UI patch.")
    text = text.replace(anchor, insertion, 1)
main.write_text(text, encoding="utf-8")

fa = repo / "V2rayNG/app/src/main/res/values-fa/strings.xml"
if fa.exists():
    strings = fa.read_text(encoding="utf-8")
    import re
    strings, count = re.subn(
        r'(<string name="title_server"[^>]*>).*?(</string>)',
        r'\1SepiPing\2',
        strings,
        count=1
    )
    if count:
        fa.write_text(strings, encoding="utf-8")

print("Installed the SepiPing branded dashboard hero and Persian title.")
