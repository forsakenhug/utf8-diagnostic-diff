"""Compare host encoding diagnostics with on-disk UTF-8 bytes."""
import argparse
import codecs
import csv
import json
from pathlib import Path
import sys


def classify(data):
    has_bom = data.startswith(codecs.BOM_UTF8)
    try:
        data.decode("utf-8-sig" if has_bom else "utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        return "invalid-utf8", exc.start + (3 if has_bom else 0)
    return ("utf8-bom" if has_bom else "utf8"), None


def compare(root, entries):
    reports = []
    seen = set()
    for row in entries:
        label = row.get("path")
        verdict = row.get("reported")
        if None in row or not label or verdict not in {"true", "false"}:
            raise ValueError("expected path,reported with true or false")
        relative = Path(label)
        if relative.is_absolute() or relative.anchor:
            raise ValueError(f"expected a path relative to the root: {label}")
        path = (root / relative).resolve()
        if root not in path.parents or path in seen:
            raise ValueError(f"outside root or duplicate path: {label}")
        seen.add(path)
        if not path.is_file():
            raise ValueError(f"not a regular file: {label}")
        policy, offset = classify(path.read_bytes())
        expected = policy != "utf8"
        observed = verdict == "true"
        if expected != observed:
            item = {"path": label, "bytes": policy,
                    "finding": "unexpected-diagnostic" if observed else "missing-diagnostic"}
            if offset is not None:
                item["invalid_byte_offset"] = offset
            reports.append(item)
    if not seen:
        raise ValueError("manifest has no input files")
    return reports


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        with args.manifest.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames != ["path", "reported"]:
                raise ValueError("expected CSV header: path,reported")
            result = compare(args.root.resolve(), reader)
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return int(bool(result))


if __name__ == "__main__":
    sys.exit(main())
