"""Compare JSON record snapshots using a stable identifier."""

import argparse
import json
from pathlib import Path
import sys


def reject_duplicate_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate object field {key!r}")
        result[key] = value
    return result


def reject_nonfinite(token):
    raise ValueError(f"invalid JSON number {token}")


def encode(value):
    return json.dumps(value, allow_nan=False, sort_keys=True, separators=(",", ":"))


def load_snapshot(path, key):
    try:
        records = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=reject_duplicate_fields,
            parse_constant=reject_nonfinite,
        )
        if not isinstance(records, list):
            raise ValueError("expected a JSON array")
        indexed = {}
        for position, row in enumerate(records, 1):
            if not isinstance(row, dict):
                raise ValueError(f"record {position} is not an object")
            identifier = row.get(key)
            if type(identifier) not in (str, int) or identifier == "":
                raise ValueError(f"record {position} needs a nonempty string or integer in {key!r}")
            lookup = encode(identifier)
            if lookup in indexed:
                raise ValueError(f"record {position} repeats identifier {identifier!r}")
            encode(row)  # Detect overflows such as 1e999 before comparing snapshots.
            indexed[lookup] = row
        return indexed
    except (OSError, UnicodeError, ValueError, RecursionError) as exc:
        raise ValueError(f"{path}: {exc}") from exc


def compare(before, after, key):
    added = [after[item] for item in sorted(after.keys() - before.keys())]
    removed = [before[item] for item in sorted(before.keys() - after.keys())]
    changed = []
    for item in sorted(before.keys() & after.keys()):
        old, new = before[item], after[item]
        fields = {}
        for field in sorted(old.keys() | new.keys()):
            if field not in old:
                fields[field] = {"operation": "added", "after": new[field]}
            elif field not in new:
                fields[field] = {"operation": "removed", "before": old[field]}
            elif encode(old[field]) != encode(new[field]):
                fields[field] = {"operation": "changed", "before": old[field], "after": new[field]}
        if fields:
            changed.append({"id": new[key], "fields": fields})
    return {
        "key": key,
        "counts": {
            "added": len(added),
            "removed": len(removed),
            "changed": len(changed),
            "unchanged": len(before.keys() & after.keys()) - len(changed),
        },
        "added": added,
        "removed": removed,
        "changed": changed,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--key", default="id", help="Identifier field (default: id)")
    parser.add_argument("--check", action="store_true", help="Exit 1 if any record changed")
    args = parser.parse_args(argv)
    try:
        report = compare(load_snapshot(args.before, args.key), load_snapshot(args.after, args.key), args.key)
    except ValueError as exc:
        print(f"recorddiff: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
    if args.check and any(report[name] for name in ("added", "removed", "changed")):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
