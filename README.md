# RecordDiff

RecordDiff compares JSON snapshots by a stable record ID. Use it to review changes between two exports or check whether a data transformation changed its output.

## Try it

With Python 3.11 or newer, run these commands from the repository root:

```text
python recorddiff.py before.json after.json
python recorddiff.py before.json after.json --check
python -m unittest -v
```

The sample reports one addition, one removal, and one changed record. Use `--key sku` if the identifier field is called `sku`. With `--check`, exit status 1 means the records differ. Exit status 2 indicates an input error.

## Input and comparison

Each file contains an array of objects. IDs can be nonempty strings or integers, and duplicate IDs are rejected. Record order and object member order are ignored. Array element order and differences between JSON value types matter. Added and removed records are included in full. For changed records, the report shows the old and new values of affected top-level fields. Missing fields are distinct from null.

The tool runs locally and holds both files in memory. Review the report before sharing it because it includes source values. This is an AI-assisted personal project. No license has been selected.
