---
"midas-skills": minor
---

Make the report gates prove what they pass, and stop growth on a short history

The Step 5.5 validator checked the pack's own structure and the arithmetic it declared, so a pack could pass with a fair value typed into the prose and no claim behind it, a number spelled out in Thai words, a claim labelled PRIMARY_VERIFIED with a one-line text file as its source, or a BLOCKER closed by the editor itself. Each of those passed in an adversarial run; each is now refused. The validator still cannot tell an invented claim from an upstream one, and a model-written fake HTML file still passes P3; the contract lists these limits.

- **`report-storytelling`** content pack is now schema 1.1. `validate_pack.py` binds every number in `report-ready.md` and in chart text to a claim value of the same unit (P1), refuses numbers written in words (P2), pins PRIMARY_VERIFIED and CROSS_CHECKED claims to a raw-looking document in the pack by SHA-256 (P3), lets only a BLOCKER's upstream owner close it with a re-run artifact (P4), feeds checks from claim ids instead of retyped numbers (P5), and refuses numbers with an empty ledger (P6). Packs at 1.0 are refused with a migration hint.
- **`earnings-quality`** `normalize.py` no longer answers YES to stacking growth on fewer than 5 years of history: the base is `PROVISIONAL`, and `--strict` (used by the pipeline) exits 3.
- **CI** runs every Python and shell test suite through `scripts/run-tests.sh`, with `requirements.txt` for numpy, scipy and pytest. The lockfile is regenerated so `npm ci` installs cleanly on npm 10.
