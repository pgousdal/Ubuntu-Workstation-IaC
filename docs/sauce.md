# SAUCE metadata

SAUCE is a 128-byte record at the end of many textmode files. The dependency-
free `scripts/sauce.py` helper recognizes `SAUCE00`, reads bounded files,
reports core title/author/group/date/type/dimensions fields, and validates basic
record structure without mutation:

```bash
python3 scripts/sauce.py info artwork.ans
python3 scripts/sauce.py validate artwork.ans --json
```

The parser reads at most the fixed trailer after checking a 64 MiB size bound.
It does not edit metadata or parse comment blocks; editors own writing. ANSI
dimension validation excludes the trailer. `metadata-example.ans` is an
original CC0 fixture generated deterministically by `scripts/bbs_fixtures.py`.
