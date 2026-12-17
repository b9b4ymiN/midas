#!/usr/bin/env python3
"""Validate a Report Storytelling pack: structure, declared arithmetic, and proof binding.

Schema 1.1 adds proof checks that make the manifest bind the manuscript:

P1 every number a reader sees (report-ready.md and visual text) must equal, at its
   displayed precision, the value of some claim of the same kind (percent or not;
   ratio/probability claims also match as a percent). Dates, years, labels and
   small list numbers with no unit are exempt. See the contract for the full list.
P2 numbers spelled in words (Thai or English) are refused; write digits and bind a claim.
P3 a claim marked PRIMARY_VERIFIED or CROSS_CHECKED needs evidence {path, sha256}
   pointing at a raw document inside the pack directory, and the hash must match.
P4 a BLOCKER can only be RESOLVED by its upstream owner, recorded as
   resolution {by, rerun_artifact}; report-storytelling can never clear one.
P5 every check reads its inputs from claim ids (input_claims); retyped numbers fail;
   tolerance is capped at 1% of expected; result_claim, if given, must equal expected.
P6 an empty claim ledger is refused.
L1 `language` is th or en, and the reader-facing prose (report-ready.md and the
   visual text) is written in it; quotations, code, links and capitalised names
   are not counted (midas_route.py has the rule and thresholds).
R1 a pack on disk belongs to a run: route.json in the pack directory or its
   parent names the line (both-stock-analysis, or report-storytelling started on
   its own) and the same language. A future-compounder run cannot hand its pack
   here.

Does NOT establish factual truth, correctness of upstream financial models,
completeness of the claims extracted from source, or quality of editorial prose.
A raw-looking evidence file proves a file is in the pack, not who wrote it.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import math
import re
import sys
import unicodedata
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path


def _load_route_module():
    """midas_route.py beside this file. Loaded by path, not by import, because
    stock-grill loads this validator by path from another skill's folder."""
    import importlib.util
    path = Path(__file__).resolve().parent / "midas_route.py"
    spec = importlib.util.spec_from_file_location("midas_route_rs", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


midas_route = _load_route_module()
ROUTE_LINES = ("both-stock-analysis", "report-storytelling")

REQUIRED_TOP = (
    "schema_version", "report_id", "ticker", "as_of", "language", "audience",
    "upstream_snapshot", "source_sections", "sections", "claims", "issues",
    "checks", "visuals", "disclaimer",
)
CLASSIFICATIONS = {"COMPANY_FACT", "MARKET_FACT", "CONSENSUS", "DERIVED", "ANALYST_ASSUMPTION", "ILLUSTRATION"}
VERIFICATIONS = {"PRIMARY_VERIFIED", "CROSS_CHECKED", "ARITHMETIC_VERIFIED", "SOURCE_ONLY", "UNVERIFIED", "CONTESTED"}
ISSUE_LEVELS = {"BLOCKER", "MAJOR", "MINOR"}
ISSUE_STATUS = {"OPEN", "RESOLVED", "ACCEPTED_WITH_DISCLOSURE"}
CHART_CLASSES = {"OBSERVED", "DERIVED", "MODEL", "ILLUSTRATION"}
SCHEMA_VERSION = "1.1"
EDITOR = "report-storytelling"
PROOF_VERIFICATIONS = {"PRIMARY_VERIFIED", "CROSS_CHECKED"}
PERCENT_OF_UNITS = {"ratio", "probability", "fraction"}
CHECK_INPUT_KEYS = {
    "pct_change": ("previous", "current"),
    "spread_pp": ("a", "b"),
    "difference": ("a", "b"),
    "sum": ("values",),
    "weighted_sum": ("values", "weights"),
}

# Markdown emphasis/code marks are removed before scanning so "_99.50_" is seen.
MARKUP = str.maketrans({c: " " for c in "_*~`"})
# Letters that look like Latin ones, so "fоrty baht" with a Cyrillic о is still
# read as forty. Full-width forms (ｆｏｒｔｙ, －) are folded with NFKC.
CONFUSABLES = str.maketrans("аеорсухіјѕԁԛԝАВЕКМНОРСТХІЈЅοΑΒΕΖΗΙΚΜΝΟΡΤΥΧ\u2010\u2011\u2012",
                            "aeopcyxijsdqwABEKMHOPCTXIJSoABEZHIKMNOPTYX---")
# Signs a reader takes as minus: hyphen-minus, minus, dashes, non-breaking and
# figure dashes, full-width and small hyphen-minus, and a down marker.
SIGNS = "-\u2212\u2013\u2014\u2010\u2011\u2012\uff0d\ufe63\u25bc\u2193"
# No \w in the lookbehind: Thai letters are \w, and a number glued to Thai text
# ("เป้าหมาย99.50บาท") must still be seen. ASCII letters or digits before a number
# mean it is part of a label such as PR9, Q3, H1 or FY25; currency prefixes are
# split off first (CURRENCY_PREFIX) so "THB99.50" is still read.
NUMBER = re.compile(r"(?<![0-9A-Za-z.])\d{1,3}(?:,\d{3})+(?:\.\d+)?|(?<![0-9A-Za-z.])\d+(?:\.\d+)?|(?<![0-9A-Za-z])\.\d+")
CURRENCY_PREFIX = re.compile(r"(THB|USD|US\$|HK\$|S\$|HKD|EUR|JPY|CNY|SGD|Bt|Rs|TP|FV|EPS|DPS|BVPS|PE|PBV|P/E|P/BV|\$|฿|€|£)(?=[\d.])", re.I)
UNIT_RX = (r"(?:%|pct\b|\u00d7|บาท|สตางค์|ล้าน|พันล้าน|ร้อย|พัน|แสน|หมื่น|เท่า|ต่อหุ้น|จุด|เปอร์เซ็นต์|ดอลลาร์|เยน|หยวน|ยูโร|x\b|THB|USD|฿|baht|"
           r"dollars?|million|billion|trillion|bn\b|mn\b|m\b|pp\b|bps\b|percent|per cent|per share|times\b|points?\b)")
UNIT_AFTER = re.compile(r"\s*" + UNIT_RX, re.I)
# A number glued to ASCII letters is a label (PR9, Q3, FY25) unless a unit follows it: PE15.2x, Bt1.5bn.
GLUED_WITH_UNIT = re.compile(r"(?<=[A-Za-z])(?=\d[\d,]*(?:\.\d+)?\s*" + UNIT_RX + ")", re.I)
UNIT_BEFORE = re.compile(r"(THB|USD|US\$|EUR|\$|฿|€|£|ร้อยละ)\s*$")
PERCENT_AFTER = re.compile(r"\s*(%|เปอร์เซ็นต์|จุดเปอร์เซ็นต์|percent|per cent|pct\b|pp\b|percentage points?)", re.I)
PERCENT_BEFORE = re.compile(r"ร้อยละ\s*$")
AMOUNT_AFTER = re.compile(r"\s*(บาท|ล้าน|พันล้าน|THB|baht|million|billion|bn\b|mn\b|m\b)", re.I)
PERCENT_UNITS = {"%", "percent", "pct", "pp", "percentage points"}
THAI_MONTH = (r"(?:ม\.ค\.|ก\.พ\.|มี\.ค\.|เม\.ย\.|พ\.ค\.|มิ\.ย\.|ก\.ค\.|ส\.ค\.|ก\.ย\.|ต\.ค\.|พ\.ย\.|ธ\.ค\.|"
              r"มกราคม|กุมภาพันธ์|มีนาคม|เมษายน|พฤษภาคม|มิถุนายน|กรกฎาคม|สิงหาคม|กันยายน|ตุลาคม|พฤศจิกายน|ธันวาคม)")
EN_MONTH = (r"\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|"
            r"Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\b\.?")
# Text that is not data: links, dates, times, footnote marks, page refs, phone
# numbers and the SEC form name 56-1. URLs stop at the first non-URL character
# (Thai text, a space, or a Markdown closing bracket).
NO_UNIT = r"(?!\s*" + UNIT_RX + ")"
# Labels such as page, step, table or figure numbers. Not data only when no unit
# follows, and the ASCII ones only as whole words ("Upstep 99.50 baht" is data).
# Thai "หน้า" also means "next" (ปีหน้า, ข้างหน้า), so those readings are not page refs.
LABEL = (r"(?:(?<!ปี)(?<!ข้าง)(?<!ไตรมาส)(?<!เดือน)(?<!สัปดาห์)(?<!งวด)(?<!ล่วง)(?<!ต่อ)หน้า(?:ที่)?|\bpages?\b|\bpp?\.|"
         r"ตารางที่|รูปที่|แผนภาพที่|\btable\b|\bfigure\b|\bfig\.)\s*\d+(?![\d.,])(?:\s*[-\u2013]\s*\d+(?![\d.,]))?" + NO_UNIT +
         r"|(?:ขั้นตอน(?:ที่)?|ส่วนที่|หัวข้อ(?:ที่)?|ข้อ(?:ที่)?|\bstep\b|\bsection\b|§)\s*\d{1,2}(?:\.\d{1,2}){0,2}(?![\d.,])" + NO_UNIT)
# Two-digit and ranged years: ปี 68, Q3/68, 3/68, FY'25, FY2025-26, 2568-69.
SHORT_YEAR = (r"(?:ปี|พ\.ศ\.|ค\.ศ\.)\s*\d{2}(?![\d.,])" + NO_UNIT +
              r"|(?:\bQ[1-4]|\b[1-4]Q?)\s*/\s*\d{2}(?:\d{2})?\b|\bFY\s*'?\d{2}(?:\d{2})?(?:\s*[-/]\s*\d{2,4})?\b"
              r"|\b(?:19|20|24|25|26)\d{2}\s*[-\u2013/]\s*\d{2}\b(?![-/])")
# Standards, index and form names: TFRS 16, IFRS 9, ISO 9001, SET50, โควิด-19, 56-1, 56-2.
NAMES = (r"\b(?:T?FRS|IFRS|IAS|TAS|ISO|SET|sSET|MAI|COVID)\s*[-\u2010-\u2014]?\s*\d+\b"
         r"|โควิด\s*[-\u2010-\u2014]?\s*19|\b56[-\u2010-\u2014][12]\b")
# Text that is not data: links, dates, times, footnote marks, labels, phone numbers.
# URLs stop at the first non-URL character (Thai text, a space, or a Markdown bracket).
NOT_PROSE = re.compile(
    r"https?://[A-Za-z0-9\-._~:/?#@!$&'+,;=%]+"
    r"|\d{4}-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])(?:[T ]\d{2}:\d{2}(?::\d{2})?)?"
    rf"|\d{{1,2}}\s*{THAI_MONTH}\s*(?:\d{{2,4}})?|{THAI_MONTH}\s*\d{{2,4}}"
    rf"|\d{{1,2}}\s+{EN_MONTH}\s+\d{{4}}|{EN_MONTH}\s+\d{{1,2}},?\s+\d{{4}}|{EN_MONTH}\s+\d{{4}}"
    r"|\b\d{1,2}/\d{1,2}/\d{2,4}\b|\b\d{1,2}\.\d{1,2}\.(?:19|20|25|26)\d{2}\b"
    r"|\b52[\s-]*(?:weeks?|wks?)\b|52\s*สัปดาห์"
    r"|\b(?:[01]?\d|2[0-3]):[0-5]\d(?::[0-5]\d)?\b(?!\s*" + UNIT_RX + ")"
    r"|\b(?:[01]?\d|2[0-3])\.[0-5]\d\s*น\."
    r"|\[\^[0-9A-Za-z_-]{1,20}\]"
    r"|\b0\d{1,2}-\d{3}-\d{3,4}\b|\+66\s?\d[\d\s-]{7,}"
    r"|" + LABEL + r"|" + SHORT_YEAR + r"|" + NAMES, re.I)
YEAR_RANGES = ((1900, 2100), (2400, 2700))  # Gregorian and Buddhist-era years
YEAR_BEFORE = re.compile(r"(?:ปี|พ\.ศ\.|ค\.ศ\.|\bin|\bsince|\byear|\bFY)\s*$", re.I)
THAI_NUM_WORD = r"(?:หนึ่ง|เอ็ด|สอง|ยี่|สาม|สี่|ห้า|หก|เจ็ด|แปด|เก้า|สิบ|ร้อย|พัน|หมื่น|แสน|ล้าน)"
THAI_DIGIT_WORD = r"(?:หนึ่ง|สอง|ยี่|สาม|สี่|ห้า|หก|เจ็ด|แปด|เก้า|สิบ)"
THAI_WORD_NUMBER = re.compile(
    rf"{THAI_DIGIT_WORD}(?:สิบ|ร้อย|พัน|หมื่น|แสน|ล้าน){THAI_NUM_WORD}+"          # ห้าพันสามร้อยล้าน (not สามร้อยยอด)
    rf"|{THAI_DIGIT_WORD}{THAI_NUM_WORD}*\s*(?:บาท|สตางค์|เปอร์เซ็นต์|เท่า|ต่อหุ้น)"     # ห้าบาท, สองเท่า
    rf"|ร้อยละ\s*{THAI_NUM_WORD}+"                                                   # ร้อยละเจ็ด
    r"|(?<![\d.,])(?<!\d )(?:ร้อย|พัน|หมื่น|แสน)(?:ล้าน)?\s*(?:บาท|เปอร์เซ็นต์|ต่อหุ้น)"  # ร้อยบาท, พันล้านบาท
    r"|(?:หนึ่ง|สอง|ยี่|สาม|สี่|ห้า|หก|เจ็ด|แปด|เก้า)สิบ"                                 # สี่สิบ, with or without a unit
    r"|(?:หนึ่ง|สอง|สาม|สี่|ห้า|หก|เจ็ด|แปด|เก้า|สิบ)(?:ร้อย(?!ยอด)|พัน|หมื่น|แสน|ล้าน)")  # ห้าล้าน, เจ็ดแสนราย
EN_NUM = (r"(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|"
          r"sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fourty|fifty|sixty|seventy|eighty|ninety|"
          r"hundred|thousand|million|billion|trillion|dozen)")
EN_WORD_NUMBER = re.compile(
    rf"(?<![\d.,])(?<!\d )\b(?!(?:hundred|thousand|million|billion|trillion)\b){EN_NUM}(?:[\s-]+(?:and[\s-]+)?{EN_NUM})*[\s-]+"
    r"(?:hundred|thousand|million|billion|trillion|baht|percent|per cent|times(?!\s+(?:a|an|per|each)\b)"
    r"|dollars?|THB|bht|satang|per share|points?)\b"
    # 13 and up in words carry no other meaning in a report, with or without a unit
    r"|(?<![\w-])(?:thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|fou?rty|fifty|"
    r"sixty|seventy|eighty|ninety)(?:[\s-]+(?:one|two|three|four|five|six|seven|eight|nine))?"
    r"(?!\w|-(?:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth)\b)"
    r"|\ban?\s+(?:hundred|thousand|million|billion|dozen)\s+(?:baht|THB|dollars?|percent|per cent|per share)\b", re.I)
RAW_MAGIC = (b"%PDF", b"<html", b"<HTML", b"<!DOCTYPE", b"<!doctype", b"PK\x03\x04")
UPSTREAM_OWNERS = {
    "har-to-api", "business-narrative", "business-drivers", "earnings-quality", "company-valuation",
    "peer-impact", "growth-outlook", "earnings-preview", "earnings-recap", "bf-tech-analysis",
    "investment-synthesis", "both-stock-analysis",
}
PACK_FILES = {"report-manifest.json", "report-ready.md", "evidence-review.md"}


def is_number(x: object) -> bool:
    return type(x) in (float, int) and math.isfinite(x)


def as_number(x: object, path: str, errors: list[str]) -> float | None:
    if not is_number(x):
        errors.append(f"{path}: expected finite number")
        return None
    return float(x)


def unique_id_list(items: object, key: str, path: str, errors: list[str]) -> dict[str, dict]:
    out = {}
    if not isinstance(items, list):
        errors.append(f"{path}: expected array")
        return out
    for i, item in enumerate(items):
        at = f"{path}[{i}]"
        if not isinstance(item, dict) or not isinstance(item.get(key), str) or not item[key].strip():
            errors.append(f"{at}: missing {key}")
            continue
        if item[key] in out:
            errors.append(f"{at}: duplicate {key} {item[key]}")
        out[item[key]] = item
    return out


def calculate(check: dict, at: str, errors: list[str], x: object = None) -> float | None:
    kind = check.get("kind")
    if x is None:
        x = check.get("inputs")
    if not isinstance(x, dict):
        errors.append(f"{at}: inputs must be object")
        return None
    if kind in ("pct_change", "spread_pp", "difference"):
        akey, bkey = ("previous", "current") if kind == "pct_change" else ("a", "b")
        a, b = as_number(x.get(akey), f"{at}.inputs.{akey}", errors), as_number(x.get(bkey), f"{at}.inputs.{bkey}", errors)
        if a is None or b is None:
            return None
        if kind == "pct_change":
            if a == 0:
                errors.append(f"{at}: previous value cannot be zero in pct_change")
                return None
            return (b - a) / abs(a) * 100
        return a - b
    if kind in ("sum", "weighted_sum"):
        values = x.get("values")
        if not isinstance(values, list) or not values:
            errors.append(f"{at}.inputs.values: nonempty list required")
            return None
        if not all(is_number(v) for v in values):
            errors.append(f"{at}.inputs.values: all elements must be finite numbers")
            return None
        if kind == "sum":
            return float(sum(values))
        weights = x.get("weights")
        if not isinstance(weights, list) or len(weights) != len(values) or not all(is_number(w) for w in weights):
            errors.append(f"{at}.inputs.weights: finite weights must match values length")
            return None
        if abs(sum(weights) - 1) > 0.00001:
            errors.append(f"{at}.inputs.weights: weights must sum to 1.0")
        return float(sum(v * w for v, w in zip(values, weights)))
    errors.append(f"{at}.kind: unsupported kind {kind!r}")
    return None


def validate(data: dict, base: Path | None = None) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["root: expected JSON object"]
    for key in REQUIRED_TOP:
        if key not in data:
            errors.append(f"root: missing {key}")
    if data.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version: expected '{SCHEMA_VERSION}' (1.0 packs carry no proof "
                      "binding; migrate: add input_claims to checks, evidence to verified claims, "
                      "resolution to resolved BLOCKERs)")
    for key in ("report_id", "ticker", "as_of", "language", "audience", "upstream_snapshot"):
        if not isinstance(data.get(key), str) or not data.get(key, "").strip():
            errors.append(f"{key}: nonempty string required")
    language = data.get("language")
    if isinstance(language, str) and language.strip() and language not in midas_route.LANGUAGES:
        errors.append(f"L1 language: '{language}' is not one of {list(midas_route.LANGUAGES)} "
                      f"(the language the user asked for, else the one they wrote in)")
    if not isinstance(data.get("disclaimer"), str) or "not financial advice" not in data.get("disclaimer", "").lower():
        errors.append("disclaimer: must contain 'Not financial advice'")
    manuscript = None
    if base is not None:
        for name in ("report-ready.md", "evidence-review.md"):
            if not (base / name).is_file() or not (base / name).read_text(encoding="utf-8").strip():
                errors.append(f"file: missing or empty {name} in manifest directory")
        if (base / "report-ready.md").is_file():
            manuscript = (base / "report-ready.md").read_text(encoding="utf-8")

    sources = data.get("source_sections")
    if not isinstance(sources, list) or not sources or not all(isinstance(s, str) and s.strip() for s in sources):
        errors.append("source_sections: expected nonempty string array")
        sources = []
    if len(sources) != len(set(sources)):
        errors.append("source_sections: duplicate source ID")
    sections = unique_id_list(data.get("sections"), "id", "sections", errors)
    covered = set()
    for sid, section in sections.items():
        ids = section.get("source_ids")
        if not isinstance(ids, list) or not ids or not all(isinstance(x, str) for x in ids):
            errors.append(f"sections.{sid}.source_ids: nonempty string array required")
            continue
        if section.get("completeness") != "COMPLETE":
            errors.append(f"sections.{sid}.completeness: expected COMPLETE")
        heading = section.get("content_heading")
        if not isinstance(heading, str) or not heading.strip():
            errors.append(f"sections.{sid}.content_heading: required")
        elif manuscript is not None:
            headings = [line.strip().lstrip("#").strip() for line in manuscript.splitlines()
                        if line.lstrip().startswith("#")]
            if heading.strip() not in headings:
                errors.append(f"sections.{sid}: content_heading not found as Markdown heading in report-ready.md")
        covered.update(ids)
    for sid in sources:
        if sid not in covered:
            errors.append(f"sections: no coverage for source section {sid}")
    for sid in sorted(covered - set(sources)):
        errors.append(f"sections: unknown source section {sid}")

    claims = unique_id_list(data.get("claims"), "id", "claims", errors)
    if isinstance(data.get("claims"), list) and not data["claims"]:
        errors.append("P6 claims: empty claim ledger; a report pack must trace its numbers to claims")
    for cid, claim in claims.items():
        for name in ("source_step", "source_ref", "period", "unit", "basis"):
            if not isinstance(claim.get(name), str) or not claim[name].strip():
                errors.append(f"claims.{cid}.{name}: required")
        if claim.get("classification") not in CLASSIFICATIONS:
            errors.append(f"claims.{cid}.classification: invalid classification")
        if claim.get("verification") not in VERIFICATIONS:
            errors.append(f"claims.{cid}.verification: invalid verification")
        if "value" in claim and not is_number(claim["value"]):
            errors.append(f"claims.{cid}.value: expected finite number")
        if claim.get("verification") in PROOF_VERIFICATIONS:
            check_evidence(cid, claim, base, errors)

    issues = unique_id_list(data.get("issues"), "id", "issues", errors)
    for iid, issue in issues.items():
        severity, status = issue.get("severity"), issue.get("status")
        if severity not in ISSUE_LEVELS or status not in ISSUE_STATUS:
            errors.append(f"issues.{iid}: invalid severity/status")
        if severity == "BLOCKER" and status != "RESOLVED":
            errors.append(f"issues.{iid}: unresolved BLOCKER; handoff forbidden")
        if severity == "BLOCKER" and status == "RESOLVED":
            check_resolution(iid, issue, base, errors)
        for name in ("owner", "explanation", "suggested_action"):
            if not isinstance(issue.get(name), str) or not issue[name].strip():
                errors.append(f"issues.{iid}.{name}: required")
        ids = issue.get("claim_ids", [])
        if not isinstance(ids, list):
            errors.append(f"issues.{iid}.claim_ids: expected array")
        else:
            for cid in ids:
                if cid not in claims:
                    errors.append(f"issues.{iid}: unknown claim {cid}")

    checks = unique_id_list(data.get("checks"), "id", "checks", errors)
    for cid, check in checks.items():
        bound = bind_check_inputs(check, claims, f"checks.{cid}", errors)
        actual = calculate(check, f"checks.{cid}", errors, bound) if bound is not None else None
        expected = as_number(check.get("expected"), f"checks.{cid}.expected", errors)
        tolerance = as_number(check.get("tolerance", 0.0001), f"checks.{cid}.tolerance", errors)
        if tolerance is not None and tolerance < 0:
            errors.append(f"checks.{cid}.tolerance: must be nonnegative")
        if None not in (expected, tolerance) and tolerance > max(0.01, 0.01 * abs(expected)):
            errors.append(f"P5 checks.{cid}.tolerance: {tolerance:g} is wider than 1% of expected (or 0.01); "
                          "a check that wide proves nothing")
        res_id = check.get("result_claim")
        if res_id is not None:
            res_claim = claims.get(res_id) if isinstance(res_id, str) else None
            if res_claim is None or not is_number(res_claim.get("value")):
                errors.append(f"P5 checks.{cid}.result_claim: {res_id!r} is not a claim with a numeric value")
            elif None not in (expected, tolerance) and abs(res_claim["value"] - expected) > tolerance:
                errors.append(f"P5 checks.{cid}: result_claim {res_id} = {res_claim['value']:g} differs from expected {expected:g}")
        if None not in (actual, expected, tolerance) and abs(actual - expected) > tolerance:
            errors.append(f"checks.{cid}: arithmetic mismatch (expected {expected:g}, computed {actual:g}, tol {tolerance:g})")

    visuals = unique_id_list(data.get("visuals"), "id", "visuals", errors)
    for vid, visual in visuals.items():
        for name in ("question", "takeaway_title", "chart_type", "unit", "period", "basis", "source_note", "text_fallback"):
            if not isinstance(visual.get(name), str) or not visual[name].strip():
                errors.append(f"visuals.{vid}.{name}: required")
        classification = visual.get("classification")
        if classification not in CHART_CLASSES:
            errors.append(f"visuals.{vid}.classification: invalid")
        ids = visual.get("source_claim_ids")
        if not isinstance(ids, list):
            errors.append(f"visuals.{vid}.source_claim_ids: expected array")
            ids = []
        if classification != "ILLUSTRATION" and not ids:
            errors.append(f"visuals.{vid}: non-illustration requires source claim IDs")
        for cid in ids:
            if cid not in claims:
                errors.append(f"visuals.{vid}: unknown claim {cid}")
            elif claims[cid].get("verification") == "CONTESTED":
                errors.append(f"visuals.{vid}: contested claim {cid} cannot be graphed as reliable evidence")
        points = visual.get("data")
        if not isinstance(points, list) or not points:
            errors.append(f"visuals.{vid}.data: nonempty array required")
            continue
        for idx, point in enumerate(points):
            if not isinstance(point, dict) or not isinstance(point.get("label"), str) or not is_number(point.get("value")):
                errors.append(f"visuals.{vid}.data[{idx}]: must contain label and finite numeric value")
                continue
            cid = point.get("claim_id")
            if classification != "ILLUSTRATION" and cid not in ids:
                errors.append(f"visuals.{vid}.data[{idx}]: claim_id must be in source_claim_ids")
            if cid in claims and not is_number(claims[cid].get("value")):
                errors.append(f"visuals.{vid}.data[{idx}]: claim {cid} has no numeric value to plot")
            elif cid in claims and abs(point["value"] - claims[cid]["value"]) > 0.000001:
                errors.append(f"visuals.{vid}.data[{idx}]: plotted value differs from source claim {cid}")
    for vid, visual in visuals.items():
        for name in ("question", "takeaway_title", "source_note", "text_fallback"):
            if isinstance(visual.get(name), str):
                check_text(visual[name], f"visuals.{vid}.{name}", claims, errors)
        for idx, point in enumerate(visual.get("data") or []):
            if isinstance(point, dict) and isinstance(point.get("label"), str):
                check_text(point["label"], f"visuals.{vid}.data[{idx}].label", claims, errors)
    if manuscript is not None:
        check_manuscript(manuscript, claims, errors)
    if base is not None:
        check_language(manuscript, visuals, language, errors)
        check_route(base, language, errors)
    return errors


def check_language(manuscript: str | None, visuals: dict[str, dict], language: object,
                   errors: list[str]) -> None:
    """L1: what the reader reads is in the pack's language."""
    if language not in midas_route.LANGUAGES or manuscript is None:
        return
    parts = midas_route.markdown_sections(manuscript)
    # Each visual field is its own part, so an English text_fallback cannot lean
    # on a Thai question and title beside it.
    for vid, visual in visuals.items():
        for name in ("question", "takeaway_title", "source_note", "text_fallback"):
            if isinstance(visual.get(name), str):
                parts.append((f"visual {vid} {name}", visual[name]))
    for err in midas_route.language_errors(parts, language, "report-ready.md"):
        errors.append(f"L1 {err}")


def check_route(base: Path, language: object, errors: list[str]) -> None:
    """R1: the pack belongs to a run that chose this line and this language."""
    base = Path(base).resolve()  # a relative manifest path has no parent to look in otherwise
    found = midas_route.find_route(base, base.parent)
    if found is None:
        errors.append(f"R1 route: no route.json in {base.name}/ or its parent; the run writes it at the "
                      f"start (line, language, the user's question)")
        return
    route, errs = midas_route.load_route(found)
    if route is not None:
        errs = midas_route.route_errors(route, ROUTE_LINES)
    errors.extend(f"R1 {e}" for e in errs)
    if isinstance(route, dict) and route.get("language") in midas_route.LANGUAGES \
            and language in midas_route.LANGUAGES and route["language"] != language:
        errors.append(f"R1 route: route.json says '{route['language']}' but the pack says '{language}'")


# --- proof checks (schema 1.1) ------------------------------------------------

def inside(base: Path, rel: object) -> Path | None:
    """Resolve rel under base; None if missing, absolute or escaping the pack."""
    if not isinstance(rel, str) or not rel.strip() or Path(rel).is_absolute():
        return None
    target = (base / rel).resolve()
    try:
        target.relative_to(base.resolve())
    except ValueError:
        return None
    return target


def check_evidence(cid: str, claim: dict, base: Path | None, errors: list[str]) -> None:
    """P3: a verified claim points at a raw document in the pack, hash-pinned."""
    at = f"claims.{cid}"
    ev = claim.get("evidence")
    if not isinstance(ev, dict) or not isinstance(ev.get("path"), str) or not ev["path"].strip() \
            or not isinstance(ev.get("sha256"), str) or not re.fullmatch(r"[0-9a-f]{64}", ev["sha256"]):
        errors.append(f"P3 {at}: {claim.get('verification')} needs evidence {{path, sha256}} of a raw source document")
        return
    if base is None:
        return
    target = inside(base, ev["path"])
    if target is None or not target.is_file():
        errors.append(f"P3 {at}: evidence file {ev['path']!r} is not inside the pack directory")
        return
    raw = target.read_bytes()
    if hashlib.sha256(raw).hexdigest() != ev["sha256"]:
        errors.append(f"P3 {at}: evidence sha256 does not match {ev['path']}")
    if not raw.lstrip()[:16].startswith(RAW_MAGIC):
        errors.append(f"P3 {at}: evidence is not a raw document (PDF/HTML/XLSX); typed notes cannot be "
                      f"{claim.get('verification')}")


def check_resolution(iid: str, issue: dict, base: Path | None, errors: list[str]) -> None:
    """P4: only the upstream owner closes a BLOCKER, and shows the re-run."""
    owner = issue.get("owner")
    res = issue.get("resolution")
    if owner not in UPSTREAM_OWNERS:
        errors.append(f"P4 issues.{iid}: BLOCKER owner {owner!r} is not an upstream analysis skill "
                      f"({', '.join(sorted(UPSTREAM_OWNERS))}); {EDITOR} can never own one")
    if not isinstance(res, dict):
        errors.append(f"P4 issues.{iid}: RESOLVED BLOCKER needs resolution {{by, rerun_artifact}}")
        return
    if res.get("by") != owner or owner not in UPSTREAM_OWNERS:
        errors.append(f"P4 issues.{iid}: resolved by {res.get('by')!r}, but only its owner {owner!r} may resolve it")
    art = res.get("rerun_artifact")
    if not isinstance(art, str) or not art.strip():
        errors.append(f"P4 issues.{iid}: resolution.rerun_artifact required (output of the owner's re-run)")
    elif Path(art).name.lower() in PACK_FILES:
        errors.append(f"P4 issues.{iid}: rerun_artifact cannot be one of the pack's own files ({art})")
    elif base is not None:
        target = inside(base, art)
        if target is None or not target.is_file():
            errors.append(f"P4 issues.{iid}: rerun_artifact {art!r} is not a file inside the pack directory")
        elif target.name.lower() in PACK_FILES or target.stat().st_size == 0:
            errors.append(f"P4 issues.{iid}: rerun_artifact {art!r} resolves to a pack file or an empty file")


def bind_check_inputs(check: dict, claims: dict[str, dict], at: str, errors: list[str]) -> dict | None:
    """P5: build a check's inputs from claim values; retyped inputs must agree."""
    keys = CHECK_INPUT_KEYS.get(check.get("kind"))
    if keys is None:
        errors.append(f"{at}.kind: unsupported kind {check.get('kind')!r}")
        return None
    links = check.get("input_claims")
    if not isinstance(links, dict):
        errors.append(f"P5 {at}: input_claims required; check inputs must come from claim ids, not retyped numbers")
        return None
    bound: dict = {}
    ok = True

    def value_of(ref: object) -> float | None:
        if not isinstance(ref, str) or ref not in claims:
            errors.append(f"P5 {at}: unknown claim {ref!r} in input_claims")
            return None
        v = claims[ref].get("value")
        if not is_number(v):
            errors.append(f"P5 {at}: claim {ref} has no numeric value")
            return None
        return float(v)

    for key in keys:
        ref = links.get(key)
        if key in ("values", "weights"):
            if not isinstance(ref, list) or not ref:
                errors.append(f"P5 {at}.input_claims.{key}: nonempty list of claim ids required")
                ok = False
                continue
            if len(set(map(str, ref))) != len(ref):
                errors.append(f"P5 {at}.input_claims.{key}: a claim id is listed twice")
                ok = False
                continue
            vals = [value_of(r) for r in ref]
            if None in vals:
                ok = False
                continue
            bound[key] = vals
        else:
            v = value_of(ref)
            if v is None:
                ok = False
                continue
            bound[key] = v
    for key in links:
        if key not in keys:
            errors.append(f"P5 {at}.input_claims.{key}: not an input of {check.get('kind')}")
    if not ok:
        return None
    typed = check.get("inputs")
    if typed is not None:
        if not isinstance(typed, dict):
            errors.append(f"{at}: inputs must be object")
            return None
        for key in typed:
            if key not in keys:
                errors.append(f"P5 {at}.inputs.{key}: not an input of {check.get('kind')}")
        for key, want in bound.items():
            if key in typed and typed[key] != want:
                errors.append(f"P5 {at}.inputs.{key}: {typed[key]!r} differs from bound claim value {want!r}")
    return bound


RANGE_TAIL = re.compile(r"\s*(?:[-\u2212\u2013\u2014]|to|ถึง)\s*\d[\d,]*(?:\.\d+)?")


def reader_text(text: str) -> str:
    """Text as a reader sees it: entities decoded, invisible format characters
    (zero-width space, joiners) removed, every Unicode digit (Thai, full-width,
    superscript) written as ASCII, Markdown emphasis removed."""
    text = html.unescape(text)
    out: list[str] = []
    for ch in text:
        if unicodedata.category(ch) == "Cf" or ch in "\ufe0e\ufe0f\u20e3":
            continue  # 4️⃣5️⃣ is 45
        if not ch.isascii():
            if unicodedata.decomposition(ch).startswith(("<super>", "<sub>")) and out and out[-1] in "0123456789.":
                out.append(" ")  # ฿21.00² is 21.00 and a footnote mark, not 21.002
            d = unicodedata.digit(ch, None)
            if d is not None:
                ch = str(d)
            elif unicodedata.category(ch) == "No" and unicodedata.numeric(ch, None) is not None:
                # a vulgar fraction: 12½ is 12.5, not 12 and noise
                frac = f"{unicodedata.numeric(ch):.4f}".rstrip("0")
                ch = frac[1:] if out and out[-1].isdigit() else frac
            elif "\uff01" <= ch <= "\uff5e" or "\ufe50" <= ch <= "\ufe6b" or "\U0001d400" <= ch <= "\U0001d7ff":
                ch = unicodedata.normalize("NFKC", ch)
        out.append(ch)
    t = "".join(out).translate(MARKUP).translate(CONFUSABLES)
    # a letter drawn like a digit inside a number: ฿1O.75, 2l.40
    t = re.sub(r"(?<=\d)[Oo](?=\d|[.,]\d)|(?<=\d[.,])[Oo](?=\d)|(?<=[฿$])[Oo](?=[.,]?\d)", "0", t)
    return re.sub(r"(?<=\d)[lI](?=\d|[.,]\d)|(?<=\d[.,])[lI](?=\d)|(?<=[฿$])[lI](?=[.,]?\d)", "1", t)


def manuscript_numbers(text: str):
    """Yield (literal, value, position, percent) for every number a reader would read as data."""
    t = reader_text(text)
    t = NOT_PROSE.sub(lambda m: " " * len(m.group()), t)
    t = CURRENCY_PREFIX.sub(lambda m: m.group() + "\u2009", t)  # split a price prefix: THB99.50, Bt99.50
    t = GLUED_WITH_UNIT.sub("\u2009", t)                         # PE15.2x, Bt1.5bn
    for m in NUMBER.finditer(t):
        lit = m.group()
        if lit.startswith("."):
            lit = "0" + lit
        value = float(lit.replace(",", ""))
        start, end = m.start(), m.end()
        before, after = t[max(0, start - 8):start], t[end:end + 24]
        # sign: a minus/dash right before the number (not a range like 4.6-5.8),
        # or accounting brackets around an amount: (50) ล้านบาท
        prev = t[start - 1] if start > 0 else ""
        # `prev and`: "" is in every string, so without it a number at the very
        # start of a text ("25%", "7 Key Risks") was read as negative.
        if prev and prev in SIGNS and (start < 2 or not t[start - 2].isdigit()):
            value, lit = -value, "-" + lit
        elif prev == "(" and after.startswith(")") and AMOUNT_AFTER.match(after[1:]):
            value, lit = -value, f"({lit})"
        # first half of a range takes the unit printed after the second half: 4.6-5.8%
        rng = RANGE_TAIL.match(t, end)
        tail = t[rng.end():rng.end() + 24] if rng else after
        has_unit = (bool(UNIT_AFTER.match(after)) or bool(UNIT_BEFORE.search(before))
                    or (rng is not None and bool(UNIT_AFTER.match(tail))))
        if (has_unit and "." not in lit and "," not in lit and YEAR_BEFORE.search(before)
                and not PERCENT_AFTER.match(after) and any(lo <= value <= hi for lo, hi in YEAR_RANGES)):
            continue  # ในปี 2568 บาทแข็งค่า, in 2025 baht strength: the unit is the next sentence's word
        if not has_unit and "." not in lit and "," not in lit:  # 2,099 is never a year
            v = abs(value)
            if any(lo <= v <= hi for lo, hi in YEAR_RANGES) or (value.is_integer() and 0 <= value <= 12):
                continue  # year, list item or section number with no unit
        percent = (bool(PERCENT_AFTER.match(after)) or bool(PERCENT_BEFORE.search(before))
                   or (rng is not None and bool(PERCENT_AFTER.match(tail))))
        yield lit, value, start, percent


def matches(value: float, literal: str, target: float) -> bool:
    """True when target, rounded half-up to the printed precision, is the printed value."""
    digits = len(literal.split(".")[1].rstrip(")")) if "." in literal else 0
    q = Decimal(1).scaleb(-digits)
    shown = Decimal(repr(abs(target))).quantize(q, rounding=ROUND_HALF_UP)
    shown = -shown if target < 0 else shown
    return abs(float(shown) - value) < 1e-9


def claim_targets(claims: dict[str, dict]) -> tuple[list[float], list[float]]:
    """Values a plain number may equal, and values a percent may equal."""
    plain: list[float] = []
    percent: list[float] = []
    for claim in claims.values():
        v = claim.get("value")
        if not is_number(v):
            continue
        unit = str(claim.get("unit", "")).strip().lower()
        if unit in PERCENT_UNITS:
            percent.append(float(v))
        elif unit in PERCENT_OF_UNITS:
            plain.append(float(v))
            percent.append(float(v) * 100)
        else:
            plain.append(float(v))
    return plain, percent


def check_text(text: str, where: str, claims: dict[str, dict], errors: list[str]) -> None:
    """P1, P2: the reader-facing numbers are the ledger's numbers, in the same unit."""
    plain, percent = claim_targets(claims)
    for lit, value, pos, is_pct in manuscript_numbers(text):
        pool = percent if is_pct else plain
        if not any(matches(value, lit, x) for x in pool):
            kind = "percent" if is_pct else "number"
            errors.append(f"P1 {where}: unbound {kind} {lit!r} at char {pos}; no claim carries this value in this unit")
    folded = reader_text(text)
    for rx in (THAI_WORD_NUMBER, EN_WORD_NUMBER):
        for m in rx.finditer(folded):
            errors.append(f"P2 {where}: number written in words {m.group()!r} at char {m.start()}; "
                          "write digits and bind a claim")


def check_manuscript(text: str, claims: dict[str, dict], errors: list[str]) -> None:
    check_text(text, "report-ready.md", claims, errors)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("--json", action="store_true", help="print JSON result")
    args = p.parse_args()
    try:
        obj = json.loads(args.manifest.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        errors = [f"unable to read manifest: {exc}"]
    else:
        errors = validate(obj, args.manifest.parent)
    if args.json:
        print(json.dumps({"ok": not errors, "errors": errors}, ensure_ascii=False, indent=2))
    else:
        print("Report Storytelling pack: PASS (structure, arithmetic and proof binding; not factual truth)" if not errors else "Report Storytelling pack: FAIL")
        for error in errors:
            print("  -", error)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())