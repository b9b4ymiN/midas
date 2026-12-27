"""The shared check behind the strengths, unproven numbers and weaknesses lists.

Every company below is invented. The base case is the example printed in
references/strengths-weaknesses.md, so the document and the script cannot drift.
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
SCRIPT = ROOT / "scripts/strengths_weaknesses.py"
spec = importlib.util.spec_from_file_location("sw", SCRIPT)
sw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sw)

RULE = (ROOT / "references/strengths-weaknesses.md").read_text(encoding="utf-8")
BASE = json.loads(re.search(r"```json\n(.*?)\n```", RULE, re.S).group(1))
FIX = {n: json.loads((Path(__file__).parent / f"fixtures/{n}.json").read_text(encoding="utf-8"))
       for n in ("resilient", "fatal")}
FIX["base"] = BASE


def run(change=None, of="base", **kw):
    d = copy.deepcopy(FIX[of])
    if change:
        change(d)
    return sw.check(d, **kw)


def only(change, text, of="base"):
    errors, _ = run(change, of)
    assert len(errors) == 1 and text in errors[0], errors


def some(change, text, of="base"):
    errors, _ = run(change, of)
    assert any(text in e for e in errors), errors


def put(path, value):
    """put("strengths.0.test.worst", 0) as a change."""
    def change(d):
        *way, last = [int(k) if k.isdigit() else k for k in path.split(".")]
        for k in way:
            d = d[k]
        d[last] = value
    return change


def drop(path):
    def change(d):
        *way, last = [int(k) if k.isdigit() else k for k in path.split(".")]
        for k in way:
            d = d[k]
        del d[last]
    return change


def all_of(*changes):
    return lambda d: [c(d) for c in changes] and None


# --- the three pictures: ordinary, resilient, fatal -----------------------

def test_the_example_in_the_rule_passes_and_names_what_was_not_counted():
    errors, warns = run()
    assert errors == [] and len(warns) == 1 and "export ban" in warns[0]


@pytest.mark.parametrize("name", ["resilient", "fatal"])
def test_fixtures_pass(name):
    assert run(of=name)[0] == []


def test_resilient_business_may_list_strengths_without_harsher_risks():
    assert run(of="resilient") == ([], [])


@pytest.mark.parametrize("change,text", [
    (put("test.risks.0.reason", "n/a"), "power"),
    (drop("test.risks.1.reason"), "volume"),
    (all_of(put("test.base_value", 41), put("test.base_reason", "seasonal"),
            put("test.scenarios.1.value", 39.5), put("test.scenarios.0.value", 41)), "latest reported figure"),
    (put("test.scenarios.1.effects.wage", None), "not sized: wage"),
])
def test_small_loss_is_refused_when_a_risk_is_not_accounted_for(change, text):
    some(change, text, "resilient")
    errors, _ = run(change, "resilient")
    assert any("within 5%" in e for e in errors), errors


def test_old_year_base_that_lands_on_today_is_refused():
    def change(d):
        d["test"].update(base_value=100, base_reason="seasonal")
        for s, e, v in zip(d["test"]["scenarios"], ({}, {}, {"tax": -12, "rival": -8, "ban": None}), (106, 100, 80)):
            s.update(effects=e, value=v)
    some(change, "within 5%")


def test_base_other_than_latest_needs_a_reason():
    some(put("test.base_value", 100), "base_reason")


@pytest.mark.parametrize("worst,ok", [(76, False), (75.9, True)])
def test_the_five_percent_line(worst, ok):
    """80 to 76 is exactly 5%."""
    d = copy.deepcopy(BASE)
    d["test"]["scenarios"] = [
        {"role": "COPES", "name": "a", "effects": {}, "value": 80, "basis": "b"},
        {"role": "WORST", "name": "w", "effects": {"tax": worst - 80, "rival": 0, "ban": None}, "value": worst,
         "basis": "b"}]
    d["test"]["risks"][1]["reason"] = "prices are fixed by contract to 2030"
    d["handoff"]["base_case_value"] = worst
    d["weaknesses"][0]["model_input"]["to"] = 76
    errors, _ = sw.check(d)
    assert (errors == []) == ok, errors


def test_a_fatal_weakness_decides_whatever_the_strengths():
    some(put("weighing.heavier", "STRENGTHS"), "could end the company", "fatal")
    some(put("weighing.heavier", "BALANCED"), "could end the company", "fatal")
    only(put("weighing.deciding", "Fuel is not hedged"), "could end the company", "fatal")


def test_fatal_is_answered_and_explained():
    only(drop("weaknesses.0.fatal"), "could this alone end the company?")
    only(drop("weaknesses.0.fatal_reason"), "fatal_reason", "fatal")
    some(all_of(put("weaknesses.0.fatal", True), put("weaknesses.0.fatal_reason", "x")), "LARGE or NOT_SIZED")


# --- scenarios ------------------------------------------------------------

@pytest.mark.parametrize("value,ok", [(61, True), (62.5, True), (59.5, True), (63, False), (59, False)])
def test_worst_adds_up(value, ok):
    errors, _ = run(put("test.scenarios.2.value", value))
    assert any("does not equal" in e for e in errors) != ok, errors


def test_every_scenario_adds_up():
    only(put("test.scenarios.1.value", 65), "scenarios[1].value")
    only(put("test.scenarios.0.value", 90), "scenarios[0].value")


@pytest.mark.parametrize("change,text", [
    (put("test.risks.1.risk", "New  tax!"), "listed twice"),
    (put("test.risks.1.id", "tax"), "listed twice"),
    (drop("test.scenarios.2.effects.ban"), "WORST leaves out 'ban'"),
    (put("test.scenarios.2.effects.ban", 0), "already sized in WORST"),
    (drop("test.risks.2.reason"), "not sized without a reason"),
    (put("test.scenarios.2.effects.tax", 9), "a rescue is not an effect"),
    (put("test.scenarios.1.effects.tax", -9.5), "larger than in the WORST"),
    (put("test.scenarios.1.effects.other", -1), "not in test.risks"),
    (put("test.scenarios.2.offset", 3), "only the COPES scenario"),
    (put("test.scenarios.0.offset", -6), "improves the measure"),
    (put("test.risks.0.already_in_base", "full"), "again"),
    (put("test.risks.0.class", "UNVERIFIED"), "UNVERIFIED figure"),
    (put("test.scenarios.0.role", "PRESSURE"), "one COPES"),
    (put("test.scenarios.1.role", "WORST"), "one WORST"),
    (put("test.scenarios.1.name", "no tax is passed on and the rival cuts prices."), "used twice"),
    (put("test.scenarios.1.basis", ""), "basis is missing"),
    (put("test.risks", []), "test.risks is empty"),
])
def test_scenario_mistakes_are_named(change, text):
    some(change, text)


def test_too_many_scenarios():
    some(lambda d: d["test"]["scenarios"].extend(
        [dict(d["test"]["scenarios"][1], name=f"p{i}") for i in range(3)]), "at most three PRESSURE")


def test_copes_is_best_and_worst_is_worst():
    some(all_of(put("test.scenarios.0.offset", 0), put("test.scenarios.0.effects", {"tax": -9, "rival": -5}),
                put("test.scenarios.0.value", 66)), "must be the best")
    some(put("test.scenarios.1.value", 55), "must be the worst")


def test_lower_is_better_measures():
    def change(d):
        t = d["test"]
        t["better_when"] = "lower"
        for s in t["scenarios"]:
            s["effects"] = {k: (None if v is None else -v) for k, v in s["effects"].items()}
            s["value"] = 160 - s["value"]
            if "offset" in s:
                s["offset"] = -s["offset"]
        d["handoff"]["base_case_value"] = 89
        d["weaknesses"][0]["model_input"]["to"] = 89
    assert run(change)[0] == []


def test_a_loss_can_get_worse():
    def change(d):
        d["test"]["latest_value"] = -10
        for s, v in zip(d["test"]["scenarios"], (-8.5, -19, -29)):
            s["value"] = v
        d["handoff"]["base_case_value"] = -19
        d["weaknesses"][0]["weight"] = "LARGE"
    assert run(change)[0] == []


@pytest.mark.parametrize("change,text", [
    (put("test.latest_period_end", "Q3"), "not a YYYY-MM-DD"),
    (put("test.latest_period_end", "2027-01-31"), "after as_of"),
    (put("test.latest_period", "2024-Q1"), "different years"),
    (put("test.latest_period", "ไตรมาส 1 ปี 2567"), "different years"),
    (put("test.better_when", ["higher"]), "better_when"),
    (put("test.latest_value", None), "numeric latest_value"),
    (put("test.latest_value", True), "numeric latest_value"),
    (put("test.scenarios.2.value", float("nan")), "must be a number"),
    (put("test.scenarios.2.value", 10 ** 400), "must be a number"),
    (put("test.status", "DONE"), "is not RESOLVED"),
    (put("test.risks.0.already_in_base", "some"), "none, part or full"),
    (put("test.risks.0.class", {}), "not an evidence class"),
    (put("test.risks", "tax"), "must be a list"),
    (put("test.risks.0", "tax"), "must be an object"),
    (put("test.scenarios.2.effects", []), "must be an object"),
    (put("test", None), "nothing was tested"),
    (put("as_of", "today"), "as_of"),
    (put("facing", " "), "facing is missing"),
])
def test_malformed_tests_are_named_not_crashed(change, text):
    some(change, text)


def test_thai_year_label_matches():
    assert run(put("test.latest_period", "ไตรมาส 3 ปี 2569"))[0] == []


@pytest.mark.parametrize("end,warned", [("2026-06-13", False), ("2026-06-12", True)])
def test_old_latest_period_is_asked_about(end, warned):
    errors, warns = run(put("test.latest_period_end", end))
    assert errors == [] and any("newer period" in w for w in warns) == warned


# --- strengths ------------------------------------------------------------

@pytest.mark.parametrize("change,text", [
    (put("strengths.0.test.worst", 0), "nothing left"),
    (put("strengths.0.test.worst", -20), "nothing left"),
    (put("strengths.0.test.limit", None), "limit must be a number"),
    (drop("strengths.0.test.limit_reason"), "limit_reason"),
    (put("strengths.0.test", {"kind": "LEVEL", "figure": "f", "unit": "%", "today": 40, "worst": 25}), "falls from"),
    (put("strengths.0.test", {"kind": "POSITION", "when": "this year", "before": 100, "after": 80}), "did not protect"),
    (put("strengths.0.test", {"kind": "POSITION", "when": "never"}), "With no such time"),
    (put("strengths.0.test.kind", "GOOD"), "LEVEL, CUSHION or POSITION"),
    (drop("strengths.0.test"), "LEVEL, CUSHION or POSITION"),
    (put("strengths.0.test.worst", None), "numbers for today and worst"),
    (put("strengths.0.test.better_when", "up"), "better_when"),
    (put("strengths.0.closest_risk", "weather"), "id of a risk"),
    (drop("strengths.0.unsized_risks"), "would not break this point"),
    (put("strengths.0.weight", "NOT_SIZED"), "weight must be"),
])
def test_strength_tests(change, text):
    only(change, text)


def test_the_tested_measure_cannot_pass_as_a_cushion():
    some(all_of(put("strengths.0.test.figure", "Profit per machine"), put("strengths.0.test.today", 80),
                put("strengths.0.test.worst", 61)), "is a LEVEL")
    some(all_of(put("strengths.0.test", {"kind": "LEVEL", "figure": "profit per machine", "unit": "baht",
                                         "today": 80, "worst": 79})), "does not match")


def test_low_debt_is_a_cushion_that_counts_down():
    debt = {"kind": "CUSHION", "figure": "debt to equity", "unit": "x", "today": 0.3, "worst": 0.6, "limit": 1,
            "limit_reason": "bank covenant", "better_when": "lower"}
    assert run(put("strengths.0.test", debt))[0] == []
    only(put("strengths.0.test", dict(debt, worst=1.1)), "nothing left")


@pytest.mark.parametrize("cls", ["MANAGEMENT_CLAIM", "UNVERIFIED", "ASSUMPTION", "INFERENCE", "MARKET_EXPECTATION"])
def test_a_claim_cannot_carry_a_strength(cls):
    only(put("strengths.0.class", cls), "cannot carry a strength")


def test_one_figure_one_strength():
    some(lambda d: d["strengths"].append(dict(d["strengths"][0], name="Cash pile")), "one cause is one point")


@pytest.mark.parametrize("name", ["net  cash", "Net-Cash", "ＮＥＴ CASH"])
def test_a_point_appears_once(name):
    only(put("unproven.0.name", name), "already in strengths")


@pytest.mark.parametrize("path,text", [
    ("strengths.0.name", "Cheap share price"), ("strengths.0.claim", "It trades at P/E 8"),
    ("strengths.0.name", "ราคาหุ้นถูก"), ("strengths.0.name", "ราคาถูก"), ("strengths.0.name", "Valuation"),
    ("unproven.0.claim", "Stock price is 40% below the target price"), ("weaknesses.0.name", "ราคาหุ้นลดลง"),
    ("strengths.0.name", "PE 8x"), ("strengths.0.name", "PER only 8x"), ("strengths.0.name", "PE ต่ำ"),
    ("strengths.0.name", "Trades below book value"), ("strengths.0.name", "Undervaluation"),
    ("strengths.0.name", "Price-to-earnings of 8"), ("strengths.0.name", "Dividend yield 8%"),
    ("strengths.0.name", "PBV 0.5 เท่า"), ("strengths.0.name", "พีอีต่ำ"), ("strengths.0.name", "EV/EBIT 5"),
    ("strengths.0.name", "ราคาต่ำกว่ามูลค่าพื้นฐาน"), ("strengths.0.name", "อัตราปันผลสูง"),
    ("strengths.0.claim", "Trades at p/e 8"), ("strengths.0.name", "P/E8"), ("strengths.0.name", "8 times earnings"),
    ("strengths.0.name", "ราคาถูกมาก"), ("weaknesses.0.name", "EV/EBITDA is high"),
    ("strengths.0.test.figure", "P/B"), ("test.measure", "share price"),
])
def test_the_share_price_is_on_no_list(path, text):
    errors, _ = run(put(path, text))
    assert any("share price" in e for e in errors), errors


@pytest.mark.parametrize("text", ["Sells at a low price", "ขายของราคาถูกที่สุดในตลาด", "Raw material price fell",
                                  "It gained market share, price held"])
def test_selling_cheaply_is_a_business_point(text):
    assert run(put("strengths.0.claim", text))[0] == []


@pytest.mark.parametrize("path,text", [
    ("weaknesses.1.claim", "An overvalued baht hurts exports"),
    ("weaknesses.1.claim", "กำไรส่วนใหญ่มาจากมูลค่ายุติธรรมของอสังหาฯ เพื่อการลงทุน"),
    ("weaknesses.1.claim", "ราคาเป้าหมายข้าวของรัฐลดลง"),
    ("strengths.0.claim", "Its plants are carried at fair value"),
    ("strengths.0.name", "PE pipe maker with the lowest cost"), ("strengths.0.name", "PE100 pipe leader"),
    ("strengths.0.name", "PE 100 pipe leader"), ("strengths.0.name", "EV/PHEV battery share"),
    ("strengths.0.claim", "Leads in EV/ESS cells"), ("strengths.0.name", "พีอีเอเป็นลูกค้าหลัก"),
    ("strengths.0.name", "EARNINGS PER UNIT"),
    ("weaknesses.0.name", "กำไรต่อหุ้นต่ำลง"), ("strengths.0.claim", "Debt is 2 times earnings"),
])
def test_words_that_are_also_about_the_business(path, text):
    errors, warns = run(put(path, text))
    assert errors == [] and len(warns) == 1


def test_a_weakness_that_mentions_the_share_price_is_asked_about():
    errors, warns = run(put("weaknesses.1.claim", "Pledged shares are sold when the share price falls"))
    assert errors == [] and any("mentions a price" in w for w in warns)
    for name in ("Overvalued baht", "ขาดทุนจากมูลค่ายุติธรรมสินทรัพย์ชีวภาพ", "Inventory valuation losses"):
        errors, warns = run(put("weaknesses.0.name", name))
        assert errors == [] and any("mentions a price" in w for w in warns)


def test_a_cushion_that_grows_is_asked_about():
    errors, warns = run(put("strengths.0.test.worst", 540))
    assert errors == [] and any("grows in the WORST" in w for w in warns)


def test_edges_that_pass():
    assert run(all_of(put("test.latest_period_end", "2026-12-20"), put("test.latest_period", "2026-Q4")))[0] == []
    level = {"kind": "LEVEL", "figure": "market share", "unit": "%", "today": 40, "worst": 38}
    assert run(put("strengths.0.test", level))[0] == []
    only(put("strengths.0.test", dict(level, worst=37.9)), "falls from")
    held = {"kind": "POSITION", "when": "2020", "before": 40, "after": 38}
    assert run(put("strengths.0.test", held))[0] == []
    only(put("strengths.0.test", dict(held, after=37.9)), "did not protect")
    only(put("strengths.0.test", dict(held, after=None)), "needs before and after")
    for points in (1, 50):
        assert run(put("handoff.safety.points", points))[0] == []
    more = lambda n: lambda d: d["test"]["scenarios"].extend(
        [dict(d["test"]["scenarios"][1], name=f"p{i}") for i in range(n)])
    assert run(more(2))[0] == []
    assert run(put("test.risks.2.reason", "x" * 15))[0] == []
    only(put("test.risks.2.reason", "x" * 14), "without a reason")
    assert run(put("test.risks.0.reason", "x" * 15), "resilient")[0] == []
    some(put("test.risks.0.reason", "x" * 14), "within 5%", "resilient")


@pytest.mark.parametrize("change,text", [
    (put("test.scenarios.1.effects.tax", "9"), "must be a number"),
    (put("weaknesses.1.class", None), "not an evidence class"),
    (all_of(put("test.base_value", "80"), put("test.base_reason", "x")), "numeric latest_value"),
    (put("weaknesses.0.model_input.input", " "), "needs an input"),
    (put("weaknesses.0.model_input.from", None), "needs an input"),
    (put("strengths.0.name", "★ !"), "no letters or digits"),
    (all_of(drop("test.scenarios.2.effects.ban"), drop("test.risks.2"), put("weaknesses.2.risks", [])), "name with null"),
    (put("weaknesses.0.weight", "SMALL"), "at least MEDIUM"),
])
def test_more_mistakes_are_named(change, text):
    some(change, text)


def test_copes_that_does_not_cope_is_asked_about():
    change = all_of(put("test.scenarios.0.offset", 0), put("test.scenarios.0.effects", {"tax": -9}),
                    put("test.scenarios.0.value", 71))
    assert not any("really copes" in w for w in run(change)[1])
    change = all_of(change, put("test.scenarios.0.effects", {"tax": -9, "rival": -1}), put("test.scenarios.0.value", 70),
                    put("test.scenarios.1.value", 70))
    assert any("really copes" in w for w in run(change)[1])


def test_the_model_really_holds_the_weakness():
    only(put("handoff.base_case_value", 79.99), "better than 71")
    some(all_of(put("weaknesses.0.risks", []), put("weaknesses.0.timing", "HAPPENED"), put("weaknesses.0.weight", "SMALL"),
                put("weaknesses.0.model_input.from", 100), put("weaknesses.0.model_input.to", 50)), "at least LARGE")


def test_a_better_figure_for_the_measure_is_never_a_weakness():
    some(all_of(put("weaknesses.0.model_input", {"input": "Profit per machine", "from": 80, "to": 120,
                                                 "better_when": "lower"})), "does not get worse")


def test_a_token_cut_is_asked_about():
    """WORST loses 19, so a quarter is 4.75."""
    renamed = put("weaknesses.0.model_input.input", "net profit per machine")
    for value, asked in ((79.9, True), (75.3, True), (75.25, False)):
        errors, warns = run(all_of(renamed, put("handoff.base_case_value", value)))
        assert errors == [] and any("less than a quarter" in w for w in warns) == asked


def improving(d):
    """A loss-maker at -40 whose signed contracts take the base case to -30."""
    t = d["test"]
    t.update(latest_value=-40, measure="operating margin", unit="%")
    for s, e, v in zip(t["scenarios"], ({}, {"tax": -9}, {"tax": -9, "rival": -10, "ban": None}), (-20, -49, -59)):
        s.update(effects=e, value=v)
    t["scenarios"][0]["offset"] = 20
    d["weaknesses"][1]["weight"] = "LARGE"
    d["weaknesses"][0]["weight"] = "LARGE"
    d["handoff"].update(base_case_value=-30, improvement_reason="contracts signed in October cover it")


def test_an_improving_company_may_say_why():
    assert run(improving)[0] == []
    only(all_of(improving, drop("handoff.improvement_reason")), "never reached the model")
    only(all_of(improving, put("handoff.base_case_value", -20)), "short of the COPES")


def test_a_seasonal_base_is_compared_with_itself():
    def change(d):
        d["test"].update(base_value=100, base_reason="sales are strongly seasonal")
        for s, v in zip(d["test"]["scenarios"], (101.5, 91, 61)):
            s["value"] = v
        d["test"]["scenarios"][2]["effects"].update(rival=-30)
        d["weaknesses"][0]["model_input"].update({"from": 100, "to": 91})
        d["handoff"]["base_case_value"] = 91
    assert run(change)[0] == []


def test_no_strength_survived_is_a_valid_answer():
    d = copy.deepcopy(BASE)
    d["strengths"] = []
    assert sw.check(d)[0] == []
    assert "ไม่มีข้อดีที่ยืนได้ทุกฉาก" in sw.render(d, "th")


# --- weaknesses and the way into the numbers ------------------------------

@pytest.mark.parametrize("change,text", [
    (put("weaknesses", []), "bull-only"),
    (put("weaknesses.0.timing", "SOON"), "HAPPENED or COMING"),
    (put("weaknesses.0.risks", "tax"), "list of risk ids"),
    (put("weaknesses.0.risks", ["nope"]), "not in test.risks"),
    (put("weaknesses.0.risks", []), "still coming"),
    (put("weaknesses.1.risks", []), "no weakness carries it"),
    (put("weaknesses.1.risks", ["rival", "tax"]), "already under weaknesses[0]"),
    (put("weaknesses.0.goes_to", "BOTH"), "MODEL or SAFETY"),
    (put("weaknesses.0.why_not_sized", "hard"), "pick one way"),
    (put("weaknesses.0.model_input.to", 80), "does not get worse"),
    (put("weaknesses.0.model_input.to", None), "needs an input, from and to"),
    (put("weaknesses.0.model_input.better_when", "up"), "better_when"),
    (put("weaknesses.0.weight", "NOT_SIZED"), "stays out of the model"),
    (put("weaknesses.0.weight", "SMALL"), "at least MEDIUM"),
    (put("weaknesses.2.model_input", {"input": "x", "from": 2, "to": 1}), "counted twice"),
    (put("weaknesses.2.weight", "LARGE"), "has a size"),
    (drop("weaknesses.2.why_not_sized"), "why_not_sized"),
])
def test_weakness_mistakes_are_named(change, text):
    some(change, text)


def test_a_sized_risk_cannot_also_raise_the_margin():
    some(all_of(put("weaknesses.0.goes_to", "SAFETY"), put("weaknesses.0.weight", "NOT_SIZED"),
                put("weaknesses.0.why_not_sized", "x"), drop("weaknesses.0.model_input")), "already sized in WORST")


def test_an_unsized_risk_cannot_hide_in_the_model():
    some(all_of(put("weaknesses.0.risks", ["tax", "ban"]), drop("weaknesses.2")), "split them")


def test_large_weight_starts_at_a_fifth():
    """16 of 80 is 20%."""
    def change(v):
        return all_of(put("test.scenarios.2.effects.rival", -v), put("test.scenarios.2.value", 71 - v),
                      put("weaknesses.1.weight", "MEDIUM"), put("weighing.heavier", "WEAKNESSES"),
                      put("strengths", []))
    some(change(16), "at least LARGE")
    assert not any("at least" in e for e in run(change(15.9))[0])


@pytest.mark.parametrize("value,text", [
    (80, "not worse than the starting"), (85, "not worse than the starting"), (60, "worse than the WORST"), (None, "must be a number")])
def test_base_case_holds_the_sized_weaknesses(value, text):
    some(put("handoff.base_case_value", value), text)


@pytest.mark.parametrize("points,text", [(0, "must be 1 to 50"), (0.05, "must be 1 to 50"), (60, "must be 1 to 50"),
                                         ("5", "must be a number")])
def test_unsized_weakness_costs_margin(points, text):
    only(put("handoff.safety.points", points), text)


def test_margin_is_not_raised_for_sized_weaknesses():
    only(put("handoff.safety.points", 5), "must be 0", "resilient")


def test_safety_kind_belongs_to_the_line():
    assert "GROWTH_CUSHION" in run(safety_kind="GROWTH_CUSHION")[0][0]
    ok = all_of(put("handoff.safety.kind", "GROWTH_CUSHION"), put("handoff.safety.points", 0.5))
    assert run(ok, safety_kind="GROWTH_CUSHION")[0] == []
    some_errors, _ = run(all_of(ok, put("handoff.safety.points", 6)), safety_kind="GROWTH_CUSHION")
    assert "0.1 to 5" in some_errors[0]


# --- weighing -------------------------------------------------------------

@pytest.mark.parametrize("change,text", [
    (put("weighing.heavier", "BULL"), "STRENGTHS, WEAKNESSES or BALANCED"),
    (put("weighing.deciding", "The economy"), "name of a point"),
    (put("weighing.deciding", "Net cash"), "is in strengths"),
    (put("weighing.deciding", "Tax not fully in yet"), "less than the heaviest"),
    (all_of(put("weighing.heavier", "STRENGTHS"), put("weighing.deciding", "Return on capital")), "carries nothing"),
    (put("weighing.verdict", ""), "verdict is missing"),
    (put("watch", "margins"), "a measure, a level and a report"),
    (drop("unproven.0.proven_by.report"), "report is missing"),
])
def test_weighing_mistakes_are_named(change, text):
    only(change, text)


def test_many_small_weaknesses_do_not_outweigh_by_count():
    def change(d):
        d["weaknesses"] += [{"name": f"Small fault {i}", "claim": "minor", "class": "FACT", "weight": "SMALL",
                             "timing": "HAPPENED", "fatal": False, "risks": [], "goes_to": "MODEL",
                             "model_input": {"input": "margin (%)", "from": 40, "to": 39.9}} for i in range(9)]
        d["weighing"].update(heavier="WEAKNESSES", deciding="Small fault 3")
    assert run(lambda d: change(d) or d["weighing"].update(FIX["resilient"]["weighing"]), "resilient")[0] == []
    only(change, "less than the heaviest", "resilient")


def test_balanced_needs_equal_weight():
    assert run(put("weighing.heavier", "BALANCED"))[0] == []
    only(all_of(put("weighing.heavier", "BALANCED"), put("strengths.0.weight", "SMALL")), "differ in weight")


# --- nothing could be tested ----------------------------------------------

def unresolved(d):
    d["test"] = {"status": "UNRESOLVED", "reason": "no unit figures are disclosed"}
    d["handoff"].pop("base_case_value")
    d["strengths"] = []


def test_unresolved_has_no_strengths():
    assert run(unresolved)[0] == []
    some(all_of(unresolved, put("strengths", BASE["strengths"])), "must be empty")
    only(all_of(unresolved, drop("test.reason")), "test.reason")
    d = copy.deepcopy(BASE)
    unresolved(d)
    assert "no unit figures are disclosed" in sw.render(d, "en")


@pytest.mark.parametrize("bad", [None, [], "x", {}, {"test": {}}, {"strengths": {}}, {"weighing": [], "handoff": 3}])
def test_junk_is_refused_not_crashed(bad):
    assert sw.check(bad)[0]


# --- printing and finding -------------------------------------------------

def heads(lang):
    w = sw.WORDS[lang]
    return [w[k] for k in ("strengths", "unproven", "weaknesses", "weighing")]


@pytest.mark.parametrize("name", sorted(FIX))
@pytest.mark.parametrize("lang", ["th", "en"])
def test_the_printed_lists_hold_every_point_in_order_and_are_found(name, lang):
    text = sw.render(FIX[name], lang)
    at = [text.index("## " + h) for h in heads(lang)]
    assert at == sorted(at)
    points = [r["name"] for k in ("strengths", "unproven", "weaknesses") for r in FIX[name][k]]
    assert re.findall(r"^\d+\. \*\*(.*?):\*\*", text, re.M) == points
    assert sw.in_report(FIX[name], text, lang) == []
    assert "None" not in text.replace("None.", "") and "{" not in text


def test_the_print_shows_figures_weight_timing_and_destination():
    th, en = sw.render(BASE, "th"), sw.render(BASE, "en")
    assert "80 → 71 · น้ำหนักกลาง · กำลังมา · เข้าโมเดล · ประมาณการ" in th
    assert "วัดขนาดไม่ได้ · กำลังมา · เข้า MOS · ยังไม่ยืนยัน" in th and "เพิ่ม MOS 5 จุด" in th
    assert "500 → 300 million baht" in en and "margin of safety +5 points" in en
    assert "could end the company" in sw.render(FIX["fatal"], "en")
    assert "ฝั่งไหนหนักกว่า: ฝั่งดี" in sw.render(FIX["resilient"], "th")


def page(d, lang="en"):
    body = re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", sw.render(d, lang))
    return "<ul><li>" + "</li><li>".join(heads(lang)) + "</li></ul>" + re.sub(r"^## (.*)$", r"<h3>\1</h3>", body, flags=re.M)


def test_html_report_after_a_table_of_contents_is_found():
    assert sw.in_report(BASE, page(BASE), "en") == []


@pytest.mark.parametrize("change", [
    lambda p: p.replace("Export markets", "Overseas"),
    lambda p: p.replace("<b>Export markets:</b>", "<!-- Export markets -->"),
    lambda p: p.replace("Good today, not proven", "Also good"),
    lambda p: p.replace("Net cash", "X").replace("Return on capital", "Net cash").replace("X", "Return on capital"),
    lambda p: "",
    lambda p: p.replace("heavier: the weaknesses", "heavier: the strengths"),
    lambda p: p.replace("61", "95"),
    lambda p: p.replace("large weight", "small weight", 1),
    lambda p: p.replace("| 61.0 |", "| 61.05 |"), lambda p: p.replace("| 61.0 |", "| 161.0 |"),
    lambda p: p.replace("<h3>Good today", "<p>Buy now, P/E 8</p><h3>Good today"),
    lambda p: "<div hidden><div>x</div>" + p + "</div>",
    lambda p: p.replace("<b>Export markets:</b>", "<script>Export markets</script>"),
    lambda p: p.replace("+5 points", "+0 points"),
    lambda p: p.replace("500 → 300", "50.0 → 300"),
    lambda p: p.replace("1. <b>Net cash", "1. <b>Cheap shares:</b> a low multiple protects the buyer from all of this\n2. <b>Net cash"),
    lambda p: p.replace("<h3>What Example", "<h3>Who Example"),
    lambda p: "<div style='display: none'>" + p.replace("<ul>", "").replace("</ul>", "") + "</div>",
    lambda p: "<p>" + ", ".join(heads("en") + [r["name"] for r in BASE["strengths"] + BASE["weaknesses"]]) + "</p>",
])
def test_a_report_that_changed_the_lists_is_refused(change):
    assert sw.in_report(BASE, change(page(BASE)), "en")


def test_evidence_markers_and_inline_tags_are_not_a_change():
    marked = page(BASE).replace("fact\n", 'fact<a class="tag" href="#appA">F01</a>\n').replace("61.0", "<b>61.0</b>")
    marked = marked.replace("less on each one", 'less on each one<a href="#appA">F02</a>')
    assert marked != page(BASE) and sw.in_report(BASE, marked, "en") == []
    wrapped = '<!doctype html><title>x</title><br/><div style="overflow: hidden" class="t hidden-print">' + marked + "</div>"
    assert sw.in_report(BASE, wrapped, "en") == []
    cited = sw.render(BASE, "en").replace("· fact\n", "· fact [F01](https://example.com/a/long/address/to/the/source)\n")
    assert sw.in_report(BASE, cited, "en") == []
    linked = sw.render(BASE, "en").replace("return on capital rests", "[return on capital](#roic) rests")
    assert sw.in_report(BASE, linked, "en") == []


def test_a_minus_sign_is_read():
    d = copy.deepcopy(BASE)
    improving(d)
    text = sw.render(d, "en")
    assert sw.in_report(d, text, "en") == []
    assert sw.in_report(d, text.replace("-59", "\u221259"), "en") == []
    assert sw.in_report(d, text.replace("-59", "59"), "en")


def test_text_cannot_open_a_heading_or_a_cell():
    d = copy.deepcopy(BASE)
    d["strengths"][0]["name"] = "Net cash\n## Weaknesses"
    d["test"]["scenarios"][1]["name"] = "a | b"
    text = sw.render(d, "en")
    assert text.count("\n## Weaknesses") == 1 and "| a / b | 71.0 |" in text


def cli(*args):
    r = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, encoding="utf-8",
                       env={"PYTHONIOENCODING": "cp1252", "PATH": ""})
    return r.returncode, r.stdout, r.stderr


def test_command_line(tmp_path):
    good, bad, pack = tmp_path / "good.json", tmp_path / "bad.json", tmp_path / "pack.json"
    good.write_text(json.dumps(BASE), encoding="utf-8-sig")
    bad.write_text(json.dumps(dict(BASE, weaknesses=[])), encoding="utf-8")
    rc, out, _ = cli(good, "--render", "en")
    assert rc == 0 and out.startswith("## What Example Coffee Machines is facing")
    (tmp_path / "r.html").write_text(page(BASE), encoding="utf-8")
    assert cli(good, "--in-report", tmp_path / "r.html", "--lang", "en")[0] == 0
    rc, out, err = cli(good, "--in-report", tmp_path / "r.html", "--lang", "th")
    assert rc == 1 and "กำลังเผชิญอะไร" in err
    rc, out, err = cli(bad, "--render", "en")
    assert rc == 1 and out == "" and "bull-only" in err
    assert cli(tmp_path / "missing.json")[0] == 1
    lists = copy.deepcopy(BASE)
    lists.pop("as_of")
    lists["handoff"]["safety"].update(kind="GROWTH_CUSHION", points=1)
    pack.write_text(json.dumps({"strengths_weaknesses": lists, "review_schedule": {"as_of": "2026-12-20"}}))
    rc, out, _ = cli(pack, "--render", "th")
    assert rc == 0 and "เผื่อการเติบโตเพิ่ม 1 จุด" in out
