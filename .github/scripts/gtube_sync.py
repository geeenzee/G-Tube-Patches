#!/usr/bin/env python3
"""G Tube Patches auto-sync helpers.

Subcommands:
  gate <required> <available>
      Exit 0 if required patcher version <= G Tube's patcher version,
      exit 2 with a clear message otherwise (the anti-repeat brake:
      patches must never require a newer patcher than G Tube ships).
  patcher-version <libs.versions.toml>
      Print the morphe-patcher version from a version catalog.
  apply-sponsorblock-off <repo-root>
      Insert `default = false` into both SponsorBlock patches (our delta
      on top of upstream). Fails loudly if the expected upstream shape
      is not found exactly once per file; never silently overwrites.
  verify-sponsorblock-off <repo-root>
      Exit 0 only if both SponsorBlock patches carry our off default.
  apply-gtube-branding <repo-root>
      Apply our branding delta (patched YouTube defaults to name
      "G Tube", G icon, G startup animation; YT Music upstream
      defaults). Assets from .github/gtube-delta. Fails loudly on
      upstream shape change; never silently overwrites.
  verify-gtube-branding <repo-root>
      Exit 0 only if the branding delta is fully applied.
  apply-gmicrog-vendor <repo-root>
      Point MicroG support at G MicroG (vendor app.gtube, package
      app.gtube.android.gms, account type app.gtube) instead of Morphe
      MicroG. Fails loudly on upstream shape change.
  verify-gmicrog-vendor <repo-root>
      Exit 0 only if the G MicroG vendor delta is fully applied.
  verify-bundle-manifest <.mpp> <version>
      Exit 0 only if the built bundle MANIFEST.MF is ours (Name
      "G Tube Patches", author/source/website geeenzee) at <version>.
  bump-version <gradle.properties>
      Bump patch version in gradle.properties, print the new version.
"""
import re
import sys
import zipfile
from pathlib import Path

SPONSORBLOCK_FILES = [
    "patches/src/main/kotlin/app/morphe/patches/youtube/layout/sponsorblock/SponsorBlockPatch.kt",
    "patches/src/main/kotlin/app/morphe/patches/music/layout/sponsorblock/SponsorBlockPatch.kt",
]
MARKER = "    // G Tube default: off (SponsorBlock API is often blocked by ad-blocking Private DNS).\n    default = false,\n"
NAME_LINE = '    name = "SponsorBlock",\n'


def parse_version(v):
    parts = []
    for piece in v.strip().lstrip("v").split("."):
        digits = re.match(r"\d+", piece)
        parts.append(int(digits.group()) if digits else 0)
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts[:3])


def gate(required, available):
    if parse_version(required) <= parse_version(available):
        print(f"OK: patches require patcher {required} <= G Tube patcher {available}")
        return 0
    print(
        f"STOP: patches require patcher {required}, but G Tube ships patcher "
        f"{available}. Sync ditahan: update G Tube dulu, baru patches menyusul. "
        f"Tidak ada build/release yang dibuat.",
        file=sys.stderr,
    )
    return 2


def patcher_version(catalog_path):
    text = Path(catalog_path).read_text()
    m = re.search(r'^morphe-patcher\s*=\s*"([^"]+)"', text, re.M)
    if not m:
        print(f"STOP: morphe-patcher tidak ditemukan di {catalog_path}", file=sys.stderr)
        return 2
    print(m.group(1))
    return 0


def apply_sponsorblock_off(root):
    for rel in SPONSORBLOCK_FILES:
        path = Path(root) / rel
        if not path.is_file():
            print(f"STOP: file SponsorBlock tidak ada: {rel}", file=sys.stderr)
            return 2
        text = path.read_text()
        if MARKER in text:
            print(f"sudah off: {rel}")
            continue
        if text.count(NAME_LINE) != 1:
            print(
                f"STOP: pola upstream berubah di {rel} "
                f"(name SponsorBlock ditemukan {text.count(NAME_LINE)}x). "
                f"Konflik delta kita — sync dibatalkan, tidak ditimpa diam-diam.",
                file=sys.stderr,
            )
            return 2
        # If upstream ever adds its own default right after the name, refuse
        # to guess; a human must reconcile.
        after = text.split(NAME_LINE, 1)[1]
        if after.startswith("    default ="):
            print(
                f"STOP: upstream kini punya default sendiri di {rel}. "
                f"Perlu rekonsiliasi manual sebelum sync.",
                file=sys.stderr,
            )
            return 2
        path.write_text(text.replace(NAME_LINE, NAME_LINE + MARKER, 1))
        print(f"SponsorBlock off diterapkan: {rel}")
    return verify_sponsorblock_off(root)


def verify_sponsorblock_off(root):
    for rel in SPONSORBLOCK_FILES:
        text = (Path(root) / rel).read_text()
        if text.count(MARKER) != 1:
            print(f"STOP: SponsorBlock default off tidak terverifikasi di {rel}", file=sys.stderr)
            return 2
    print("OK: SponsorBlock default off terverifikasi (YouTube + Music)")
    return 0


def bump_version(properties_path):
    path = Path(properties_path)
    text = path.read_text()
    m = re.search(r"^version\s*=\s*(\d+)\.(\d+)\.(\d+)\s*$", text, re.M)
    if not m:
        print(f"STOP: version tidak ditemukan di {properties_path}", file=sys.stderr)
        return 2
    new = f"{m.group(1)}.{m.group(2)}.{int(m.group(3)) + 1}"
    path.write_text(text[: m.start()] + f"version = {new}" + text[m.end():])
    print(new)
    return 0

# --- G Tube branding delta -------------------------------------------------
# Owner choice 2026-12-21: patched YouTube defaults to name "G Tube",
# the G launcher icon, and the G startup animation (not Morphe M).
# YT Music keeps upstream defaults. Assets live in .github/gtube-delta/
# (preserved across sync tree replacement, like the workflows) and are
# copied over the bundled "custom" template resources, so the existing
# Custom branding machinery carries them. Every text edit below must
# match upstream exactly once, or already be applied; anything else is
# a conflict and the sync fails instead of silently overwriting.

BRANDING_BASE = "patches/src/main/kotlin/app/morphe/patches/shared/layout/branding/BaseCustomBrandingPatch.kt"
BRANDING_FINGERPRINTS = "patches/src/main/kotlin/app/morphe/patches/shared/layout/branding/Fingerprints.kt"
BRANDING_STARTUP = "patches/src/main/kotlin/app/morphe/patches/shared/layout/branding/StartupAnimationResourcePatch.kt"
EXT_BRANDING = "extensions/shared-youtube/library/src/main/java/app/morphe/extension/shared/patches/CustomBrandingPatch.java"
EXT_SPLASH = "extensions/shared-youtube/library/src/main/java/app/morphe/extension/shared/patches/SplashAnimationPatch.java"
STRINGS_YOUTUBE = "patches/src/main/resources/addresources/values/youtube/strings.xml"
ARRAYS_YOUTUBE = "patches/src/main/resources/addresources/values/youtube/arrays.xml"
EXT_DISCORD_RPC = "extensions/shared-youtube/library/src/main/java/app/morphe/extension/shared/discordrpc/DiscordRpcPatch.java"
STRINGS_SHARED = "patches/src/main/resources/addresources/values/shared-youtube/strings.xml"
EXT_SETTINGS = "extensions/shared-youtube/library/src/main/java/app/morphe/extension/shared/settings/SharedYouTubeSettings.java"
BASE_THEME = "patches/src/main/kotlin/app/morphe/patches/shared/layout/theme/BaseThemePatch.kt"

BRANDING_EDITS = [
    # Bundle metadata (MANIFEST.MF Name/Author/Source/Website shown in
    # G Tube Sources). Sync tree replacement restored upstream Morphe
    # values in 1.0.7, so the imported bundle read "Morphe Patches";
    # this delta reapplies ours and verify fails if it ever slips again.
    ("patches/build.gradle.kts",
     '        name = providers.gradleProperty("patchesName").getOrElse("Morphe Patches")\n'
     '        description = "Patches for Morphe"\n'
     '        source = "git@github.com:MorpheApp/morphe-patches.git"\n'
     '        author = "MorpheApp"\n'
     '        contact = "na"\n'
     '        website = "https://morphe.software"',
     '        name = providers.gradleProperty("patchesName").getOrElse("G Tube Patches")\n'
     '        description = "Patches for G Tube (fork of Morphe Patches)"\n'
     '        source = "git@github.com:geeenzee/G-Tube-Patches.git"\n'
     '        author = "geeenzee"\n'
     '        contact = "na"\n'
     '        website = "https://github.com/geeenzee/G-Tube-Patches"'),
    (BRANDING_BASE,
     "                val iconStyle = resolveIconStyle(appIconStyle, customIcon)\n\n                // The icon the app starts with",
     "                val iconStyle = resolveIconStyle(appIconStyle, customIcon, isYouTubeMusic)\n\n                // The icon the app starts with"),
    (BRANDING_BASE,
     "                    val enabledIconStyle = resolveIconStyle(appIconStyle, customIcon)",
     "                    val enabledIconStyle = resolveIconStyle(appIconStyle, customIcon, isYouTubeMusic)"),
    (BRANDING_BASE,
     "    val iconStyle = resolveIconStyle(appIconStyle, customIcon)\n\n    // Nothing to replace",
     "    val iconStyle = resolveIconStyle(appIconStyle, customIcon, isYouTubeMusic)\n\n    // Nothing to replace"),
    (BRANDING_BASE,
     "                    val enabledNameIndex = if (useCustomName) numberOfPresetAppNames else 1 // 1 indexing",
     "                    // G Tube: YouTube defaults to preset name 2 (\"G Tube\"); YT Music keeps 1.\n"
     "                    val enabledNameIndex = if (useCustomName) numberOfPresetAppNames else if (isYouTubeMusic) 1 else 2 // 1 indexing"),
    (BRANDING_BASE,
     "        if (appIconStyle == CUSTOM_USER_ICON_STYLE_NAME && !useCustomIcon) {",
     "        // G Tube: for YouTube the bundled custom icon is the G icon, so no folder is required.\n"
     "        if (appIconStyle == CUSTOM_USER_ICON_STYLE_NAME && !useCustomIcon && isYouTubeMusic) {"),
    (BRANDING_BASE,
     "        if (useCustomIcon) {\n            preferences += ListPreference(\n                key = \"morphe_custom_branding_icon\",",
     "        // G Tube: YouTube defaults to the bundled G icon, so its icon\n"
     "        // preference must list the custom style even without a user folder.\n"
     "        if (useCustomIcon || !isYouTubeMusic) {\n            preferences += ListPreference(\n                key = \"morphe_custom_branding_icon\","),
    (BRANDING_BASE,
     "                NumberOfPresetAppNamesExtensionFingerprint.method.returnEarly(numberOfPresetAppNames)",
     "                NumberOfPresetAppNamesExtensionFingerprint.method.returnEarly(numberOfPresetAppNames)\n"
     "                // G Tube: default app name index 2 (\"G Tube\") for YouTube, 1 for YT Music.\n"
     "                PatchedDefaultAppNameIndexExtensionFingerprint.method.returnEarly(if (isYouTubeMusic) 1 else 2)"),
    (BRANDING_BASE,
     "                        customIcon,\n                        customName\n                    )",
     "                        customIcon,\n                        customName,\n                        isYouTubeMusic\n                    )"),
    (BRANDING_BASE,
     "    customIcon: String?,\n    customName: String?\n) {",
     "    customIcon: String?,\n    customName: String?,\n    isYouTubeMusic: Boolean\n) {"),
    (BRANDING_BASE,
     "/**\n * The icon style to use, resolving the 'Automatic' option value.\n */\n"
     "private fun resolveIconStyle(appIconStyle: String?, customIcon: String?): String =\n"
     "    appIconStyle\n"
     "        ?: if (customIcon != null) CUSTOM_USER_ICON_STYLE_NAME else DEFAULT_ICON_STYLE_NAME",
     "/**\n * The icon style to use, resolving the 'Automatic' option value.\n"
     " * G Tube: YouTube defaults to the bundled G icon (the custom template);\n"
     " * YT Music keeps the upstream default.\n */\n"
     "private fun resolveIconStyle(appIconStyle: String?, customIcon: String?, isYouTubeMusic: Boolean): String =\n"
     "    appIconStyle\n"
     "        ?: if (customIcon != null || !isYouTubeMusic) CUSTOM_USER_ICON_STYLE_NAME else DEFAULT_ICON_STYLE_NAME"),
    (BRANDING_BASE,
     "            'Automatic' uses the custom icon if one is provided, and otherwise 'Black'.",
     "            'Automatic' uses the custom icon if one is provided, otherwise the G Tube icon for YouTube and 'Black' for YT Music."),
    (BRANDING_FINGERPRINTS,
     "internal object NotificationBuilderFingerprint",
     "internal object PatchedDefaultAppNameIndexExtensionFingerprint : Fingerprint(\n"
     "    definingClass = EXTENSION_CLASS,\n"
     "    name = \"patchedDefaultAppNameIndex\",\n"
     "    accessFlags = listOf(AccessFlags.PRIVATE, AccessFlags.STATIC),\n"
     "    returnType = \"I\",\n"
     "    parameters = listOf()\n"
     ")\n\n"
     "internal object NotificationBuilderFingerprint"),
    (BRANDING_STARTUP,
     '                "morphe_startup_animation_play.json"',
     '                "morphe_startup_animation_play.json",\n'
     '                // G Tube startup animation for the bundled G icon.\n'
     '                "gtube_startup_animation.json"'),
    (EXT_BRANDING,
     '                case PLAY, PLAY_BLACK -> "morphe_startup_animation_play";\n                default -> null;',
     '                case PLAY, PLAY_BLACK -> "morphe_startup_animation_play";\n'
     '                // G Tube: the bundled custom icon is the G icon, with its own animation.\n'
     '                case CUSTOM -> "gtube_startup_animation";\n'
     '                default -> null;'),
    (EXT_BRANDING,
     "    public static int getDefaultAppNameIndex() {\n"
     "        return userProvidedCustomName()\n"
     "                ? numberOfPresetAppNames()\n"
     "                : 1;\n"
     "    }",
     "    public static int getDefaultAppNameIndex() {\n"
     "        return userProvidedCustomName()\n"
     "                ? numberOfPresetAppNames()\n"
     "                : patchedDefaultAppNameIndex();\n"
     "    }\n\n"
     "    /**\n"
     "     * Injection point. G Tube patches set this to 2 (\"G Tube\") for\n"
     "     * YouTube and keep 1 for YT Music.\n"
     "     */\n"
     "    @SuppressWarnings(\"SameReturnValue\")\n"
     "    private static int patchedDefaultAppNameIndex() {\n"
     "        // Modified during patching, but requires a default if custom branding is excluded.\n"
     "        return 1;\n"
     "    }"),
    (EXT_SPLASH,
     "    public static SplashScreenAnimationStyle getDefaultStyle() {\n"
     "        return isRiveIncluded()\n"
     "                ? SplashScreenAnimationStyle.RIVE_GLOW_MORPHE\n"
     "                : getDefaultLottieStyle();\n"
     "    }",
     "    public static SplashScreenAnimationStyle getDefaultStyle() {\n"
     "        // G Tube: default splash is the Lottie animation matching the\n"
     "        // launcher icon (the G animation for the G icon), not the\n"
     "        // Morphe Rive glow. Glow styles stay selectable in settings.\n"
     "        return getDefaultLottieStyle();\n"
     "    }"),
    (BRANDING_BASE,
     "                        } else {\n"
     "                            // The YT application name can appear in some places alongside the system\n"
     "                            // YouTube app, such as the settings app list and in the \"open with\" file picker.\n"
     "                            // Because the YouTube app cannot be completely uninstalled and only disabled,\n"
     "                            // use a custom name for this situation to disambiguate which app is which.\n"
     "                            \"@string/morphe_custom_branding_name_entry_2\"\n"
     "                        }",
     "                        } else if (isYouTubeMusic) {\n"
     "                            // The YT application name can appear in some places alongside the system\n"
     "                            // YouTube app, such as the settings app list and in the \"open with\" file picker.\n"
     "                            // Because the YouTube app cannot be completely uninstalled and only disabled,\n"
     "                            // use a custom name for this situation to disambiguate which app is which.\n"
     "                            \"@string/morphe_custom_branding_name_entry_2\"\n"
     "                        } else {\n"
     "                            // G Tube: literal application label, so the manager's\n"
     "                            // patched-result screen and the system app list read\n"
     "                            // \"G Tube\" straight from the manifest instead of\n"
     "                            // resolving the preset string resource.\n"
     "                            \"G Tube\"\n"
     "                        }"),
    (STRINGS_YOUTUBE,
     '<string name="morphe_custom_branding_name_entry_2" translatable="false">YouTube Morphe</string>',
     '<string name="morphe_custom_branding_name_entry_2" translatable="false">G Tube</string>'),
    (STRINGS_YOUTUBE,
     '<string name="morphe_custom_branding_name_entry_3" translatable="false">YT Morphe</string>',
     '<string name="morphe_custom_branding_name_entry_3" translatable="false">YT G Tube</string>'),
    (ARRAYS_YOUTUBE,
     "        <item>YouTube</item>\n        <item>YouTube Morphe</item>",
     "        <item>YouTube</item>\n        <item>G Tube</item>"),
    (EXT_DISCORD_RPC,
     '        YOUTUBE_MORPHE("YouTube Morphe"),',
     '        YOUTUBE_MORPHE("G Tube"),'),
    (STRINGS_SHARED,
     '<string name="morphe_splash_screen_style_entry_3">Morphe Color</string>',
     '<string name="morphe_splash_screen_style_entry_3">G Tube Color</string>'),
    (STRINGS_SHARED,
     '<string name="morphe_splash_screen_style_entry_5">Morphe Monochrome</string>',
     '<string name="morphe_splash_screen_style_entry_5">G Tube Monochrome</string>'),
    (STRINGS_SHARED,
     '<string name="morphe_custom_branding_icon_entry_7">Custom</string>',
     '<string name="morphe_custom_branding_icon_entry_7">G Tube</string>'),
    # G Tube aurora default theme colors (owner 2026-12-21): deep
    # violet-blue dark background, soft lavender light background.
    # Defaults only; the user can change them in G Tube settings.
    (EXT_SETTINGS,
     'public static final EnumSetting<ThemeColorDark> THEME_COLOR_DARK = new EnumSetting<>("morphe_theme_color_dark", ThemeColorDark.PURE_BLACK, true);',
     'public static final EnumSetting<ThemeColorDark> THEME_COLOR_DARK = new EnumSetting<>("morphe_theme_color_dark", ThemeColorDark.CUSTOM, true); // G Tube aurora default'),
    (EXT_SETTINGS,
     'public static final EnumSetting<ThemeColorLight> THEME_COLOR_LIGHT = new EnumSetting<>("morphe_theme_color_light", ThemeColorLight.WHITE, true);',
     'public static final EnumSetting<ThemeColorLight> THEME_COLOR_LIGHT = new EnumSetting<>("morphe_theme_color_light", ThemeColorLight.CUSTOM, true); // G Tube aurora default'),
    # Upstream v2.7+ dropped the availability argument from these
    # StringSetting constructors (sync gagal 2026-12-23..28 karenanya).
    (EXT_SETTINGS,
     'new StringSetting("morphe_theme_color_dark_custom", "#0F0F0F", true);',
     'new StringSetting("morphe_theme_color_dark_custom", "#1B1233", true); // G Tube aurora'),
    (EXT_SETTINGS,
     'new StringSetting("morphe_theme_color_light_custom", "#FFFFFF", true);',
     'new StringSetting("morphe_theme_color_light_custom", "#ECE7FF", true); // G Tube aurora'),
    (BASE_THEME,
     'internal const val DEFAULT_THEME_COLOR_DARK = "@android:color/black"',
     'internal const val DEFAULT_THEME_COLOR_DARK = "#1B1233" // G Tube aurora'),
    (BASE_THEME,
     'internal const val DEFAULT_THEME_COLOR_LIGHT = "@android:color/white"',
     'internal const val DEFAULT_THEME_COLOR_LIGHT = "#ECE7FF" // G Tube aurora'),
]


# Delta asset (relative to .github/gtube-delta) -> resource path in repo.
BRANDING_EDITS += [
    ("extensions/reddit/src/main/java/app/morphe/extension/reddit/ui/MorpheSettingsIconVectorDrawable.java",
     'createPathFromPathData("M4.716,3.50031 C2.84895,3.50031,2.50031,4.91697,2.50031,5.76697 L2.50031,18.347 C2.55522,19.5369,3.34356,20.5003,4.49674,20.5003 C5.64992,20.5003,6.63835,19.537,6.69327,18.347 L6.69327,10.697 C8.23084,12.5103,9.30955,15.627,12.0003,15.7403 C15.7934,15.7403,17.9174,6.59783,21.5003,5.96401 C21.4703,4.73698,21.0961,3.50031,19.284,3.50031 C17.417,3.50031,15.8991,6.33364,14.9656,7.5803 C14.0321,8.82696,13.5928,10.187,12.0003,10.187 C10.4078,10.187,9.9136,8.77034,9.03499,7.58034 C8.10146,6.33364,6.58305,3.50031,4.716,3.50031 Z")',
     'createPathFromPathData("M19.8,8.2 A8.4,8.4 0 1,0 19.8,15.8 L19.8,12.6 L13.4,12.6"); // G Tube: G letter icon'),
    ("extensions/reddit/src/main/java/app/morphe/extension/reddit/ui/MorpheSettingsIconVectorDrawable.java",
     'createPathFromPathData("M17.3067,15.8 L17.3067,18.347 C17.3616,19.537,18.35,20.5003,19.5032,20.5003 C20.6564,20.5003,21.4453,19.537,21.5002,18.347 L21.5002,9.2 C21.5002,7.8742,17.3067,13.9316,17.3067,15.8 Z")',
     'createPathFromPathData("M0,0"); // G Tube: single-path G, no second stroke'),
]

BRANDING_ASSETS = [
    ("gtube_startup_animation.json",
     "patches/src/main/resources/custom-branding/raw/gtube_startup_animation.json"),
    ("morphe_notification_icon_custom.xml",
     "patches/src/main/resources/custom-branding/drawable/morphe_notification_icon_custom.xml"),
    ("morphe_adaptive_monochrome_custom.xml",
     "patches/src/main/resources/custom-branding/drawable/morphe_adaptive_monochrome_custom.xml"),
] + [
    # G Tube: settings M icon -> G letter (owner choice 2026-12-21).
    (f"settings-icon/{name}",
     f"patches/src/main/resources/settings/drawable/{name}")
    for name in ("morphe_settings_icon_light.xml",
                 "morphe_settings_icon_dark.xml",
                 "morphe_settings_icon_bold_light.xml",
                 "morphe_settings_icon_bold_dark.xml",
                 "morphe_settings_icon_reddit.xml",
                 "morphe_settings_logo.xml")
] + [
    (f"icon/mipmap-{dpi}/morphe_adaptive_{layer}_custom.png",
     f"patches/src/main/resources/custom-branding/mipmap-{dpi}/morphe_adaptive_{layer}_custom.png")
    for dpi in ("mdpi", "hdpi", "xhdpi", "xxhdpi", "xxxhdpi")
    for layer in ("background", "foreground")
]


# --- G Tube label rename ---------------------------------------------------
# Owner choice 2026-12-21: user-visible "Morphe" labels in the patched
# apps (Settings entry title, settings screens, dialogs) read "G Tube".
# Preference keys and internal identifiers stay untouched. Kept as-is:
# names of the actual Morphe icon/header/glow styles (still selectable
# upstream styles), the Spicy Lyrics catalog entry, SponsorBlock
# import/export platform names, and the MicroG recommendation credit.
LABEL_KEEP_KEYS = {
    "morphe_custom_branding_icon_entry_2",
    "morphe_custom_branding_icon_entry_3",
    "morphe_custom_branding_icon_entry_4",
    "morphe_custom_branding_icon_entry_5",
    "morphe_custom_branding_icon_entry_6",
    "morphe_custom_branding_notification_icon_entry_2",
    "morphe_custom_branding_notification_icon_entry_3",
    "morphe_header_logo_entry_2",
    "morphe_header_logo_entry_4",
    "morphe_splash_screen_style_entry_7",
    "morphe_splash_screen_style_entry_8",
    "morphe_music_spicylyrics_key_dialog_instruction",
    "morphe_sb_settings_ie_summary",
    "morphe_sb_settings_ie_summary_warning",
    "gms_core_dialog_conflict_message",
}
REDDIT_SETTINGS = "patches/src/main/kotlin/app/morphe/patches/reddit/misc/settings/SettingsPatch.kt"


def _rename_labels_in_text(text):
    import re
    def sub_string(m):
        if m.group(1) in LABEL_KEEP_KEYS:
            return m.group(0)
        return m.group(0).replace("Morphe", "G Tube")
    text = re.sub(r'<string name="([^"]+)"[^>]*>[^<]*Morphe[^<]*</string>',
                  sub_string, text)
    text = re.sub(r'<item>[^<]*Morphe[^<]*</item>',
                  lambda m: m.group(0).replace("Morphe", "G Tube"), text)
    return text


def rename_morphe_labels(root, apply_changes):
    root = Path(root)
    base = root / "patches/src/main/resources/addresources"
    changed = 0
    for path in sorted(base.glob("values*/**/*.xml")):
        text = path.read_text()
        new = _rename_labels_in_text(text)
        if new != text:
            changed += 1
            if apply_changes:
                path.write_text(new)
    reddit = root / REDDIT_SETTINGS
    if reddit.is_file():
        text = reddit.read_text()
        old = 'strings.resourceOrNull("label_privacy_policy")?.text = "Morphe"'
        new = 'strings.resourceOrNull("label_privacy_policy")?.text = "G Tube"'
        if old in text:
            changed += 1
            if apply_changes:
                reddit.write_text(text.replace(old, new, 1))
    return changed


def verify_morphe_labels(root):
    root = Path(root)
    title = (root / "patches/src/main/resources/addresources/values/shared/strings.xml").read_text()
    if '<string name="morphe_settings_title" translatable="false">G Tube</string>' not in title:
        print("STOP: label Settings belum G Tube", file=sys.stderr)
        return 2
    if rename_morphe_labels(root, apply_changes=False):
        print("STOP: masih ada label Morphe terlihat user yang belum diganti", file=sys.stderr)
        return 2
    print("OK: label user Morphe -> G Tube terverifikasi (gaya ikon/header/glow Morphe tetap)")
    return 0


def apply_gtube_branding(root):
    root = Path(root)
    delta = root / ".github" / "gtube-delta"
    if not delta.is_dir():
        print("STOP: .github/gtube-delta tidak ada; delta branding tidak bisa diterapkan.",
              file=sys.stderr)
        return 2
    for rel, old, new in BRANDING_EDITS:
        path = root / rel
        if not path.is_file():
            print(f"STOP: file branding tidak ada: {rel}", file=sys.stderr)
            return 2
        text = path.read_text()
        if new in text:
            if text.count(new) != 1:
                print(f"STOP: delta branding dobel di {rel}. Konflik — sync dibatalkan.",
                      file=sys.stderr)
                return 2
            print(f"sudah branding G Tube: {rel} ({new[:48]}...)")
            continue
        if text.count(old) != 1:
            print(
                f"STOP: pola upstream berubah di {rel} "
                f"(pola ditemukan {text.count(old)}x). "
                f"Konflik delta branding — sync dibatalkan, tidak ditimpa diam-diam.",
                file=sys.stderr,
            )
            return 2
        path.write_text(text.replace(old, new, 1))
        print(f"branding G Tube diterapkan: {rel}")
    for src_rel, dst_rel in BRANDING_ASSETS:
        src = delta / src_rel
        dst = root / dst_rel
        if not src.is_file():
            print(f"STOP: aset delta hilang: .github/gtube-delta/{src_rel}", file=sys.stderr)
            return 2
        dst.parent.mkdir(parents=True, exist_ok=True)
        if not dst.is_file() or dst.read_bytes() != src.read_bytes():
            dst.write_bytes(src.read_bytes())
            print(f"aset branding G Tube disalin: {dst_rel}")
    rename_morphe_labels(root, apply_changes=True)
    return verify_gtube_branding(root)


def verify_gtube_branding(root):
    root = Path(root)
    delta = root / ".github" / "gtube-delta"
    for rel, _old, new in BRANDING_EDITS:
        text = (root / rel).read_text()
        if text.count(new) != 1:
            print(f"STOP: branding G Tube tidak terverifikasi di {rel}", file=sys.stderr)
            return 2
    for src_rel, dst_rel in BRANDING_ASSETS:
        src, dst = delta / src_rel, root / dst_rel
        if not dst.is_file() or dst.read_bytes() != src.read_bytes():
            print(f"STOP: aset branding G Tube tidak terverifikasi: {dst_rel}",
                  file=sys.stderr)
            return 2
    if verify_morphe_labels(root) != 0:
        return 2
    print("OK: branding G Tube terverifikasi (nama G Tube, ikon G, splash G; Music default upstream)")
    return 0




# --- G MicroG vendor delta --------------------------------------------------
# Owner choice 2026-12-29: patched apps pair with G MicroG (our GmsCore
# fork, package app.gtube.android.gms, account type app.gtube), not
# Morphe MicroG. The vendor constant drives package/authorities/
# permissions/account type; the extension PoTokens service prefixes and
# the default patched package names are hard-coded upstream and are
# repointed here too. The Morphe token API statement is replaced with an
# honest fork statement (its NOTICE terms require that) and the default
# token mode is Local, since the Morphe API is private to official
# Morphe patches. API_STATEMENT_KEY stays as G MicroG expects it.

GMS_PATCH = "patches/src/main/kotlin/app/morphe/patches/shared/misc/gms/MicroGSupportPatch.kt"
YT_CONSTANTS = "patches/src/main/kotlin/app/morphe/patches/youtube/misc/gms/Constants.kt"
MUSIC_CONSTANTS = "patches/src/main/kotlin/app/morphe/patches/music/misc/gms/Constants.kt"
CLONE_PATCH = "patches/src/main/kotlin/app/morphe/patches/all/misc/clone/CloneAppPatch.kt"
EXT_GMS = "extensions/shared-youtube/library/src/main/java/app/morphe/extension/shared/patches/MicroGSupportPatch.java"
EXT_SPOOF = "extensions/shared-youtube/library/src/main/java/app/morphe/extension/shared/spoof/MicroGStreamSpoofingPatch.java"
EXT_SPOOF_TEST = "extensions/shared-youtube/library/src/test/java/app/morphe/extension/shared/spoof/MicroGStreamSpoofingPatchTest.java"
FIX_PKG_TEST = "patches/src/test/kotlin/app/morphe/patches/shared/misc/gms/FixMicroGPackageNameTest.kt"

MICROG_EDITS = [
    (GMS_PATCH,
     '/**\n * Package name prefix of Morphe MicroG 8.0 and later. Older versions use "app.revanced".\n */\n'
     'internal const val GMS_CORE_VENDOR_GROUP_ID = "app.morphe"',
     '/**\n * Package name prefix of G MicroG (our GmsCore fork, app.gtube.android.gms).\n'
     ' * Upstream Morphe uses "app.morphe"; G Tube patches pair with G MicroG.\n */\n'
     'internal const val GMS_CORE_VENDOR_GROUP_ID = "app.gtube"'),
    (GMS_PATCH,
     '/**\n * Package name prefix Morphe MicroG requires, unless an app has its original package name.\n */\n'
     'private const val MORPHE_PACKAGE_NAME_PREFIX = "$GMS_CORE_VENDOR_GROUP_ID."',
     '/**\n * Package name prefix G MicroG requires, unless an app has its original package name.\n */\n'
     'private const val MORPHE_PACKAGE_NAME_PREFIX = "$GMS_CORE_VENDOR_GROUP_ID."'),
    (YT_CONSTANTS,
     'const val MORPHE_YOUTUBE_PACKAGE_NAME = "app.morphe.android.youtube"',
     'const val MORPHE_YOUTUBE_PACKAGE_NAME = "app.gtube.android.youtube" // G Tube default package'),
    (MUSIC_CONSTANTS,
     'internal const val MORPHE_MUSIC_PACKAGE_NAME = "app.morphe.android.apps.youtube.music"',
     'internal const val MORPHE_MUSIC_PACKAGE_NAME = "app.gtube.android.apps.youtube.music" // G Tube default package'),
    (CLONE_PATCH,
     '"\\"MicroG support\\" adds \\"app.morphe.\\" to the start if the name does not have it, " +',
     '"\\"MicroG support\\" adds \\"app.gtube.\\" to the start if the name does not have it, " +'),
    (EXT_GMS,
     '            case "app.morphe" -> "https://morphe.software/microg";',
     '            case "app.gtube" -> "https://github.com/geeenzee/G-Tube/releases/download/g-microg-8.0.1/G-MicroG-8.0.1.apk"; // G MicroG download'),
    (EXT_GMS,
     '        return "app.morphe"; // Modified during patching.',
     '        return "app.gtube"; // Modified during patching. G Tube pairs with G MicroG.'),
    (EXT_SPOOF,
     '        LOCAL("app.morphe.microg.local", "Local token"),',
     '        LOCAL("app.gtube.microg.local", "Local token"),'),
    (EXT_SPOOF,
     '        API("app.morphe.microg.api", "API token");',
     '        API("app.gtube.microg.api", "API token");'),
    (EXT_SPOOF,
     '            return IS_YOUTUBE_MUSIC ? API : LOCAL;',
     '            // G Tube: the Morphe token API is private to official Morphe\n'
     '            // patches, so the default is the local token for both apps.\n'
     '            return LOCAL;'),
    (EXT_SPOOF,
     '    private static final String MORPHE_PACKAGE_NAME_PREFIX = "app.morphe.";',
     '    private static final String MORPHE_PACKAGE_NAME_PREFIX = "app.gtube."; // G Tube package prefix'),
    (EXT_SPOOF,
     '    private static final String API_STATEMENT = "This app was patched with the official patches of "\n'
     '            + "https://github.com/MorpheApp/morphe-patches, and not with a fork or derivative work. "\n'
     '            + "I understand that the Morphe token API is a private service, is not open source, "\n'
     '            + "and must not be used by any other project.";',
     '    private static final String API_STATEMENT = "This app was patched with G Tube Patches, "\n'
     '            + "a fork of https://github.com/MorpheApp/morphe-patches, and pairs with G MicroG. "\n'
     '            + "It is not patched with the official Morphe patches and does not use the "\n'
     '            + "private Morphe token API.";'),
    (EXT_SPOOF_TEST,
     '    private static final String TOKEN_ACTION = "app.morphe.android.gms.potokens.service.START";',
     '    private static final String TOKEN_ACTION = "app.gtube.android.gms.potokens.service.START";'),
    (EXT_SPOOF_TEST,
     '    private static final String OTHER_ACTION = "app.morphe.android.gms.droidguard.service.START";',
     '    private static final String OTHER_ACTION = "app.gtube.android.gms.droidguard.service.START";'),
    (EXT_SPOOF_TEST,
     '        assertEquals("app.morphe.microg.api.potokens.service.START",',
     '        assertEquals("app.gtube.microg.api.potokens.service.START",'),
    (EXT_SPOOF_TEST,
     '        assertEquals("app.morphe.microg.local.potokens.service.START",',
     '        assertEquals("app.gtube.microg.local.potokens.service.START",'),
    (EXT_GMS,
     '    private static final String MICROG_LATEST_RELEASE_URL =\n'
     '            "https://raw.githubusercontent.com/MorpheApp/MicroG-RE/main/microg-release.json";',
     '    private static final String MICROG_LATEST_RELEASE_URL =\n'
     '            "https://raw.githubusercontent.com/geeenzee/G-Tube-Patches/main/microg-release.json"; // G MicroG releases'),
    (EXT_GMS,
     '    private static final String OFFICIAL_MICROG_SIGNING_CERT_SHA256 =\n'
     '            "0b6c9515afb195fac59601696ba0a7907a0b217ccf720b43148427ccf64343e7";',
     '    private static final String OFFICIAL_MICROG_SIGNING_CERT_SHA256 =\n'
     '            "8a7911685a9d501ea5ba108635a8081da37054869e6ddf92ffff9758335a33ea"; // G MicroG signing cert'),
    ("patches/src/main/resources/addresources/values/shared/strings.xml",
     'Tap to uninstall it, then reopen this app and install MicroG RE"',
     'Tap to uninstall it, then reopen this app and install G MicroG"'),
]


def _apply_edits(root, edits, label):
    root = Path(root)
    for rel, old, new in edits:
        path = root / rel
        if not path.is_file():
            print(f"STOP: file {label} tidak ada: {rel}", file=sys.stderr)
            return 2
        text = path.read_text()
        if new in text:
            if text.count(new) != 1:
                print(f"STOP: delta {label} dobel di {rel}. Konflik — sync dibatalkan.",
                      file=sys.stderr)
                return 2
            print(f"sudah {label}: {rel} ({new[:48]}...)")
            continue
        if text.count(old) != 1:
            print(
                f"STOP: pola upstream berubah di {rel} "
                f"(pola ditemukan {text.count(old)}x). "
                f"Konflik delta {label} — sync dibatalkan, tidak ditimpa diam-diam.",
                file=sys.stderr,
            )
            return 2
        path.write_text(text.replace(old, new, 1))
        print(f"{label} diterapkan: {rel}")
    return 0


def apply_gmicrog_vendor(root):
    rc = _apply_edits(root, MICROG_EDITS, "vendor G MicroG")
    if rc != 0:
        return rc
    # The package-name fixer test encodes the vendor prefix in every
    # expectation; rewrite its literals wholesale (idempotent).
    test = Path(root) / FIX_PKG_TEST
    if test.is_file():
        text = test.read_text()
        new = text.replace('"app.morphe.', '"app.gtube.')
        if new != text:
            test.write_text(new)
            print(f"vendor G MicroG diterapkan: {FIX_PKG_TEST}")
    return verify_gmicrog_vendor(root)


def verify_gmicrog_vendor(root):
    root = Path(root)
    for rel, _old, new in MICROG_EDITS:
        if (root / rel).read_text().count(new) != 1:
            print(f"STOP: vendor G MicroG tidak terverifikasi di {rel}", file=sys.stderr)
            return 2
    test = root / FIX_PKG_TEST
    if test.is_file() and '"app.morphe.' in test.read_text():
        print(f"STOP: vendor G MicroG tidak terverifikasi di {FIX_PKG_TEST}", file=sys.stderr)
        return 2
    print("OK: vendor G MicroG terverifikasi (app.gtube.android.gms, account type app.gtube, PoTokens lokal)")
    return 0


EXPECTED_MANIFEST = {
    "Name": "G Tube Patches",
    "Description": "Patches for G Tube (fork of Morphe Patches)",
    "Source": "git@github.com:geeenzee/G-Tube-Patches.git",
    "Author": "geeenzee",
    "Website": "https://github.com/geeenzee/G-Tube-Patches",
}


def verify_bundle_manifest(mpp_path, expected_version):
    """Fail if a built .mpp would import under the upstream name.

    Reads META-INF/MANIFEST.MF (the metadata G Tube Sources shows) and
    checks it is ours, at the expected version. Guards the 1.0.7 bug
    where sync restored Morphe metadata and the bundle imported as
    "Morphe Patches".
    """
    try:
        with zipfile.ZipFile(mpp_path) as z:
            raw = z.read("META-INF/MANIFEST.MF").decode("utf-8", "replace")
    except Exception as e:
        print(f"STOP: MANIFEST.MF tidak terbaca dari {mpp_path}: {e}", file=sys.stderr)
        return 2
    # Unfold continuation lines (leading space) per jar manifest spec.
    unfolded = re.sub(r"\r?\n ", "", raw)
    manifest = {}
    for line in unfolded.splitlines():
        if ": " in line:
            key, value = line.split(": ", 1)
            manifest[key.strip()] = value.strip()
    expected = dict(EXPECTED_MANIFEST, Version=expected_version)
    bad = {k: (manifest.get(k), v) for k, v in expected.items()
           if manifest.get(k) != v}
    if bad:
        for key, (got, want) in bad.items():
            print(f"STOP: MANIFEST {key}={got!r}, harusnya {want!r}. "
                  f"Bundle akan tampil salah nama di Sources; build ditolak.",
                  file=sys.stderr)
        return 2
    print(f"OK: MANIFEST bundle G Tube Patches {expected_version} "
          f"(Name/Author/Source/Website ours)")
    return 0


def main(argv):
    if len(argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    cmd, args = argv[1], argv[2:]
    if cmd == "gate" and len(args) == 2:
        return gate(*args)
    if cmd == "patcher-version" and len(args) == 1:
        return patcher_version(*args)
    if cmd == "apply-sponsorblock-off" and len(args) == 1:
        return apply_sponsorblock_off(*args)
    if cmd == "verify-sponsorblock-off" and len(args) == 1:
        return verify_sponsorblock_off(*args)
    if cmd == "apply-gtube-branding" and len(args) == 1:
        return apply_gtube_branding(args[0])
    if cmd == "verify-gtube-branding" and len(args) == 1:
        return verify_gtube_branding(args[0])
    if cmd == "apply-gmicrog-vendor" and len(args) == 1:
        return apply_gmicrog_vendor(args[0])
    if cmd == "verify-gmicrog-vendor" and len(args) == 1:
        return verify_gmicrog_vendor(args[0])
    if cmd == "bump-version" and len(args) == 1:
        return bump_version(*args)
    if cmd == "verify-bundle-manifest" and len(args) == 2:
        return verify_bundle_manifest(*args)
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
