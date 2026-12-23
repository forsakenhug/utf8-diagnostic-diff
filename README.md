# UTF-8 Diagnostic Diff

Compare a host's reported encoding diagnostic against a strict **UTF-8 without BOM** policy on the file's bytes. Use this to triage unexpected warnings and warnings missed by a particular editor, compiler, or analyzer host. It does not run an analyzer, infer legacy encodings, alter files, or know which files a host analyzed.

Prepare one row per file that the host **actually analyzed**, including files that produced no encoding diagnostic. A host that skipped the rule or file entirely must not be represented as having checked it.

```csv
path,reported
src/Example.cs,true
src/Other.cs,false
```

Run `python utf8_diagnostic_diff.py <source-root> host.csv` (Python 3.10+, standard library). Repeat with a manifest for each host. Exit **0** means agreement, **1** means at least one disagreement, **2** means the input could not be compared. Only discrepancies are printed; offending text is not reported. Paths in the manifest must be relative to the source root.

Tests: `python -m unittest -v`. Examples are synthetic; no Roslyn host or upstream build was run.
