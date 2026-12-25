"""A strength is what is still true in the bad case.

The two mistakes these tests pin down were both made in a real run and neither was
visible in the finished text: a good number listed as a strength although the
report's own risks could take it away, and a bad case built on last year's figure
that landed on the level the company had already reported. All figures below are
invented.
"""
import copy
import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "fc_validate_pack", ROOT / "future-compounder" / "scripts" / "validate_pack.py")
vp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vp)

GOOD = {
    "review_schedule": {"as_of": "2026-12-20"},
    "strengths_weaknesses": {
        "bad_case": {
            "status": "RESOLVED", "measure": "profit per machine", "better_when": "higher",
            "latest_period": "2026-Q3", "latest_period_end": "2026-09-30", "latest_value": 80,
            "base_value": 80,
            "effects": [
                {"risk": "new tax", "already_in_base": "part", "counted": -9, "class": "ESTIMATE"},
                {"risk": "rival price cuts", "already_in_base": "none", "counted": -10,
                 "class": "ESTIMATE"},
            ],
            "value": 61,
        },
        "strengths": [{"name": "Net cash", "claim": "no debt to refinance", "class": "FACT",
                       "closest_risk": "sales fall 30%", "in_bad_case": "still net cash"}],
        "unproven": [{"name": "Return on capital", "claim": "40% today", "class": "DERIVED",
                      "proven_by": "above 25% in the FY2027 results"}],
        "weaknesses": [{"name": "Profit per machine", "claim": "100 to 80", "class": "FACT"}],
        "verdict_effect": "stands on net cash alone; growth is unproven",
    },
}


def check(change=None):
    pack = copy.deepcopy(GOOD)
    if change:
        change(pack["strengths_weaknesses"])
    return vp.check_strengths_weaknesses(pack)


def bad(**fields):
    return lambda sw: sw["bad_case"].update(**fields)


def effect(i=0, **fields):
    return lambda sw: sw["bad_case"]["effects"][i].update(**fields)


def only(errors, text):
    assert len(errors) == 1 and text in errors[0], errors


def test_good_lists_pass_clean():
    assert check() == ([], [])


@pytest.mark.parametrize("pack", [{}, {"strengths_weaknesses": {}}, {"strengths_weaknesses": ""}])
def test_absent_lists_warn_but_do_not_fail_an_old_run(pack):
    errors, warns = vp.check_strengths_weaknesses(pack)
    assert errors == [] and "absent" in warns[0]


def test_the_check_runs_inside_the_pack_validator():
    errors, warns = vp.validate("compounder_thesis_pack", {})
    assert any("strengths_weaknesses is absent" in w for w in warns)
    errors, _ = vp.validate("compounder_thesis_pack", {"strengths_weaknesses": {"strengths": []}})
    assert any("bad_case is missing" in e for e in errors)


# --- the bad case that is really today ------------------------------------

def old_year(sw):
    """100 - 12 - 8 = 80 adds up, but 80 is what the latest quarter already shows."""
    sw["bad_case"].update(base_value=100, value=80)
    sw["bad_case"]["effects"][0].update(counted=-12, already_in_base="none")
    sw["bad_case"]["effects"][1]["counted"] = -8


def test_bad_case_from_last_full_year_is_refused():
    errors, _ = check(old_year)
    assert any("base_reason" in e for e in errors) and any("today's level" in e for e in errors)


def test_a_reason_for_the_old_base_does_not_excuse_landing_on_today():
    def change(sw):
        old_year(sw)
        sw["bad_case"]["base_reason"] = "seasonal, so the last twelve months"
    only(check(change)[0], "today's level")


def test_longer_base_with_a_reason_passes_when_clearly_worse():
    def change(sw):
        old_year(sw)
        sw["bad_case"].update(base_reason="seasonal", value=60)
        sw["bad_case"]["effects"][1]["counted"] = -28
    assert check(change) == ([], [])


@pytest.mark.parametrize("counted,ok", [(-3.9, False), (-4, False), (-4.1, True)])
def test_the_gap_to_today_must_be_more_than_five_percent(counted, ok):
    def change(sw):
        sw["bad_case"].update(value=80 + counted, effects=[
            {"risk": "tax", "already_in_base": "none", "counted": counted, "class": "ESTIMATE"}])
    errors, _ = check(change)
    if ok:
        assert errors == []
    else:
        only(errors, "today's level")


def test_lower_is_better_measures_work_both_ways():
    def change(sw):
        sw["bad_case"].update(better_when="lower", value=99)
        sw["bad_case"]["effects"][0]["counted"] = 9
        sw["bad_case"]["effects"][1]["counted"] = 10
    assert check(change) == ([], [])
    errors, _ = check(bad(better_when="lower"))
    assert any("today's level" in e for e in errors) and any("rescue" in e for e in errors)


def test_a_loss_can_get_worse():
    assert check(bad(latest_value=-10, base_value=-10, value=-29)) == ([], [])


@pytest.mark.parametrize("end,warned", [("2026-06-13", False), ("2026-06-12", True), ("2025-12-31", True)])
def test_old_latest_period_is_questioned_not_refused(end, warned):
    """190 and 191 days before as_of, and an annual-only reporter."""
    errors, warns = check(bad(latest_period_end=end))
    assert errors == [] and bool(warns) == warned


@pytest.mark.parametrize("effects,value", [
    ([{"risk": "tax", "already_in_base": "none", "counted": -0.01, "class": "ESTIMATE"}], 59.99),
    ([{"risk": "tax", "already_in_base": "full", "counted": 0, "class": "ESTIMATE"}], 60),
    ([{"risk": "tax", "already_in_base": "none", "counted": None, "why_not_counted": "no data",
       "class": "ESTIMATE"}], 60),
])
def test_a_low_base_is_not_a_bad_case_by_itself(effects, value):
    """A growing company's last twelve months sit below its latest quarter."""
    errors, _ = check(bad(base_value=60, base_reason="twelve months", effects=effects, value=value))
    only(errors, "nothing was stressed")


def test_the_example_in_the_contract_passes():
    text = (ROOT / "future-compounder/references/pipeline-contract.md").read_text(encoding="utf-8")
    block = re.search(r'```\n("strengths_weaknesses": \{.*?\n\})\n```', text, re.S).group(1)
    errors, warns = vp.check_strengths_weaknesses(
        {**json.loads("{" + block + "}"), "review_schedule": {"as_of": "2026-12-20"}})
    assert errors == [] and len(warns) == 1 and "not counted" in warns[0]


# --- effects --------------------------------------------------------------

@pytest.mark.parametrize("value,ok", [(61, True), (62.5, True), (59.5, True), (63, False), (59, False)])
def test_sum_must_match_within_rounding(value, ok):
    errors, _ = check(bad(value=value))
    if ok:
        assert errors == []
    else:
        only(errors, "does not equal")


def test_effect_already_in_the_base_is_not_counted_twice():
    only(check(effect(already_in_base="full"))[0], "counted again")


def test_effect_fully_in_the_base_may_be_listed_at_zero():
    def change(sw):
        effect(already_in_base="full", counted=0)(sw)
        sw["bad_case"]["value"] = 70
    assert check(change) == ([], [])


def test_a_rescue_is_not_an_effect():
    errors, _ = check(effect(counted=9))
    assert any("rescue" in e for e in errors)


@pytest.mark.parametrize("held", ["none", "part"])
def test_a_listed_risk_is_not_silently_counted_as_zero(held):
    def change(sw):
        effect(counted=0, already_in_base=held)(sw)
        sw["bad_case"]["value"] = 70
    only(check(change)[0], "counts 0")


def test_a_risk_nobody_can_size_is_named_and_warned_about():
    def change(sw):
        effect(counted=None, why_not_counted="no split by country")(sw)
        sw["bad_case"]["value"] = 70
    errors, warns = check(change)
    assert errors == [] and len(warns) == 1 and "not counted" in warns[0]
    def silent(sw):
        effect(counted=None)(sw)
        sw["bad_case"]["value"] = 70
    only(check(silent)[0], "why_not_counted is missing")


# --- the three lists ------------------------------------------------------

def test_no_strength_survived_is_a_valid_answer():
    assert check(lambda sw: sw.update(strengths=[])) == ([], [])


def unresolved(sw):
    sw["bad_case"] = {"status": "UNRESOLVED", "reason": "no unit figures disclosed"}


def test_untested_strength_is_refused():
    only(check(unresolved)[0], "must be empty")


def test_unresolved_needs_a_reason_and_no_strengths():
    def change(sw):
        unresolved(sw)
        sw["strengths"] = []
    assert check(change) == ([], [])
    def no_reason(sw):
        change(sw)
        del sw["bad_case"]["reason"]
    only(check(no_reason)[0], "without a reason")


@pytest.mark.parametrize("cls", ["MANAGEMENT_CLAIM", "UNVERIFIED", "ASSUMPTION", "INFERENCE",
                                 "MARKET_EXPECTATION"])
def test_a_claim_cannot_carry_a_strength(cls):
    only(check(lambda sw: sw["strengths"][0].update({"class": cls}))[0], "cannot carry a strength")


@pytest.mark.parametrize("lst,field", [("strengths", "in_bad_case"), ("strengths", "closest_risk"),
                                       ("unproven", "proven_by"), ("weaknesses", "claim"),
                                       ("weaknesses", "name")])
@pytest.mark.parametrize("value", [None, " ", 5])
def test_required_line_fields(lst, field, value):
    only(check(lambda sw: sw[lst][0].update({field: value}))[0], f"{lst}[0].{field} is missing")


def test_a_point_appears_once():
    only(check(lambda sw: sw["unproven"][0].update(name="net  cash"))[0], "already in strengths")


def test_bull_only_and_missing_effect_fail():
    only(check(lambda sw: sw.update(weaknesses=[]))[0], "bull-only")
    only(check(lambda sw: sw.update(verdict_effect=" "))[0], "verdict_effect")


@pytest.mark.parametrize("change,text", [
    (lambda sw: sw.update(bad_case="terrible", strengths=[]), "nothing was tested"),
    (bad(status="DONE"), "is not RESOLVED"),
    (bad(measure=""), "measure is missing"),
    (bad(latest_period=None), "latest_period is missing"),
    (bad(latest_period_end="Q3"), "not an ISO"),
    (bad(latest_period_end="2027-01-31"), "after review_schedule.as_of"),
    (bad(better_when=["higher"]), "better_when must be"),
    (bad(effects=[]), "effects is empty"),
    (bad(effects=["tax"]), "effects[0] must be an object"),
    (bad(latest_value=None), "needs a numeric"),
    (bad(base_value="80"), "needs a numeric"),
    (bad(value=float("nan")), "needs a numeric"),
    (bad(value=10 ** 400), "needs a numeric"),
    (effect(risk=""), "risk is missing"),
    (effect(**{"class": {}}), "not an evidence class"),
    (effect(already_in_base="some"), "already_in_base must be"),
    (effect(counted=True), "counted must be a number"),
    (lambda sw: sw.update(strengths="cash"), "strengths must be a list"),
    (lambda sw: sw.update(strengths=["cash"]), "strengths[0] must be an object"),
    (lambda sw: sw["strengths"][0].update({"class": ["FACT"]}), "not an evidence class"),
])
def test_malformed_lists_are_named_not_crashed(change, text):
    errors, _ = check(change)
    assert any(text in e for e in errors), errors


def test_lists_that_are_not_an_object():
    assert vp.check_strengths_weaknesses({"strengths_weaknesses": ["cash"]})[0] == [
        "strengths_weaknesses must be an object"]
