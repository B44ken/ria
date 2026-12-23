# Saved review freshness

From the repository root:

```sh
python3 pcb/review_freshness.py
python3 pcb/review_freshness.py --json
python3 -m unittest discover -s pcb/tests -p 'test_review_freshness.py' -v
```

The checker is read-only, uses Python's standard library, and prints to stdout. It does not launch KiCad, modify the board, regenerate exports, contact services, or install dependencies. An optional repository path supports frozen review snapshots.

It follows the unique local `build/charge-review/.../review.md` link in the introduction of `pcb/review.md`, before the first level-two heading. It does **not** select the highest numbered folder or reuse the old pass10 checker. Repeated links to the same review are allowed; competing review links fail closed. Plain and titled inline Markdown links are supported. Code examples/comments are ignored; reference-style intro links are rejected. This is an explicit local document convention, not a general Markdown parser.

The selected directory must contain `review.md` and a valid `progress.json` identifying `pcb/ria.kicad_pcb`. Every entry in its `source_sha256` map is compared with current bytes. Board, root schematic and project entries are mandatory. Duplicate JSON keys, nonstandard numeric constants, malformed hashes, unsafe paths and missing evidence are rejected. Source and review paths cannot resolve outside the requested repository.

| Exit | Meaning | Next step |
|---|---|---|
| 0 | All **declared** source hashes match | Consult actual review results; this is not manufacturing approval. |
| 2 | Source bytes differ from the active review | Treat the review as historical for changed inputs; complete/review the newer work before relying on old qualification. |
| 3 | Evidence or source input missing/invalid, or active link unresolved | Correct the index/manifest or make required inputs available. Do not guess the latest report. |
| 4 | An observed file or symlink changed during the check | Let the active save finish, then rerun. |

Expected source drift while editing is **not** evidence of a defective design. A fresh result is **not** proof that all dependencies were declared, nor that reports/exports were actually generated from those bytes. DRC, electrical connectivity, BOM/CPL correctness, quote inputs, mechanical fit, firmware and powered validation are outside scope. Saved readiness flags are echoed under `reported_flags_not_revalidated`; no release permission is granted.

The checker rereads observed bytes and symlink destinations before returning. This detects persistent changes during capture, including missing files appearing. It does not lock the checkout, provide an atomic multi-file snapshot, detect change-and-revert, or guarantee that nothing changes after the final read.

The earlier `build/charge-review/cost-down-10/independent-evidence-check/` remains a historical, broader pass10 report-consistency audit. Its BOM/CPL/DRC assertions are not run or silently generalized by this tool.
