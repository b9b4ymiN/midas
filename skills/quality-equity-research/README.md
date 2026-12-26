# Quality Equity Research v1.5.0

Skill เดียวสำหรับวิเคราะห์หุ้นทุกตลาด โดยแบ่งงานเป็น 5 stages ที่มีคู่มือและ gate แยกกัน ไม่ใช่ 5 skills. ใช้หลัก progressive disclosure ของ Agent Skills (https://agentskills.io/specification): โหลด `SKILL.md` และ reference เฉพาะที่จำเป็น.

## ติดตั้ง
Skill นี้มากับ midas plugin (สายวิจัยที่ 3 ของ router `midas`) ติดตั้ง plugin แล้วใช้ได้เลย ไม่ต้องแตก ZIP หรือย้ายโฟลเดอร์เอง. Specialist skills ที่ใช้ร่วม (`both-stock-analysis`, `business-drivers`, `earnings-quality`, `stock-grill` ฯลฯ) อยู่ใน plugin เดียวกัน. ไม่ได้รวม runtime ของ Brain MCP หรือ swarm.

ทุกงานเริ่มด้วย `00_Control/route.json` (สาย `quality-equity-research` + ภาษาของเอกสาร) ดู SKILL.md §0. เอกสารสำหรับผู้อ่านเขียนเป็นภาษาที่ผู้ใช้ขอ ถ้าไม่ได้บอกให้ใช้ภาษาที่ผู้ใช้พิมพ์มา ไม่ล็อกตามตลาดของหุ้น.

## คำสั่งเริ่ม
```
ใช้ quality-equity-research วิเคราะห์ NYSE:FERG
เริ่ม P01 เท่านั้น, Quality Swing 6–24 เดือน
ใช้ข้อมูลเดิมถ้ามี แยก Narratives และ Numbers
ส่งแผน 200–300 คำให้ approve ก่อนทำ และหยุดที่ gate
```

Resume: `ใช้ quality-equity-research resume NYSE:FERG จาก gate ล่าสุด`.
Full pipeline: `ใช้ quality-equity-research วิเคราะห์ SET:NNCL ทั้ง 5 ขั้น รอ approve แต่ละ gate`.
Refresh: `ใช้ quality-equity-research refresh NYSE:FERG หลังงบล่าสุด ตรวจผลกระทบ P03–P05`.

## Files
- `SKILL.md`: orchestrator, core rules, methodology discovery, graph and gate control.
- `references/00-execution.md`: planning, verification and evidence rules.
- `references/01-business.md` … `05-valuation.md`: detailed numbered narratives/numbers, tasks, dependencies, DoD, outputs.
- `references/06-sector-adapters.md`: sector-specific metrics, forecast and valuation methods.
- `references/07-data-contracts.md`: data provenance, state, handoff and versions.
- `assets/`: empty JSON/CSV/Markdown templates.

## Design decisions & limits
Skill เป็น instruction package ไม่ใช่ executable orchestration runtime; Agent ต้องมีเครื่องมือค้นข้อมูล อ่านไฟล์ คำนวณ และเขียนไฟล์จริงจึงทำได้ครบ. Brain MCP/agents are optional integrations, not fabricated calls. In the midas plugin the existing methodology skills (SKILL.md §3) take precedence, with explicit fallback and conflict handling. Sector adapters are general frameworks, not guarantees of data availability or investment suitability. No live analysis, trade, remote install or actual workflow approval has been performed. Test on one issuer before production adoption. This is a research framework, not investment advice.

## V1.1 — Narrative-first + verified research
- History and future scenarios: read references/08-narrative-research.md; distinguish evidence and inference, explain strategy evolution, customers, competition and causal economic consequences. Every stage has Business Story and full dossier.
- Runtime protocol: references/09-verification.md; Python 3.10+ standard library only. Run `python -m unittest discover -s tests -v` from skill root (the repo's `scripts/run-tests.sh` also runs these tests with pytest). Run dataset/gate validators and active state checker on actual issuer artifacts (see 09). Tests use synthetic fixtures and selected numerical regression examples from the pilot, not live issuer certification.
- Proposed mandate (6–24 months, MOS 25%, annualized base scenario return 15%, strict) is pending separate confirmation; user approval of skill design does not lock these values. No investment recommendation without confirmed mandate.
- Upgrading: back up the old skill folder, replace the skill files as a unit, keep issuer workspaces separate. Migrate V1.0 state to V1.1 dimensions with missing evidence/verification pending, preserve approvals and invalidate affected downstream results. Do not treat old PASS as verified automatically. No automated migration of private research files is performed.
- Standalone chat: can read instructions and prepare artifacts, but no claim of code execution if absent. Qualitative evaluation cases in tests/qualitative-eval.md are intended for future actual model runs.
- Limits: the validators check structured evidence/lineage, hashes, supplied computations and declared approval records, not factual truth or authenticity, nor enforcement against an agent ignoring the skill. The integrated operating schedule is a simplified model, not a full GAAP three-statement engine. Sector-specific valuations and all material computations not covered by helpers require additional verified models. Existing local specialist skills and real Gemini/zcode runtime not tested.

## V1.2 — Business Understanding First
Read `references/10-business-story.md` for the mandatory reader contract. P01 is a long-form business lesson, typically 10–20 minutes or longer, with everyday words in the route's document language, customer stories, history, causal future direction and counterevidence. Every stage has a Business_Story.md as main output, plus existing technical evidence. No arbitrary word cap. Optional summaries do not satisfy the reader gate.

Upgrade: replace only the skill folder, preserve issuer workspaces and approved mandate files exactly (do not replace them with proposed defaults). Existing V1.1 gates lacking reader artifacts will require a targeted presentation review under V1.2; reuse verified research rather than rerun all stages. Version revised reports and revalidate dependent manifests. No automated workspace migration or actual external agent test performed.

## V1.3 — Proof before consistency
Read `references/11-proof-before-consistency.md`. Add proof registry and report bindings from assets, retain original source captures and verified text excerpts, link every populated dataset row and actual calculation input to receipts. Bind every numeric token in the three reader/analyst reports (plus P05 final report), with reviewed nonfinancial exclusions. `validate_gate.py` checks proof first and skips report consistency on proof failure. Existing gates must be repaired and reapproved, not silently grandfathered. Test results validate code, not issuer truth; real source and semantic review remain essential.

## V1.4 — midas line 3
Moved into the midas repo as its third research line. New: `00_Control/route.json` is required at intake and named (hashed) in every gate manifest; `validate_gate.py` refuses a missing route, a route for another line, an upstream gate with a different route, or a Business_Story.md / P05 final report not in the route's language (`scripts/midas_route.py`, the repo-wide checker). The Thai-only default is replaced by the repo's one language rule. Existing workspaces: add `route.json`, add it to each manifest and revalidate; a Business_Story.md in another language than the route must be rewritten. Personal machine paths removed.
