#!/usr/bin/env python3
"""Fail when the midas research lines blur into each other.

A user's request should reach exactly one research line. The model picks a
skill from its description, so two descriptions that claim the same request
send the same question down different lines on different days. This check
reads skills/midas/references/lines.json (each line's one question and the
phrases that ask it) and fails when:

  RT1 a line's description uses a phrase another line owns, outside its own
      closing "Not for:" sentence (where naming the other line is the point);
  RT2 a line's description has no closing "Not for:" sentence (the last
      sentence) that names every other line, or does not ask lines.json's
      tie_break question for a request that names a stock but not the question;
  RT3 the router's "Which line" table is missing a line or its question;
  RT4 two lines own the same phrase;
  RT5 lines.json and midas_route.py (the run contract) list different lines;
  RT6 the vendored copies of midas_route.py differ;
  RT7 any other skill's description claims a phrase owned by a line it does
      not belong to, outside a "Not for:" sentence. A skill belongs to the
      line whose lines.json "family" folder is the longest prefix of its path
      (skills/compounder/ -> future-compounder, skills/quality-equity-research/
      -> quality-equity-research, everything else under skills/ ->
      both-stock-analysis).
  RT8 a line's or the router's description is longer than 1024 characters,
      the Agent Skills limit (agentskills.io/specification); a client may cut
      it, and the closing "Not for:" sentence is the part that goes first;
  RT9 the vendored copies of references/strengths-weaknesses.md or of the script
      that enforces it, strengths_weaknesses.py, differ, or a skill that ships
      the rule never tells the reader to open it.

Usage: python scripts/check_routing.py [repo-root]     exit 0 pass, 1 fail.
stdlib only.
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

MAX_DESCRIPTION = 1024  # Agent Skills spec: description max 1024 characters

ROUTE_COPIES = ("skills/pipeline/report-storytelling/scripts/midas_route.py",
                "skills/compounder/future-compounder/scripts/midas_route.py",
                "skills/stock-grill/scripts/midas_route.py",
                "skills/compounder/compounder-bf-report/scripts/midas_route.py",
                "skills/quality-equity-research/scripts/midas_route.py")

# The skill that settles the verdict on each research line ships the rule for
# strengths and weaknesses; the report skills render what it sorted.
SW_RULE = "references/strengths-weaknesses.md"
SW_SKILLS = ("skills/compounder/compounder-grill", "skills/pipeline/investment-synthesis",
             "skills/quality-equity-research")
SW_SCRIPTS = ("skills/pipeline/investment-synthesis/scripts/strengths_weaknesses.py",
              "skills/compounder/future-compounder/scripts/strengths_weaknesses.py",
              "skills/quality-equity-research/scripts/strengths_weaknesses.py")


def description(skill_md: str) -> str:
    """The frontmatter description, folded to one line."""
    m = re.match(r"---\n(.*?)\n---", skill_md, re.S)
    if not m:
        return ""
    lines = m.group(1).splitlines()
    out, on = [], False
    for line in lines:
        if line.startswith("description:"):
            on = True
            rest = line[len("description:"):].strip()
            if rest not in (">", "|", ">-", "|-"):
                out.append(rest)
            continue
        if on:
            if re.match(r"^[A-Za-z_-]+:", line):
                break
            out.append(line.strip())
    return " ".join(x for x in out if x)


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower().replace("\u2011", "-"))


def _family(rel: str, lines: list[dict]) -> str:
    """The line a skill at `rel` works for: the longest lines.json "family"
    folder that `rel` sits in; both-stock-analysis when none does."""
    best, owner = "", "both-stock-analysis"
    for x in lines:
        fam = x.get("family", "")
        if fam and rel.startswith(fam) and len(fam) > len(best):
            best, owner = fam, x["line"]
    return owner


def check(root: Path) -> list[str]:
    errors: list[str] = []
    reg = json.loads((root / "skills/midas/references/lines.json").read_text(encoding="utf-8"))
    lines = reg.get("lines") or []
    names = [x["line"] for x in lines]

    owner: dict[str, str] = {}
    for x in lines:
        for phrase in x.get("owns", []):
            p = _norm(phrase)
            if p in owner and owner[p] != x["line"]:
                errors.append(f"RT4 '{phrase}' is owned by both {owner[p]} and {x['line']}")
            owner[p] = x["line"]

    for x in lines:
        md = (root / x["skill"]).read_text(encoding="utf-8")
        desc = description(md)
        if not desc:
            errors.append(f"RT2 {x['line']}: no description in {x['skill']}")
            continue
        if len(desc) > MAX_DESCRIPTION:
            errors.append(f"RT8 {x['line']}: description is {len(desc)} characters; the Agent Skills limit is "
                          f"{MAX_DESCRIPTION}, and a client that cuts it drops the 'Not for:' sentence first")
        head, sep, not_for = desc.partition("Not for:")
        if not sep:
            errors.append(f"RT2 {x['line']}: description has no closing 'Not for:' sentence")
        elif re.search(r"[.!?]\s+\S", not_for.strip()):
            errors.append(f"RT2 {x['line']}: the 'Not for:' sentence must be the description's last sentence; "
                          f"nothing after it may claim more requests")
        tie = reg.get("tie_break", "")
        if tie and tie not in head:
            errors.append(f"RT2 {x['line']}: description must ask lines.json's tie_break question word for word "
                          f"(before 'Not for:') when a request names a stock but not the question")
        head = head.replace(tie, " ") if tie else head
        others = [n for n in names if n != x["line"]]
        for other in others:
            if sep and other not in not_for:
                errors.append(f"RT2 {x['line']}: its 'Not for:' sentence does not name {other}")
        h = _norm(head)
        for phrase, line in owner.items():
            if line != x["line"] and re.search(rf"(?<![a-z0-9]){re.escape(phrase)}", h):
                errors.append(f"RT1 {x['line']}: description says '{phrase}', which asks {line}'s question; "
                              f"move it into the 'Not for:' sentence or drop it")

    line_skills = {(root / x["skill"]).resolve() for x in lines} | {(root / "skills/midas/SKILL.md").resolve()}
    for md in sorted((root / "skills").rglob("SKILL.md")):
        if md.resolve() in line_skills:
            continue
        rel = md.relative_to(root).as_posix()
        family = _family(rel, lines)
        head = _norm(description(md.read_text(encoding="utf-8")).partition("Not for:")[0])
        for phrase, line in owner.items():
            if line != family and line in names and re.search(rf"(?<![a-z0-9]){re.escape(phrase)}", head):
                errors.append(f"RT7 {rel}: description says '{phrase}', which asks {line}'s question, but the "
                              f"skill belongs to {family}; move it into a 'Not for:' sentence or drop it")

    router = (root / "skills/midas/SKILL.md").read_text(encoding="utf-8")
    if len(description(router)) > MAX_DESCRIPTION:
        errors.append(f"RT8 router: skills/midas/SKILL.md description is {len(description(router))} characters; "
                      f"the Agent Skills limit is {MAX_DESCRIPTION}")
    table = router.partition("## Which line")[2].partition("\n## ")[0]
    if not table:
        errors.append("RT3 router: skills/midas/SKILL.md has no '## Which line' section")
    for x in lines:
        if table and (f"`{x['line']}`" not in table or x["question"] not in table):
            errors.append(f"RT3 router: the 'Which line' table must list `{x['line']}` with its question "
                          f"\"{x['question']}\"")
    if table and reg.get("tie_break", "") not in table:
        errors.append("RT3 router: the 'Which line' section must ask lines.json's tie_break question word for word")

    copies = [(root / c) for c in ROUTE_COPIES]
    missing = [str(c) for c in copies if not c.is_file()]
    if missing:
        errors.append(f"RT6 missing midas_route.py copies: {missing}")
    else:
        first = copies[0].read_bytes()
        for c in copies[1:]:
            if c.read_bytes() != first:
                errors.append(f"RT6 {c.relative_to(root)} differs from {copies[0].relative_to(root)}; "
                              f"copy it again (cp {ROUTE_COPIES[0]} {c.relative_to(root)})")
        spec = importlib.util.spec_from_file_location("midas_route_ck", copies[0])
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)  # type: ignore[union-attr]
        if tuple(names) != tuple(mod.RESEARCH_LINES):
            errors.append(f"RT5 lines.json lists {names} but midas_route.py RESEARCH_LINES is "
                          f"{list(mod.RESEARCH_LINES)}")

    first_rule = root / SW_SKILLS[0] / SW_RULE
    for skill in SW_SKILLS:
        rule, md = root / skill / SW_RULE, root / skill / "SKILL.md"
        if not rule.is_file():
            errors.append(f"RT9 missing {skill}/{SW_RULE}")
        elif first_rule.is_file() and rule.read_bytes() != first_rule.read_bytes():
            errors.append(f"RT9 {skill}/{SW_RULE} differs from {SW_SKILLS[0]}/{SW_RULE}; copy it again")
        if not md.is_file() or SW_RULE not in md.read_text(encoding="utf-8"):
            errors.append(f"RT9 {skill}/SKILL.md does not point to {SW_RULE}")
    for c in SW_SCRIPTS:
        if not (root / c).is_file():
            errors.append(f"RT9 missing {c}")
        elif (root / SW_SCRIPTS[0]).is_file() and (root / c).read_bytes() != (root / SW_SCRIPTS[0]).read_bytes():
            errors.append(f"RT9 {c} differs from {SW_SCRIPTS[0]}; copy it again")
    return errors


def main(argv: list[str]) -> int:
    root = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parents[1]
    errors = check(root)
    for e in errors:
        print(f"[FAIL] {e}")
    print("routing: PASS" if not errors else f"routing: FAIL ({len(errors)})")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
