# tidy — sort a messy Downloads folder

Sort a folder into Images, Documents, Video, Audio, Archives and Code. It shows the plan first, moves only when you ask, and writes an undo file.

Live page: **https://shakra000.github.io/shakra-python-tidy/**

> **بالعربية:** أداة ترتّب لك مجلد الفوضى: تقرأ الملفات وتوزّعها على مجلدات (صور، مستندات، فيديو، صوت، أرشيف، كود)، وما تلمس شي قبل ما توافق، وبتكتب ملف تراجع يرجّع كل شي بمكانه.

**Try it:** https://shakra000.github.io/shakra-python-tidy/

Your Downloads folder is a pile: photos, PDFs, a video, three installers, a zip you never opened. This reads the folder, says where every file belongs, and moves nothing until you say so. When it does move them, it writes an undo file first, so one command puts everything back.

## The command line tool

```bash
curl -fsSL https://raw.githubusercontent.com/shakra000/shakra-python-tidy/main/tidy.py -o tidy.py

python3 tidy.py ~/Downloads            # the plan, nothing moves
python3 tidy.py ~/Downloads --apply    # do it
python3 tidy.py ~/Downloads --undo tidy-undo-20261220-101500.json
```

Three steps, and the middle one is the only one that touches your files:

1. **Plan**: prints every file and the folder it belongs in, with a count per folder.
2. **Apply**: moves the files, then writes `tidy-undo-<date>.json` inside the folder.
3. **Undo**: reads that file and puts every file back where it came from.

`--json` gives the plan or the result to a script.

## The folders

| Folder | What goes in |
| --- | --- |
| Images | jpg, jpeg, png, gif, webp, svg, heic, bmp, tiff |
| Documents | pdf, doc, docx, odt, txt, rtf, md, epub, ppt, pptx, xls, xlsx |
| Video | mp4, mov, mkv, avi, webm, m4v |
| Audio | mp3, wav, m4a, flac, ogg, opus |
| Archives | zip, rar, 7z, tar, gz, bz2, xz, iso |
| Code | py, js, ts, html, css, json, c, cpp, java, sh, sql, yml, yaml |
| Other | anything else |

## What it will not do

- **It will not overwrite.** If `photo.jpg` already exists in `Images`, the new one becomes `photo-2.jpg`, and the same rule applies when two files in the list share a name.
- **It will not touch hidden files or folders.** A dotfile stays where it is.
- **It will not run wild.** It only looks at the files directly inside the folder you name, not at everything below it.
- **It will not move anything without `--apply`.**

## The page

For when you only want to see the plan: `ls ~/Downloads`, paste the names, and the page shows the same list, file by file, with a count per folder. A web page cannot touch your disk, so the page plans and the tool moves.

## Files

```
tidy.py              the command line tool, standard library only
docs/index.html      the page
docs/logo.png        the Shakra logo used in the header
docs/styles.css      the dark circuit look, plus the print rules
docs/tidy.js         the plan, no dependencies
docs/app.js          wiring the page to it
tests/               python tests for the tool, node tests for the page
```

## Tests

```bash
python3 tests/test_tidy.py    # 15 checks
node tests/tidy.test.cjs      # 13 checks
```

The Python side builds real temporary folders and checks the categories, the dry run that changes nothing, the moves, the undo file, the undo itself, a file that went missing before the undo, the clash suffix, and the refusal of a folder that does not exist. The Node side checks the same rules on the page: categories, capital letters, unknown types, pasted lists with Windows line endings and paths, name clashes, hidden files, and the counts.

## Ideas or something missing?

Open an issue here, or find me at https://shakrama.blogspot.com/.

## License

MIT. See [LICENSE](LICENSE).
