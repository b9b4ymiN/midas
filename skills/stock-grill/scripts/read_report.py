#!/usr/bin/env python3
"""
read_report.py — read a finished BF-Report and check whether it agrees with
itself, before anyone argues about whether it is right.

Why this exists
---------------
stock-grill used to consume "the output of five skills", which in practice
meant whatever was still in context. Reading the report file instead has two
consequences. The obvious one: you attack the document that will actually be
acted on, rather than a remembered version of it. The less obvious one, and the
reason for this script: once the input is a single file with a fixed section
structure, a whole class of error becomes mechanically checkable — the report
contradicting itself.

That class is worth catching first because it is invisible from inside. A
scenario target that quietly ignores the fair value two sections above it, a
current price that differs between the valuation and the technical read because
they were fetched an hour apart, probabilities that do not sum to 100 — none of
these are wrong opinions. They are wrong arithmetic, and arguing about the
thesis on top of them wastes the argument.

What it does NOT do: judge whether the thesis is any good. That is R1-R5, and
it needs a reader. This is R0.

stdlib only.

Usage
-----
  read_report.py TU_BF-Report.html                 # R0 checks, human readable
  read_report.py report.html --extract             # structured JSON for the grill
  read_report.py report.html --json                # checks as JSON
  read_report.py report.html --manifest run/report-storytelling/report-manifest.json --strict

R0-LANG: the report says its language in <html lang="th|en">, and the prose a
reader sees is in that language (quotes, code, links and names aside); with
--manifest, it is the Step 5.5 pack's language. The rule and its thresholds
live in midas_route.py beside this script.

R0-BIND (--manifest): every number a reader sees in the HTML must equal a claim
in the Step 5.5 content pack, read with the same rules as report-storytelling's
validate_pack.py (P1/P2). bf-report is a renderer; a figure it adds that the
evidence pack does not carry is refused. --strict makes a missing manifest a
high finding, which is how the pipeline runs it.

Exit codes: 0 clean, 1 findings, 2 unreadable (report, manifest or validator).
"""
from __future__ import annotations

import argparse
import base64
import binascii
import importlib.util
import json
import os
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Dict, List, NamedTuple, Optional, Sequence, Set, Tuple
from urllib.parse import unquote

SECTION_NAMES = {
    "s1": "Business & Narrative",
    "s2": "Financial Dashboard",
    "s3": "Valuation",
    "s4": "Earnings & Sentiment",
    "s5": "Technical Timing",
    "s6": "Scenarios & Investment Plan",
    "s7": "Key Risks",
}

# Numbers that read as money: 1,234.56 / ฿1,234 / $1,234 / 1234
MONEY_RE = re.compile(r"[฿$€£¥]?\s?\d{1,3}(?:,\d{3})*(?:\.\d+)?|\b\d+\.\d+\b")
PCT_RE = re.compile(r"(-?\d{1,3}(?:\.\d+)?)\s?%")
# A number carrying a currency mark. Needed because "+55%" and "฿55.00" both
# reduce to 55 once the symbols are stripped, and reading a return figure as a
# price target produced a confident, wrong finding on a correct report. The
# house style requires every figure to carry its unit, so the mark is a
# reliable discriminator when it is present.
CURRENCY_NUM_RE = re.compile(r"[฿$€£¥]\s?(\d{1,3}(?:,\d{3})*(?:\.\d+)?)")
# Any number immediately followed by a percent sign, so it can be subtracted
# from the price candidates when no currency marks exist at all.
PCT_NUM_RE = re.compile(r"(-?\d{1,3}(?:,\d{3})*(?:\.\d+)?)\s?%")

# The current price under any label a report uses for it, English or Thai. A
# label the regex missed let two different prices through unchallenged
# ("ราคาหุ้นวันนี้" 15.90 next to "Current price" 13.40), so the list is wide
# and the exclusions below keep other prices (targets, stops, 52-week highs,
# last week's close) from being read as the current one.
PRICE_LABEL_RE = re.compile(
    r"(?:current|last|latest|today'?s)\s+(?:share\s+|stock\s+|market\s+)?price|share price|stock price"
    r"|market price|price today|last close|latest close|\bspot\b"
    r"|\btrad(?:es|ing) at\b|\bclos(?:ed|es|ing) at\b"
    r"|ราคา(?:หุ้น)?\s*(?:ณ\s*)?(?:ปัจจุบัน|ล่าสุด|วันนี้|ตอนนี้)|ราคาปิด|ปิดล่าสุด|ซื้อขาย(?:ที่|ล่าสุด|อยู่ที่)|ราคาตลาด", re.I)
NOT_SPOT_RE = re.compile(
    r"target|fair|intrinsic|entry|stop|\bhighs?\b|\blows?\b|average|avg|week|month|year|\b52\b|ratio|multiple"
    r"|price\s*/\s*(?:book|earn|sales|bv|cash|nav)|\bP\s*/\s*(?:E|BV?|S|CF|NAV)\b|previous|prior|\bago\b|yesterday"
    r"|\bfrom\b|\bwas\b|เมื่อวาน|เคย|จาก|ต่อมูลค่า|ต่อกำไร"
    r"|เป้า|เหมาะสม|ยุติธรรม|แท้จริง|เข้าซื้อ|ตัดขาดทุน|แนวรับ|แนวต้าน|สูงสุด|ต่ำสุด|เฉลี่ย|สัปดาห์|เดือน|ก่อน|ที่แล้ว", re.I)
FV_LABEL_RE = re.compile(
    r"fair value|fair price|intrinsic value|มูลค่าที่เหมาะสม|มูลค่าเหมาะสม|ราคาที่เหมาะสม|ราคาเหมาะสม"
    r"|มูลค่ายุติธรรม|มูลค่าที่แท้จริง|มูลค่าแท้จริง|มูลค่าพื้นฐาน", re.I)


# Short labels that name the current price only when they are the whole label
# of a stat card or a table row ("Close", "ราคาหุ้น", "Price (THB)"); in prose
# these words mean other things ("close to", "ราคาหุ้นอาจขึ้นไปถึง").
CARD_PRICE_RE = re.compile(
    r"^\s*(?:close|closing price|last|price|price now|ราคา|ราคาหุ้น|ราคาปิด|ราคาตอนนี้|ราคาซื้อขายล่าสุด)"
    r"\s*(?:\([^)]{0,24}\)|,\s*(?:THB|฿|บาท|baht|USD|\$)|(?:ณ|as of|at|@)\s*[^:：]{0,24})?\s*[:：]?\s*$", re.I)


def is_price_label(label: str, card: bool = False) -> bool:
    hit = PRICE_LABEL_RE.search(label) or (card and CARD_PRICE_RE.match(label))
    return bool(hit) and not NOT_SPOT_RE.search(label)


PROSE_PRICE_RE = re.compile(r"(?:[฿$]\s?|THB\s?)?(\d{1,3}(?:,\d{3})*(?:\.\d+)?|\d+\.\d+)"
                            r"(?!\s*(?:%|x\b|×|เท่า|times\b|bn\b|m\b|mn\b|million|billion|ล้าน|pp\b|bps\b|\d|[.,]\d))")


def prose_prices(text: str) -> List[float]:
    """The figure right after a current-price label in running text, when
    nothing between them says it is another price."""
    out: List[float] = []
    for m in PRICE_LABEL_RE.finditer(text):
        n = next((x for x in PROSE_PRICE_RE.finditer(text, m.end(), m.end() + 40)
                  if re.search(r"[฿$]|THB|\.", x.group()) or "บาท" in text[x.end():x.end() + 6]), None)
        if not n:
            continue
        # what comes before the label counts only inside its own clause
        before = re.split(r"[.;:,()—–]", text[max(0, m.start() - 25):m.start()])[-1]
        window = before + text[m.start():n.start()]
        if NOT_SPOT_RE.search(window):
            continue
        v = _num(n.group(1))
        if v:
            out.append(v)
    return out
PROB_LABEL_RE = re.compile(r"prob|ความน่าจะเป็น|weight", re.I)
SCENARIO_RE = re.compile(r"\b(bull|base|bear)\b|กรณีดี|กรณีฐาน|กรณีแย่", re.I)


class ReportParser(HTMLParser):
    """Walks the document, keeping track of which numbered section we are in.

    Deliberately tolerant: a report that has been hand-edited, translated, or
    built from an older template must still parse. Anything it cannot find is
    reported as not-found rather than assumed.
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.sections: Dict[str, Dict[str, Any]] = {}
        self.current = "head"
        self._stack: List[Tuple[str, Dict[str, str]]] = []
        self._text: List[str] = []
        self.stats: List[Dict[str, str]] = []
        self._stat: Optional[Dict[str, str]] = None
        self._stat_field: Optional[str] = None
        self.anchors: set = set()
        self.links: List[str] = []
        self.tables: List[List[List[str]]] = []
        self._table: Optional[List[List[str]]] = None
        self._row: Optional[List[str]] = None
        self._cell: Optional[List[str]] = None
        self.title = ""
        self._in_title = False

    # -- helpers
    def _cls(self, attrs: Dict[str, str]) -> str:
        return attrs.get("class", "") or ""

    def handle_starttag(self, tag, attrs_list):
        attrs = dict(attrs_list)
        self._stack.append((tag, attrs))
        aid = attrs.get("id")
        if aid:
            self.anchors.add(aid)
            if re.fullmatch(r"s\d+", aid):
                self.current = aid
                self.sections.setdefault(aid, {"text": [], "numbers": [], "pcts": []})
        if tag == "title":
            self._in_title = True
        if tag == "a" and attrs.get("href", "").startswith("#"):
            self.links.append(attrs["href"][1:])
        cls = self._cls(attrs)
        if tag == "div" and "stat" in cls.split():
            self._stat = {"section": self.current, "value": "", "label": "", "delta": ""}
        if self._stat is not None and tag == "div":
            c = cls.split()
            if "v" in c:
                self._stat_field = "value"
            elif "k" in c:
                self._stat_field = "label"
            elif "d" in c:
                self._stat_field = "delta"
        if tag == "table":
            self._table = []
        if tag == "tr" and self._table is not None:
            self._row = []
        if tag in ("td", "th") and self._row is not None:
            self._cell = []

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag in ("td", "th") and self._cell is not None and self._row is not None:
            self._row.append(" ".join("".join(self._cell).split()))
            self._cell = None
        if tag == "tr" and self._row is not None and self._table is not None:
            if any(c for c in self._row):
                self._table.append(self._row)
            self._row = None
        if tag == "table" and self._table is not None:
            if self._table:
                self.tables.append({"section": self.current, "rows": self._table})
            self._table = None
        if tag == "div":
            if self._stat_field:
                self._stat_field = None
            elif self._stat is not None:
                # closing the .stat wrapper
                if self._stat.get("value") or self._stat.get("label"):
                    self.stats.append(self._stat)
                self._stat = None
        if self._stack:
            self._stack.pop()

    def handle_data(self, data):
        if self._in_title:
            self.title += data
            return
        txt = data.strip()
        if not txt:
            return
        if self._cell is not None:
            self._cell.append(data)
            return
        if self._stat is not None and self._stat_field:
            self._stat[self._stat_field] += txt
            return
        sec = self.sections.setdefault(
            self.current, {"text": [], "numbers": [], "pcts": []}
        )
        sec["text"].append(txt)


def _num(s: str) -> Optional[float]:
    s = re.sub(r"\s*(?:บาท|baht|thb|bht)\.?\s*$", "", s.strip(), flags=re.I)
    s = re.sub(r"^\s*(?:THB|Bt\.?)\s*", "", s, flags=re.I)
    s = re.sub(r"[฿$€£¥,\s]", "", s)
    try:
        return float(s)
    except ValueError:
        return None


def extract(html: str) -> Dict[str, Any]:
    p = ReportParser()
    p.feed(html)
    out: Dict[str, Any] = {
        "title": " ".join(p.title.split()),
        "sections_found": sorted(k for k in p.sections if re.fullmatch(r"s\d+", k)),
        "sections_expected": sorted(SECTION_NAMES),
        "stats": p.stats,
        "tables": p.tables,
        "anchors": sorted(p.anchors),
        "internal_links": sorted(set(p.links)),
        "placeholders": [],
    }
    # unfilled template markers are worth catching before anything else
    for m in re.findall(r"\[[a-zA-Z฿$][^\]\n]{0,60}\]", html):
        out["placeholders"].append(m)
    out["placeholders"] = sorted(set(out["placeholders"]))[:40]
    if "<!-- FILL" in html:
        out["fill_markers"] = html.count("<!-- FILL")
    # Table cells are captured into `tables`, not into the section's prose, so
    # a section's numbers must be gathered from both. Scenario targets live in
    # a table in every real report — reading only the prose meant the
    # target-vs-fair-value check silently never fired.
    table_text: Dict[str, List[str]] = {}
    for t in p.tables:
        table_text.setdefault(t["section"], []).extend(
            cell for row in t["rows"] for cell in row
        )

    for sid, sec in p.sections.items():
        if not re.fullmatch(r"s\d+", sid):
            continue
        prose = " ".join(sec["text"])
        blob = prose + " " + " ".join(table_text.get(sid, []))
        sec["numbers"] = [n for n in (_num(x) for x in MONEY_RE.findall(blob)) if n is not None]
        sec["pcts"] = [float(x) for x in PCT_RE.findall(blob)]
        money = [n for n in (_num(x) for x in CURRENCY_NUM_RE.findall(blob)) if n is not None]
        if money:
            sec["money"] = money
            sec["money_basis"] = "currency-marked"
        else:
            pcts = {n for n in (_num(x) for x in PCT_NUM_RE.findall(blob)) if n is not None}
            sec["money"] = [n for n in sec["numbers"] if n not in pcts]
            sec["money_basis"] = "percent-excluded (no currency marks found)"
        sec["chars"] = len(prose)          # prose only — a table is not narrative
        sec["table_cells"] = len(table_text.get(sid, []))
        sec.pop("text", None)
    out["sections"] = {k: v for k, v in p.sections.items() if re.fullmatch(r"s\d+", k)}
    return out


# --- What a reader sees ------------------------------------------------------

# Text in these is never shown to a reader; it is read only for the text the
# code would add to the page.
CODE_TAGS = {"script", "style"}
# Elements with no end tag.
VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param",
             "source", "track", "wbr", "image"}
# Text in these starts a new block, so "฿21.00" in one cell and "+55%" in the
# next are read as two figures, and a unit in one cell never attaches to a
# number in another. SVG <tspan> is inline (it renders on the same line as its
# <text>), so it does not split a number. <sup>/<sub> are footnote marks.
BLOCK_TAGS = {"address", "article", "aside", "blockquote", "br", "button", "caption", "dd", "details",
              "div", "dl", "dt", "figcaption", "figure", "footer", "form", "h1", "h2", "h3", "h4", "h5",
              "h6", "header", "hr", "legend", "li", "main", "nav", "ol", "optgroup", "option",
              "p", "pre", "section", "select", "summary", "sup", "sub", "table", "tbody", "td",
              "textarea", "tfoot", "th", "thead", "title", "tr", "ul", "svg", "text", "g",
              "foreignobject", "noscript"}
HEADING_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
# Attributes a reader sees: image alt text, hover titles, a field's shown text.
READER_ATTRS = ("alt", "title", "aria-label", "placeholder", "label")
VALUE_TAGS = {"input", "button", "option", "li", "meter", "progress", "data", "output"}
# Content from another document that R0 does not read.
EMBED_TAGS = {"iframe", "object", "embed", "frame", "frameset", "portal", "applet"}
SEP = "\n¦ "  # block boundary that no unit, sign or range pattern can cross

# Inline CSS (or a class whose rule) can remove text from view or move it off
# screen. Such text may or may not be seen, so R0 reads the page both ways.
HIDE_STYLE_RE = re.compile(
    r"display\s*:\s*none|visibility\s*:\s*(?:hidden|collapse)|opacity\s*:\s*0*(?:\.0+)?\s*(?:[;!}]|$)"
    r"|font-size\s*:\s*0*(?:\.0+)?(?:px|em|rem|pt|%)?\s*(?:[;!}]|$)|position\s*:\s*(?:absolute|fixed)"
    r"|clip(?:-path)?\s*:|text-indent\s*:|transform\s*:|color\s*:\s*transparent"
    r"|(?:^|[;{\s])(?:max-)?(?:width|height)\s*:\s*0*(?:\.0+)?(?:px|em|rem|%)?\s*(?:[;!}]|$)", re.I)
CSS_RULE_RE = re.compile(r"([^{}@]+)\{([^{}]*)\}")


class Block(NamedTuple):
    section: str
    text: str
    kind: str        # heading, toc, cell, stat, marker, mark, attr, embedded, other
    ref: str = ""    # a heading's id or a contents link's target


def hiding_classes(html: str) -> Set[str]:
    """Classes whose own rule (a single-class selector) hides or moves text."""
    out: Set[str] = set()
    for css in re.findall(r"<style[^>]*>(.*?)</style\s*>", html, re.I | re.S):
        for sel, body in CSS_RULE_RE.findall(css):
            if HIDE_STYLE_RE.search(body):
                for one in sel.split(","):
                    m = re.fullmatch(r"\s*\.([\w-]+)\s*", one)
                    if m:
                        out.add(m.group(1))
    return out


def _data_uri(value: str) -> Optional[Tuple[str, str]]:
    m = re.match(r"\s*data:([^,;]*)((?:;[^,;]*)*),(.*)", value, re.S | re.I)
    if not m:
        return None
    mime, params, body = m.group(1).lower(), m.group(2).lower(), m.group(3)
    try:
        raw = base64.b64decode(unquote(body), validate=False) if ";base64" in params else unquote(body).encode()
        return mime, raw.decode("utf8", "replace")
    except (ValueError, binascii.Error):
        return mime, ""


class VisibleText(HTMLParser):
    """Every piece of text a reader can see, block by block, with the section
    it sits in. Inline tags (<b>, <span>, <tspan>) do not split a number:
    "<b>99</b>.50" is read as 99.50, the way it renders. Text that CSS or the
    `hidden` attribute may take out of view is kept in `blocks` and left out of
    `shown`, so a check can read the page both ways."""

    def __init__(self, hiding: Optional[Set[str]] = None, depth: int = 0) -> None:
        super().__init__(convert_charrefs=True)
        self.hiding = hiding or set()
        self.depth = depth
        self.blocks: List[Block] = []
        self.shown: List[Block] = []
        self.headings: List[Tuple[int, str]] = []
        self.section = "head"
        self.code: List[str] = []       # script, style and handler text
        self.embedded: List[str] = []   # frames, objects, external scripts and styles
        self._stack: List[Tuple[str, bool, bool, bool]] = []  # tag, code, concealed, nav
        self._all: List[str] = []
        self._vis: List[str] = []
        self._kind, self._ref = "other", ""
        self._heading: Optional[List[str]] = None
        # quoted text, set aside by the language check (R0-LANG) as Step 5.5
        # sets aside a Markdown block quote: blocks inside <blockquote>, and
        # the words of each <q> (a browser draws them in quote marks)
        self.quote_blocks: Set[int] = set()
        self.inline_quotes: List[str] = []
        self._q: List[List[str]] = []

    # state
    def _in_code(self) -> bool:
        return any(c for _, c, _, _ in self._stack)

    def _concealed(self) -> bool:
        return any(h for _, _, h, _ in self._stack)

    def _in_nav(self) -> bool:
        return any(n for _, _, _, n in self._stack)

    def _flush(self) -> None:
        a = " ".join("".join(self._all).split())
        v = " ".join("".join(self._vis).split())
        self._all, self._vis = [], []
        if a:
            if any(t == "blockquote" for t, _, _, _ in self._stack):
                self.quote_blocks.add(len(self.blocks))
            self.blocks.append(Block(self.section, a, self._kind, self._ref))
        if v:
            self.shown.append(Block(self.section, v, self._kind, self._ref))

    def _add(self, text: str, kind: str, concealed: bool) -> None:
        text = " ".join(text.split())
        if not text:
            return
        self.blocks.append(Block(self.section, text, kind))
        if not concealed:
            self.shown.append(Block(self.section, text, kind))

    def _read_document(self, text: str, concealed: bool) -> None:
        """An embedded SVG or HTML document (a data: image, srcdoc) is read as
        part of the page, since the reader sees what it draws."""
        if self.depth >= 2:
            self.embedded.append("nested document")
            return
        inner = VisibleText(hiding_classes(text), self.depth + 1)
        inner.feed(text)
        inner.close()
        for b in inner.blocks:
            self._add(b.text, "embedded", concealed)
        self.code.extend(inner.code)
        self.embedded.extend(inner.embedded)

    def handle_starttag(self, tag, attrs_list):
        attrs = {k.lower(): (v or "") for k, v in attrs_list}
        in_code = self._in_code()
        concealed = self._concealed()
        style = attrs.get("style", "")
        classes = set(attrs.get("class", "").split())
        hides = ("hidden" in attrs or bool(HIDE_STYLE_RE.search(style)) or bool(classes & self.hiding)
                 or (tag == "input" and attrs.get("type", "").lower() == "hidden"))
        is_code = tag in CODE_TAGS or (tag == "template" and not ({"shadowrootmode", "shadowroot"} & set(attrs)))
        if not in_code:
            # code a reader never sees but that can write text into the page
            for k, v in attrs.items():
                if k.startswith("on") and v:
                    self.code.append(v)
            if style:
                self.code.append("x{" + style + "}")
            if tag in EMBED_TAGS:
                self.embedded.append(f"<{tag}>")
            if "srcdoc" in attrs:
                self.embedded.append(f"<{tag} srcdoc>")
                self._read_document(attrs["srcdoc"], concealed or hides)
            if tag == "script" and attrs.get("src"):
                d = _data_uri(attrs["src"])
                if d:
                    self.code.append(d[1])
                else:
                    self.embedded.append("external script " + attrs["src"][:60])
            if tag == "link" and "stylesheet" in attrs.get("rel", "").lower() and attrs.get("href"):
                d = _data_uri(attrs["href"])
                if d:
                    self.code.append(d[1])
                else:
                    self.embedded.append("external stylesheet " + attrs["href"][:60])
            for k in ("src", "href", "xlink:href", "data", "srcset", "poster"):
                d = _data_uri(attrs.get(k, "")) if attrs.get(k) else None
                if d and re.search(r"svg|html|xml", d[0]) and tag not in ("script", "link"):
                    self._read_document(d[1], concealed or hides)
            if tag == "meta" and attrs.get("http-equiv", "").lower() == "refresh":
                self.embedded.append("<meta refresh> to another page")
            if tag in ("img", "source", "image", "input", "video", "audio", "track"):
                for k in ("src", "href", "xlink:href", "srcset", "poster"):
                    v = (attrs.get(k) or "").strip()
                    if not v:
                        continue
                    if not v.lower().startswith("data:"):
                        self.embedded.append(f"<{tag} {k}> outside file {v[:60]}")
                    elif k == "srcset" and re.search(r"data:image/svg", v[5:], re.I):
                        self.embedded.append(f"<{tag} srcset> with an SVG candidate")
            if tag == "use" and attrs.get(("href" if "href" in attrs else "xlink:href"), "").strip()[:1] not in ("#", ""):
                self.embedded.append("<use> of an outside file")
        if tag in BLOCK_TAGS and not in_code:
            self._flush()
            self._kind, self._ref = "other", ""
            if tag in ("td", "dd"):
                self._kind = "cell"
            elif tag == "th":
                self._kind = "colhead"
            elif tag == "div" and classes & {"v", "value", "num", "kpi-value", "stat-value"}:
                self._kind = "stat"
            elif tag in HEADING_TAGS:
                self._kind, self._ref = "heading", attrs.get("id", "")
            elif tag in ("sup", "sub"):
                self._kind = "mark"
        aid = attrs.get("id")
        if aid and tag in ("section", "header", "footer", "main", "article", "div") and (
                re.fullmatch(r"s\d+", aid) or tag in ("section", "header", "footer")):
            self.section = aid
        if tag in HEADING_TAGS and not in_code:
            self._heading = []
        if tag == "a" and not in_code and self._in_nav() and attrs.get("href", "").startswith("#"):
            self._kind, self._ref = "toc", attrs["href"][1:]
        if not in_code:
            hidden_here = concealed or hides
            for a in READER_ATTRS:
                if attrs.get(a):
                    self._add(attrs[a], "attr", hidden_here)
            if tag in VALUE_TAGS and attrs.get("value") and attrs.get("type", "").lower() != "hidden":
                self._add(attrs["value"], "marker" if tag == "li" else "attr", hidden_here)
            if tag == "ol" and attrs.get("start"):
                self._add(attrs["start"], "marker", hidden_here)
        if tag == "q" and not in_code:
            self._q.append([])
        if tag not in VOID_TAGS:
            self._stack.append((tag, is_code, hides, tag == "nav"))

    def handle_startendtag(self, tag, attrs_list):
        self.handle_starttag(tag, attrs_list)
        if tag not in VOID_TAGS:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if not any(t == tag for t, _, _, _ in self._stack):
            return  # a stray end tag closes nothing
        in_code = self._in_code()
        if tag in BLOCK_TAGS and not in_code:
            self._flush()
            self._kind, self._ref = "other", ""
        if tag == "q" and self._q and not in_code:
            words = " ".join("".join(self._q.pop()).split())
            if words:
                self.inline_quotes.append(words)
        if tag in HEADING_TAGS and self._heading is not None and not in_code:
            self.headings.append((len(self.blocks), " ".join("".join(self._heading).split())))
            self._heading = None
        while self._stack:
            t = self._stack.pop()[0]
            if t == tag:
                break

    def handle_data(self, data):
        if self._in_code():
            self.code.append(data)
            return
        self._all.append(data)
        for buf in self._q:
            buf.append(data)
        if not self._concealed():
            self._vis.append(data)
        if self._heading is not None:
            self._heading.append(data)

    def unknown_decl(self, data):
        # <![CDATA[...]]> inside SVG is text a browser draws
        if data[:6].upper() == "CDATA[":
            self.handle_data(data[6:])

    def close(self):
        super().close()
        self._flush()


def read_page(html: str) -> VisibleText:
    v = VisibleText(hiding_classes(html))
    v.feed(html)
    v.close()
    return v


def visible_blocks(html: str) -> Tuple[List[Tuple[str, str]], List[Tuple[int, str]]]:
    v = read_page(html)
    return [(b.section, b.text) for b in v.blocks], v.headings


# Text that reaches the reader without being in the HTML as written: a script
# or an event handler that writes into the page, or CSS generated content.
SCRIPT_WRITES_RE = re.compile(
    r"innerHTML|outerHTML|innerText|outerText|textContent|document\.write|insertAdjacent(?:HTML|Text|Element)"
    r"|createTextNode|new\s+Text\b|createElement|nodeValue|document\.title|DOMParser|attachShadow"
    r"|\.(?:append|prepend|after|before|replaceChildren|replaceWith|appendChild|insertBefore|replaceChild"
    r"|setHTML(?:Unsafe)?)\s*\(|\.(?:data|value)\s*=(?!=)|\beval\s*\(|\bFunction\s*\(|\batob\s*\("
    r"|\bimport\s*\(|setTimeout\s*\(\s*['\"`]"
    r"|\[\s*['\"`][^\]]*(?:HTML|Text|inner|outer|write)[^\]]*\]"
    r"|setAttribute(?:NS)?\s*\([^,]*['\"`](?:title|alt|aria-label|value|placeholder|label|srcdoc|src|href"
    r"|style|data|start|class)['\"`]")
CSS_TEXT_PROP_RE = re.compile(
    r"(?<![\w-])(content|quotes|list-style(?:-type)?|string-set)\s*:\s*([^;}]*)|@counter-style|@import"
    r"|(?<![\w-])counter-(?:reset|set|increment)\s*:\s*[^;}]*\d", re.I)


def _css_unescape(s: str) -> str:
    s = re.sub(r"\\([0-9a-fA-F]{1,6})\s?",
               lambda m: chr(int(m.group(1), 16)) if int(m.group(1), 16) < 0x110000 else "", s)
    return re.sub(r"\\(.)", r"\1", s)


def css_text(css: str, word_rx: Sequence[Any] = ()) -> List[str]:
    """CSS that writes text a reader sees: a quoted string with a digit or a
    number word, attr(), counter() or url() in content, @counter-style, @import."""
    found: List[str] = []
    for m in CSS_TEXT_PROP_RE.finditer(css):
        if m.group(1) is None:
            found.append(m.group())
            continue
        prop, value = m.group(1).lower(), _css_unescape(m.group(2))
        strings = " ".join(a or b for a, b in re.findall(r"\"([^\"]*)\"|'([^']*)'", value))
        risky = bool(re.search(r"\d", strings)) or any(rx.search(strings) for rx in word_rx)
        if prop == "content" and re.search(r"attr\(|counters?\(|url\(", value, re.I):
            risky = True
        if risky:
            found.append(m.group()[:60])
    return found


CSS_URL_RE = re.compile(r"url\(\s*[\"']?\s*([^)\"'\s]*)", re.I)
RASTER_DATA_RE = re.compile(r"data:image/(?:png|jpe?g|gif|webp|avif)[;,]", re.I)


def css_images(css: str) -> List[str]:
    """An image pulled in by CSS (background, mask, border-image): an SVG one
    can draw any figure and an outside one is not in the file, and R0 reads
    neither. A raster data: image is a picture, like the chart snapshot."""
    out: List[str] = []
    for m in CSS_URL_RE.finditer(_css_unescape(css)):
        u = m.group(1)
        if u.startswith("#") or RASTER_DATA_RE.match(u):
            continue
        out.append("CSS url(" + u[:50] + ")")
    return out


BIDI_RE = re.compile(r"[\u202a-\u202e]|<bdo\b|unicode-bidi\s*[:=]\s*[\"']?\s*(?:bidi-|isolate-)?override", re.I)


def bidi_overrides(html: str) -> List[str]:
    """Bidi override characters, <bdo> and unicode-bidi overrides draw digits
    in reverse: the HTML says 12.4 and the reader sees 4.21."""
    import html as _h
    text = _css_unescape(_h.unescape(html))
    return sorted({repr(m.group())[:40] for m in BIDI_RE.finditer(text)})


def hidden_channels(html: str, vp=None) -> List[str]:
    v = read_page(html)
    code = "\n".join(v.code)
    found = sorted({m.group()[:40] for m in SCRIPT_WRITES_RE.finditer(code)})
    words = (vp.THAI_WORD_NUMBER, vp.EN_WORD_NUMBER) if vp is not None else ()
    found += css_text(code, words)
    return found


def embedded_content(html: str) -> List[str]:
    return list(dict.fromkeys(read_page(html).embedded))


# --- Sources a reader can follow ----------------------------------------------

SOURCES_HEAD_RE = re.compile(r"source|แหล่งข้อมูล|แหล่งที่มา|ที่มาของข้อมูล|อ้างอิง|references", re.I)
# A block that is only a sources label (<strong>Sources</strong>, a table
# header, an <h5>), read as a heading.
SOURCES_LABEL_RE = re.compile(
    r"^\s*(?:data\s+)?(?:sources?|references|แหล่ง(?:ที่มา|ข้อมูล)|ที่มา(?:ของข้อมูล)?|อ้างอิง)"
    r"(?:\s*(?:&|and|และ)\s*(?:dates?|วันที่))?\s*[:：—–-]?\s*$", re.I)
SOURCES_LINE_RE = re.compile(r"^\s*(?:data\s+)?sources?\s*[:：—–-]|^\s*(?:แหล่ง(?:ที่มา|ข้อมูล)|ที่มา)\s*[:：—–-]",
                             re.I)
# A citation a reader could go and open: a link or domain, or a named document
# or data provider. "my own memory" is none of these.
TRACEABLE_RE = re.compile(
    r"https?://|\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|net|org|co\.th|or\.th|go\.th|in\.th|ac\.th|th|io|gov|ai|"
    r"co|info|biz|asia|jp|cn|hk|sg|uk|de|fr|au|ca|us)\b"
    r"|\b56-1\b|one report|annual report|รายงานประจำปี|แบบ\s*56|งบการเงิน|financial statements?|\b10-[KQ]\b|\b20-F\b"
    r"|\bfilings?\b|results? release|earnings release|press release|investor presentation|opportunity day"
    r"|investor relations|\bIR\b|ข่าวแจ้งตลาด|ตลาดหลักทรัพย์|\bSET\b|ก\.ล\.ต\.?|\bSEC\b|MD&A|คำอธิบายและการวิเคราะห์"
    r"|bloomberg|refinitiv|factset|capital iq|yfinance|yahoo|stockanalysis|settrade|tradingview|morningstar|"
    r"consensus|บทวิเคราะห์|research note", re.I)
# A source that is the writer's (or a model's) own head is not a source. Read
# across the whole report, not only the sources block.
UNSOURCED_RE = re.compile(
    r"\b(?:my|our|own)\s+(?:own\s+)?(?:memory|knowledge|recollection|experience)\b|\bfrom (?:my |our )?memory\b"
    r"|\bas (?:I|we) recall\b|\b(?:I|we) (?:recall|remember(?:ed)?)\b|\bwhat (?:I|we) remember\b|\brecollection\b"
    r"|\bmemori[sz]ed\b|training (?:data|knowledge)|model knowledge|general knowledge|common knowledge"
    r"|\b(?:model|claude|chat\s*gpt|gpt|llm|ai)(?:'s)?\s+(?:own\s+)?(?:training|knowledge|memory)\b"
    r"|ความจำ|จำได้|จำมา|ความรู้ทั่วไป|ความรู้(?:ของ)?(?:ผม|ฉัน|เรา|ตัวเอง)|ประสบการณ์ส่วนตัว|ตามที่ทราบ", re.I)
# An AI chat tool is not a source, even when it has a domain.
AI_SOURCE_RE = re.compile(r"chat\s*gpt|openai|\bclaude\b|anthropic|\bgemini\b|copilot|perplexity|\bLLMs?\b"
                          r"|language model|\bAI\s+(?:model|tool|chat|assistant)", re.I)


def sources_text(page: "VisibleText") -> str:
    """The text of the sources block: everything under a heading or a label
    block that names sources, up to the next heading, plus any paragraph that
    opens 'Sources:'."""
    blocks = page.blocks
    parts: List[str] = []
    marks = list(page.headings)
    marks += [(i + 1, b.text) for i, b in enumerate(blocks) if b.kind != "heading" and SOURCES_LABEL_RE.match(b.text)]
    marks.sort()
    for n, (start, head) in enumerate(marks):
        if SOURCES_HEAD_RE.search(head):
            # the next mark's own text is the block just before it
            end = marks[n + 1][0] - 1 if n + 1 < len(marks) else len(blocks)
            parts.extend(b.text for b in blocks[start:end] if b.text != head)
    parts.extend(b.text for b in blocks if SOURCES_LINE_RE.search(b.text))
    return SEP.join(dict.fromkeys(parts))


# --- R0-BIND: every figure in the HTML is a claim in the Step 5.5 pack ---------

VALIDATOR_ENV = "MIDAS_VALIDATE_PACK"
_HERE = Path(__file__).resolve().parent
BUNDLED_VALIDATORS = (_HERE.parent.parent / "pipeline" / "report-storytelling" / "scripts" / "validate_pack.py",
                      _HERE.parent.parent / "report-storytelling" / "scripts" / "validate_pack.py")
BUNDLED_TEMPLATES = (_HERE.parent.parent / "pipeline" / "bf-report" / "references" / "report_template.html",
                     _HERE.parent.parent / "bf-report" / "references" / "report_template.html")


def _load_route():
    """midas_route.py, vendored beside this script (an installed skill gets
    only its own folder; scripts/run-tests.sh keeps the copies identical)."""
    spec = importlib.util.spec_from_file_location("midas_route_sg", _HERE / "midas_route.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


LANG_KINDS = ("heading", "toc", "cell", "colhead", "stat", "mark", "other", "attr", "embedded")


def language_findings(html: str, page: "VisibleText", manifest: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """R0-LANG: one declared language, and the page written in it."""
    if not (_HERE / "midas_route.py").is_file():
        return [_finding("high", "LANG_NOT_CHECKED",
                         "midas_route.py is not beside read_report.py, so the report's language was not "
                         "checked; reinstall stock-grill whole")]
    mr = _load_route()
    out: List[Dict[str, Any]] = []
    lang = mr.html_lang(html)
    if lang is None or lang == "":
        out.append(_finding("high", "LANG_MISSING",
                            "the page does not say its language: <html lang> is missing or empty. bf-report "
                            "sets it from route.json (th or en)"))
    elif lang not in mr.LANGUAGES:
        out.append(_finding("high", "LANG_UNSUPPORTED",
                            f"<html lang=\"{lang}\"> is not one of {list(mr.LANGUAGES)}", {"lang": lang}))
    else:
        # Judged by heading, as Step 5.5 judges report-ready.md, so an English
        # sub-section cannot hide inside a long Thai section.
        sections: Dict[str, List[str]] = {}
        heading = ""
        for i, b in enumerate(page.blocks):
            if b.kind == "heading":
                heading = b.text[:40]
            if b.kind not in LANG_KINDS:
                continue
            # a '>' the page itself starts a line with is text, not a quote mark
            text = re.sub(r"^\s*>+", " ", b.text)
            if i in page.quote_blocks:
                text = "> " + text
            else:
                for q in page.inline_quotes:
                    if q in text:
                        text = text.replace(q, "\n> " + q + "\n", 1)
            sections.setdefault(f"{b.section} {heading}".strip(), []).append(text)
        errs = mr.language_errors([(k, "\n".join(v)) for k, v in sections.items()], lang, "page",
                                  markup=False)
        if errs:
            out.append(_finding("high", "LANG_PROSE",
                                f"the page says lang=\"{lang}\" but its prose is not written in it; a report "
                                f"is written in the one language the user asked for", errs[:8]))
    if manifest is not None:
        want = manifest.get("language")
        if want in mr.LANGUAGES and lang in mr.LANGUAGES and lang != want:
            out.append(_finding("high", "LANG_MANIFEST",
                                f"the page is lang=\"{lang}\" but the Step 5.5 pack is '{want}'",
                                {"page": lang, "manifest": want}))
    return out


def find_validator(explicit: Optional[str]) -> Optional[Path]:
    """report-storytelling's validate_pack.py: the one place the reading rules
    (what counts as a number, a unit, a percent, a word number) are defined, so
    Step 5.5 and Step 7 can never disagree about what a reader sees. The copy
    in this repository comes before the environment variable, so a stray
    variable cannot swap in a validator that passes everything."""
    for c in (explicit, *BUNDLED_VALIDATORS, os.environ.get(VALIDATOR_ENV)):
        if c and Path(c).is_file():
            return Path(c)
    return None


def is_bundled(path: Optional[Path]) -> bool:
    return path is not None and any(path.resolve() == b.resolve() for b in BUNDLED_VALIDATORS if b.is_file())


def load_validator(path: Path):
    spec = importlib.util.spec_from_file_location("midas_validate_pack", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    for name in ("validate", "manuscript_numbers", "matches", "claim_targets", "reader_text",
                 "THAI_WORD_NUMBER", "EN_WORD_NUMBER"):
        if not hasattr(mod, name):
            raise ImportError(f"{path} has no {name}; it is not report-storytelling's schema 1.1 validator")
    return mod


def boilerplate(template_html: str) -> Dict[Tuple[str, str, str], int]:
    """Fixed text of the bf-report template that carries a figure: the
    contents list, subsection headings, sensitivity-grid steps, the 100%
    probability totals and the horizon columns. A report keeps these verbatim,
    so they are read as template, not as figures to bind. Each is keyed by
    section, kind of element and exact text, and counted: the same text in
    another section, in another kind of element (a <p> where the template
    has a column head), a second time, or changed by a character, is bound
    like any other. Data cells and stat values are never template."""
    page = read_page(template_html)
    out: Dict[Tuple[str, str, str], int] = {}
    for b in page.blocks:
        if re.search(r"\d", b.text) and not re.search(r"[\[\]]", b.text) and b.kind not in ("cell", "stat"):
            out[(b.section, b.kind, b.text)] = out.get((b.section, b.kind, b.text), 0) + 1
    return out


def check_targets(manifest: Dict[str, Any], claims: Dict[str, Dict[str, Any]], vp) -> Tuple[List[float], List[float]]:
    """A check's expected result is a figure Step 5.5 has already proved from
    its claims (the probabilities sum to 100%, the upside is 25.4%), so the
    report may print it."""
    plain: List[float] = []
    percent: List[float] = []
    pct_units = getattr(vp, "PERCENT_UNITS", set())
    of_units = getattr(vp, "PERCENT_OF_UNITS", set())
    for c in manifest.get("checks", []) or []:
        if not isinstance(c, dict) or not isinstance(c.get("expected"), (int, float)) or isinstance(c.get("expected"), bool):
            continue
        x = float(c["expected"])
        ids: List[str] = []
        for v in (c.get("input_claims") or {}).values():
            ids.extend(v if isinstance(v, list) else [v])
        units = {str(claims.get(i, {}).get("unit", "")).strip().lower() for i in ids if isinstance(i, str)}
        if c.get("kind") in ("pct_change", "spread_pp") or (units and units <= pct_units):
            percent.append(x)
        elif units and units <= of_units:
            plain.append(x)
            percent.append(x * 100)
        else:
            plain.append(x)
    return plain, percent


def _context(text: str, pos: int, width: int = 40) -> str:
    return text[max(0, pos - width):pos + width].replace(SEP, " | ").strip()


NUMBERING_UNIT_RE = re.compile(
    r"\s*(?:%|×|x\b|เท่า|baht|บาท|thb|฿|\$|pp\b|bps|ล้าน|million|bn\b|m\b|times|per\b|ต่อ)", re.I)


def _numbering(b: Block, sections: Set[str], heading_ids: Set[str]) -> str:
    """The section number a heading or a contents link opens with ("1.1",
    "7"). Only a number the page's own structure backs counts: a heading's id
    names the section it sits in (s7-2 inside s7), a contents link points at a
    section or heading that exists, a heading with no id opens with its own
    section's number. A subsection part above 20, or a unit after the number
    (45% upside, 4.99 baht), makes it a figure, not a section number."""
    if b.kind not in ("heading", "toc"):
        return ""
    m = re.fullmatch(r"s(\d+)(?:-(\d+))?", b.ref or "")
    if m:
        if b.kind == "heading" and b.section != f"s{m.group(1)}":
            return ""
        if b.kind == "toc" and b.ref not in sections and b.ref not in heading_ids:
            return ""
        if m.group(2) and int(m.group(2)) > 20:
            return ""
        num = m.group(1) + (f".{m.group(2)}" if m.group(2) else "")
    else:
        sm = re.fullmatch(r"s(\d+)", b.section)
        lead = re.match(r"(\d+)(?:\.(\d{1,2}))?(?![\d.,])", b.text)
        if b.kind != "heading" or not sm or not lead or lead.group(1) != sm.group(1):
            return ""
        if lead.group(2) and int(lead.group(2)) > 20:
            return ""
        num = lead.group()
    if not re.match(re.escape(num) + r"(?![\d.,])", b.text) or NUMBERING_UNIT_RE.match(b.text, len(num)):
        return ""
    return num


def _unbound(blocks: List[Block], vp, plain: List[float], percent: List[float],
             skip: Dict[Tuple[str, str, str], int], reading: str) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    by_section: Dict[str, List[str]] = {}
    left = dict(skip)  # each piece of template text is used once
    sections = {b.section for b in blocks}
    heading_ids = {b.ref for b in blocks if b.kind == "heading" and b.ref}
    for b in blocks:
        key = (b.section, b.kind, b.text)
        if left.get(key, 0) > 0:
            left[key] -= 1
            continue
        text = b.text
        num = _numbering(b, sections, heading_ids)
        if num:
            text = " " * len(num) + text[len(num):]
        by_section.setdefault(b.section, []).append(text)
        # A table cell or stat value that is only a small whole number ("11") is
        # data; the general rule skips 0-12 because in prose they count things.
        if b.kind in ("cell", "stat", "marker"):
            core = vp.reader_text(text).strip()
            if re.fullmatch(r"[+]?\d{1,2}", core) and int(core) <= 12 and not any(vp.matches(int(core), core, x) for x in plain):
                out.append({"section": b.section, "number": core, "context": core, "reading": reading})
    for sec, texts in by_section.items():
        text = SEP.join(texts)
        shown = vp.reader_text(text)
        for lit, value, pos, is_pct in vp.manuscript_numbers(text):
            pool = percent if is_pct else plain
            if not any(vp.matches(value, lit, x) for x in pool):
                out.append({"section": sec, "number": lit + ("%" if is_pct else ""),
                            "context": _context(shown, pos), "reading": reading})
    return out


def _readings(page: "VisibleText") -> List[Tuple[str, List[Block]]]:
    if [b.text for b in page.shown] == [b.text for b in page.blocks]:
        return [("as written", page.blocks)]
    # CSS or the `hidden` attribute may take some text out of view: read the
    # page with it and without it, since either is what some reader sees
    return [("as written", page.blocks), ("with hidden text left out", page.shown)]


def bind(html: str, manifest: Dict[str, Any], manifest_dir: Path, vp,
         skip: Optional[Dict[Tuple[str, str, str], int]] = None) -> List[Dict[str, Any]]:
    """R0-BIND. The pack must still pass Step 5.5, it must be this company's
    pack, and every number and word-number a reader sees must be one of its
    claims at the precision printed."""
    F: List[Dict[str, Any]] = []
    errs = vp.validate(manifest, manifest_dir)
    if errs:
        F.append(_finding("high", "MANIFEST_INVALID",
                          f"the Step 5.5 content pack no longer passes validate_pack.py ({len(errs)} error(s)); "
                          f"numbers cannot be bound to a pack that fails its own gate", errs[:6]))
    claims = {c["id"]: c for c in manifest.get("claims", []) if isinstance(c, dict) and "id" in c}
    page = read_page(html)
    head = vp.reader_text(" ".join(b.text for b in page.blocks
                                   if b.section in ("head", "header") or b.kind == "heading"))
    ticker = str(manifest.get("ticker", "")).strip().split(".")[0]
    if ticker and not re.search(r"(?<![A-Za-z0-9])" + re.escape(ticker) + r"(?![A-Za-z0-9])", head):
        F.append(_finding("high", "MANIFEST_MISMATCH",
                          f"the manifest is for {ticker!r} but the report's title, header and headings never "
                          f"name that ticker; this is another company's evidence pack", {"ticker": ticker}))
    plain, percent = vp.claim_targets(claims)
    more_plain, more_percent = check_targets(manifest, claims, vp)
    plain, percent = plain + more_plain, percent + more_percent
    unbound: List[Dict[str, Any]] = []
    seen: Set[Tuple[str, str]] = set()
    for reading, blocks in _readings(page):
        for item in _unbound(blocks, vp, plain, percent, skip or {}, reading):
            key = (item["section"], item["number"])
            if key not in seen:
                seen.add(key)
                unbound.append(item)
    if unbound:
        F.append(_finding("high", "NUMBER_UNBOUND",
                          f"{len(unbound)} figure(s) in the report match no claim in the Step 5.5 manifest "
                          f"at the precision printed. bf-report renders the evidence pack; it does not add "
                          f"figures. Add each figure upstream as a claim, re-run Step 5.5, then re-render",
                          unbound[:12]))
    return F


def word_numbers(html: str, vp) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    seen: Set[Tuple[str, str]] = set()
    for _, blocks in _readings(read_page(html)):
        for b in blocks:
            folded = vp.reader_text(b.text)
            for rx in (vp.THAI_WORD_NUMBER, vp.EN_WORD_NUMBER):
                for m in rx.finditer(folded):
                    if (b.section, m.group()) not in seen:
                        seen.add((b.section, m.group()))
                        out.append({"section": b.section, "words": m.group(), "context": _context(folded, m.start())})
    return out


# --- R0 checks --------------------------------------------------------------

def _finding(sev: str, code: str, msg: str, evidence: Any = None) -> Dict[str, Any]:
    f = {"severity": sev, "code": code, "message": msg}
    if evidence is not None:
        f["evidence"] = evidence
    return f


def check(html: str, ex: Dict[str, Any], tol_pct: float, vp=None,
          manifest: Optional[Dict[str, Any]] = None, manifest_dir: Optional[Path] = None,
          strict: bool = False, skip: Optional[Dict[Tuple[str, str, str], int]] = None,
          validator_path: Optional[Path] = None,
          template_path: Optional[Path] = None) -> List[Dict[str, Any]]:
    F: List[Dict[str, Any]] = []
    page = read_page(html)

    # 0. R0-BIND and numbers in words
    if vp is not None and validator_path is not None and not is_bundled(validator_path):
        F.append(_finding("high" if strict else "medium", "VALIDATOR_EXTERNAL",
                          f"the reading rules came from {validator_path}, not from this repository's "
                          f"report-storytelling; a different validator can pass anything",
                          {"validator": str(validator_path)}))
    if manifest is not None and template_path is not None and not any(
            template_path.resolve() == t.resolve() for t in BUNDLED_TEMPLATES if t.is_file()):
        F.append(_finding("high" if strict else "medium", "TEMPLATE_EXTERNAL",
                          f"the template's fixed text came from {template_path}, not from this repository's "
                          f"bf-report; any text in that file would pass as template",
                          {"template": str(template_path)}))
    if manifest is not None and vp is not None:
        F.extend(bind(html, manifest, manifest_dir or Path("."), vp, skip))
    elif strict:
        F.append(_finding("high", "BIND_NOT_RUN",
                          "no Step 5.5 manifest was given, so no figure in the report was checked "
                          "against the evidence pack (pass --manifest <report-manifest.json>)"))
    F.extend(language_findings(html, page, manifest))
    channels = hidden_channels(html, vp)
    if channels:
        F.append(_finding("high", "TEXT_OUTSIDE_HTML",
                          "a script or CSS rule adds text to the page that is not in the HTML as written, so "
                          "R0 cannot read it. bf-report writes every figure into the HTML itself", channels[:8]))
    bidi = bidi_overrides(html)
    if bidi:
        F.append(_finding("high", "BIDI_OVERRIDE",
                          "a bidi override draws text in reverse, so the digits a reader sees are not the "
                          "ones in the HTML. bf-report never needs one", bidi[:8]))
    embedded = list(dict.fromkeys(page.embedded + css_images("\n".join(page.code))))
    if embedded:
        F.append(_finding("high", "EMBEDDED_CONTENT",
                          "the report pulls in content R0 cannot read (a frame, an object, an outside script "
                          "or stylesheet, an outside or SVG image). A BF-Report is one self-contained file; "
                          "pictures are raster data: URIs",
                          embedded[:8]))
    if vp is not None:
        words = word_numbers(html, vp)
        if words:
            F.append(_finding("high", "WORD_NUMBER",
                              f"{len(words)} figure(s) written in words; a number in words cannot be "
                              f"checked against anything. Write digits and bind a claim", words[:12]))
    else:
        F.append(_finding("low", "WORDS_NOT_CHECKED",
                          "report-storytelling's validate_pack.py was not found, so numbers written "
                          f"in words were not checked (set {VALIDATOR_ENV} or pass --validator)"))

    # 1. unfilled template
    if ex.get("fill_markers"):
        F.append(_finding("high", "UNFILLED",
                          f"{ex['fill_markers']} <!-- FILL --> marker(s) left in the document",
                          None))
    ph = [p for p in ex["placeholders"] if re.search(r"\[(฿|\$)?0|placeholder|TICKER|date\]", p, re.I)]
    if ph:
        F.append(_finding("high", "PLACEHOLDER",
                          "template placeholders still present — the report was not fully filled",
                          ph[:8]))

    # 2. missing sections
    missing = [s for s in SECTION_NAMES if s not in ex["sections_found"]]
    if missing:
        F.append(_finding("medium", "SECTION_MISSING",
                          "expected section(s) absent: " +
                          ", ".join(f"§{s[1:]} {SECTION_NAMES[s]}" for s in missing)))

    # 3. broken internal links
    broken = [l for l in ex["internal_links"] if l not in ex["anchors"]]
    if broken:
        F.append(_finding("medium", "LINK_BROKEN",
                          "cross-reference(s) point at anchors that do not exist", broken))

    # 4. current price consistent across sections
    prices: List[Tuple[str, float]] = []
    for st in ex["stats"]:
        if is_price_label(st.get("label", ""), card=True):
            v = _num(st.get("value", ""))
            if v:
                prices.append((st.get("section", "?"), v))
    for t in ex["tables"]:  # a label cell and the value cell after it
        for row in t["rows"]:
            for i, cell in enumerate(row[:-1]):
                if is_price_label(cell, card=True):
                    j = i + 1
                    if re.fullmatch(r"\s*(?:THB|฿|บาท|baht|USD|\$)\s*", row[j], re.I) and j + 1 < len(row):
                        j += 1  # Current price | THB | 13.40
                    v = _num(row[j])
                    if v and "%" not in row[j]:
                        prices.append((t["section"], v))
    for t in ex["tables"]:  # a two-row table: the label in the header, the value under it
        rows = t["rows"]
        if len(rows) == 2:
            for j, cell in enumerate(rows[0]):
                if j < len(rows[1]) and is_price_label(cell):
                    v = _num(rows[1][j])
                    if v and "%" not in rows[1][j]:
                        prices.append((t["section"], v))
    blocks = page.blocks
    for i, b in enumerate(blocks[:-1]):  # <dt>Current price</dt><dd>13.40</dd>
        nxt = blocks[i + 1]
        if b.kind == "stat" and nxt.section == b.section and is_price_label(nxt.text, card=True):
            v = _num(b.text)  # a card in any class: the value, then its label
            if v and "%" not in b.text:
                prices.append((b.section, v))
            continue
        if b.kind in ("other", "colhead") and nxt.kind == "cell" and nxt.section == b.section \
                and is_price_label(b.text, card=True) and "%" not in nxt.text:
            v = _num(nxt.text)
            if v:
                prices.append((b.section, v))
    for b in page.blocks:  # prose: "ราคาหุ้นวันนี้ 16.80 บาท", "the current price of ฿13.40"
        prices.extend((b.section, v) for v in prose_prices(b.text))
    if len(prices) > 1:
        lo, hi = min(p[1] for p in prices), max(p[1] for p in prices)
        if lo and (hi - lo) / lo * 100 > tol_pct:
            F.append(_finding("high", "PRICE_DISAGREE",
                              f"'current price' differs by {(hi-lo)/lo*100:.1f}% between sections "
                              f"(>{tol_pct}%) — the sections were built from different data pulls",
                              [{"section": s, "value": v} for s, v in prices]))

    # 5. fair value present and scenario targets anchored to it
    fvs = [( st.get("section","?"), _num(st.get("value",""))) for st in ex["stats"]
           if FV_LABEL_RE.search(st.get("label",""))]
    fvs = [(s, v) for s, v in fvs if v]
    if not fvs:
        F.append(_finding("medium", "FV_NOT_FOUND",
                          "no 'fair value' stat card found — §3's headline number could not be "
                          "located, so scenario targets cannot be checked against it"))
    else:
        fv = fvs[0][1]
        s6 = ex["sections"].get("s6", {})
        basis = s6.get("money_basis", "")
        tgts = [n for n in s6.get("money", []) if fv and 0.2 * fv < n < 5 * fv]
        if tgts:
            hi = max(tgts)
            if hi > fv * 1.6:
                sev = "medium" if basis == "currency-marked" else "low"
                F.append(_finding(sev, "TARGET_UNANCHORED",
                                  f"§6 contains a target ({hi:,.2f}) more than 60% above the §3 "
                                  f"fair value ({fv:,.2f}). A bull case may legitimately exceed "
                                  f"fair value, but the report must say which driver changes to "
                                  f"get there — check that it does"
                                  + ("" if basis == "currency-marked" else
                                     f" [low confidence: {basis}]"),
                                  {"fair_value": fv, "highest_target": hi, "basis": basis}))

    # 6. scenario probabilities
    probs: List[float] = []
    for t in ex["tables"]:
        if t["section"] != "s6":
            continue
        rows = t["rows"]
        if not rows:
            continue
        header = [c.lower() for c in rows[0]]
        pcol = next((i for i, c in enumerate(header) if PROB_LABEL_RE.search(c)), None)
        if pcol is None:
            continue
        for r in rows[1:]:
            if pcol < len(r) and SCENARIO_RE.search(" ".join(r)):
                m = PCT_RE.search(r[pcol])
                if m:
                    probs.append(float(m.group(1)))
    if probs:
        total = sum(probs)
        if abs(total - 100) > 1.0:
            F.append(_finding("high", "PROB_SUM",
                              f"scenario probabilities sum to {total:.0f}%, not 100%", probs))
        if len(probs) == 3 and max(probs) < 50:
            F.append(_finding("medium", "PROB_NO_VIEW",
                              f"no scenario carries >=50% ({probs}) — investment-synthesis's own "
                              f"rule says a near-even split means there is no real view"))
    elif "s6" in ex["sections_found"]:
        F.append(_finding("low", "PROB_NOT_FOUND",
                          "could not find scenario probabilities in §6 — check they are stated"))

    # 7. sources / as-of in the appendix
    tail = html[-14000:].lower()
    if not re.search(r"source|แหล่งข้อมูล|data source", tail):
        F.append(_finding("medium", "NO_SOURCES",
                          "no sources section found near the end — every figure should be "
                          "traceable to where it came from"))
    else:
        src = sources_text(page)
        ai = AI_SOURCE_RE.search(src)
        if ai:
            F.append(_finding("high", "SOURCE_NOT_DOCUMENT",
                              f"the sources block cites {ai.group()!r}; an AI tool is not a source a reader "
                              f"can check", src[:300]))
        if src and not TRACEABLE_RE.search(src):
            F.append(_finding("high", "SOURCES_UNTRACEABLE",
                              "the sources block names no link, filing, company document or data "
                              "provider, so no figure can be traced back", src[:300]))
        elif not src:
            F.append(_finding("medium", "SOURCES_UNREAD",
                              "the word 'source' appears near the end but no sources heading or "
                              "'Sources:' paragraph was found to read"))
    whole = SEP.join(b.text for b in page.blocks)
    bad = UNSOURCED_RE.search(whole)
    if bad:
        F.append(_finding("high", "SOURCE_NOT_DOCUMENT",
                          f"the report cites {bad.group()!r}; memory or general knowledge is not a source "
                          f"a reader can check", _context(whole, bad.start(), 80)))
    if not re.search(r"as of|as-of|ณ วันที่|ข้อมูล ณ", html, re.I):
        F.append(_finding("medium", "NO_ASOF",
                          "no as-of date found — a report without one cannot be judged stale"))

    # 8. fallback-sourced data acknowledged
    if re.search(r"\bFALLBACK\b", html):
        F.append(_finding("low", "FALLBACK_PRESENT",
                          "the report contains FALLBACK-tagged figures — confirm the flag is "
                          "explained to the reader, not just printed"))

    # 9. disclaimer
    if not re.search(r"not financial advice|ไม่ใช่คำแนะนำ", html, re.I):
        F.append(_finding("high", "NO_DISCLAIMER",
                          "the not-financial-advice disclaimer is missing"))

    # 10. thin sections
    for sid in ex["sections_found"]:
        n = ex["sections"][sid].get("chars", 0)
        if n < 200:
            F.append(_finding("low", "SECTION_THIN",
                              f"§{sid[1:]} {SECTION_NAMES.get(sid,'')} has only {n} characters "
                              f"of prose — likely a stub"))
    return F


def render(ex: Dict[str, Any], findings: List[Dict[str, Any]], bound: bool = False) -> str:
    L = [f"# R0 — internal consistency: {ex['title'] or '(untitled report)'}", ""]
    L.append("R0-BIND: every figure checked against the Step 5.5 manifest" if bound else
             "R0-BIND: not run (no --manifest) — figures were not checked against the evidence pack")
    L.append(f"sections found: {', '.join('§'+s[1:] for s in ex['sections_found']) or 'none'}")
    L.append(f"stat cards: {len(ex['stats'])} · tables: {len(ex['tables'])} · "
             f"internal links: {len(ex['internal_links'])}")
    L.append("")
    if not findings:
        L.append("No internal inconsistencies found. The report does not contradict itself —")
        L.append("which says nothing yet about whether it is right. Proceed to R1.")
        return "\n".join(L)
    order = {"high": 0, "medium": 1, "low": 2}
    for f in sorted(findings, key=lambda x: order.get(x["severity"], 3)):
        L.append(f"[{f['severity'].upper():6}] {f['code']}")
        L.append(f"         {f['message']}")
        if f.get("evidence"):
            ev = json.dumps(f["evidence"], ensure_ascii=False)
            L.append(f"         evidence: {ev[:300]}")
        L.append("")
    hi = sum(1 for f in findings if f["severity"] == "high")
    L.append(f"{len(findings)} finding(s), {hi} high.")
    if hi:
        L.append("Resolve the high findings before R1 — arguing about a thesis built on numbers")
        L.append("that disagree with each other wastes the argument.")
    return "\n".join(L)


def main() -> int:
    p = argparse.ArgumentParser(description="Read a BF-Report and run the R0 consistency pass")
    p.add_argument("report", help="Path to the BF-Report .html")
    p.add_argument("--extract", action="store_true", help="Emit the structured extract instead of checks")
    p.add_argument("--json", action="store_true", help="Emit findings as JSON")
    p.add_argument("--tolerance", type=float, default=1.0,
                   help="Percent disagreement allowed between repeated figures (default 1.0)")
    p.add_argument("--manifest", default=None,
                   help="Step 5.5 report-manifest.json; turns on R0-BIND (every figure must be a claim)")
    p.add_argument("--strict", action="store_true",
                   help="Pipeline mode: a missing --manifest is a high finding")
    p.add_argument("--validator", default=None,
                   help="Path to report-storytelling's validate_pack.py (found automatically in the plugin)")
    p.add_argument("--template", default=None,
                   help="bf-report's report_template.html; its fixed text (contents, headings, grid steps) is "
                        "not bound (found automatically in the plugin)")
    p.add_argument("--out", default=None)
    args = p.parse_args()

    try:
        with open(args.report, encoding="utf-8", errors="replace") as f:
            html = f.read()
    except OSError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2

    vpath = find_validator(args.validator)
    if args.validator and (vpath is None or Path(args.validator).resolve() != vpath.resolve()):
        print(f"ERROR: --validator {args.validator} not found", file=sys.stderr)
        return 2
    vp = None
    if vpath is not None:
        try:
            vp = load_validator(vpath)
        except Exception as e:  # a broken validator must not pass silently
            print(f"ERROR: cannot load {vpath}: {e}", file=sys.stderr)
            return 2
    manifest = None
    if args.manifest:
        if vp is None:
            print("ERROR: --manifest needs report-storytelling's validate_pack.py "
                  f"(set {VALIDATOR_ENV} or pass --validator)", file=sys.stderr)
            return 2
        try:
            manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            print(f"ERROR: cannot read manifest: {e}", file=sys.stderr)
            return 2
        if not isinstance(manifest, dict):
            print("ERROR: manifest is not a JSON object", file=sys.stderr)
            return 2

    skip: Dict[Tuple[str, str, str], int] = {}
    tpath = Path(args.template) if args.template else next((t for t in BUNDLED_TEMPLATES if t.is_file()), None)
    if args.template and not (tpath and tpath.is_file()):
        print(f"ERROR: --template {args.template} not found", file=sys.stderr)
        return 2
    if manifest is not None and tpath is not None:
        skip = boilerplate(tpath.read_text(encoding="utf-8", errors="replace"))

    ex = extract(html)
    if args.extract:
        payload = ex
    else:
        findings = check(html, ex, args.tolerance, vp=vp, manifest=manifest,
                         manifest_dir=Path(args.manifest).resolve().parent if args.manifest else None,
                         strict=args.strict, skip=skip, validator_path=vpath,
                         template_path=tpath if (manifest is not None and args.template) else None)
        payload = {"report": args.report, "title": ex["title"],
                   "sections_found": ex["sections_found"],
                   "bind": {"ran": manifest is not None, "manifest": args.manifest,
                            "validator": str(vpath) if vpath else None,
                            "template": str(tpath) if (manifest is not None and tpath) else None},
                   "findings": findings}

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)

    if args.extract or args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print(render(ex, payload["findings"], payload["bind"]["ran"]))
    return 0 if (args.extract or not payload.get("findings")) else 1


if __name__ == "__main__":
    sys.exit(main())
