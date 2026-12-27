#!/usr/bin/env python3
"""Check, and print, the lists every midas research line shows its reader.

What the company is facing, a few scenarios on one business measure, then
strengths true in every scenario, good numbers not proven yet, weaknesses, which
side is heavier, and what goes into the numbers. The rules are in
references/strengths-weaknesses.md beside this skill's SKILL.md; that file also
holds a complete example of the JSON this script reads.

    python strengths_weaknesses.py lists.json                    check, exit 1 on any error
    python strengths_weaknesses.py lists.json --render th        check, then print the lists
    python strengths_weaknesses.py lists.json --in-report R.html check, then find them in the report

A compounder_thesis_pack.json works too: its `strengths_weaknesses` field is read.

It checks structure, arithmetic, and that one judgement does not contradict
another. It cannot tell whether a figure is true, whether a material risk was
left out, or whether two risks with different names are the same one.

Vendored byte-identical in investment-synthesis, future-compounder and
quality-equity-research (scripts/check_routing.py RT9). stdlib only.
Research and educational output only. Not financial advice.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import re
import sys
import unicodedata
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

NEAR = 0.05          # closer to the latest figure than this is "still at today's level"
ROUNDING = 0.02      # room for rounding when a scenario is added up
STALE_DAYS = 190     # covers a half-year reporter; older is asked about, not refused
LARGE, MEDIUM = 0.20, 0.05   # share of the measure lost: from here on LARGE, MEDIUM
MIN_REASON = 15      # characters; "n/a" is not a reason for a risk that costs nothing

RANK = {"SMALL": 1, "MEDIUM": 2, "LARGE": 3}
CLASSES = {"FACT", "DERIVED", "MANAGEMENT_CLAIM", "MARKET_EXPECTATION", "ESTIMATE",
           "ASSUMPTION", "INFERENCE", "UNVERIFIED"}
STRENGTH_CLASSES = {"FACT", "DERIVED", "ESTIMATE"}
# kind: (smallest, largest) number of points an unsized weakness may add
SAFETY = {"MARGIN_OF_SAFETY": (1, 50), "GROWTH_CUSHION": (0.1, 5)}

# The share price is not a feature of the business. The share price itself or a multiple of
# it is refused in every point's name, and in the claim of a good point. The wider words are
# refused only in the name of a good point or a tested figure, because "fair value" or an
# "overvalued baht" can be about the business; elsewhere they are asked about.
_MULTIPLE = re.compile(
    r"(?i:\b(?:share|stock) price\b|\bp/(?:e|bv?)(?![a-z])|\bprice[- ]to[- ](?:earnings|book|sales|cash)"
    r"|\bdividend yield|\bev/(?:ebit(?:da)?|sales|revenue|fcf|ic)\b)|\bP/(?:S|FCF)\b"
    r"|\bP(?:ER?|BV?)(?= ratio\b| (?:of |only )?\d{1,2}(?!\d)|\d{1,2}(?:\.\d+)? ?(?:x\b|เท่า)| ?(?:ต่ำ|ถูก))"
    r"|ราคาหุ้น|(?<!ต่อ)หุ้น(?:ราคา)?(?:ถูก|แพง|ต่ำ)|พี/?(?:อี|บี)(?!เอ)|อัตรา(?:เงิน)?ปันผลตอบแทน")
_VALUATION = re.compile(
    r"\bvaluation|\b(?:under|over)valu|\bbelow (?:book|fair|intrinsic)|\bfair value|\bintrinsic value|\btarget price"
    r"|\bmargin of safety|\bupside\b|\d ?(?:x|times) (?:earnings|book|sales)|^(?:cheap|low price|cheap price|cheap "
    r"(?:shares?|stock))$|เท่าของกำไร|ราคาเป้าหมาย|มูลค่ายุติธรรม|ต่ำกว่ามูลค่า|อัตราปันผล"
    r"|^(?:ราคา(?:ถูก|แพง)(?:มาก|อยู่)?|มูลค่าถูก|อัพไซด์)$", re.I)


def _priced(name: str, claim: str = "") -> bool:
    return bool(_MULTIPLE.search(name) or _VALUATION.search(name.strip()) or _MULTIPLE.search(claim))


def _num(v: Any) -> bool:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return False
    try:
        return math.isfinite(v)
    except OverflowError:
        return False


def _text(v: Any) -> bool:
    return isinstance(v, str) and v.strip() != ""


def _in(v: Any, allowed) -> bool:
    return isinstance(v, str) and v in allowed


def _key(name: str) -> str:
    """Two names that differ only in case, spaces or punctuation are one name."""
    s = unicodedata.normalize("NFKC", name).casefold()
    return "".join(c for c in s if unicodedata.category(c)[0] not in "PSZC")


def _date(v: Any):
    try:
        return _dt.date.fromisoformat(v) if isinstance(v, str) and len(v) == 10 else None
    except ValueError:
        return None


def _dict(v: Any) -> dict:
    return v if isinstance(v, dict) else {}


def _rows(owner: dict, field: str, where: str, errors: list) -> list:
    rows = owner.get(field)
    if not isinstance(rows, list):
        errors.append(f"{where}{field} must be a list")
        return []
    good = []
    for i, row in enumerate(rows):
        if isinstance(row, dict):
            good.append((f"{where}{field}[{i}]", row))
        else:
            errors.append(f"{where}{field}[{i}] must be an object")
    return good


def _need(row: dict, fields, where: str, errors: list) -> None:
    for f in fields:
        if not _text(row.get(f)):
            errors.append(f"{where}.{f} is missing")


def _marker(row: dict, field: str, where: str, errors: list) -> None:
    """What would settle it: a measure, a level, and the report that shows it."""
    if not isinstance(row.get(field), dict):
        errors.append(f"{where}{field} must name a measure, a level and a report")
    else:
        _need(row[field], ("measure", "level", "report"), f"{where}{field}", errors)


def _check_test(t: dict, as_of, errors: list, warns: list) -> dict | None:
    """The scenarios. Returns what the lists are checked against, or None."""
    if t.get("status") == "UNRESOLVED":
        _need(t, ("reason",), "test", errors)
        return None
    if t.get("status") != "RESOLVED":
        errors.append(f"test.status={t.get('status')!r} is not RESOLVED or UNRESOLVED")
        return None

    _need(t, ("measure", "unit", "latest_period"), "test", errors)
    if _priced(str(t.get("measure"))):
        errors.append("test.measure is about the share price; test the business")
    end = _date(t.get("latest_period_end"))
    if end is None:
        errors.append(f"test.latest_period_end={t.get('latest_period_end')!r} is not a YYYY-MM-DD date")
    else:
        if as_of and end > as_of:
            errors.append("test.latest_period_end is after as_of")
        elif as_of and (as_of - end).days > STALE_DAYS:
            warns.append(f"test.latest_period_end is {(as_of - end).days} days before as_of; check that no "
                         f"newer period has been reported")
        years = [int(y) for y in re.findall(r"(?<!\d)(?:19|20|25)\d\d(?!\d)", str(t.get("latest_period")))]
        years = [y - 543 if y >= 2500 else y for y in years]
        if years and all(abs(y - end.year) > 1 for y in years):
            errors.append(f"test.latest_period={t.get('latest_period')!r} and latest_period_end={end} are "
                          f"different years")

    better = t.get("better_when")
    if not _in(better, {"higher", "lower"}):
        errors.append("test.better_when must be 'higher' or 'lower'")
    sign = -1 if better == "lower" else 1   # after this, worse is always negative

    latest, base = t.get("latest_value"), t.get("base_value", t.get("latest_value"))
    if not (_num(latest) and _num(base)):
        errors.append("test needs a numeric latest_value (and base_value, where it is given)")
        return None
    if base != latest and not _text(t.get("base_reason")):
        errors.append(f"test.base_value={base} is not the latest reported figure ({latest}); start from the "
                      f"latest period, or give base_reason")

    risks: dict[str, dict] = {}
    names: set[str] = set()
    for where, r in _rows(t, "risks", "test.", errors):
        _need(r, ("id", "risk"), where, errors)
        if not _in(r.get("class"), CLASSES):
            errors.append(f"{where}.class={r.get('class')!r} is not an evidence class")
        if not _in(r.get("already_in_base"), {"none", "part", "full"}):
            errors.append(f"{where}.already_in_base must be none, part or full: how much of the risk the "
                          f"starting figure already holds")
        if _text(r.get("id")):
            if r["id"] in risks or (_text(r.get("risk")) and _key(r["risk"]) in names):
                errors.append(f"{where} is listed twice; one risk is counted once")
            risks[r["id"]] = r
            names.add(_key(str(r.get("risk"))))
    if not risks:
        errors.append("test.risks is empty: name the business risks the research found")

    scen = _rows(t, "scenarios", "test.", errors)
    roles = [s.get("role") for _, s in scen]
    if not (2 <= len(scen) <= 5) or roles.count("COPES") != 1 or roles.count("WORST") != 1 \
            or any(not _in(r, {"COPES", "PRESSURE", "WORST"}) for r in roles):
        errors.append("test.scenarios needs one COPES, one WORST and at most three PRESSURE")
        return None
    worst = next(s for _, s in scen if s["role"] == "WORST")
    hit = _dict(worst.get("effects"))

    seen: set[str] = set()
    values: dict[int, float] = {}
    for i, (where, s) in enumerate(scen):
        _need(s, ("name", "basis"), where, errors)
        if _text(s.get("name")):
            if _key(s["name"]) in seen:
                errors.append(f"{where}.name is used twice")
            seen.add(_key(s["name"]))
        effects = s.get("effects")
        if not isinstance(effects, dict):
            errors.append(f"{where}.effects must be an object: risk id to its effect on the measure")
            effects = {}
        total: float | None = base
        for rid, v in effects.items():
            if rid not in risks:
                errors.append(f"{where}.effects names '{rid}', which is not in test.risks")
                total = None
            elif v is None and s is worst:
                pass
            elif not _num(v):
                errors.append(f"{where}.effects.{rid} must be a number"
                              + (", or null when it cannot be sized" if s is worst else ""))
                total = None
            elif sign * v > 0:
                errors.append(f"{where}.effects.{rid} improves the measure: a rescue is not an effect. Relief "
                              f"goes in the COPES scenario's offset, with its basis")
                total = None
            elif s is not worst and abs(v) > abs(hit.get(rid) if _num(hit.get(rid)) else 0) + 1e-12:
                errors.append(f"{where}.effects.{rid} is larger than in the WORST scenario")
                total = None
            elif total is not None:
                total += v
        if "offset" in s:
            if s["role"] != "COPES":
                errors.append(f"{where}.offset: only the COPES scenario may count relief")
                total = None
            elif not _num(s["offset"]) or sign * s["offset"] < 0:
                errors.append(f"{where}.offset must be a number that improves the measure")
                total = None
            elif total is not None:
                total += s["offset"]
        if not _num(s.get("value")):
            errors.append(f"{where}.value must be a number")
            continue
        values[i] = s["value"]
        if total is not None and abs(total - s["value"]) > max(abs(base), abs(s["value"])) * ROUNDING + 1e-9:
            errors.append(f"{where}.value={s['value']} does not equal the starting figure plus its effects "
                          f"({total:g})")

    # Every risk is answered in the WORST scenario: a cost, a reason it costs nothing, or
    # a reason it cannot be sized.
    unsized, sized = set(), set()
    for rid, r in risks.items():
        if rid not in hit:
            errors.append(f"WORST leaves out '{rid}': give its effect, 0 or null, with the risk's reason")
            continue
        v = hit[rid]
        if v is None:
            unsized.add(rid)
            warns.append(f"'{r.get('risk')}' is not sized, so the worst scenario could be worse; the report "
                         f"must say so")
        elif _num(v) and v != 0:
            sized.add(rid)
            if r.get("already_in_base") == "full":
                errors.append(f"WORST counts '{rid}' again: the starting figure already holds all of it")
            if r.get("class") == "UNVERIFIED":
                errors.append(f"WORST counts '{rid}' from an UNVERIFIED figure; confirm it, or leave it unsized")
        if (v is None or v == 0) and not (_text(r.get("reason")) and len(r["reason"].strip()) >= MIN_REASON):
            errors.append(f"'{rid}' is {'not sized' if v is None else 'counted as 0'} without a reason")

    if len(values) != len(scen):
        return None
    w = values[scen.index(next(x for x in scen if x[1] is worst))]
    copes = values[roles.index("COPES")]
    if sign * (latest - copes) > abs(latest - w) / 2:
        warns.append(f"COPES ({copes}) gives back less than half of what WORST loses; check that the company "
                     f"really copes in it")
    if any(sign * (v - copes) > 1e-12 for v in values.values()):
        errors.append("the COPES scenario must be the best of the scenarios")
    if any(sign * (w - v) > 1e-12 for v in values.values()):
        errors.append("the WORST scenario must be the worst of the scenarios")

    # A worst case at today's level is either a business that takes the hits, or a test
    # that never stressed anything. It passes only when the first can be read off.
    if sign * (latest - w) <= abs(latest) * NEAR or sign * (base - w) <= abs(base) * NEAR:
        thin = sorted(i for i, r in risks.items()
                      if not (_text(r.get("reason")) and len(r["reason"].strip()) >= MIN_REASON))
        why = ("it does not start from the latest reported figure" if base != latest else
               f"not sized: {', '.join(sorted(unsized))}" if unsized else
               f"no reason why so little is lost: {', '.join(thin)}" if thin else "")
        if why:
            errors.append(f"WORST={w} is within {NEAR:.0%} of the latest figure ({latest}). A resilient "
                          f"business may show that, but only when every risk is sized and has a reason ({why})")
    return {"sign": sign, "latest": latest, "base": base, "copes": copes, "worst": w, "risks": risks, "sized": sized, "unsized": unsized,
            "hit": hit, "measure": _key(str(t.get("measure"))), "promised": []}


def _check_strength(row: dict, where: str, ctx: dict, figures: dict, errors: list, warns: list) -> None:
    """Does the point's own figure pass the test for its kind?"""
    if row.get("closest_risk") not in ctx["risks"] if _text(row.get("closest_risk")) else True:
        errors.append(f"{where}.closest_risk must be the id of a risk in test.risks")
    if ctx["unsized"] and not _text(row.get("unsized_risks")):
        errors.append(f"{where}.unsized_risks is missing: say why {', '.join(sorted(ctx['unsized']))} would not "
                      f"break this point, or move it to unproven")
    t = row.get("test")
    if not isinstance(t, dict) or not _in(t.get("kind"), {"LEVEL", "CUSHION", "POSITION"}):
        errors.append(f"{where}.test.kind must be LEVEL, CUSHION or POSITION")
        return
    kind = t["kind"]
    if kind == "POSITION":
        _need(t, ("when",), f"{where}.test", errors)
        a, b, sign = t.get("before"), t.get("after"), ctx["sign"]
        if not (_num(a) and _num(b)):
            errors.append(f"{where}.test needs before and after: the measure the last time it was under "
                          f"pressure. With no such time, the point is unproven")
        elif sign * (a - b) > abs(a) * NEAR:
            errors.append(f"{where} did not protect the measure ({a} to {b}, {t.get('when')}); move it to "
                          f"unproven")
        return
    _need(t, ("figure", "unit"), f"{where}.test", errors)
    fig = _key(str(t.get("figure")))
    if _priced(str(t.get("figure"))):
        errors.append(f"{where}.test.figure is about the share price; the lists are about the business")
    if fig in figures:
        errors.append(f"{where} rests on the same figure as {figures[fig]}; one cause is one point")
    figures[fig] = where
    a, b = t.get("today"), t.get("worst")
    better = t.get("better_when", "higher")
    if not (_num(a) and _num(b)):
        errors.append(f"{where}.test needs numbers for today and worst: what is left in the WORST scenario")
        return
    if not _in(better, {"higher", "lower"}):
        errors.append(f"{where}.test.better_when must be 'higher' or 'lower'")
        return
    sign = -1 if better == "lower" else 1
    if fig == ctx["measure"] and kind != "LEVEL":
        errors.append(f"{where} is the tested measure itself, so it is a LEVEL")
        kind = "LEVEL"
    if fig == ctx["measure"] and not (math.isclose(a, ctx["latest"]) and math.isclose(b, ctx["worst"])):
        errors.append(f"{where}.test does not match the tested measure ({ctx['latest']} to {ctx['worst']})")
    if kind == "LEVEL":
        if sign * (a - b) > abs(a) * NEAR:
            errors.append(f"{where} falls from {a} to {b} in the WORST scenario; move it to unproven")
    else:
        _need(t, ("limit_reason",), f"{where}.test", errors)
        if not _num(t.get("limit")):
            errors.append(f"{where}.test.limit must be a number: where the cushion is used up")
        elif sign * (b - t["limit"]) <= 0:
            errors.append(f"{where} has nothing left in the WORST scenario ({b} against a limit of "
                          f"{t['limit']}); move it to unproven")
        elif sign * (b - a) > 0:
            warns.append(f"{where} grows in the WORST scenario ({a} to {b}); check that the risks were worked "
                         f"through to it")


def _check_weakness(row: dict, where: str, ctx: dict | None, linked: dict, errors: list) -> None:
    if not _in(row.get("timing"), {"HAPPENED", "COMING"}):
        errors.append(f"{where}.timing must be HAPPENED or COMING")
    if not isinstance(row.get("fatal"), bool):
        errors.append(f"{where}.fatal must be true or false: could this alone end the company?")
    elif row["fatal"]:
        _need(row, ("fatal_reason",), where, errors)
        if _in(row.get("weight"), {"SMALL", "MEDIUM"}):
            errors.append(f"{where} could end the company, so its weight is LARGE or NOT_SIZED")

    ids = row.get("risks")
    if not isinstance(ids, list) or any(not _text(i) for i in ids):
        errors.append(f"{where}.risks must be a list of risk ids (empty for a fault the figures already hold)")
        ids = []
    if ctx:
        if not ids and row.get("timing") == "COMING":
            errors.append(f"{where} is still coming, so it is a risk the scenarios must test; link it in risks")
        for i in ids:
            if i not in ctx["risks"]:
                errors.append(f"{where}.risks names '{i}', which is not in test.risks")
            elif i in linked:
                errors.append(f"{where}: risk '{i}' is already under {linked[i]}; one cause is one point")
            linked.setdefault(i, where)

    # One way into the numbers: the model when it can be sized, the margin when it cannot.
    own = 0.0   # share of the tested measure its own model_input takes off
    to = row.get("goes_to")
    size = row.get("model_input")
    if to == "MODEL":
        if not isinstance(size, dict) or not _text(size.get("input")) or not (
                _num(size.get("from")) and _num(size.get("to"))):
            errors.append(f"{where}.model_input needs an input, from and to. With no figure to give, it goes to "
                          f"the safety margin instead")
        else:
            same = ctx is not None and _key(size["input"]) == ctx["measure"]
            worse = ctx["sign"] if same else -1 if size.get("better_when", "higher") == "lower" else 1
            if not _in(size.get("better_when", "higher"), {"higher", "lower"}):
                errors.append(f"{where}.model_input.better_when must be 'higher' or 'lower'")
            elif worse * (size["from"] - size["to"]) <= 0:
                errors.append(f"{where}.model_input does not get worse ({size['from']} to {size['to']}); where lower "
                              f"is better, say better_when: lower")
            elif same:
                ctx["promised"].append((where, size["to"]))
                own = abs(size["from"] - size["to"]) / abs(size["from"]) if size["from"] else 0
        if row.get("why_not_sized") not in (None, ""):
            errors.append(f"{where} goes into the model and also says why it was not sized; pick one way")
        if row.get("weight") == "NOT_SIZED":
            errors.append(f"{where} is NOT_SIZED, so it raises the safety margin and stays out of the model")
        if ctx and any(i in ctx["unsized"] for i in ids):
            errors.append(f"{where} goes into the model but holds a risk that is not sized; split them")
    elif to == "SAFETY":
        _need(row, ("why_not_sized",), where, errors)
        if size is not None:
            errors.append(f"{where} raises the safety margin and also changes the model: counted twice")
        if _in(row.get("weight"), RANK):
            errors.append(f"{where} has a size ({row['weight']}), so it goes into the model")
        if ctx and not ids:
            errors.append(f"{where} cannot be sized, so it is a risk the scenarios name with null; link it in risks")
        if ctx and any(i in ctx["risks"] and i not in ctx["unsized"] for i in ids):
            errors.append(f"{where} raises the safety margin but its risk is already sized in WORST: counted twice")
    else:
        errors.append(f"{where}.goes_to must be MODEL or SAFETY, one of them")

    if ctx and ctx["latest"] and _in(row.get("weight"), RANK):
        lost = max(own, sum(abs(ctx["hit"][i]) for i in set(ids) & ctx["sized"]) / abs(ctx["latest"]))
        floor = "LARGE" if lost >= LARGE - 1e-9 else "MEDIUM" if lost >= MEDIUM - 1e-9 else "SMALL"
        if RANK[row["weight"]] < RANK[floor]:
            errors.append(f"{where} costs {lost:.0%} of the measure, so its weight is at least {floor}")


def check(sw: Any, as_of: Any = None, safety_kind: str = "MARGIN_OF_SAFETY") -> tuple[list[str], list[str]]:
    """Return (errors, warnings)."""
    errors: list[str] = []
    warns: list[str] = []
    if not isinstance(sw, dict):
        return ["the lists must be an object"], warns
    day = as_of if isinstance(as_of, _dt.date) else _date(as_of if as_of is not None else sw.get("as_of"))
    if day is None:
        errors.append("as_of is not a YYYY-MM-DD date")
    _need(sw, ("facing",), "lists", errors)
    if not isinstance(sw.get("test"), dict):
        errors.append("test is missing: nothing was tested")
        ctx = None
    else:
        ctx = _check_test(sw["test"], day, errors, warns)

    seen: dict[str, tuple[str, dict]] = {}
    figures: dict[str, str] = {}
    linked: dict[str, str] = {}
    lists: dict[str, list] = {}
    for lst in ("strengths", "unproven", "weaknesses"):
        lists[lst] = _rows(sw, lst, "", errors)
        for where, row in lists[lst]:
            _need(row, ("name", "claim"), where, errors)
            if not _in(row.get("class"), CLASSES):
                errors.append(f"{where}.class={row.get('class')!r} is not an evidence class")
            elif lst == "strengths" and row["class"] not in STRENGTH_CLASSES:
                errors.append(f"{where}.class={row['class']} cannot carry a strength; move it to unproven")
            weights = set(RANK) | ({"NOT_SIZED"} if lst == "weaknesses" else set())
            if not _in(row.get("weight"), weights):
                errors.append(f"{where}.weight must be one of {', '.join(sorted(weights))}")
            name, claim = str(row.get("name") or ""), str(row.get("claim") or "")
            good = lst != "weaknesses"
            if _priced(name, claim) if good else _MULTIPLE.search(name):
                errors.append(f"{where} is about the share price; the lists are about the business")
            elif not good and (_MULTIPLE.search(claim) or _VALUATION.search(name.strip())):
                warns.append(f"{where} mentions a price or a valuation; check that the point is about the business")
            if _text(name) and not _key(name):
                errors.append(f"{where}.name has no letters or digits")
            if _key(name):
                if _key(name) in seen:
                    errors.append(f"{where}: '{name}' is already in {seen[_key(name)][0]}; a point appears once")
                seen.setdefault(_key(name), (lst, row))
            if lst == "strengths" and ctx:
                _check_strength(row, where, ctx, figures, errors, warns)
            elif lst == "unproven":
                _marker(row, "proven_by", f"{where}.", errors)
            elif lst == "weaknesses":
                _check_weakness(row, where, ctx, linked, errors)
    if lists["strengths"] and ctx is None and _dict(sw.get("test")).get("status") == "UNRESOLVED":
        errors.append("strengths must be empty while nothing could be tested")
    if sw.get("weaknesses") == []:
        errors.append("weaknesses is empty: a bull-only report fails")
    if ctx:
        for i in sorted((ctx["sized"] | ctx["unsized"]) - set(linked)):
            errors.append(f"risk '{i}' weighs on the WORST scenario but no weakness carries it")

    # Which side is heavier. Weighed, never counted.
    w = _dict(sw.get("weighing"))
    _need(w, ("why", "verdict"), "weighing", errors)
    heavier = w.get("heavier")
    home, point = seen.get(_key(w["deciding"]), (None, {})) if _text(w.get("deciding")) else (None, {})
    top = {k: max([RANK.get(r.get("weight"), 0) if _text(r.get("weight")) else 0 for _, r in lists[k]] or [0])
           for k in lists}
    fatal = [r for _, r in lists["weaknesses"] if r.get("fatal") is True]
    if home is None:
        errors.append("weighing.deciding must be the name of a point in the lists")
    if not _in(heavier, {"STRENGTHS", "WEAKNESSES", "BALANCED"}):
        errors.append("weighing.heavier must be STRENGTHS, WEAKNESSES or BALANCED")
    elif fatal and (heavier != "WEAKNESSES" or not point.get("fatal")):
        errors.append(f"'{fatal[0].get('name')}' could end the company, so it decides and WEAKNESSES is heavier, "
                      f"whatever the strengths")
    elif heavier == "BALANCED":
        if top["strengths"] != top["weaknesses"]:
            errors.append("weighing.heavier is BALANCED, but the heaviest strength and weakness differ in weight")
    elif home is not None:
        side, other = (("strengths", "weaknesses") if heavier == "STRENGTHS" else ("weaknesses", "strengths"))
        if home != side:
            errors.append(f"weighing.deciding is in {home}, but {heavier} is called heavier"
                          + ("; a number that is not proven carries nothing" if home == "unproven" else ""))
        elif point.get("weight") != "NOT_SIZED" and RANK.get(str(point.get("weight")), 0) < top[other]:
            errors.append(f"weighing.deciding weighs {point.get('weight')}, less than the heaviest point on the "
                          f"other side")

    # The hand-off to the numbers.
    h = _dict(sw.get("handoff"))
    if ctx:
        v = h.get("base_case_value")
        _need(h, ("base_case_reason",), "handoff", errors)
        if not _num(v):
            errors.append("handoff.base_case_value must be a number: the level of the measure the base case uses")
        else:
            # Not better than the start once risks are sized. A company that is improving may
            # say why, and still stays short of the scenario where everything is handled.
            gain = ctx["sign"] * (v - ctx["base"])
            if ctx["sized"] and gain >= 0 or gain > 1e-12:
                if not _text(h.get("improvement_reason")):
                    errors.append(f"handoff.base_case_value={v} is not worse than the starting figure ({ctx['base']}), "
                                  f"so the sized weaknesses never reached the model. If the company is improving, say "
                                  f"what already shows it in improvement_reason")
                elif ctx["sign"] * (v - ctx["copes"]) >= 0:
                    errors.append(f"handoff.base_case_value={v} must stay short of the COPES scenario ({ctx['copes']})")
            elif ctx["sized"] and -gain < (ctx["sign"] * (ctx["base"] - ctx["worst"])) / 4:
                warns.append(f"handoff.base_case_value={v} takes in less than a quarter of what WORST loses; check that "
                             f"the sized weaknesses are really in the model")
            for where, to in ctx["promised"]:
                if ctx["sign"] * (v - to) > 1e-12 and not _text(h.get("improvement_reason")):
                    errors.append(f"handoff.base_case_value={v} is better than {to}, where {where} says the model goes")
            if ctx["sign"] * (ctx["worst"] - v) > 1e-12:
                errors.append(f"handoff.base_case_value={v} is worse than the WORST scenario ({ctx['worst']})")
    safety = _dict(h.get("safety"))
    kind, points = safety.get("kind"), safety.get("points")
    need_safety = any(r.get("goes_to") == "SAFETY" for _, r in lists["weaknesses"])
    if kind != safety_kind:
        errors.append(f"handoff.safety.kind must be {safety_kind} on this line")
    if not _num(points):
        errors.append("handoff.safety.points must be a number, 0 when nothing raises it")
    elif not need_safety and points != 0:
        errors.append("handoff.safety.points must be 0: every weakness is sized and already in the model")
    elif need_safety:
        lo, hi = SAFETY[safety_kind]
        _need(safety, ("reason",), "handoff.safety", errors)
        if not lo <= points <= hi:
            errors.append(f"handoff.safety.points={points} must be {lo} to {hi} percentage points: a weakness "
                          f"nobody could size has to cost something")
    _marker(sw, "watch", "", errors)
    return errors, warns


# --- printing -------------------------------------------------------------

WORDS = {
    "th": {
        "facing": "{}กำลังเผชิญอะไร", "scenario": "ฉาก", "today": "วันนี้ ({})",
        "strengths": "ข้อดีที่ยืนได้ทุกฉาก", "unproven": "ดีวันนี้ รอพิสูจน์", "weaknesses": "ข้อเสีย",
        "weighing": "ฝั่งไหนหนักกว่า", "none": "ไม่มีข้อดีที่ยืนได้ทุกฉาก", "no_unproven": "ไม่มี",
        "STRENGTHS": "ฝั่งดี", "WEAKNESSES": "ฝั่งเสีย", "BALANCED": "ใกล้เคียงกัน",
        "LARGE": "น้ำหนักมาก", "MEDIUM": "น้ำหนักกลาง", "SMALL": "น้ำหนักน้อย", "NOT_SIZED": "วัดขนาดไม่ได้",
        "HAPPENED": "เกิดแล้ว", "COMING": "กำลังมา", "MODEL": "เข้าโมเดล", "MARGIN_OF_SAFETY": "เข้า MOS",
        "GROWTH_CUSHION": "เผื่อเพิ่ม", "fatal": "อาจทำให้บริษัทไม่รอด",
        "FACT": "ข้อเท็จจริง", "DERIVED": "คำนวณ", "ESTIMATE": "ประมาณการ", "ASSUMPTION": "ประมาณการ",
        "INFERENCE": "ประมาณการ", "MARKET_EXPECTATION": "ประมาณการ", "MANAGEMENT_CLAIM": "ผู้บริหารพูด",
        "UNVERIFIED": "ยังไม่ยืนยัน",
        "worst": "{} (แย่สุด)", "left": "ฉากแย่สุด: {a} → {b} {u} เสี่ยงสุดจาก{r}",
        "held": "ครั้งล่าสุดที่โดนกดดัน ({w}) {m}: {a} → {b} {u} เสี่ยงสุดจาก{r}",
        "prove": "พิสูจน์เมื่อ {measure} {level} ({report})", "change": "{input}: {a} → {b}",
        "unsized": "ยังไม่นับ (วัดขนาดไม่ได้): {} ฉากแย่สุดจึงอาจแย่กว่านี้",
        "untested": "ยังทดสอบไม่ได้: {}", "decides": "ข้อที่ตัดสิน", "numbers": "เอาไปคำนวณต่อ",
        "base": "กรณีฐานใช้{m} {b} {u} แทน {a}", "verdict": "คำตัดสิน", "watch": "ดูต่อ",
        "MARGIN_OF_SAFETY+": "เพิ่ม MOS {} จุด", "GROWTH_CUSHION+": "เผื่อการเติบโตเพิ่ม {} จุด",
    },
    "en": {
        "facing": "What {} is facing", "scenario": "Scenario", "today": "Today ({})",
        "strengths": "Strengths in every scenario", "unproven": "Good today, not proven",
        "weaknesses": "Weaknesses", "weighing": "Which side is heavier",
        "none": "No strength holds in every scenario.", "no_unproven": "None.",
        "STRENGTHS": "the strengths", "WEAKNESSES": "the weaknesses", "BALANCED": "about even",
        "LARGE": "large weight", "MEDIUM": "medium weight", "SMALL": "small weight", "NOT_SIZED": "cannot be sized",
        "HAPPENED": "already happened", "COMING": "coming", "MODEL": "into the model",
        "MARGIN_OF_SAFETY": "into the margin of safety", "GROWTH_CUSHION": "into the growth cushion",
        "fatal": "could end the company",
        "FACT": "fact", "DERIVED": "calculated", "ESTIMATE": "estimate", "ASSUMPTION": "estimate",
        "INFERENCE": "estimate", "MARKET_EXPECTATION": "estimate", "MANAGEMENT_CLAIM": "management says",
        "UNVERIFIED": "not confirmed",
        "worst": "{} (worst)", "left": "Worst scenario: {a} → {b} {u}; closest risk: {r}",
        "held": "Last time under pressure ({w}), {m}: {a} → {b} {u}; closest risk: {r}",
        "prove": "Proven when {measure} is {level} ({report})", "change": "{input}: {a} → {b}",
        "unsized": "Not counted, because it cannot be sized: {}. The worst scenario could be worse.",
        "untested": "Could not be tested: {}", "decides": "Deciding point", "numbers": "Into the numbers",
        "base": "the base case uses {m} of {b} {u} instead of {a}", "verdict": "Verdict", "watch": "Watch",
        "MARGIN_OF_SAFETY+": "margin of safety +{} points", "GROWTH_CUSHION+": "growth cushion +{} points",
    },
}


def _n(v: float, places: int | None = None) -> str:
    if places is not None:
        return f"{v:,.{places}f}"
    s = f"{v:,.6f}".rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def _one_line(v: Any) -> Any:
    """Every text on one line, so that no value can open a heading or a table row."""
    if isinstance(v, str):
        return " ".join(v.split())
    if isinstance(v, dict):
        return {k: _one_line(x) for k, x in v.items()}
    return [_one_line(x) for x in v] if isinstance(v, list) else v


def _places(values) -> int:
    """Decimals to show so that a column of figures lines up."""
    return max((len(_n(v).partition(".")[2]) for v in values), default=0)


def render(sw: dict, lang: str) -> str:
    """The lists as Markdown. Call it on lists that passed check()."""
    w = WORDS[lang]
    sw = _one_line(sw)
    t, h = sw["test"], sw["handoff"]
    tested = t["status"] == "RESOLVED"
    who = str(sw.get("company") or "").strip()
    who = (who + " " if who else "") if lang == "th" else (who or "the company")
    out = [f"## {w['facing'].format(who)}", "", sw["facing"].strip(), ""]
    if tested:
        risks = {r["id"]: r for r in t["risks"]}
        dp = _places([t["latest_value"], h["base_case_value"]] + [s["value"] for s in t["scenarios"]])
        out += [f"| {w['scenario']} | {t['measure']} ({t['unit']}) |", "|---|---|",
                f"| {w['today'].format(t['latest_period'])} | {_n(t['latest_value'], dp)} |"]
        order = {"COPES": 0, "PRESSURE": 1, "WORST": 2}
        for s in sorted(t["scenarios"], key=lambda s: order[s["role"]]):
            name = s["name"].replace("|", "/")
            out.append(f"| {w['worst'].format(name) if s['role'] == 'WORST' else name} | {_n(s['value'], dp)} |")
        out.append("")
        worst = next(s for s in t["scenarios"] if s["role"] == "WORST")
        left_out = [risks[i]["risk"] for i, v in worst["effects"].items() if v is None]
        if left_out:
            out += [w["unsized"].format(", ".join(left_out)), ""]
    else:
        out += [w["untested"].format(t["reason"]), ""]

    def line(i: int, row: dict, more: str, tags: list[str]) -> str:
        return f"{i}. **{row['name'].strip()}:** " + " · ".join(
            [x for x in (row["claim"].strip(), more) if x] + [w[row["weight"]], *tags, w[row["class"]]])

    out += [f"## {w['strengths']}", ""]
    for i, r in enumerate(sw["strengths"], 1):
        x, risk = r["test"], risks[r["closest_risk"]]["risk"]
        more = (w["held"].format(w=x["when"], m=t["measure"], u=t["unit"], a=_n(x["before"]), b=_n(x["after"]), r=risk) if x["kind"] == "POSITION"
                else w["left"].format(a=_n(x["today"]), b=_n(x["worst"]), u=x["unit"], r=risk))
        out.append(line(i, r, more, []))
    out += ([] if sw["strengths"] else [w["none"]]) + ["", f"## {w['unproven']}", ""]
    out += [line(i, r, w["prove"].format(**r["proven_by"]), []) for i, r in enumerate(sw["unproven"], 1)]
    out += ([] if sw["unproven"] else [w["no_unproven"]]) + ["", f"## {w['weaknesses']}", ""]
    for i, r in enumerate(sw["weaknesses"], 1):
        m = r.get("model_input")
        more = w["change"].format(input=m["input"], a=_n(m["from"]), b=_n(m["to"])) if m else r["why_not_sized"].strip()
        out.append(line(i, r, more, ([w["fatal"]] if r["fatal"] else []) + [w[r["timing"]],
                        w["MODEL" if m else h["safety"]["kind"]]]))
    g = sw["weighing"]
    into = []
    if tested:
        into.append(w["base"].format(m=t["measure"], a=_n(t["latest_value"], dp),
                                     b=_n(h["base_case_value"], dp), u=t["unit"])
                    + f" ({h['base_case_reason'].strip()})")
    if h["safety"]["points"]:
        into.append(w[h["safety"]["kind"] + "+"].format(_n(h["safety"]["points"])) + f" ({h['safety']['reason'].strip()})")
    out += ["", f"## {w['weighing']}: {w[g['heavier']]}", "",
            f"**{w['decides']}:** {g['deciding'].strip()}{' ' if lang == 'th' else '. '}{g['why'].strip()}", ""]
    if into:
        out += [f"**{w['numbers']}:** " + " · ".join(into), ""]
    out += [f"**{w['verdict']}:** {g['verdict'].strip()}", "",
            f"**{w['watch']}:** " + "{measure} {level} ({report})".format(**sw["watch"]), ""]
    return re.sub(r"(?<=\d) %", "%", "\n".join(out))


# Between two printed lines a report may only add evidence markers (F01) and list numbers.
_MARKERS = re.compile(r"(?:[a-z]{0,3}\u0001\d+\u0001)*")
_MARKER_LINK = re.compile(r"\[\^?[A-Za-z]{0,3}\d+\](?:\([^)]*\))?")
_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
_HIDES = re.compile(r"display\s*:\s*none|visibility\s*:\s*(?:hidden|collapse)", re.I)


def _letters(text: str) -> str:
    """What a reader reads, without spaces and punctuation. Each figure is kept whole
    between two marks, with its sign and decimals: 61.0 is not found in 61.05."""
    def figure(m):
        return "\u0001" + m.group(0).replace(",", "") + "\u0001"
    text = unicodedata.normalize("NFKC", text).replace("\u2212", "-").casefold().replace("\u0001", "")
    out, at = [], 0
    for m in re.finditer(r"(?<![\w.])-?\d[\d,]*(?:\.\d+)?|\d[\d,]*(?:\.\d+)?", text):
        out += [c for c in text[at:m.start()] if unicodedata.category(c)[0] not in "PSZC"] + [figure(m)]
        at = m.end()
    return "".join(out + [c for c in text[at:] if unicodedata.category(c)[0] not in "PSZC"])


class _Reader(HTMLParser):
    """The text a page shows: no scripts, no hidden elements, no evidence-marker links."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.open: list[tuple[str, bool]] = []
        self.text: list[str] = []
        self.link: int | None = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.text.append(" ")
        if tag in _VOID:
            return
        hides = tag in ("script", "style", "template", "title") or "hidden" in a or bool(_HIDES.search(a.get("style") or ""))
        self.open.append((tag, hides or bool(self.open and self.open[-1][1])))
        if tag == "a":
            self.link = len(self.text)

    def handle_startendtag(self, tag, attrs):
        self.text.append(" ")

    def handle_endtag(self, tag):
        if tag in [t for t, _ in self.open]:
            while self.open.pop()[0] != tag:
                pass
        if tag == "a" and self.link is not None:
            if re.fullmatch(r"\s*\[?[A-Za-z]{0,3}\d+\]?\s*", "".join(self.text[self.link:])):
                del self.text[self.link:]
            self.link = None
        self.text.append(" ")

    def handle_data(self, data):
        if not (self.open and self.open[-1][1]):
            self.text.append(data)


def _page(text: str) -> str:
    reader = _Reader()
    reader.feed(re.sub(r"\]\([^)]*\)", "]", _MARKER_LINK.sub(" ", text)))
    reader.close()
    return _letters("".join(reader.text))


def in_report(sw: dict, text: str, lang: str) -> list[str]:
    """The lists that passed are the ones the reader sees: every printed line is in the
    report, whole and in order, with nothing but markers in between."""
    pieces = []
    for line in render(sw, lang).splitlines():
        shown = re.sub(r"^(?:#+|\d+\.) ", "", line.strip())
        if _letters(shown):
            pieces.append((shown, _letters(shown)))
    page = _page(text)
    start, far, why = page.find(pieces[0][1]), -1, f"the report does not show '{pieces[0][0]}'"
    while start >= 0:
        at = start + len(pieces[0][1])
        for i, (shown, piece) in enumerate(pieces[1:], 1):
            found = page.find(piece, at)
            if found < 0 or not _MARKERS.fullmatch(page, at, found):
                if i > far:
                    far = i
                    why = (f"the report does not show this line as it was checked: '{shown[:120]}'" if found < 0 else
                           f"the report adds something before '{shown[:80]}'; the lists stand as printed")
                break
            at = found + len(piece)
        else:
            return []
        start = page.find(pieces[0][1], start + 1)
    return [why]


def load(path: str) -> tuple[Any, Any, str]:
    """(lists, as_of, safety kind) from a lists file or a compounder thesis pack."""
    doc = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if isinstance(doc, dict) and isinstance(doc.get("compounder_thesis_pack"), dict):
        doc = doc["compounder_thesis_pack"]
    if isinstance(doc, dict) and "strengths_weaknesses" in doc:
        return doc["strengths_weaknesses"], _dict(doc.get("review_schedule")).get("as_of", ""), "GROWTH_CUSHION"
    return doc, None, "MARGIN_OF_SAFETY"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("lists")
    ap.add_argument("--render", choices=sorted(WORDS), help="print the lists as Markdown in this language")
    ap.add_argument("--in-report", metavar="FILE", help="the finished .md or .html report to find them in")
    ap.add_argument("--lang", choices=sorted(WORDS), help="the report's language (default: --render, else th)")
    args = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):   # a Windows console may not take Thai or an arrow
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    try:
        sw, as_of, kind = load(args.lists)
        report = Path(args.in_report).read_text(encoding="utf-8") if args.in_report else None
    except (OSError, ValueError) as e:
        print(f"[FAIL] {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    errors, warns = check(sw, as_of, kind)
    if not errors and report is not None:
        errors = in_report(sw, report, args.lang or args.render or "th")
    for m in warns:
        print(f"[WARN] {m}", file=sys.stderr)
    for m in errors:
        print(f"[FAIL] {m}", file=sys.stderr)
    if errors:
        return 1
    print("[OK] lists checked", file=sys.stderr)
    if args.render:
        print(render(sw, args.render))
    return 0


if __name__ == "__main__":
    sys.exit(main())
