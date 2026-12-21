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
  bump-version <gradle.properties>
      Bump patch version in gradle.properties, print the new version.
"""
import re
import sys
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
    if cmd == "bump-version" and len(args) == 1:
        return bump_version(*args)
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
