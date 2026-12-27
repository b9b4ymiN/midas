"""The thesis pack carries the strengths and weaknesses lists, and the plan their cushion.

The checks themselves are tested in pipeline/investment-synthesis/tests; the script is
the same file (check_routing.py RT9). Here: that the pack validator runs it, that an old
run stays valid, that a new run may not leave it out, and that the points for weaknesses
nobody could size reach the plan. All figures are invented.
"""
import copy
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


vp = load("fc_validate_pack", "future-compounder/scripts/validate_pack.py")
pm = load("fc_plan_math", "compounder-accumulation-plan/scripts/plan_math.py")

RULE = (ROOT / "compounder-grill/references/strengths-weaknesses.md").read_text(encoding="utf-8")
LISTS = json.loads(re.search(r"```json\n(.*?)\n```", RULE, re.S).group(1))
del LISTS["as_of"]
LISTS["handoff"]["safety"].update(kind="GROWTH_CUSHION", points=2)
PACK = {"review_schedule": {"as_of": "2026-12-20"}, "strengths_weaknesses": LISTS}


def test_good_lists_pass():
    errors, warns = vp.check_strengths_weaknesses(PACK)
    assert errors == [] and len(warns) == 1 and "export ban" in warns[0]


@pytest.mark.parametrize("pack", [{}, {"strengths_weaknesses": {}}, {"strengths_weaknesses": ""}])
def test_absent_lists_warn_on_an_old_run_and_fail_a_new_one(pack):
    errors, warns = vp.check_strengths_weaknesses(pack)
    assert errors == [] and "absent" in warns[0]
    errors, warns = vp.check_strengths_weaknesses(pack, required=True)
    assert "absent" in errors[0] and warns == []


def test_the_check_runs_inside_the_pack_validator():
    def lines(*a):
        return [e for e in vp.validate("compounder_thesis_pack", *a)[0] if "strengths_weaknesses" in e]
    assert lines(PACK) == [] and lines({}) == []
    assert "absent" in lines({}, True)[0]
    bad = copy.deepcopy(PACK)
    bad["strengths_weaknesses"]["weaknesses"] = []
    assert any("bull-only" in e for e in lines(bad))


def test_as_of_comes_from_the_review_schedule():
    early = copy.deepcopy(PACK)
    early["review_schedule"]["as_of"] = "2026-09-01"
    assert any("after as_of" in e for e in vp.check_strengths_weaknesses(early)[0])
    assert any("as_of" in e for e in vp.check_strengths_weaknesses({"strengths_weaknesses": LISTS})[0])


def test_this_line_sets_no_margin_of_safety():
    bad = copy.deepcopy(PACK)
    bad["strengths_weaknesses"]["handoff"]["safety"]["kind"] = "MARGIN_OF_SAFETY"
    assert any("GROWTH_CUSHION" in e for e in vp.check_strengths_weaknesses(bad)[0])


def test_flag_reaches_a_run_directory_and_a_single_file(tmp_path):
    (tmp_path / "route.json").write_text(json.dumps({
        "schema": "midas-route-v1", "line": "future-compounder", "language": "en",
        "question": "can it keep compounding", "reason": "a compounding question"}))
    pack = tmp_path / "compounder_thesis_pack.json"
    pack.write_text(json.dumps({"x": 1}))
    script = str(ROOT / "future-compounder/scripts/validate_pack.py")
    for path in (tmp_path, pack):
        for flag, mark in (([], "! strengths_weaknesses is absent"), (["--require-lists"], "- strengths_weaknesses is absent")):
            out = subprocess.run([sys.executable, script, str(path), *flag], capture_output=True, text=True).stdout
            assert mark in out, out


# --- the cushion ----------------------------------------------------------

def plan(tmp_path, *extra):
    out = tmp_path / "plan.json"
    rc = pm.main(["--price", "30", "--fcf-per-share", "1.5", "--durable-growth", "0.10",
                  "--archetype", "emerging-starter", "--out", str(out), *extra])
    assert rc == 0
    return json.loads(out.read_text(encoding="utf-8"))


def test_unsized_weaknesses_lower_the_accumulate_ceiling_only(tmp_path):
    plain, wide = plan(tmp_path), plan(tmp_path, "--extra-cushion", "0.02")
    assert plain["extra_cushion"] == 0 and wide["extra_cushion"] == 0.02
    a, b = plain["accumulation_bands"], wide["accumulation_bands"]
    assert b[0]["upper"] < a[0]["upper"] and "a cushion of 4.0 points" in b[0]["condition"]
    assert b[1]["upper"] == a[1]["upper"]
    assert plain["expected_return_paths"] == wide["expected_return_paths"]


@pytest.mark.parametrize("value", ["2", "-0.01", "0.06"])
def test_points_passed_as_a_whole_number_are_refused(tmp_path, value):
    with pytest.raises(SystemExit):
        plan(tmp_path, f"--extra-cushion={value}")


def test_the_condition_says_where_the_extra_points_come_from(tmp_path):
    assert "nobody could size" in plan(tmp_path, "--extra-cushion", "0.02")["accumulation_bands"][0]["condition"]
    assert "nobody could size" not in plan(tmp_path)["accumulation_bands"][0]["condition"]


@pytest.mark.parametrize("gate,used,rc", [("PASSED", 0.02, 0), ("PASSED", 0, 1), ("PASSED", None, 1), ("BLOCKED", None, 0)])
def test_the_plan_carries_the_thesis_points(tmp_path, capsys, gate, used, rc):
    """PACK asks for 2 points."""
    found = {}
    for name, pack in (("compounder_thesis_pack", PACK), ("accumulation_pack", {"gate": gate, "extra_cushion": used})):
        found[name] = str(tmp_path / f"{name}.json")
        Path(found[name]).write_text(json.dumps(pack))
    assert vp.check_extra_cushion(found, list(found)) == rc
    assert ("2 points" in capsys.readouterr().out) == bool(rc)
    assert vp.check_extra_cushion(found, ["compounder_thesis_pack"]) == 0
    Path(found["compounder_thesis_pack"]).write_text("{}")
    assert vp.check_extra_cushion(found, list(found)) == 0   # a run from before the lists


def test_a_run_directory_runs_the_cushion_check(tmp_path, capsys):
    for name, pack in (("compounder_thesis_pack", PACK), ("accumulation_pack", {"gate": "PASSED"})):
        (tmp_path / f"{name}.json").write_text(json.dumps(pack))
    assert vp.run_dir(str(tmp_path), None) == 1
    assert "extra_cushion" in capsys.readouterr().out
