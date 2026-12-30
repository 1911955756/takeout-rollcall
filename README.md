# Takeout Rollcall

**Which Google Takeout ZIP should I download again?** Check a folder of numbered ZIPs for gaps, duplicate downloads, incomplete files and unreadable entries before extracting a large export.

[Check ZIP numbering in your browser](https://1911955756.github.io/takeout-rollcall/) · No installation or uploads. Enter the expected part count to detect missing final parts. For grouped ZIP names ending in `-1-001.zip`, use `1:3,2:2` for three parts in group 1 and two in group 2. The offline v0.1.0 page supports single sequences only. Use the Python tool to check archive contents and CRCs.

[Save the offline numbering checker](https://github.com/1911955756/takeout-rollcall/releases/download/v0.1.0/takeout-rollcall.html) · [Download the free Python tool](https://github.com/1911955756/takeout-rollcall/releases/latest/download/rollcall.py) · [Report an issue](https://github.com/1911955756/takeout-rollcall/issues/new)

### Run locally

Use Python 3.10+ on Windows, macOS or Linux. No pip packages, network calls, tracking, uploads or archive extraction. Use only with trusted downloads. Reading every entry may take a long time on large archives. Close the window or press Ctrl+C to cancel.

1. Keep the original filenames. Put one export in a folder of its own.
2. Run `python3 rollcall.py` (Windows: `py rollcall.py`). The window requires Tkinter. Choose the folder, then enter the number of ZIPs listed by Google, or 0 if unknown.
3. Or run from a terminal (replace 6 with the actual count):
   
       python3 rollcall.py "/path/to/folder" --expected 6

Example: files numbered 001, 003 and 004 with expected count 5 will flag parts **2 and 5**. Without the expected count, no program can infer every missing tail part from the filenames alone.

### What the result means

- PASS (exit 0): one timestamp group, expected numbers present, standard ZIP reads including CRC checks succeeded. **Never delete originals based on this report.** It cannot tell whether Google included everything, verify authenticity, detect a valid but substituted ZIP, or validate restored albums.
- REVIEW (exit 1): read the flagged lines. A naming mismatch or an unsupported archive can also cause a warning. Confirm against the [Google download page](https://takeout.google.com/) before retrying.
- UNCONFIRMED (exit 2): count unknown. Compare against Google's part list. Command-line input errors also use code 2.

Recognizes names like `takeout-20260607T000000Z-001.zip` and expects a file under `Takeout/`. Only top-level names beginning with takeout are inspected. Renamed exports, nested archives, TGZ, encrypted ZIPs and other layouts are outside this pilot. [Google export help](https://support.google.com/accounts/answer/3024190).

### Could one ZIP overwrite files from another?

[Download the separate cross-volume checker](https://github.com/1911955756/takeout-rollcall/releases/download/v0.1.0/series_check.py) **before extracting**. For trusted Takeout ZIPs only. It works locally and reports volume numbers and counts without listing private paths.

```sh
python3 series_check.py "/path/to/downloads" --expected 1:3,2:2
```

This example expects three ZIPs numbered `-1-001.zip` through `-1-003.zip` and two numbered `-2-001.zip` through `-2-002.zip` from one export. For ordinary `-001.zip` numbering, use `--expected 1:3` for three parts. Omit the option if unsure. A missing last part then cannot be detected.

If an exact internal path occurs in multiple ZIPs with different sizes or CRCs, extract the parts into **separate folders** and review them before merging. Never delete originals on this basis. Matching size and CRC do not prove identical contents. This check reads ZIP directories only. It cannot detect missing source photos, damaged payloads or collisions caused by case folding or path normalization.

Exit 0 means no differing cross-volume signatures found with the supplied counts, 1 flags conflicts, and 2 means incomplete or ambiguous input. Read the report even on exit 2, as conflicts may also be present.

### Optional feedback

If you tried it, [share an optional scan report](https://github.com/1911955756/takeout-rollcall/issues/new?template=scan.yml). Count separate exports, excluding retries and demos. GitHub issues are **public**. Do not include files, names, timestamps, screenshots, logs or account details. GitHub reports aggregate repository traffic and download counts. The tool itself sends nothing.

### Tests

Run `python3 -m unittest -v` from the repository. The tests create disposable synthetic ZIPs and check that the tool leaves their contents unchanged.
