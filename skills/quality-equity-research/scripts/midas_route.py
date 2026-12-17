#!/usr/bin/env python3
"""The midas run contract: which research line a run belongs to, and the
language its documents are written in.

Every midas run writes `route.json` at its start, before any analysis:

    {"schema": "midas-route-v1",
     "line": "both-stock-analysis",          # the research line that owns the run
     "language": "th",                        # the language every document is written in
     "question": "PTT ราคานี้คุ้มไหม",        # the user's own words
     "reason": "asks what it is worth today, wants one full report"}

The language is the one the user asked for; when they did not ask, it is the
language they wrote in. It is never set from the stock's market: a Thai stock
asked about in English gets an English report.

The gates read this file: a pack from one line is refused by another line's
gate, and a document whose prose is not in the declared language is refused.

This file is vendored byte-identical into every skill that runs the check
(report-storytelling, future-compounder, compounder-bf-report, stock-grill,
quality-equity-research) because an installed skill only gets its own
folder. `scripts/check_routing.py` (RT6) fails if the copies differ.

CLI
---
    python midas_route.py check-route run/route.json [--line both-stock-analysis]
    python midas_route.py check-text report-ready.md --lang th
    python midas_route.py check-html report.html --route run/route.json

Exit code 0 = passes, 1 = refused, 2 = usage or read error. stdlib only.
"""
from __future__ import annotations

import argparse
import html as _html
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

SCHEMA = "midas-route-v1"

# Research lines own a run end to end. Entry points are skills a user may
# start on their own (router "How to choose"), which still declare a route.
RESEARCH_LINES = ("both-stock-analysis", "future-compounder", "quality-equity-research")
ENTRY_POINTS = ("report-storytelling",)
LINES = RESEARCH_LINES + ENTRY_POINTS

LANGUAGES = ("th", "en")

# A judged stretch of prose must say enough to judge. Below this many counted
# letters a section is skipped; a whole document below it is refused.
MIN_SECTION_LETTERS = 80
MIN_DOC_LETTERS = 40
# Share of counted letters in the document's own script.
TH_MIN_SHARE = 0.50   # a Thai document: at least half its letters are Thai
# One Thai section may lean on English terms (router, valuation, data layer)
# more than the whole; below this it reads as an English section.
TH_MIN_SECTION_SHARE = 0.35
EN_MIN_SHARE = 0.85   # an English document: at least 85% of its letters are Latin
# Latin script is not English: an English document's words include the small
# words every English sentence uses (the, and, of, is, ...). French or
# Vietnamese marked 'en' has almost none.
EN_MIN_FUNCTION_SHARE = 0.10
EN_MIN_WORDS = 30
# Quotations and code are not judged, so they may be at most half as long as
# the report's own prose (a third of all its letters).
MAX_ASIDE_RATIO = 0.5

# Thai consonants and the vowels written as letters; the baht sign, vowel
# marks above or below a consonant and tone marks are not letters, and are not
# counted on either side.
THAI_LETTER = re.compile(r"[\u0E01-\u0E2F\u0E30\u0E32\u0E33\u0E40-\u0E46]")
LATIN_LETTER = re.compile(r"[A-Za-z\u00C0-\u024F]")
# Any other letter (Cyrillic, Greek, CJK, ...): it is neither language, so it
# counts against both. Full-width and mathematical Latin are folded to plain
# Latin first (NFKC), so a look-alike alphabet cannot hide English.
ANY_LETTER = re.compile(r"[^\W\d_]")

# Not prose: code, links, addresses, markup, and quoted words. A Thai report
# may quote an English filing and an English report may quote a Thai label;
# neither changes the language the report itself is written in.
_FENCE = re.compile(r"```.*?```|~~~.*?~~~", re.S)
_INLINE_CODE = re.compile(r"`[^`\n]*`")
_URL = re.compile(r"(?:https?://|www\.)\S+|\S+@\S+\.\w+")
# Markup tags in a source file. Only stripped before entities are decoded, so
# "&lt;we think ...&gt;" written to show angle brackets is still read, and
# "P/E < 10 ... > 15" is not a tag.
_TAG = re.compile(r"<[A-Za-z/!][^<>\n]{0,400}>")
_MD_LINK_TARGET = re.compile(r"\]\([^)\s]*\)")
_QUOTED = re.compile(r"\u201c[^\u201d\n]{0,300}\u201d|\"[^\"\n]{0,300}\"|\u00ab[^\u00bb\n]{0,300}\u00bb"
                     r"|\u300c[^\u300d\n]{0,300}\u300d")
_BLOCKQUOTE = re.compile(r"^[ \t]*>.*$", re.M)
# Names and abbreviations: DCF, WACC, PTT.BK, EV/EBITDA, Thai Union, Bank of
# Thailand. A Thai report keeps company and product names as written; counting
# them would make every Thai report with an English company name "English".
# A run of three or more capitalised words that holds an English function word
# ("We Think Margins Will Expand", "THE STOCK IS CHEAP") is a sentence in
# Title Case or capitals, not a name, and is counted.
_CAP = r"[A-Z\u00C0-\u00DE][A-Za-z\u00C0-\u024F0-9.&/'-]*"
_CAP_RUN = re.compile(rf"(?<![A-Za-z\u00C0-\u024F]){_CAP}(?:[ \t,;:]+{_CAP})*")
_FUNCTION = {"the", "a", "an", "and", "or", "but", "of", "to", "in", "on", "for", "with", "is", "are",
             "was", "were", "be", "will", "would", "can", "we", "our", "it", "its", "this", "that",
             "not", "has", "have", "they", "their", "as", "at", "by", "from", "if", "so", "than"}

# Identifiers: file, skill and field names joined by - _ . or / (both-stock-
# analysis, validate_pack, report-ready.md). They are names, not prose, unless a
# part is a function word that only sentences use ("the-company-is-cheap").
_IDENT = re.compile(r"(?<![\w-])[A-Za-z][A-Za-z0-9]*(?:[-_./][A-Za-z0-9]+)+(?![\w-])")
_IDENT_OK = {"to", "of", "and", "for", "a", "in", "on", "by", "at", "or"}


def _ident_out(m: "re.Match[str]") -> str:
    parts = [w.lower() for w in re.split(r"[-_./]", m.group(0))]
    return m.group(0) if any(w in _FUNCTION and w not in _IDENT_OK for w in parts) else " "


_MD_HEADING = re.compile(r"^#{1,6}\s+(.*)$", re.M)


# Function words that also sit inside names (The Siam Commercial Bank, Bank of
# Thailand, Bank for International Settlements) do not by themselves make a
# sentence; an article counts only after the first word.
_NAME_WORDS = {"the", "a", "an", "of", "and", "for"}


def _names_out(m: "re.Match[str]") -> str:
    words = [w.strip(".'&/-").lower() for w in re.split(r"[ \t,;:]+", m.group(0))]
    sentence = len(words) >= 3 and any(
        (w in _FUNCTION and w not in _NAME_WORDS) or (i > 0 and w in ("the", "a", "an"))
        for i, w in enumerate(words))
    return m.group(0) if sentence else " "


def _letters(t: str) -> int:
    return len(ANY_LETTER.findall(t))


def _prepare(text: str, markup: bool = True) -> str:
    """NFKC text with markup tags removed and entities decoded. `markup=False`
    is for text a reader already extracted (no tags, entities decoded)."""
    t = unicodedata.normalize("NFKC", text)
    if markup:
        t = unicodedata.normalize("NFKC", _html.unescape(_TAG.sub(" ", t)))
    return t


def _prose(text: str, markup: bool = True) -> str:
    """The report's own prose: code, links, quotations, block quotes,
    identifiers and capitalised names left out."""
    t = _prepare(text, markup)
    for rx in (_FENCE, _INLINE_CODE, _URL, _MD_LINK_TARGET, _QUOTED, _BLOCKQUOTE):
        t = rx.sub(" ", t)
    t = _IDENT.sub(_ident_out, t)
    return _CAP_RUN.sub(_names_out, t)


def counted_letters(text: str, markup: bool = True) -> Tuple[int, int, int]:
    """(Thai, Latin, other) letters in the prose of `text`, after code, links,
    markup, quotations and capitalised names are left out."""
    t = _prose(text, markup)
    th, la, n = len(THAI_LETTER.findall(t)), len(LATIN_LETTER.findall(t)), _letters(t)
    return th, la, max(0, n - th - la)


def english_words(text: str, markup: bool = True) -> Tuple[int, int]:
    """(Latin words, English function words) in the prose of `text`."""
    words = re.findall(r"[A-Za-z\u00C0-\u024F']+", _prose(text, markup))
    return len(words), sum(w.strip("'").lower() in _FUNCTION for w in words)


def set_aside_letters(text: str, markup: bool = True) -> int:
    """Letters in quotations, block quotes and code: text that is set aside
    from the language count. A report may quote; it may not be mostly quotes."""
    t = _prepare(text, markup)
    for rx in (_URL, _MD_LINK_TARGET):
        t = rx.sub(" ", t)
    return sum(_letters(m.group(0)) for rx in (_FENCE, _INLINE_CODE, _QUOTED, _BLOCKQUOTE)
               for m in rx.finditer(t))


def _share(th: int, la: int, n: int, lang: str) -> float:
    return (th if lang == "th" else la) / n


def _floor(lang: str, section: bool = False) -> float:
    if lang == "th":
        return TH_MIN_SECTION_SHARE if section else TH_MIN_SHARE
    return EN_MIN_SHARE


def _judge(share: float, lang: str, section: bool = False) -> bool:
    return share >= _floor(lang, section)


def _script(lang: str) -> str:
    return "Thai" if lang == "th" else "Latin (English)"


def language_errors(sections: Iterable[Tuple[str, str]], lang: str, where: str = "document",
                    markup: bool = True) -> List[str]:
    """Refuse prose that is not in `lang`. `sections` is (name, text) pairs;
    every section long enough to judge is judged on its own, so one English
    section cannot hide inside a long Thai document, and the whole is judged
    too, so splitting prose into short sections hides nothing. `markup=False`
    for text a reader already took out of HTML; there a line that starts with
    '> ' is a quotation the reader marked."""
    if lang not in LANGUAGES:
        return [f"{where}: language '{lang}' is not one of {list(LANGUAGES)}"]
    errors: List[str] = []
    total_th = total_la = total = aside = words = small = 0
    for name, text in sections:
        th, la, other = counted_letters(text, markup)
        n = th + la + other
        total_th, total_la, total = total_th + th, total_la + la, total + n
        aside += set_aside_letters(text, markup)
        w, f = english_words(text, markup)
        words, small = words + w, small + f
        if n < MIN_SECTION_LETTERS:
            continue
        share = _share(th, la, n, lang)
        if not _judge(share, lang, section=True):
            errors.append(f"{where}: section '{name[:60]}' is {share:.0%} {_script(lang)} letters; a "
                          f"'{lang}' document needs {_rule(lang, section=True)} in each section")
    if aside > total * MAX_ASIDE_RATIO:
        errors.append(f"{where}: {aside} letters are in quotations or code and {total} in the report's "
                      f"own prose; quotes and code are not judged, so they may be at most "
                      f"{MAX_ASIDE_RATIO:.0%} as long as the prose")
    if total < MIN_DOC_LETTERS:
        errors.append(f"{where}: only {total} letters of prose to judge (names, quotes and code are "
                      f"not counted); write the document in '{lang}'")
    elif not _judge(_share(total_th, total_la, total, lang), lang):
        errors.append(f"{where}: {_share(total_th, total_la, total, lang):.0%} {_script(lang)} letters "
                      f"overall; a '{lang}' document needs {_rule(lang)}")
    elif lang == "en" and words >= EN_MIN_WORDS and small < words * EN_MIN_FUNCTION_SHARE:
        errors.append(f"{where}: the Latin-script prose has {small} of {words} words that English "
                      f"sentences use (the, and, of, is, ...); it reads as another language written in "
                      f"Latin letters, not English")
    return errors


def _rule(lang: str, section: bool = False) -> str:
    return f"at least {_floor(lang, section):.0%}"


def markdown_sections(text: str) -> List[Tuple[str, str]]:
    """Split Markdown at its headings: (heading, body) pairs, the text before
    the first heading named 'preamble'."""
    out: List[Tuple[str, str]] = []
    last, name = 0, "preamble"
    for m in _MD_HEADING.finditer(text):
        out.append((name, text[last:m.start()]))
        name, last = m.group(1).strip(), m.start()
    out.append((name, text[last:]))
    return out


_HTML_LANG = re.compile(r"<html\b[^>]*?(?<![\w:-])lang\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s>]+))", re.I)


def html_lang(html_text: str) -> Optional[str]:
    """The primary language subtag of <html lang>, lower case, or None."""
    m = _HTML_LANG.search(html_text)
    if not m:
        return None
    value = next(g for g in m.groups() if g is not None).strip().lower()
    return re.split(r"[-_]", value)[0] if value else ""


def html_lang_errors(html_text: str, lang: str) -> List[str]:
    got = html_lang(html_text)
    if got is None:
        return [f"<html lang> is missing; set it to '{lang}'"]
    if got != lang:
        return [f"<html lang=\"{got}\"> but the run's language is '{lang}'"]
    return []


def load_route(path: Path) -> Tuple[Optional[Dict[str, Any]], List[str]]:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None, [f"route: {path} not found — every midas run writes route.json at its start "
                      f"(line, language, the user's question)"]
    except (OSError, ValueError) as e:
        return None, [f"route: cannot read {path}: {e}"]
    return data, route_errors(data)


def route_errors(route: Any, line: Optional[Iterable[str]] = None) -> List[str]:
    if not isinstance(route, dict):
        return ["route: not a JSON object"]
    errors: List[str] = []
    if route.get("schema") != SCHEMA:
        errors.append(f"route: schema must be '{SCHEMA}'")
    if route.get("line") not in LINES:
        errors.append(f"route: line '{route.get('line')}' is not one of {list(LINES)}")
    if route.get("language") not in LANGUAGES:
        errors.append(f"route: language '{route.get('language')}' is not one of {list(LANGUAGES)}")
    for key in ("question", "reason"):
        if not isinstance(route.get(key), str) or not route[key].strip():
            errors.append(f"route: {key} must be a non-empty string")
    if line is not None:
        allowed = tuple(line)
        if route.get("line") in LINES and route.get("line") not in allowed:
            errors.append(f"route: this run belongs to '{route.get('line')}', not {list(allowed)}; "
                          f"lines do not share packs or verdicts")
    return errors


def find_route(*dirs: Path) -> Optional[Path]:
    """route.json in the first of `dirs` that has one."""
    for d in dirs:
        p = Path(d) / "route.json"
        if p.is_file():
            return p
    return None


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("check-route")
    r.add_argument("route")
    r.add_argument("--line", action="append", choices=LINES)
    t = sub.add_parser("check-text")
    t.add_argument("path")
    t.add_argument("--lang", required=True, choices=LANGUAGES)
    h = sub.add_parser("check-html")
    h.add_argument("path")
    g = h.add_mutually_exclusive_group(required=True)
    g.add_argument("--route")
    g.add_argument("--lang", choices=LANGUAGES)
    h.add_argument("--line", action="append", choices=LINES, help="with --route: the line this report belongs to")
    a = ap.parse_args(argv)

    if a.cmd == "check-route":
        route, errors = load_route(Path(a.route))
        if route is not None and a.line:
            errors = route_errors(route, a.line)
    else:
        try:
            text = Path(a.path).read_text(encoding="utf-8")
        except OSError as e:
            print(f"ERROR: {e}", file=sys.stderr)
            return 2
        if a.cmd == "check-text":
            errors = language_errors(markdown_sections(text), a.lang, a.path)
        else:
            lang, errors = a.lang, []
            if a.route:
                route, errors = load_route(Path(a.route))
                if route is not None and a.line:
                    errors = route_errors(route, a.line)
                lang = route.get("language") if isinstance(route, dict) else None
            if not errors:
                errors = html_lang_errors(text, lang) + language_errors(html_sections(text), lang, a.path,
                                                                        markup=False)
    for e in errors:
        print(f"[FAIL] {e}")
    print("PASS" if not errors else "FAIL")
    return 1 if errors else 0


_DROP = re.compile(r"<(script|style|svg|template|noscript)\b.*?</\1\s*>|<!--.*?-->", re.S | re.I)
_HTML_HEADING = re.compile(r"(?=<h[1-3]\b)", re.I)


_QUOTE_EL = re.compile(r"<(blockquote|q)\b[^>]*>(.*?)</\1\s*>", re.S | re.I)


def html_sections(html_text: str) -> List[Tuple[str, str]]:
    """Visible-ish text of an HTML document split at its h1–h3 headings, as a
    reader takes it out: tags gone, entities decoded, each <blockquote> and <q>
    on its own line marked '> '. Judge it with language_errors(..., markup=False).
    A plain reading for the CLI; stock-grill's R0 uses its own reader, which
    also leaves out hidden text."""
    body = _DROP.sub(" ", html_text)
    body = _QUOTE_EL.sub(lambda m: "\n\x00" + " ".join(_TAG.sub(" ", m.group(2)).split()) + "\n", body)
    out = []
    for i, part in enumerate(_HTML_HEADING.split(body)):
        text = _html.unescape(_TAG.sub(" ", part))
        text = re.sub(r"(?m)^[ \t]*>", " ", text).replace("\x00", "> ")
        name = re.sub(r"\s+", " ", text.replace("> ", " ")).strip()[:40] if i else "before the first heading"
        out.append((name or f"section {i}", text))
    return out


if __name__ == "__main__":
    sys.exit(main())
