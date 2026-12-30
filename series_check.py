"""Read-only Takeout ZIP directory comparison. No payload reads or filenames in reports."""
import argparse
from datetime import datetime
import collections
import re
import sys
import zipfile
from pathlib import Path

NAME = re.compile(r"takeout-(\d{8}T\d{6}Z)-(?:(\d+)-)?(\d{3,})\.zip", re.I)


def inspect(folder, expected=None):
    """expected maps series numbers to expected part counts. Return report lines and status."""
    lines = []
    problems = collections.Counter()
    volumes = {}
    stamps = set()
    naming_styles = set()
    try:
        paths = list(Path(folder).iterdir())
    except OSError:
        return ["Cannot read input folder."], 2
    for path in paths:
        if not path.name.lower().startswith("takeout"):
            continue
        m = NAME.fullmatch(path.name)
        if not m or path.is_symlink() or not path.is_file():
            problems["unsupported or partial items"] += 1
            continue
        stamp, series, part = m.groups()
        try:
            datetime.strptime(stamp.upper(), "%Y%m%dT%H%M%SZ")
        except ValueError:
            problems["invalid export timestamps"] += 1
            continue
        naming_styles.add(series is not None)
        s, p = int(series or 1), int(part)
        if not 1 <= s <= 100000 or not 1 <= p <= 100000:
            problems["invalid volume numbers"] += 1
            continue
        stamps.add(stamp.upper())
        if (s, p) in volumes:
            problems["duplicate volume numbers"] += 1
            continue
        volumes[s, p] = path
    if len(stamps) != 1:
        problems["export timestamp groups (expected one)"] = len(stamps) or 1
    if len(naming_styles) > 1:
        problems["mixed series naming styles"] = 1
    parts = collections.defaultdict(set)
    for s, p in volumes:
        parts[s].add(p)
    if expected is None:
        lines.append("UNCONFIRMED: expected volume counts not supplied; missing final volumes cannot be detected.")
        for nums in parts.values():
            problems["missing intermediate volumes"] += max(nums) - len(nums)
    else:
        for s in set(parts) | set(expected):
            n = expected.get(s)
            if n is None or not 1 <= n <= 100000:
                problems["unexpected or invalid series"] += 1
                continue
            found = parts.get(s, set())
            valid = sum(p <= n for p in found)
            problems["missing expected volumes"] += n - valid
            problems["unexpected volumes"] += len(found) - valid
    if len(stamps) != 1 or problems["duplicate volume numbers"] or len(naming_styles) > 1:
        for label, n in sorted(problems.items()):
            if n:
                lines.append(f"WARNING: {label}: {n}")
        return lines, 2

    entries = collections.defaultdict(list)
    for volume, path in sorted(volumes.items()):
        try:
            with zipfile.ZipFile(path) as archive:
                count = 0
                for info in archive.infolist():
                    if info.is_dir():
                        continue
                    if "\x00" in info.orig_filename:
                        problems["invalid entry names"] += 1
                        continue
                    count += 1
                    entries[info.filename].append((volume, info.file_size, info.CRC))
                if not count:
                    problems["empty volumes"] += 1
        except (OSError, ValueError, zipfile.BadZipFile, NotImplementedError, EOFError):
            problems["unreadable central directories"] += 1
    risk = same = within = 0
    risk_volumes = collections.Counter()
    for records in entries.values():
        vs = {r[0] for r in records}
        if len(records) > len(vs):
            within += 1
        if len(vs) < 2:
            continue
        if len({(size, crc) for _, size, crc in records}) > 1:
            risk += 1
            risk_volumes[tuple(sorted(vs))] += 1
        else:
            same += 1
    lines.append(f"Scanned volumes: {len(volumes)}")
    lines.append(f"Cross-volume paths with different size or CRC32: {risk}")
    for vs, n in sorted(risk_volumes.items()):
        labels = ", ".join(f"{s}-{p:03}" for s, p in vs)
        lines.append(f"  Volumes {labels}: {n} paths")
    lines.append(f"Cross-volume paths with same size and CRC32, identity unconfirmed: {same}")
    lines.append(f"Paths repeated within a volume: {within}")
    lines.append("Central directory only. Payload integrity and source completeness are unverified.")
    for label, n in sorted(problems.items()):
        if n:
            lines.append(f"WARNING: {label}: {n}")
    if within:
        lines.append("WARNING: repeated paths within a volume may also overwrite.")
    incomplete = bool(any(problems.values()) or expected is None or within)
    return lines, 2 if incomplete else 1 if risk else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder")
    parser.add_argument("--expected", help="Series counts, e.g. 1:3,2:4")
    args = parser.parse_args()
    expected = None
    if args.expected:
        try:
            pairs = [tuple(map(int, item.split(":"))) for item in args.expected.split(",")]
            if any(len(pair) != 2 or not all(1 <= x <= 100000 for x in pair) for pair in pairs):
                raise ValueError
            expected = dict(pairs)
            if len(expected) != len(pairs):
                raise ValueError
        except ValueError:
            print("Invalid expected counts.", file=sys.stderr)
            return 2
    lines, code = inspect(args.folder, expected)
    print("\n".join(lines))
    return code


if __name__ == "__main__":
    sys.exit(main())
