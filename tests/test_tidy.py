"""python3 tests/test_tidy.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import tidy  # noqa: E402


def touch(folder, name, size=10):
    path = os.path.join(folder, name)
    parent = os.path.dirname(path)
    if parent and parent != folder:
        os.makedirs(parent, exist_ok=True)
    with open(path, "wb") as handle:
        handle.write(b"x" * size)
    return path


class Categories(unittest.TestCase):
    def test_known_extensions(self):
        self.assertEqual(tidy.category_for("photo.JPG"), "Images")
        self.assertEqual(tidy.category_for("cv.pdf"), "Documents")
        self.assertEqual(tidy.category_for("clip.mov"), "Video")
        self.assertEqual(tidy.category_for("song.mp3"), "Audio")
        self.assertEqual(tidy.category_for("backup.zip"), "Archives")
        self.assertEqual(tidy.category_for("app.py"), "Code")

    def test_unknown_and_missing_extensions(self):
        self.assertEqual(tidy.category_for("notes"), "Other")
        self.assertEqual(tidy.category_for("thing.xyz"), "Other")
        self.assertEqual(tidy.category_for("archive.tar.gz"), "Archives")

    def test_hidden_files(self):
        self.assertTrue(tidy.is_hidden(".bashrc"))
        self.assertFalse(tidy.is_hidden("notes.txt"))


class Planning(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        for name in ["photo.jpg", "cv.pdf", "clip.mp4", "song.mp3", "pack.zip", "app.py", "notes", ".hidden"]:
            touch(self.tmp, name)
        os.makedirs(os.path.join(self.tmp, "already-a-folder"))

    def test_plan_ignores_hidden_files_and_folders(self):
        names = tidy.list_files(self.tmp)
        self.assertNotIn(".hidden", names)
        self.assertNotIn("already-a-folder", names)
        self.assertEqual(len(names), 7)

    def test_plan_puts_each_file_in_its_category(self):
        moves = tidy.plan(self.tmp)
        targets = {m["name"]: m["target"] for m in moves}
        self.assertTrue(targets["photo.jpg"].endswith(os.path.join("Images", "photo.jpg")))
        self.assertTrue(targets["cv.pdf"].endswith(os.path.join("Documents", "cv.pdf")))
        self.assertTrue(targets["notes"].endswith(os.path.join("Other", "notes")))

    def test_plan_does_not_touch_anything(self):
        tidy.plan(self.tmp)
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "photo.jpg")))
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "Images")))

    def test_two_files_with_the_same_name_get_a_suffix(self):
        moves = tidy.plan(self.tmp, names=["photo.jpg", "photo.jpg"])
        self.assertTrue(moves[0]["target"].endswith("photo.jpg"))
        self.assertTrue(moves[1]["target"].endswith("photo-2.jpg"))

    def test_an_existing_file_in_the_target_folder_is_not_overwritten(self):
        touch(self.tmp, os.path.join("Images", "photo.jpg"), size=99)
        moves = tidy.plan(self.tmp)
        photo = [m for m in moves if m["name"] == "photo.jpg"][0]
        self.assertTrue(photo["target"].endswith("photo-2.jpg"))

    def test_counts_are_grouped(self):
        counts = tidy.summarise(tidy.plan(self.tmp))
        self.assertEqual(counts["Images"], 1)
        self.assertEqual(counts["Documents"], 1)
        self.assertEqual(counts["Other"], 1)


class Applying(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        for name in ["photo.jpg", "cv.pdf", "notes"]:
            touch(self.tmp, name)

    def test_apply_moves_files_and_writes_an_undo_file(self):
        moves = tidy.plan(self.tmp)
        moved, undo_path = tidy.apply_plan(moves, self.tmp)
        self.assertEqual(len(moved), 3)
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "Images", "photo.jpg")))
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "Documents", "cv.pdf")))
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "photo.jpg")))
        self.assertTrue(os.path.basename(undo_path).startswith("tidy-undo-"))
        with open(undo_path, encoding="utf-8") as handle:
            data = json.load(handle)
        self.assertEqual(len(data["moves"]), 3)

    def test_undo_puts_everything_back(self):
        moves = tidy.plan(self.tmp)
        _, undo_path = tidy.apply_plan(moves, self.tmp)
        restored, skipped = tidy.undo(undo_path)
        self.assertEqual(restored, 3)
        self.assertEqual(skipped, [])
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "photo.jpg")))
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "Images", "photo.jpg")))

    def test_undo_reports_a_file_that_is_no_longer_there(self):
        moves = tidy.plan(self.tmp)
        _, undo_path = tidy.apply_plan(moves, self.tmp)
        os.remove(os.path.join(self.tmp, "Images", "photo.jpg"))
        restored, skipped = tidy.undo(undo_path)
        self.assertEqual(restored, 2)
        self.assertEqual(len(skipped), 1)


class CommandLine(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        for name in ["photo.jpg", "cv.pdf"]:
            touch(self.tmp, name)

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, os.path.join(ROOT, "tidy.py")] + list(args),
            capture_output=True, text=True, check=False
        )

    def test_dry_run_moves_nothing(self):
        result = self.run_cli(self.tmp)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Nothing was moved", result.stdout)
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "photo.jpg")))

    def test_apply_then_undo_from_the_command_line(self):
        result = self.run_cli(self.tmp, "--apply", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(len(data["moved"]), 2)
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "Images", "photo.jpg")))
        back = self.run_cli(self.tmp, "--undo", os.path.basename(data["undo_file"]), "--json")
        self.assertEqual(back.returncode, 0, back.stderr)
        self.assertEqual(json.loads(back.stdout)["restored"], 2)
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "photo.jpg")))

    def test_a_missing_folder_is_refused(self):
        result = self.run_cli(os.path.join(self.tmp, "nope"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("is not a folder", result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
