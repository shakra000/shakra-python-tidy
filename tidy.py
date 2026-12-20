#!/usr/bin/env python3
"""tidy - put a messy folder in order, safely.

Reads a folder, decides where each file belongs, and moves nothing until you
say so. Every run that moves files writes an undo file, so one command puts
everything back.

    python3 tidy.py ~/Downloads              # show the plan, move nothing
    python3 tidy.py ~/Downloads --apply      # do it
    python3 tidy.py ~/Downloads --undo tidy-undo-20261220-101500.json
"""
import argparse
import json
import os
import shutil
import sys
import time

CATEGORIES = {
    "Images": [".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".heic", ".bmp", ".tiff"],
    "Documents": [".pdf", ".doc", ".docx", ".odt", ".txt", ".rtf", ".md", ".epub", ".ppt", ".pptx", ".xls", ".xlsx"],
    "Video": [".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v"],
    "Audio": [".mp3", ".wav", ".m4a", ".flac", ".ogg", ".opus"],
    "Archives": [".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz", ".iso"],
    "Code": [".py", ".js", ".ts", ".html", ".css", ".json", ".c", ".cpp", ".java", ".sh", ".sql", ".yml", ".yaml"],
}
OTHER = "Other"

EXTENSION_TO_CATEGORY = {}
for _category, _extensions in CATEGORIES.items():
    for _extension in _extensions:
        EXTENSION_TO_CATEGORY[_extension] = _category


def category_for(name):
    """'photo.JPG' -> 'Images', 'notes' -> 'Other'."""
    _, extension = os.path.splitext(name)
    return EXTENSION_TO_CATEGORY.get(extension.lower(), OTHER)


def is_hidden(name):
    return name.startswith(".")


def list_files(folder):
    """The files directly inside folder, hidden ones and the undo files skipped."""
    names = []
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        if os.path.isdir(path) or is_hidden(name):
            continue
        if name.startswith("tidy-undo-"):
            continue
        names.append(name)
    return names


def unique_target(folder, category, name, taken):
    """A target path that does not exist and was not planned already."""
    target_dir = os.path.join(folder, category)
    candidate = os.path.join(target_dir, name)
    stem, extension = os.path.splitext(name)
    counter = 2
    while os.path.exists(candidate) or candidate in taken:
        candidate = os.path.join(target_dir, "%s-%d%s" % (stem, counter, extension))
        counter += 1
    return candidate


def plan(folder, names=None):
    """What would move where. Nothing is touched."""
    if names is None:
        names = list_files(folder)
    moves = []
    taken = set()
    for name in names:
        category = category_for(name)
        target = unique_target(folder, category, name, taken)
        taken.add(target)
        moves.append({
            "name": name,
            "category": category,
            "source": os.path.join(folder, name),
            "target": target,
        })
    return moves


def summarise(moves):
    counts = {}
    for move in moves:
        counts[move["category"]] = counts.get(move["category"], 0) + 1
    return dict(sorted(counts.items()))


def apply_plan(moves, folder):
    """Move the files, then write the undo file. Returns (moved, undo_path)."""
    moved = []
    for move in moves:
        target_dir = os.path.dirname(move["target"])
        os.makedirs(target_dir, exist_ok=True)
        shutil.move(move["source"], move["target"])
        moved.append({"from": move["source"], "to": move["target"]})
    stamp = time.strftime("%Y%m%d-%H%M%S")
    undo_path = os.path.join(folder, "tidy-undo-%s.json" % stamp)
    with open(undo_path, "w", encoding="utf-8") as handle:
        json.dump({"created": stamp, "folder": folder, "moves": moved}, handle, indent=2)
    return moved, undo_path


def undo(undo_path):
    """Put every file back where it came from. Returns (restored, skipped)."""
    with open(undo_path, encoding="utf-8") as handle:
        data = json.load(handle)
    restored, skipped = 0, []
    for move in data.get("moves", []):
        source, target = move["to"], move["from"]
        if not os.path.exists(source):
            skipped.append(target)
            continue
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.move(source, target)
        restored += 1
    return restored, skipped


def render(folder, moves, applied=None, undo_path=None):
    counts = summarise(moves)
    lines = ["tidy: %s" % folder]
    if not moves:
        lines.append("Nothing to move. The folder is already in order.")
        return "\n".join(lines)
    lines.append("%d file(s) would move:" % len(moves))
    for category, count in counts.items():
        lines.append("  %-10s %d" % (category, count))
    lines.append("")
    for move in moves:
        lines.append("  %-10s %s" % (move["category"], move["name"]))
    if applied:
        lines.append("")
        lines.append("Moved %d file(s)." % applied)
        lines.append("Undo with: python3 tidy.py %s --undo %s" % (folder, os.path.basename(undo_path)))
    else:
        lines.append("")
        lines.append("Nothing was moved. Add --apply to do it.")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Put a messy folder in order, safely.")
    parser.add_argument("path", help="the folder to tidy")
    parser.add_argument("--apply", action="store_true", help="actually move the files")
    parser.add_argument("--undo", metavar="FILE", help="undo a previous run from its undo file")
    parser.add_argument("--json", action="store_true", help="print JSON instead of text")
    args = parser.parse_args(argv)

    folder = os.path.abspath(args.path)

    if args.undo:
        undo_path = args.undo if os.path.isabs(args.undo) else os.path.join(folder, args.undo)
        if not os.path.exists(undo_path):
            print("tidy: %s not found" % undo_path, file=sys.stderr)
            return 2
        restored, skipped = undo(undo_path)
        if args.json:
            print(json.dumps({"restored": restored, "skipped": skipped}, indent=2))
        else:
            print("Put back %d file(s)." % restored)
            if skipped:
                print("%d file(s) were not where tidy left them: %s" % (len(skipped), ", ".join(skipped)), file=sys.stderr)
        return 0

    if not os.path.isdir(folder):
        print("tidy: %s is not a folder" % args.path, file=sys.stderr)
        return 2

    moves = plan(folder)

    if args.apply and moves:
        moved, undo_path = apply_plan(moves, folder)
        if args.json:
            print(json.dumps({"folder": folder, "moved": moved, "undo_file": undo_path}, indent=2))
        else:
            print(render(folder, moves, applied=len(moved), undo_path=undo_path))
        return 0

    if args.json:
        print(json.dumps({"folder": folder, "plan": moves, "counts": summarise(moves)}, indent=2))
    else:
        print(render(folder, moves))
    return 0


if __name__ == "__main__":
    sys.exit(main())
