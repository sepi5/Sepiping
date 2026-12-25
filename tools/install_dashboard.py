#!/usr/bin/env python3
"""Apply SepiPing's Persian branding and rounded server cards."""
from pathlib import Path
import re
import sys

repo = Path(sys.argv[1])
server_list = repo / "V2rayNG/app/src/main/java/com/v2ray/ang/ui/mobile/main/component/MainServerPager.kt"
if not server_list.is_file():
    raise SystemExit("MainServerPager.kt is missing.")
rows = server_list.read_text(encoding="utf-8")
if "RoundedCornerShape(20.dp)" not in rows:
    rows = rows.replace(
        "import androidx.compose.foundation.shape.CircleShape",
        "import androidx.compose.foundation.shape.CircleShape\nimport androidx.compose.foundation.shape.RoundedCornerShape",
        1,
    )
    anchor = """.fillMaxWidth()
            .height(IntrinsicSize.Min)
            .semantics {"""
    card_style = """.fillMaxWidth()
            .padding(horizontal = 12.dp, vertical = 5.dp)
            .clip(RoundedCornerShape(20.dp))
            .background(
                if (isSelected) MaterialTheme.colorScheme.secondaryContainer
                else MaterialTheme.colorScheme.surfaceContainerLow
            )
            .height(IntrinsicSize.Min)
            .semantics {"""
    if anchor not in rows:
        raise SystemExit("Server row style insertion point changed.")
    rows = rows.replace(anchor, card_style, 1)
    server_list.write_text(rows, encoding="utf-8")

fa = repo / "V2rayNG/app/src/main/res/values-fa/strings.xml"
if fa.exists():
    strings = fa.read_text(encoding="utf-8")
    strings, count = re.subn(
        r'(<string name="title_server"[^>]*>).*?(</string>)',
        r'\1SepiPing\2',
        strings,
        count=1,
    )
    if count:
        fa.write_text(strings, encoding="utf-8")

print("Applied SepiPing rounded server cards and Persian title.")
