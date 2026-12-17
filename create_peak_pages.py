#!/usr/bin/env python3
"""Interactively create panorama pages for new peak folders.

Run ``python create_peak_pages.py`` from the site folder. Folders containing
one or more WEBP and/or GPX files without an index.html are listed and named
one by one. The page is based on chapmanhill/index.html.
"""

from __future__ import annotations

import argparse
from datetime import datetime
import json
import re
from pathlib import Path


DEMO_PANORAMA = "https://pannellum.org/images/alma.jpg"


def place_panorama_controls(page: str) -> str:
    """Put the panorama picker below the viewer and above the trail overview."""
    controls = (
        '<div class="panorama-picker" role="group" aria-label="Panorama selection">'
        '<button id="panorama-prev" type="button" aria-label="Previous panorama" class="panorama-arrow" title="Previous panorama">‹</button>'
        '<span id="panorama-date" class="panorama-date" aria-live="polite"></span>'
        '<button id="panorama-next" type="button" aria-label="Next panorama" class="panorama-arrow" title="Next panorama">›</button></div>'
    )
    page = re.sub(r'<button id="panorama-prev"[^>]*>‹</button>\s*', '', page)
    page = re.sub(r'<button id="panorama-next"[^>]*>›</button>\s*', '', page)
    page = re.sub(r'<(?:span|div) id="panorama-date"[^>]*></(?:span|div)>\s*', '', page)
    page = re.sub(r'\s*<div class="h-4 w-\[1px\] bg-darkborder"></div>\s*(?=<button id="btn-autorotate")', '\n', page, count=1)
    page = re.sub(r'<div class="panorama-picker"[^>]*>.*?</div>', '', page, flags=re.DOTALL)
    page = re.sub(r'<div id="panorama"[^>]*></div>', '<div id="panorama" class="w-full h-full" role="region" aria-label="360-degree panorama viewer"></div>', page, count=1)
    page = re.sub(r'(<div class="relative w-full h-\[450px\] sm:h-\[550px\] md:h-\[620px\] bg-darkbg">\s*<div id="panorama"[^>]*></div>\s*</div>)', r'\1\n' + controls, page, count=1)
    page = re.sub(r'\.panorama-arrow\s*\{[^}]*\}', '.panorama-arrow { width:34px; height:34px; border:1px solid #a17f48; border-radius:6px; background:rgba(17,17,17,.94); color:#bfa168; font-size:22px; line-height:1; cursor:pointer; flex:0 0 auto; }', page, count=1)
    page = re.sub(r'\.panorama-arrow:hover\s*\{[^}]*\}', '.panorama-arrow:hover { background:#a17f48; color:#111; }', page, count=1)
    page = re.sub(r'\s*\.panorama-prev\s*\{[^}]*\}', '', page, count=1)
    page = re.sub(r'\s*\.panorama-next\s*\{[^}]*\}', '', page, count=1)
    page = re.sub(r'\.panorama-picker\s*\{[^}]*\}', '', page)
    page = re.sub(r'\.panorama-date\s*\{[^}]*\}', '.panorama-date { color:#bfa168; font-size:12px; text-align:center; white-space:nowrap; padding:0 6px; }\n        .panorama-picker { position:relative; z-index:2; display:flex; justify-content:center; align-items:center; gap:8px; width:max-content; max-width:100%; margin:10px auto 0; padding:6px 8px; border:1px solid #262626; border-radius:9px; background:#161616; }', page, count=1)
    return page


def find_candidates(root: Path) -> list[tuple[Path, list[Path], list[Path]]]:
    """Find media folders without an index page, excluding generated/cache dirs."""
    ignored = {".git", ".venv", "venv", "__pycache__", "node_modules"}
    found = []
    for folder in sorted(root.rglob("*"), key=lambda path: str(path).lower()):
        if not folder.is_dir() or ignored.intersection(folder.relative_to(root).parts):
            continue
        if (folder / "index.html").exists():
            continue

        files = [path for path in folder.iterdir() if path.is_file()]
        panoramas = sorted((p for p in files if p.suffix.lower() == ".webp"), key=lambda p: p.name.lower())
        tracks = sorted((p for p in files if p.suffix.lower() == ".gpx"), key=lambda p: p.name.lower())
        if panoramas or tracks:
            found.append((folder, panoramas, tracks))
    return found


def find_media_folders(root: Path) -> list[tuple[Path, list[Path], list[Path]]]:
    """Find every folder with WEBP or GPX assets, whether or not it has a page."""
    ignored = {".git", ".venv", "venv", "__pycache__", "node_modules"}
    found = []
    for folder in sorted(root.rglob("*"), key=lambda path: str(path).lower()):
        if not folder.is_dir() or ignored.intersection(folder.relative_to(root).parts):
            continue
        files = [path for path in folder.iterdir() if path.is_file()]
        panoramas = sorted((p for p in files if p.suffix.lower() == ".webp"), key=lambda p: p.name.lower())
        tracks = sorted((p for p in files if p.suffix.lower() == ".gpx"), key=lambda p: p.name.lower())
        if panoramas or tracks:
            found.append((folder, panoramas, tracks))
    return found


def make_page(template: str, display_name: str, folder: Path, panoramas: list[Path], track: str | None) -> str:
    """Replace Chapman Hill-specific values and disable absent media features."""
    page = template
    # Replace longer strings first so the title labels remain well formed.
    page = page.replace("Chapman 360 Panorama", f"{display_name} 360 Panorama")
    page = page.replace("Chapman Panorama", f"{display_name} Panorama")
    page = page.replace("Chapman Hill", display_name)
    panorama = panoramas[0].name if panoramas else None
    page = page.replace('"chapman360.webp"', json.dumps(panorama or DEMO_PANORAMA))
    page = page.replace("chapman360.webp", panorama or "demo panorama")
    page = page.replace("chapmanhill.gpx", track or "")
    page = page.replace("__CHAPMAN_GPX_URL", "__PEAK_GPX_URL")

    entries = [{"src": path.name, "date": datetime.fromtimestamp(path.stat().st_ctime).date().isoformat()} for path in panoramas]
    if not entries:
        entries = [{"src": DEMO_PANORAMA, "date": "Date unknown"}]
    page = re.sub(r"const PANORAMAS = \[.*?\];", f"const PANORAMAS = {json.dumps(entries, ensure_ascii=False)};", page, count=1)
    page = page.replace("`r`n        if (PANORAMAS.length < 2) document.querySelectorAll(\".panorama-arrow\").forEach(button => button.hidden = true);", "")
    page = page.replace("const PRIMARY_IMAGE = PANORAMAS[currentPanoramaIndex].src;", "if (PANORAMAS.length < 2) document.querySelectorAll('.panorama-arrow').forEach(button => button.hidden = true);\n        const PRIMARY_IMAGE = PANORAMAS[currentPanoramaIndex].src;")

    page = place_panorama_controls(page)

    if track is None:
        page = page.replace(
            "            const gpx = new L.GPX(GPX_URL, {",
            """            if (!GPX_URL) {
                const status = document.getElementById('gpx-distance');
                const downloadButton = document.getElementById('btn-download-gpx');
                if (status) status.textContent = 'No trail file available';
                if (downloadButton) downloadButton.hidden = true;
                return;
            }

            const gpx = new L.GPX(GPX_URL, {""",
        )
        page = page.replace("const url = window.__PEAK_GPX_URL || '';", "const url = window.__PEAK_GPX_URL;")
        page = page.replace("const url = window.__PEAK_GPX_URL || ' ';", "const url = window.__PEAK_GPX_URL;")
        page = page.replace(
            "const url = window.__PEAK_GPX_URL || 'chapmanhill.gpx';",
            "const url = window.__PEAK_GPX_URL;\n            if (!url) return;",
        )
    return page


def main() -> int:
    parser = argparse.ArgumentParser(description="Create index.html pages for new peak folders.")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent,
                        help="Site directory to scan (defaults to this script's directory).")
    parser.add_argument("--dry-run", action="store_true", help="List candidate folders without prompting or writing files.")
    args = parser.parse_args()
    root = args.root.resolve()
    template_path = root / "chapmanhill" / "index.html"
    if not template_path.is_file():
        parser.error(f"Could not find the Chapman Hill template: {template_path}")

    template = template_path.read_text(encoding="utf-8")
    print("\nPeak page options")
    print("1. Find peak folders without an index.html")
    print("2. Refresh existing pages with new WEBPs and creation dates")
    while True:
        option = input("Choose 1 or 2: ").strip()
        if option in {"1", "2"}:
            break
        print("Please enter 1 or 2.")

    media_folders = find_media_folders(root)
    if option == "2":
        pages = [(folder, images, tracks) for folder, images, tracks in media_folders if (folder / "index.html").is_file()]
        if not pages:
            print("No existing peak pages found to refresh.")
            return 0
        refreshed = 0
        for folder, images, tracks in pages:
            target = folder / "index.html"
            current = target.read_text(encoding="utf-8")
            # Derive the existing display name from the page title.
            match = re.search(r"<title>(.*?)</title>", current, re.IGNORECASE | re.DOTALL)
            if not match:
                print(f"  Skipped {target.relative_to(root)} (no title found).")
                continue
            display_name = re.sub(r"\s*\|.*$", "", match.group(1)).strip()
            entries = [{"src": path.name, "date": datetime.fromtimestamp(path.stat().st_ctime).date().isoformat()} for path in images]
            if not entries:
                entries = [{"src": DEMO_PANORAMA, "date": "Date unknown"}]
            updated = re.sub(r"const PANORAMAS = \[.*?\];", f"const PANORAMAS = {json.dumps(entries, ensure_ascii=False)};", current, count=1)
            updated = updated.replace("`r`n        if (PANORAMAS.length < 2) document.querySelectorAll(\".panorama-arrow\").forEach(button => button.hidden = true);", "")
            if "const PANORAMAS =" not in updated or "const PRIMARY_IMAGE = PANORAMAS[currentPanoramaIndex].src;" not in updated:
                print(f"  Skipped {target.relative_to(root)} (panorama support missing; recreate page to add it).")
                continue
            updated = updated.replace("if (PANORAMAS.length < 2) document.querySelectorAll('.panorama-arrow').forEach(button => button.hidden = true);", "")
            updated = updated.replace("const PRIMARY_IMAGE = PANORAMAS[currentPanoramaIndex].src;", "if (PANORAMAS.length < 2) document.querySelectorAll('.panorama-arrow').forEach(button => button.hidden = true);\n        const PRIMARY_IMAGE = PANORAMAS[currentPanoramaIndex].src;", 1)
            updated = updated.replace("PANORAMAS[currentPanoramaIndex].date || 'Date unknown'", "formatPanoramaDate(PANORAMAS[currentPanoramaIndex].date)")
            if "function formatPanoramaDate(" not in updated:
                helper = "\n        function formatPanoramaDate(isoDate) { if (!isoDate || isoDate === 'Date unknown') return 'Date unknown'; const parts = isoDate.split('-'); return parts.length === 3 ? `${parts[2]}/${parts[1]}/${parts[0]}` : isoDate; }\n"
                updated = updated.replace("function changePanorama(direction)", helper + "        function changePanorama(direction)", 1)
            updated = place_panorama_controls(updated)
            target.write_text(updated, encoding="utf-8", newline="\n")
            print(f"  Refreshed {target.relative_to(root)} ({len(images)} WEBP file(s)).")
            refreshed += 1
        print(f"Refreshed {refreshed} page(s).")
        return 0

    candidates = [(folder, images, tracks) for folder, images, tracks in media_folders if not (folder / "index.html").exists()]
    if not candidates:
        print("No peak folders with WEBP or GPX files are missing index.html.")
        return 0
    print("Folders that need a page:")
    for folder, panoramas, tracks in candidates:
        media = [path.name for path in panoramas + tracks]
        print(f"  {folder.relative_to(root)}: {', '.join(media)}")
    if args.dry_run:
        return 0
    created = 0
    for folder, panoramas, tracks in candidates:
        relative = folder.relative_to(root)
        display_name = input(f"Display name for '{relative}': ").strip()
        if not display_name:
            print("  Skipped (display name was blank).")
            continue
        if len(panoramas) > 1:
            print("  WEBP files found:")
            for number, path in enumerate(panoramas, start=1):
                print(f"    {number}. {path.name}")
            while True:
                choice = input(f"  Panorama number [1]: ").strip() or "1"
                if choice.isdigit() and 1 <= int(choice) <= len(panoramas):
                    panorama = panoramas[int(choice) - 1].name
                    break
                print("  Enter one of the listed numbers.")
        else:
            panorama = panoramas[0].name if panoramas else None
        track = tracks[0].name if tracks else None
        if len(tracks) > 1:
            print(f"  Multiple GPX files found; using {track}.")

        target = folder / "index.html"
        target.write_text(make_page(template, display_name, folder, panoramas, track), encoding="utf-8", newline="\n")
        print(f"  Created {target.relative_to(root)}")
        created += 1

    print(f"Created {created} page{'s' if created != 1 else ''}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
