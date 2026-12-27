"""Phase 1: the research lines stay apart (check_routing.py) and the shared run
contract midas_route.py reads languages the same way everywhere."""
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
CHECK = REPO / "scripts" / "check_routing.py"
ROUTE_SRC = REPO / "skills" / "pipeline" / "report-storytelling" / "scripts" / "midas_route.py"

spec = importlib.util.spec_from_file_location("midas_route_t", ROUTE_SRC)
mr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mr)

FILES = ("scripts/check_routing.py", "skills/midas/SKILL.md", "skills/midas/references/lines.json",
         "skills/pipeline/both-stock-analysis/SKILL.md", "skills/compounder/future-compounder/SKILL.md",
         "skills/pipeline/report-storytelling/scripts/midas_route.py",
         "skills/compounder/future-compounder/scripts/midas_route.py",
         "skills/stock-grill/scripts/midas_route.py",
         "skills/compounder/compounder-bf-report/scripts/midas_route.py",
         "skills/compounder/compounder-accumulation-plan/SKILL.md",
         "skills/quality-equity-research/SKILL.md",
         "skills/quality-equity-research/scripts/midas_route.py",
         "skills/compounder/compounder-grill/SKILL.md",
         "skills/compounder/compounder-grill/references/strengths-weaknesses.md",
         "skills/pipeline/investment-synthesis/SKILL.md",
         "skills/pipeline/investment-synthesis/references/strengths-weaknesses.md",
         "skills/quality-equity-research/references/strengths-weaknesses.md",
         "skills/pipeline/investment-synthesis/scripts/strengths_weaknesses.py",
         "skills/compounder/future-compounder/scripts/strengths_weaknesses.py",
         "skills/quality-equity-research/scripts/strengths_weaknesses.py")

SW_SCRIPTS = FILES[-3:]

SW_SKILLS = ("skills/compounder/compounder-grill", "skills/pipeline/investment-synthesis",
             "skills/quality-equity-research")


@pytest.fixture
def repo(tmp_path):
    for rel in FILES:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REPO / rel, tmp_path / rel)
    return tmp_path


def run(root):
    out = subprocess.run([sys.executable, "-I", str(root / "scripts/check_routing.py"), str(root)],
                         capture_output=True, text=True)
    return out.returncode, out.stdout


def edit(root, rel, old, new):
    p = root / rel
    s = p.read_text(encoding="utf-8")
    assert old in s, old
    p.write_text(s.replace(old, new, 1), encoding="utf-8")


def test_repo_passes():
    rc, out = run(REPO)
    assert rc == 0, out


def test_copy_passes(repo):
    assert run(repo)[0] == 0


@pytest.mark.parametrize("phrase", ["fair value", "target price", "is it cheap", "DCF"])
def test_compounder_description_cannot_claim_valuation(repo, phrase):
    edit(repo, "skills/compounder/future-compounder/SKILL.md", "Use when the question",
         f"Gives a {phrase} too. Use when the question")
    rc, out = run(repo)
    assert rc == 1 and "RT1 future-compounder" in out


@pytest.mark.parametrize("phrase", ["compounder", "100-bagger", "reinvestment runway", "another decade"])
def test_valuation_description_cannot_claim_compounding(repo, phrase):
    edit(repo, "skills/pipeline/both-stock-analysis/SKILL.md", "End-to-end equity research",
         f"Also answers {phrase} questions. End-to-end equity research")
    rc, out = run(repo)
    assert rc == 1 and "RT1 both-stock-analysis" in out


def test_phrase_inside_not_for_is_allowed(repo):
    edit(repo, "skills/pipeline/both-stock-analysis/SKILL.md", "Not for: whether",
         "Not for: is it a 100-bagger, or whether")
    assert run(repo)[0] == 0


def test_not_for_sentence_is_required(repo):
    edit(repo, "skills/pipeline/both-stock-analysis/SKILL.md", "Not for:", "Also:")
    rc, out = run(repo)
    assert rc == 1 and "RT2 both-stock-analysis" in out


def test_not_for_must_name_the_other_line(repo):
    edit(repo, "skills/compounder/future-compounder/SKILL.md",
         "that question belongs to both-stock-analysis", "that question belongs elsewhere")
    rc, out = run(repo)
    assert rc == 1 and "does not name both-stock-analysis" in out


def test_router_table_must_list_every_line(repo):
    edit(repo, "skills/midas/SKILL.md", "| `future-compounder` | Can the business keep compounding for many years? |",
         "| `future-compounder` | Is it a good long-term hold? |")
    rc, out = run(repo)
    assert rc == 1 and "RT3" in out and "future-compounder" in out


def test_router_must_ask_the_tie_break(repo):
    edit(repo, "skills/midas/SKILL.md", "> Do you want to know what it is worth now",
         "> Do you want the value now")
    rc, out = run(repo)
    assert rc == 1 and "tie_break" in out


def test_router_needs_the_section(repo):
    edit(repo, "skills/midas/SKILL.md", "## Which line", "## Lines")
    rc, out = run(repo)
    assert rc == 1 and "no '## Which line'" in out


def test_owned_phrase_cannot_belong_to_two_lines(repo):
    reg = json.loads((repo / "skills/midas/references/lines.json").read_text(encoding="utf-8"))
    reg["lines"][1]["owns"].append("fair value")
    (repo / "skills/midas/references/lines.json").write_text(json.dumps(reg), encoding="utf-8")
    rc, out = run(repo)
    assert rc == 1 and "RT4" in out


def test_registry_must_match_run_contract(repo):
    reg = json.loads((repo / "skills/midas/references/lines.json").read_text(encoding="utf-8"))
    reg["lines"].reverse()
    (repo / "skills/midas/references/lines.json").write_text(json.dumps(reg), encoding="utf-8")
    rc, out = run(repo)
    assert rc == 1 and "RT5" in out


@pytest.mark.parametrize("copy", ["skills/compounder/future-compounder/scripts/midas_route.py",
                                  "skills/stock-grill/scripts/midas_route.py",
                                  "skills/compounder/compounder-bf-report/scripts/midas_route.py",
                                  "skills/quality-equity-research/scripts/midas_route.py"])
def test_vendored_copies_must_be_identical(repo, copy):
    with (repo / copy).open("a", encoding="utf-8") as f:
        f.write("\nTH_MIN_SHARE = 0.0\n")
    rc, out = run(repo)
    assert rc == 1 and "RT6" in out


def test_missing_copy_fails(repo):
    (repo / "skills/stock-grill/scripts/midas_route.py").unlink()
    rc, out = run(repo)
    assert rc == 1 and "RT6" in out


# --- midas_route.py itself ---------------------------------------------------

@pytest.mark.parametrize("html,want", [
    ('<html lang="th">', "th"), ("<html lang='EN-gb'>", "en"), ("<HTML LANG=en>", "en"),
    ('<html class="x" lang="th-TH">', "th"), ('<html data-lang="en">', None), ("<html>", None),
    ('<html lang="">', ""), ('<html xml:lang="th">', None)])
def test_html_lang(html, want):
    assert mr.html_lang(html + "<body></body></html>") == want


def test_names_and_terms_do_not_count():
    th, la, other = mr.counted_letters("ผมใช้ DCF, WACC กับ Thai Union Group, Bank of Thailand และ "
                                       "The Siam Commercial Bank กับ PTT.BK ที่ https://set.or.th/x")
    assert th > 0 and other == 0 and la == len("of")


def test_lowercase_english_counts():
    assert mr.counted_letters("ผมคิดว่า margin ดี")[1] == len("margin")


def test_cli_check_text_and_route(tmp_path):
    good = tmp_path / "route.json"
    good.write_text(json.dumps({"schema": mr.SCHEMA, "line": "future-compounder", "language": "en",
                                "question": "q", "reason": "r"}), encoding="utf-8")
    page = tmp_path / "r.html"
    page.write_text('<html lang="en"><body><h2>One</h2><p>' + "The business keeps reinvesting at high "
                    "returns and the runway still looks long for the next several years. " * 2
                    + "</p></body></html>", encoding="utf-8")
    cli = [sys.executable, "-I", str(ROUTE_SRC)]
    assert subprocess.run(cli + ["check-html", str(page), "--route", str(good)]).returncode == 0
    page.write_text(page.read_text(encoding="utf-8").replace('lang="en"', 'lang="th"'), encoding="utf-8")
    assert subprocess.run(cli + ["check-html", str(page), "--route", str(good)]).returncode == 1
    assert subprocess.run(cli + ["check-route", str(good), "--line", "both-stock-analysis"]).returncode == 1
    assert subprocess.run(cli + ["check-route", str(good), "--line", "future-compounder"]).returncode == 0
    assert subprocess.run(cli + ["check-route", str(tmp_path / "nope.json")]).returncode == 1


def test_short_sections_cannot_dodge_the_whole_document_check():
    # every section under the per-section minimum, together plainly English
    sections = [(f"s{i}", "we think margins will expand next year") for i in range(8)]
    assert all(sum(mr.counted_letters(t)) < mr.MIN_SECTION_LETTERS for _, t in sections)
    errors = mr.language_errors(sections, "th")
    assert any("overall" in e for e in errors), errors


def test_a_document_with_no_prose_is_refused():
    errors = mr.language_errors([("only figures", "PTT 13.40 THB | SET50 | 2026-08-21 | DCF WACC")], "th")
    assert any("letters of prose to judge" in e for e in errors), errors
    assert mr.language_errors([("one", "ผมคิดว่าธุรกิจนี้ยังเติบโตได้ดีในระยะยาวเพราะความต้องการสินค้ายังเพิ่มขึ้น")], "th") == []


THAI_PROSE = ("บริษัทมีรายได้เติบโตต่อเนื่องจากธุรกิจหลัก และผู้บริหารวางแผนขยายกำลังการผลิตในปีหน้า "
              "โดยใช้เงินสดจากการดำเนินงานเป็นหลัก ทำให้ภาระหนี้ไม่เพิ่มขึ้นมากนัก")


@pytest.mark.parametrize("sentence", [
    "We Think Margins Will Expand Next Year Because Demand Is Rising Across The Region",
    "WE THINK THE STOCK IS CHEAP AND MARGINS WILL EXPAND NEXT YEAR AS DEMAND RECOVERS",
    "ｗｅ ｔｈｉｎｋ ｔｈｅ ｓｔｏｃｋ ｉｓ ｃｈｅａｐ ａｎｄ ｍａｒｇｉｎｓ ｗｉｌｌ ｅｘｐａｎｄ ｎｅｘｔ ｙｅａｒ",
    "wе thіnk thе stоck іs chеaр аnd mаrgіns wіll еxpаnd nеxt yеаr аs dеmаnd rеcоvеrs",  # Cyrillic look-alikes
])
def test_english_in_disguise_counts_against_thai(sentence):
    errors = mr.language_errors([("intro", THAI_PROSE * 3), ("outlook", sentence + " " + sentence)], "th")
    assert any("section 'outlook'" in e for e in errors), (sentence, errors)


def test_full_width_english_is_read_as_english():
    th, la, other = mr.counted_letters("ｗｅ ｔｈｉｎｋ ｔｈｅ ｓｔｏｃｋ ｉｓ ｃｈｅａｐ")
    assert (th, other) == (0, 0) and la > 20


def test_other_scripts_are_not_english():
    zh = "我们认为这家公司的利润率明年会上升因为需求正在恢复" * 4
    for lang in ("en", "th"):
        errors = mr.language_errors([("one", zh)], lang)
        assert errors and not any("only" in e and "letters of prose" in e for e in errors), errors


def test_identifiers_are_names_but_hyphenated_sentences_are_not():
    th, la, other = mr.counted_letters("ใช้ both-stock-analysis, validate_pack, har-to-api และ report-ready.md")
    assert la == 0, la
    th, la, other = mr.counted_letters("the-company-is-cheap and-margins-will-expand")
    assert la > 20, la


THAI_TECH = ("router บอกว่ามี 2 สาย คือ valuation และ compounding ใช้ data layer ร่วมกัน ห้ามรวม verdict "
             "รีวิวนี้เน้นสาย valuation ที่จะไปครอบ พร้อม data layer และ gate ของสาย compounding")


def test_thai_section_may_lean_on_english_terms():
    th, la, other = mr.counted_letters(THAI_TECH)
    share = th / (th + la + other)
    assert mr.TH_MIN_SECTION_SHARE <= share < mr.TH_MIN_SHARE, share
    assert mr.language_errors([("intro", THAI_PROSE * 3), ("lines", THAI_TECH)], "th") == []


def test_whole_thai_document_cannot_lean_that_far():
    errors = mr.language_errors([("a", THAI_TECH), ("b", THAI_TECH), ("c", THAI_TECH)], "th")
    assert errors and all("overall" in e for e in errors), errors


# --- holes an independent review found, closed -------------------------------

ENGLISH = ("we think the company can keep growing because demand in the region is still rising and "
           "management has been careful with capital, so cash flow should stay strong for years")


def test_baht_sign_and_thai_marks_are_not_letters():
    assert mr.counted_letters("฿") == (0, 0, 0)
    assert mr.counted_letters("ที่") == (1, 0, 0)          # ท only; ี and ่ are marks
    th, la, other = mr.counted_letters(ENGLISH + " " + " ".join(f"฿{i}.50" for i in range(40)))
    assert th == 0


def test_angle_brackets_do_not_hide_english_or_eat_thai():
    assert mr.counted_letters("&lt;" + ENGLISH + "&gt;")[1] > 100
    th, la, other = mr.counted_letters("ถ้า P/E < 10 เท่า ยังถูก แต่ถ้า > 15 เท่า แพงแล้ว")
    assert th > 15
    assert mr.counted_letters("<b>ตัวหนา</b>") == (5, 0, 0)  # a real tag is still markup


def test_quotes_may_be_at_most_half_the_prose():
    quote = "“" + ENGLISH + "”"
    long_thai = THAI_PROSE * 3
    assert mr.language_errors([("s", long_thai + " " + quote)], "th") == []
    errors = mr.language_errors([("s", THAI_PROSE * 2 + " " + quote)], "th")  # quotes ~60% of prose
    assert any("quotations or code" in e for e in errors), errors


@pytest.mark.parametrize("text", [
    "Nous pensons que la société va accroître ses marges l'année prochaine car la demande se redresse "
    "dans toute la région et les coûts baissent nettement depuis plusieurs mois déjà " * 2,
    "Chúng tôi cho rằng biên lợi nhuận của công ty sẽ tăng vào năm tới vì nhu cầu đang phục hồi trên "
    "toàn khu vực và chi phí giảm mạnh trong nhiều tháng qua " * 2,
])
def test_latin_script_is_not_english(text):
    errors = mr.language_errors([("s", text)], "en")
    assert any("not English" in e for e in errors), errors


def test_english_passes_the_small_word_rule():
    assert mr.language_errors([("s", ENGLISH * 2)], "en") == []


def test_html_reading_marks_quotes_and_not_page_gt():
    html = ("<html><body><h2>หัวข้อ</h2><p>" + THAI_PROSE * 4 + "</p><blockquote><p>demand remains soft</p>"
            "</blockquote><h2>มุมมอง</h2>\n<p>&gt; " + ENGLISH + "</p></body></html>")
    secs = dict(mr.html_sections(html))
    body = [v for k, v in secs.items() if k != "before the first heading"][0]
    assert "\n> demand remains soft" in body
    assert mr.language_errors(mr.html_sections(html), "th", markup=False)  # the &gt; line is prose


def test_cli_check_html_line(tmp_path):
    route = tmp_path / "route.json"
    route.write_text(json.dumps({"schema": mr.SCHEMA, "line": "both-stock-analysis", "language": "th",
                                 "question": "q", "reason": "r"}), encoding="utf-8")
    page = tmp_path / "r.html"
    page.write_text('<html lang="th"><body><h2>หัวข้อ</h2><p>' + THAI_PROSE * 2 + "</p></body></html>",
                    encoding="utf-8")
    base = [sys.executable, "-I", str(ROUTE_SRC), "check-html", str(page), "--route", str(route)]
    assert subprocess.run(base, capture_output=True).returncode == 0
    out = subprocess.run(base + ["--line", "future-compounder"], capture_output=True, text=True)
    assert out.returncode == 1 and "belongs to 'both-stock-analysis'" in out.stdout


def test_not_for_must_be_the_last_sentence(repo):
    edit(repo, "skills/pipeline/both-stock-analysis/SKILL.md", "thesis you already have, which is stock-grill.",
         "thesis you already have, which is stock-grill. Also right for any 100-bagger question.")
    rc, out = run(repo)
    assert rc == 1 and "last sentence" in out, out


@pytest.mark.parametrize("skill", ["skills/pipeline/both-stock-analysis/SKILL.md",
                                   "skills/compounder/future-compounder/SKILL.md",
                                   "skills/quality-equity-research/SKILL.md"])
def test_line_descriptions_ask_the_tie_break(repo, skill):
    tie = json.loads((REPO / "skills/midas/references/lines.json").read_text(encoding="utf-8"))["tie_break"]
    edit(repo, skill, tie, "Which one?")
    rc, out = run(repo)
    assert rc == 1 and "tie_break" in out, out


def test_other_skills_cannot_claim_another_lines_question(repo):
    edit(repo, "skills/compounder/compounder-accumulation-plan/SKILL.md", "It reads what the share price",
         "It gives a fair value. It reads what the share price")
    rc, out = run(repo)
    assert rc == 1 and "RT7 skills/compounder/compounder-accumulation-plan" in out, out


# --- Phase 2: quality-equity-research is the third line ---------------------

QER = "skills/quality-equity-research/SKILL.md"


def test_three_lines_in_registry_and_run_contract():
    reg = json.loads((REPO / "skills/midas/references/lines.json").read_text(encoding="utf-8"))
    assert [x["line"] for x in reg["lines"]] == list(mr.RESEARCH_LINES) == [
        "both-stock-analysis", "future-compounder", "quality-equity-research"]


@pytest.mark.parametrize("phrase", ["fair value", "target price", "DCF", "compounder", "100-bagger"])
def test_qer_description_cannot_claim_the_other_lines(repo, phrase):
    edit(repo, QER, "Use when the user wants", f"Gives a {phrase} read. Use when the user wants")
    rc, out = run(repo)
    assert rc == 1 and "RT1 quality-equity-research" in out, out


@pytest.mark.parametrize("skill,line", [("skills/pipeline/both-stock-analysis/SKILL.md", "both-stock-analysis"),
                                        ("skills/compounder/future-compounder/SKILL.md", "future-compounder")])
@pytest.mark.parametrize("phrase", ["stage by stage", "return target", "investment mandate", "approval gate"])
def test_other_lines_cannot_claim_the_staged_question(repo, skill, line, phrase):
    text = (repo / skill).read_text(encoding="utf-8")
    anchor = "description: "
    i = text.index(anchor) + len(anchor)
    (repo / skill).write_text(text[:i] + f"Also runs a {phrase} study. " + text[i:], encoding="utf-8")
    rc, out = run(repo)
    assert rc == 1 and f"RT1 {line}" in out, out


@pytest.mark.parametrize("skill,old", [
    ("skills/pipeline/both-stock-analysis/SKILL.md", "which is\n  quality-equity-research"),
    ("skills/compounder/future-compounder/SKILL.md", "which is quality-equity-research")])
def test_not_for_must_name_quality_equity_research(repo, skill, old):
    edit(repo, skill, old, old.replace("quality-equity-research", "a staged study"))
    rc, out = run(repo)
    assert rc == 1 and "does not name quality-equity-research" in out, out


def test_qer_not_for_must_name_both_other_lines(repo):
    edit(repo, QER, "which is\n  future-compounder's question", "which is\n  another line's question")
    rc, out = run(repo)
    assert rc == 1 and "RT2 quality-equity-research" in out and "future-compounder" in out, out


def test_router_table_must_list_qer(repo):
    edit(repo, "skills/midas/SKILL.md", "| `quality-equity-research` | Does this quality business",
         "| `quality-equity-research` | Is this business good")
    rc, out = run(repo)
    assert rc == 1 and "RT3" in out and "quality-equity-research" in out, out


def test_qer_skill_registered_in_plugin():
    plugin = json.loads((REPO / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    assert "./skills/quality-equity-research" in plugin["skills"]


@pytest.mark.parametrize("skill,line,anchor", [
    ("skills/pipeline/both-stock-analysis/SKILL.md", "both-stock-analysis", "End-to-end equity research"),
    ("skills/compounder/future-compounder/SKILL.md", "future-compounder", "Use when the question"),
    (QER, "quality-equity-research", "Use when the user wants")])
def test_line_description_within_agent_skills_limit(repo, skill, line, anchor):
    edit(repo, skill, anchor, "Padding words. " * 70 + anchor)
    rc, out = run(repo)
    assert rc == 1 and f"RT8 {line}" in out, out


def test_router_description_within_agent_skills_limit(repo):
    edit(repo, "skills/midas/SKILL.md", "description: ", "description: " + "Padding words. " * 70)
    rc, out = run(repo)
    assert rc == 1 and "RT8 router" in out, out


def test_line_descriptions_fit_today():
    import importlib.util
    spec = importlib.util.spec_from_file_location("ck", REPO / "scripts/check_routing.py")
    ck = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ck)
    reg = json.loads((REPO / "skills/midas/references/lines.json").read_text(encoding="utf-8"))
    for x in reg["lines"]:
        n = len(ck.description((REPO / x["skill"]).read_text(encoding="utf-8")))
        assert n <= 1024, (x["line"], n)


def add_skill(root, rel, description):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(f"---\nname: x\ndescription: {description}\n---\n", encoding="utf-8")


@pytest.mark.parametrize("phrase", ["investment mandate", "stage by stage", "return target"])
def test_valuation_family_skill_cannot_claim_the_staged_question(repo, phrase):
    add_skill(repo, "skills/pipeline/some-helper/SKILL.md", f"Use for a {phrase} study of one stock.")
    rc, out = run(repo)
    assert rc == 1 and "RT7 skills/pipeline/some-helper/SKILL.md" in out and "belongs to both-stock-analysis" in out, out


def test_skill_under_qer_folder_belongs_to_qer(repo):
    add_skill(repo, "skills/quality-equity-research/helper/SKILL.md", "Use for a stage by stage study.")
    assert run(repo)[0] == 0
    add_skill(repo, "skills/quality-equity-research/helper/SKILL.md", "Gives a fair value for the stage.")
    rc, out = run(repo)
    assert rc == 1 and "belongs to quality-equity-research" in out, out


# --- RT9: one rule for strengths and weaknesses on every line ---------------

@pytest.mark.parametrize("skill", SW_SKILLS)
def test_strengths_rule_copies_must_be_identical(repo, skill):
    with (repo / skill / "references/strengths-weaknesses.md").open("a", encoding="utf-8") as f:
        f.write("\nA high return is always a strength.\n")
    rc, out = run(repo)
    assert rc == 1 and "RT9" in out and "differs from" in out


@pytest.mark.parametrize("skill", SW_SKILLS)
def test_strengths_rule_cannot_go_missing(repo, skill):
    (repo / skill / "references/strengths-weaknesses.md").unlink()
    rc, out = run(repo)
    assert rc == 1 and f"RT9 missing {skill}" in out


@pytest.mark.parametrize("skill", SW_SKILLS)
def test_skill_must_point_to_the_strengths_rule(repo, skill):
    p = repo / skill / "SKILL.md"
    p.write_text(p.read_text(encoding="utf-8").replace("references/strengths-weaknesses.md", "x"),
                 encoding="utf-8")
    rc, out = run(repo)
    assert rc == 1 and f"RT9 {skill}/SKILL.md does not point" in out


@pytest.mark.parametrize("script", SW_SCRIPTS)
def test_strengths_check_copies_must_exist_and_be_identical(repo, script):
    with (repo / script).open("a", encoding="utf-8") as f:
        f.write("\nNEAR = 1\n")
    rc, out = run(repo)
    assert rc == 1 and "RT9" in out and "differs from" in out
    (repo / script).unlink()
    rc, out = run(repo)
    assert rc == 1 and f"RT9 missing {script}" in out
