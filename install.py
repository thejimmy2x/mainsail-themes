#!/usr/bin/env python3
"""Install, switch or remove a Mainsail theme. Run this on the printer's host (the Pi), not as root.

  python3 install.py crayon          install a theme, switch to it, or update it
  python3 install.py --uninstall     put back what was there before
  python3 install.py --list          show the themes

Only Mainsail's look is changed. Printer config files are never touched and Klipper is not restarted.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGE = "theme-settings.html"
LIBRARY = ".theme-library"  # every theme ready to use, for the Apply buttons on the Theme page
STOCK = "stock"             # Mainsail without a theme, but with the link to the Theme page
LINK = {
    "title": "Theme",
    "href": "/" + PAGE,
    "target": "_self",
    "position": 85,
    "icon": "M12,3A9,9 0 0,0 3,12A9,9 0 0,0 12,21A1.5,1.5 0 0,0 13.5,19.5C13.5,19.11 13.35,18.76 13.11,18.5C12.88,18.23 12.73,17.88 12.73,17.5A1.5,1.5 0 0,1 14.23,16H16A5,5 0 0,0 21,11C21,6.58 16.97,3 12,3Z",
}


def theme_ids():
    return sorted(p.parent.name for p in (HERE / "themes").glob("*/settings.json"))


def installed_id(live):
    """The id of the theme in place, or None if it is not one of ours."""
    try:
        found = json.loads((live / "settings.json").read_text(encoding="utf-8")).get("id")
    except (OSError, ValueError, AttributeError):
        return None
    return found if found in [*theme_ids(), STOCK] else None


def remove(path):
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path)


def user_files(folder):
    return [p for p in folder.glob("user*") if p.is_file()] if folder.is_dir() else []


def menu_links(live):
    """The side menu links already in place, without ours."""
    try:
        links = json.loads((live / "navi.json").read_text(encoding="utf-8"))
        return [x for x in links if x.get("href") != LINK["href"]]
    except FileNotFoundError:
        return []
    except (OSError, ValueError, AttributeError, TypeError):
        print("Note: the old navi.json could not be read, so its links were not carried over.")
        return []


def build(theme, out, saved, links):
    """Put the finished theme folder together in out."""
    remove(out)
    shutil.copytree(HERE / "themes" / theme, out, ignore=shutil.ignore_patterns("preview.jpg"))
    for f in (HERE / "shared").glob("*.css"):
        shutil.copy(f, out / f.name)
    for f in user_files(saved):
        shutil.copy(f, out / f.name)
    # A stamp per version, so a browser never mixes the files of two themes.
    names = [p for p in sorted(out.iterdir()) if not p.name.startswith("user")]
    stamp = hashlib.sha256(b"".join(p.read_bytes() for p in names)).hexdigest()[:10]
    for name in ("custom.css", "theme.css"):
        css = (out / name).read_text(encoding="utf-8")
        css = re.sub(r'url\("(?!data:)([\w.-]+)"\)', rf'url("\1?v={stamp}")', css)
        (out / name).write_text(css, encoding="utf-8")
    if links:
        (out / "navi.json").write_text(json.dumps(links, indent=2) + "\n", encoding="utf-8")


def build_library(library):
    """Every theme plus stock, for the Theme page. The page adds the user's own files and menu links."""
    new = library.with_name(library.name + "-new")
    remove(new)
    catalog = []
    for theme in theme_ids():
        build(theme, new / theme, new, [])
        info = json.loads((new / theme / "settings.json").read_text(encoding="utf-8"))
        catalog.append({"id": theme, "name": info.get("name", theme), "about": info.get("about", "")})
        picture = HERE / "themes" / theme / "preview.jpg"
        if picture.is_file():
            shutil.copy(picture, new / f"{theme}.jpg")
    stock = {"id": STOCK, "name": "Stock Mainsail", "about": "Mainsail as it ships, with no theme."}
    (new / STOCK).mkdir()
    (new / STOCK / "settings.json").write_text(json.dumps(stock, indent=2) + "\n", encoding="utf-8")
    shutil.copy(HERE / "page/stock.jpg", new / f"{STOCK}.jpg")
    (new / "catalog.json").write_text(json.dumps([*catalog, stock], indent=2) + "\n", encoding="utf-8")
    remove(library)
    new.rename(library)


def set_aside(live, store):
    """Move the current .theme out of the way. Nothing the user made is deleted."""
    current = installed_id(live)
    if current:
        (store / current).mkdir(parents=True, exist_ok=True)
        for f in user_files(live):
            shutil.copy(f, store / current / f.name)
        target = store / f"{current}-previous"
        remove(target)
    elif live.exists() or live.is_symlink():
        store.mkdir(parents=True, exist_ok=True)
        target = store / "original"
        n = 1
        while target.exists() or target.is_symlink():
            n += 1
            target = store / f"original-{n}"
    else:
        return
    live.rename(target)


def install(theme, config, web):
    live, store, new = config / ".theme", config / ".theme-backup", config / ".theme-new"
    has_web = (web / "index.html").is_file()
    links = menu_links(live) + ([LINK] if has_web else [])
    # Same theme again: its settings are still in the live folder. Another one: they may be in the store.
    saved = live if installed_id(live) == theme else store / theme
    build(theme, new, saved, links)
    set_aside(live, store)
    new.rename(live)
    print(f"Installed {theme} in {live}")
    if has_web:
        build_library(config / LIBRARY)
        try:
            shutil.copy(HERE / "page" / PAGE, web / PAGE)
            print(f"Theme page: open Theme in Mainsail's side menu (/{PAGE})")
        except OSError as err:
            print(f"The Theme page could not be copied to {web}: {err}. You can still edit user.css by hand.")
    else:
        print(f"Mainsail was not found in {web}, so the Theme page was left out. Use --web to say where it is.")
    print("Reload Mainsail with Ctrl+Shift+R.")


def uninstall(config, web):
    live, store = config / ".theme", config / ".theme-backup"
    if not installed_id(live):
        sys.exit("None of these themes is installed. Nothing was changed.")
    set_aside(live, store)
    remove(config / LIBRARY)
    # original, original-2, original-3: the highest number is what was in use just before.
    originals = [p for p in store.glob("original*") if re.fullmatch(r"original(-\d+)?", p.name)]
    if originals:
        max(originals, key=lambda p: int(p.name.partition("-")[2] or 1)).rename(live)
        print("Put your earlier theme back.")
    else:
        print("Removed. Mainsail is back to its stock look.")
    try:
        (web / PAGE).unlink()
    except FileNotFoundError:
        pass
    except OSError as err:
        print(f"The Theme page could not be removed: {err}. Delete {web / PAGE} by hand.")
    print(f"Your theme settings are kept in {store}. Reload Mainsail with Ctrl+Shift+R.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("theme", nargs="?", choices=theme_ids(), help="the theme to install")
    parser.add_argument("--config", type=Path, default=Path.home() / "printer_data/config", help="printer config folder (default: %(default)s)")
    parser.add_argument("--web", type=Path, default=Path.home() / "mainsail", help="Mainsail's web folder (default: %(default)s)")
    parser.add_argument("--uninstall", action="store_true", help="remove the theme and put back what was there before")
    parser.add_argument("--list", action="store_true", help="show the themes")
    args = parser.parse_args()
    if args.list:
        print("\n".join(theme_ids()))
        return
    if bool(args.theme) == args.uninstall:
        parser.error("name one theme, or use --uninstall")
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        sys.exit("Run this as your normal user, without sudo.")
    if not args.config.is_dir():
        sys.exit(f"No such folder: {args.config}. Use --config to say where printer.cfg is.")
    if args.uninstall:
        uninstall(args.config, args.web)
    else:
        install(args.theme, args.config, args.web)


if __name__ == "__main__":
    main()
