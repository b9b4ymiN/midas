"""A future-compounder run is its own line: its packs are only valid inside a run
whose route.json names future-compounder (phase 1 of the QER plan)."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "future-compounder" / "scripts" / "validate_pack.py"
ROUTE = {"schema": "midas-route-v1", "line": "future-compounder", "language": "th",
         "question": "GULF ยังทบต้นได้อีกนานไหม", "reason": "asks whether the business can keep compounding"}


def run(tmp_path, route, target="dir", stage="market_growth_pack"):
    run_dir = tmp_path / "run"
    run_dir.mkdir(exist_ok=True)
    (run_dir / "market_growth_pack.json").write_text("{}", encoding="utf-8")
    if route is not None:
        (run_dir / "route.json").write_text(route if isinstance(route, str) else json.dumps(route),
                                            encoding="utf-8")
    path = run_dir if target == "dir" else run_dir / "market_growth_pack.json"
    args = [sys.executable, "-I", str(SCRIPT), str(path)] + (["--stage", stage] if target == "dir" else [])
    out = subprocess.run(args, capture_output=True, text=True)
    return out.returncode, out.stdout


@pytest.mark.parametrize("target", ["dir", "file"])
def test_route_is_required(tmp_path, target):
    rc, out = run(tmp_path, None, target)
    assert rc == 1 and "[FAIL]    route" in out and "not found" in out


@pytest.mark.parametrize("target", ["dir", "file"])
def test_other_line_is_refused(tmp_path, target):
    for line in ("both-stock-analysis", "quality-equity-research", "report-storytelling"):
        rc, out = run(tmp_path, {**ROUTE, "line": line}, target)
        assert rc == 1 and "[FAIL]    route" in out and "lines do not share packs" in out


@pytest.mark.parametrize("change", [{"schema": "x"}, {"language": "klingon"}, {"question": ""},
                                    {"line": "no-such-line"}])
def test_bad_route_is_refused(tmp_path, change):
    rc, out = run(tmp_path, {**ROUTE, **change})
    assert rc == 1 and "[FAIL]    route" in out


def test_unreadable_route_is_refused(tmp_path):
    rc, out = run(tmp_path, "{nope")
    assert rc == 1 and "cannot read" in out


@pytest.mark.parametrize("target", ["dir", "file"])
def test_own_route_is_accepted(tmp_path, target):
    rc, out = run(tmp_path, ROUTE, target)
    assert "[OK]      route" in out
    assert "[FAIL]    route" not in out


def test_good_route_does_not_pass_a_bad_pack(tmp_path):
    rc, out = run(tmp_path, ROUTE)
    assert rc == 1 and "[FAIL]    market_growth_pack" in out
