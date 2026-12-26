#!/usr/bin/env bash
# Run every Python and shell test suite in the repo. Used by CI; run locally with
#   pip install -r requirements.txt && bash scripts/run-tests.sh
# Exits non-zero if any suite fails. Each suite resolves its own skill root.
set -u
cd "$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)" || exit 1

failed=()
run() {
  echo "== $1"
  if "${@:2}"; then echo "   ok"; else echo "   FAILED: $1"; failed+=("$1"); fi
  echo
}

for t in $(find skills -path '*/tests/test_*.sh' | sort); do
  run "$t" bash "$t"
done

# One list, used both to run pytest and to check that it covers every test file.
PYTEST_DIRS="skills/midas/tests skills/compounder/tests skills/har-to-api/tests skills/pipeline/report-storytelling/tests skills/pipeline/investment-synthesis/tests skills/stock-grill/tests skills/quality-equity-research/tests"

for d in $PYTEST_DIRS; do
  run "pytest $d" python3 -m pytest -q "$d"
done

run "compounder validate_skills" python3 skills/compounder/tests/validate_skills.py
run "routing (lines apart, one language rule, identical midas_route.py copies)" python3 scripts/check_routing.py

# Pytest directories must cover every test_*.py file, so a new suite is not
# silently skipped.
for f in $(find skills -path '*/tests/test_*.py' | sort); do
  covered=0
  for d in $PYTEST_DIRS; do
    case "$f" in "$d"/*) covered=1 ;; esac
  done
  if [ "$covered" -eq 0 ]; then echo "== unlisted pytest file: $f"; failed+=("unlisted $f"); fi
done

if [ ${#failed[@]} -gt 0 ]; then
  echo "FAILED suites (${#failed[@]}):"; printf '  - %s\n' "${failed[@]}"; exit 1
fi
echo "All suites passed."
