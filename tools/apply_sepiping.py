#!/usr/bin/env python3
"""Apply SepiPing visual defaults to the checked-out v2rayNG Android source."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
theme = root / "V2rayNG/app/src/main/java/com/v2ray/ang/ui/mobile/compose/Theme.kt"
if not theme.is_file():
    raise SystemExit(f"Theme source not found: {theme}")

source = theme.read_text(encoding="utf-8")
light = """private val LightColor = lightColorScheme(
    primary = Color(0xFF6D28D9),
    onPrimary = Color(0xFFFFFFFF),
    primaryContainer = Color(0xFFE9D5FF),
    onPrimaryContainer = Color(0xFF2E1065),
    secondary = Color(0xFF9333EA),
    onSecondary = Color(0xFFFFFFFF),
    secondaryContainer = Color(0xFFF3E8FF),
    onSecondaryContainer = Color(0xFF3B0764),
    tertiary = Color(0xFF0F9D8A),
    onTertiary = Color(0xFFFFFFFF),
    tertiaryContainer = Color(0xFFCCFBF1),
    onTertiaryContainer = Color(0xFF042F2E),
    error = Color(0xFFBA1A1A),
    errorContainer = Color(0xFFFFDAD6),
    onError = Color(0xFFFFFFFF),
    onErrorContainer = Color(0xFF410002),
    background = Color(0xFFFFFBFF),
    onBackground = Color(0xFF1D1925),
    surface = Color(0xFFFFFBFF),
    onSurface = Color(0xFF1D1925),
    surfaceVariant = Color(0xFFEDE5F5),
    onSurfaceVariant = Color(0xFF4D4358),
    outline = Color(0xFF81758D),
    outlineVariant = Color(0xFFD0C4D9),
    inverseSurface = Color(0xFF322D39),
    inverseOnSurface = Color(0xFFF7F0FA),
    inversePrimary = Color(0xFFD0BCFF),
    scrim = Color(0xFF000000),
    surfaceTint = Color(0xFF6D28D9),
    surfaceContainerLowest = Color(0xFFFFFFFF),
    surfaceContainerLow = Color(0xFFFAF5FF),
    surfaceContainer = Color(0xFFF5EEFA),
    surfaceContainerHigh = Color(0xFFEFE7F5),
    surfaceContainerHighest = Color(0xFFE9E0F0),
)

"""
dark = """private val DarkColor = darkColorScheme(
    primary = Color(0xFFD0BCFF),
    onPrimary = Color(0xFF381E72),
    primaryContainer = Color(0xFF4F378B),
    onPrimaryContainer = Color(0xFFE9DDFF),
    secondary = Color(0xFFE0B6FF),
    onSecondary = Color(0xFF49236A),
    secondaryContainer = Color(0xFF613B83),
    onSecondaryContainer = Color(0xFFF2DAFF),
    tertiary = Color(0xFF80D8C8),
    onTertiary = Color(0xFF003731),
    tertiaryContainer = Color(0xFF005047),
    onTertiaryContainer = Color(0xFF9DF2E2),
    error = Color(0xFFFFB4AB),
    errorContainer = Color(0xFF93000A),
    onError = Color(0xFF690005),
    onErrorContainer = Color(0xFFFFDAD6),
    background = Color(0xFF15111C),
    onBackground = Color(0xFFEAE0F2),
    surface = Color(0xFF15111C),
    onSurface = Color(0xFFEAE0F2),
    surfaceVariant = Color(0xFF494052),
    onSurfaceVariant = Color(0xFFD0C4D9),
    outline = Color(0xFF988DA4),
    outlineVariant = Color(0xFF494052),
    inverseSurface = Color(0xFFEAE0F2),
    inverseOnSurface = Color(0xFF322D39),
    inversePrimary = Color(0xFF6D28D9),
    scrim = Color(0xFF000000),
    surfaceTint = Color(0xFFD0BCFF),
    surfaceContainerLowest = Color(0xFF100D16),
    surfaceContainerLow = Color(0xFF1D1825),
    surfaceContainer = Color(0xFF211B2A),
    surfaceContainerHigh = Color(0xFF2C2536),
    surfaceContainerHighest = Color(0xFF382F43),
)

// SepiPing semantic colors
"""
source, n1 = re.subn(r"private val LightColor = lightColorScheme\([\s\S]*?\n\)\n\n", light, source, count=1)
source, n2 = re.subn(r"private val DarkColor = darkColorScheme\([\s\S]*?\n\)\n\n// Semantic Colors\n", dark, source, count=1)
source = source.replace("Color(0xFF009966) // Green", "Color(0xFF0F9D8A) // Teal")
source = source.replace("Color(0xFFFF0099) // Pink Red", "Color(0xFFE5487E) // Rose")
source = source.replace("Color(0xFFf97910) // Orange", "Color(0xFF9333EA) // Purple")
source = source.replace("Color(0xFF9C9C9C) // Gray", "Color(0xFF9A8EAA) // Muted purple")
source = source.replace("Color(0xFF646464) // Dark Gray", "Color(0xFF746A80) // Dark muted purple")
source = source.replace("MmkvManager.decodeSettingsBool(AppConfig.PREF_DYNAMIC_COLOR, true)", "MmkvManager.decodeSettingsBool(AppConfig.PREF_DYNAMIC_COLOR, false)")
source = source.replace("dynamicColor && Build.VERSION.SDK_INT >= Build.VERSION_CODES.S", "dynamicColor && Build.VERSION.SDK_INT >= Build.VERSION_CODES.S")
if n1 != 1 or n2 != 1:
    raise SystemExit(f"Unexpected theme source format (light={n1}, dark={n2}); refusing partial patch.")
theme.write_text(source, encoding="utf-8")

# Ensure the shipped Persian locale also uses the SepiPing name.
fa = root / "V2rayNG/app/src/main/res/values-fa/strings.xml"
if fa.exists():
    text = fa.read_text(encoding="utf-8")
    text = re.sub(r'(<string name="app_name"[^>]*>).*?(</string>)', r'\1SepiPing\2', text, count=1)
    fa.write_text(text, encoding="utf-8")

print("SepiPing purple light/dark theme applied; dynamic Android wallpaper colors default to off.")
