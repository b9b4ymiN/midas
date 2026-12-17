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

for d in skills/midas/tests skills/compounder/tests skills/har-to-api/tests skills/pipeline/report-storytelling/tests skills/stock-grill/tests; do
  run "pytest $d" python3 -m pytest -q "$d"
done

run "compounder validate_skills" python3 skills/compounder/tests/validate_skills.py
run "routing (lines apart, one language rule, identical midas_route.py copies)" python3 scripts/check_routing.py

# Pytest directories must cover every test_*.py file, so a new suite is not
# silently skipped.
for f in $(find skills -path '*/tests/test_*.py' | sort); do
  case "$f" in
    skills/midas/tests/*|skills/compounder/tests/*|skills/har-to-api/tests/*|skills/pipeline/report-storytelling/tests/*|skills/stock-grill/tests/*) ;;
    *) echo "== unlisted pytest file: $f"; failed+=("unlisted $f") ;;
  esac
done

if [ ${#failed[@]} -gt 0 ]; then
  echo "FAILED suites (${#failed[@]}):"; printf '  - %s\n' "${failed[@]}"; exit 1
fi
echo "All suites passed."
