<p align="center">
  <a href="https://github.com/b9b4ymiN/midas">
    <img alt="ปรมาจารย์แพนด้าลงทุนผู้เคร่งขรึมกำลังดีดนิ้วด้วยถุงมือทองในโปสเตอร์การ์ตูนวินเทจ" src="assets/midas-panda-banner.png" width="560">
  </a>
</p>

<p align="center">
  <a href="README.md">English</a> · <strong>ไทย</strong>
</p>

# midas

[![skills.sh](https://skills.sh/b/b9b4ymiN/midas)](https://skills.sh/b9b4ymiN/midas)
[![Claude Code Plugin](https://img.shields.io/badge/Claude%20Code-Install%20Plugin-5A32FB?style=flat-square)](#claude-code)

Midas คือชุดทักษะวิจัยการลงทุนสำหรับ AI agent ช่วยให้คุณเริ่มจาก ticker แล้วพัฒนาไปเป็นบทวิเคราะห์ที่มีแหล่งข้อมูล การประเมินมูลค่า แผนแบบมีเงื่อนไข และรายงาน HTML ที่สมบูรณ์ในไฟล์เดียว จากนั้นยังสามารถท้าทายผลงานนั้นก่อนที่คุณจะนำเงินจริงไปลงทุน

Midas มี **เส้นทางวิจัยสองเส้นที่ตอบคนละคำถาม** คุณเลือกเส้นทางจากคำถามที่อยากรู้จริงๆ:

- **“ตอนนี้หุ้นตัวนี้ควรมีมูลค่าเท่าไร”** → **เส้นประเมินมูลค่า** (`both-stock-analysis`) เชื่อมเรื่องราวของธุรกิจเข้ากับมูลค่าที่เหมาะสม ช่วงของสถานการณ์ และแผนเข้าซื้อ
- **“บริษัทนี้จะโตทบต้นต่อไปได้อีกหลายปีไหม”** → **เส้นการเติบโตทบต้น** (`future-compounder`) ถามว่าเงินก้อนถัดไปที่บริษัทเอากลับไปลงทุนยังให้ผลตอบแทนดีอยู่หรือไม่ และจะทำแบบนั้นได้อีกนานแค่ไหน เส้นนี้ตั้งใจไม่ให้มูลค่าที่เหมาะสม ราคาเป้าหมาย หรือจังหวะเข้าซื้อ

สองเส้นใช้ชั้นดึงข้อมูลเดียวกัน ตัวเลขจึงตรงกัน แต่ข้อสรุปแยกจากกันโดยตั้งใจ เพราะบริษัทหนึ่งอาจเป็นธุรกิจที่ทบต้นได้ดีแต่ราคาแพงเกินไป หรือราคาถูกแต่ไม่มีความสามารถในการทบต้นเลย

คุณไม่จำเป็นต้องจำชื่อทักษะทั้งหมด เริ่มด้วย `/midas` (หรือ `/midas-skills:midas` ถ้าติดตั้งแบบ Claude Code plugin) อธิบายสิ่งที่ต้องการด้วยภาษาปกติ แล้วระบบจะชี้ไปยัง workflow ที่เหมาะสม

> **เนื้อหาสำหรับการวิจัยและการศึกษาเท่านั้น ไม่ใช่คำแนะนำทางการเงิน** Midas ไม่ได้ตัดสินใจลงทุนแทนคุณและไม่รับประกันผลตอบแทน

## Midas ทำอะไร

Midas แยกงานลงทุนออกเป็นหน้าที่ที่ชัดเจน:

- **เลือก:** หาวิธีที่เหมาะกับคำถามที่คุณกำลังถาม
- **รวบรวม:** ดึงข้อมูลการเงินแบบระบุวันที่พร้อมแหล่งที่มา และบันทึก snapshot ที่นำมาเปิดซ้ำได้
- **สร้าง:** เชื่อมเรื่องราวของธุรกิจกับกำไร มูลค่า catalyst และจังหวะทางเทคนิค
- **อธิบาย:** เปลี่ยนงานทั้งหมดให้เป็น BF-Report แบบ HTML ที่อ่านง่ายและสมบูรณ์ในไฟล์เดียว
- **ท้าทาย:** มองหาข้อขัดแย้ง สมมติฐานที่เปราะบาง และเหตุผลที่ thesis อาจล้มเหลว

ทุกแผนเป็นแผนแบบมีเงื่อนไข โดยควรระบุว่าหลักฐานใดจะทำให้ thesis แข็งแรงขึ้น สิ่งใดจะทำให้อ่อนลง และควรทบทวนสถานการณ์เมื่อใด มนุษย์ยังคงมีอำนาจตัดสินใจ

## ทำไมจึงมี Midas

ความผิดพลาดในการลงทุนมักเริ่มหลังจากได้แนวคิดดีๆ ครั้งแรก เมื่อเราชอบ thesis หนึ่ง หลักฐานที่สนับสนุนมักรู้สึกหนักแน่นกว่าหลักฐานที่คัดค้าน หลายเดือนต่อมา เราอาจลืมเหตุผลที่เข้าลงทุน หรือค่อยๆ เปลี่ยนกฎเมื่อราคาเคลื่อนไหวสวนทาง

Midas ออกแบบมาโดยมีเกราะป้องกันสามชั้น:

1. **ติดตามหลักฐานได้** ตัวเลขสำคัญมีแหล่งที่มาและวันที่ของข้อมูล
2. **บันทึกเหตุผลไว้** รายงานเชื่อมเรื่องราว ตัวเลข scenario และเงื่อนไขในการทบทวนเข้าด้วยกัน
3. **โจมตี thesis ที่ทำเสร็จแล้ว** `stock-grill` ตรวจความสอดคล้องภายในรายงานก่อน stress-test เหตุผล

เป้าหมายไม่ใช่การรับประกันผลลัพธ์ที่ดี แต่คือทำให้กระบวนการตัดสินใจชัดเจน ทำซ้ำได้ และหาเหตุผลเข้าข้างตัวเองย้อนหลังได้ยากขึ้น

## การติดตั้ง

Midas คือชุด [Agent Skills](https://code.claude.com/docs/en/skills) ติดตั้งได้สองทาง: เป็น Claude Code plugin หรือติดตั้งทักษะโดยตรงสำหรับ agent ใดๆ ที่รองรับ `skills` CLI (Codex และตัวอื่นๆ)

### Claude Code

```bash
claude plugin marketplace add b9b4ymiN/midas
claude plugin install midas-skills@midas
```

Midas ยังไม่อยู่ใน plugin directory ทางการของ Anthropic จึงต้อง add marketplace จาก GitHub repo ก่อน เมื่อได้รับการอนุมัติแล้ว คำสั่งจะย่อเหลือ `claude plugin install midas-skills` (หรือ `/plugin install midas-skills` ในเซสชัน) หลังติดตั้งให้ **restart session** เพื่อให้ทักษะใหม่ปรากฏ วิธีนี้ติดตั้ง**ครบทั้ง 29 ทักษะ** ไม่มีตัวเลือกติดตั้งบางส่วนสำหรับ plugin — ถ้าต้องการเฉพาะบางทักษะ ให้ใช้วิธี `npx skills` ด้านล่าง

ทักษะที่ติดตั้งด้วยวิธีนี้จะถูกเติมชื่อ plugin นำหน้า: router จะกลายเป็น `/midas-skills:midas` และทักษะที่ถูกอ้างถึงในเอกสารนี้ (เช่น `future-compounder`) จะเรียกจริงว่า `midas-skills:future-compounder`

### Codex และ agent อื่นๆ

คุณต้องมี Node.js พร้อม `npm`/`npx`, Python 3.8 ขึ้นไป และสภาพแวดล้อม AI agent ที่รองรับ Agent Skills แบบติดตั้งได้ Node.js ใช้ติดตั้งทักษะ ส่วน Python ใช้รัน data และ analytical helper ใน workflow แบบเต็ม บน Windows ให้ตรวจทั้งสองรายการด้วย `npx --version` และ `python --version` รันคำสั่งต่อไปนี้ใน terminal ไม่ใช่ในแชตของ agent วิธีนี้ใช้กับ Claude Code ได้เช่นกัน ถ้าคุณต้องการสำเนาที่แก้ไขได้และไม่มีการเติมชื่อ namespace (ชื่อทักษะยังเป็น `/midas`, `future-compounder` ตามเดิม) แทนที่จะใช้ plugin ด้านบน:

ติดตั้งทุกทักษะแบบ global:

```bash
npx skills add b9b4ymiN/midas -g --all --copy
```

แนะนำให้ใช้ `--copy` บน Windows เพราะช่วยหลีกเลี่ยงปัญหาสิทธิ์ของ symbolic link ที่พบบ่อย หลังติดตั้งให้ **restart agent session** เพื่อให้ทักษะใหม่ปรากฏขึ้น ตัวเลือก `-g` ทำให้ใช้งานทักษะได้แบบ global หากระบบไม่รู้จัก `npx` ให้ติดตั้ง Node.js รุ่นปัจจุบันแล้วเปิด terminal ใหม่ก่อนลองอีกครั้ง

<details>
<summary><strong>ติดตั้งเฉพาะทักษะที่เลือก</strong></summary>

```bash
npx skills add b9b4ymiN/midas -g -s stock-grill -s minervini-sepa --copy
```

ใช้วิธีนี้เมื่อต้องการเฉพาะการทบทวนแบบ adversarial และ workflow SEPA แบบ standalone คุณสามารถดูรายการทักษะที่มีอยู่ก่อนด้วย `npx skills add b9b4ymiN/midas -l`

</details>

<details>
<summary><strong>ติดตั้งสำเนาที่แก้ไขได้ภายในโปรเจกต์ปัจจุบัน</strong></summary>

ไม่ใส่ `-g` เพื่อให้ติดตั้งเป็นไฟล์ภายในโปรเจกต์ที่คุณเปิดดูและแก้ไขได้:

```bash
npx skills add b9b4ymiN/midas --all
```

สำเนาที่ติดตั้งจะไม่เปลี่ยนเองโดยอัตโนมัติ รัน `npx skills update` เมื่อคุณต้องการอัปเดต

</details>

## เริ่มใช้งานอย่างรวดเร็ว

หากไม่แน่ใจว่าจะเริ่มจากตรงไหน ให้พิมพ์ข้อความนี้ในแชตหรือ prompt ของ AI agent หลัง restart session (ใช้ `/midas-skills:midas` แทน `/midas` ถ้าติดตั้งแบบ Claude Code plugin):

```text
/midas
I want to analyze CPALL.BK but I do not know which workflow to use.
```

`/midas` จะอธิบายว่าทักษะใดเหมาะกับคำขอ ไม่ได้เรียกใช้ทุกวิธีโดยอัตโนมัติ เมื่อทราบเส้นทางที่ชัดเจนแล้ว ให้ขอ agent ดำเนินการต่อด้วยทักษะที่แนะนำ

หากต้องการวิเคราะห์บริษัทแบบครบถ้วน คุณสามารถขอโดยตรงได้เช่นกัน:

```text
Run a full analysis of CPALL.BK and produce the final BF-Report.
```

คำขอนี้จะไปยัง `both-stock-analysis` ซึ่งยืนยันตลาด รวบรวม data snapshot ชุดเดียวที่สอดคล้องกัน เดิน research pipeline สร้างรายงาน และจบด้วยการทบทวนแบบ adversarial

## Workflow ที่ใช้บ่อย

คุณเขียนคำขอด้วยภาษาปกติได้ Slash command มีประโยชน์สำหรับทักษะที่ผู้ใช้เรียกเอง เช่น `/midas` (`/midas-skills:midas` ถ้าติดตั้งแบบ Claude Code plugin) ส่วนทักษะที่โมเดลเรียกใช้สามารถถูกเลือกโดยอัตโนมัติเมื่อคำขอของคุณชัดเจน

| สิ่งที่คุณต้องการ | ตัวอย่าง prompt | ทักษะและผลลัพธ์ |
|---|---|---|
| รายงานการลงทุนแบบครบถ้วน | `Run a full analysis of CPALL.BK and produce the final BF-Report.` | `both-stock-analysis` → research pipeline ครบชุดและ BF-Report แบบ HTML |
| คำตอบว่าโตทบต้นได้อีกนานแค่ไหน | `Can CPALL.BK keep compounding for the next ten years?` | `future-compounder` → หลักฐานเรื่องผลตอบแทน การลงทุนซ้ำ และระยะเวลา โดยแยกรายงาน “โอกาส” กับ “ความมั่นใจ” ออกจากกัน |
| การประเมินมูลค่าเฉพาะด้าน | `Estimate the fair value of NVDA using DCF, relative valuation, and SOTP where applicable.` | `company-valuation` → fair value แบบผสมและ sensitivity grid |
| การทบทวน setup แบบ Minervini | `Run the Minervini SEPA process on AAPL.` | `minervini-sepa` → การประเมิน SEPA สี่ด่านและ setup แบบมีเงื่อนไข |
| อ่านแรงกดดันจาก option dealer / gamma | `What does option flow say about NVDA right now?` | `option-flow` → regime แบบ sticky/slippery, call/put wall และเช็คว่า stop อยู่นอก noise band หรือไม่ |
| ข้อมูลที่ย้อนดูแหล่งที่มาได้ | `Fetch reproducible financial facts for TU.BK and save a dated snapshot.` | `har-to-api` → JSON snapshot ที่มีแหล่งข้อมูลและเปิดซ้ำได้ |
| ท้าทายรายงานที่มีอยู่ | `Stress-test this BF-Report before I make a decision.` | `stock-grill` → ตรวจความสอดคล้อง โจมตีห้ารอบ และ decision journal |

## สิ่งที่คุณจะได้รับ

การทำงานแบบเต็มรูปแบบสร้าง audit trail แทนคำตอบขนาดใหญ่ที่ไม่อธิบายที่มา:

1. **Sourced data snapshot** — ชุดข้อมูลแบบระบุวันที่ที่ทั้งการวิเคราะห์ใช้ร่วมกัน
2. **Business narrative** — บริษัททำอะไร เหตุใดจึงอาจเติบโต และเรื่องราวควรสะท้อนในตัวเลขอย่างไร
3. **Business drivers** — ตัวแปรที่ทำให้กำไรเปลี่ยน พร้อม sensitivity และจังหวะเวลา
4. **Normalized earnings** — ฐานกำไรที่ปรับวัฏจักรและรายการครั้งเดียวแล้ว
5. **Valuation** — DCF, relative valuation, SOTP เมื่อเหมาะสม, fair value แบบผสม และ sensitivity grid
6. **Context** — คู่แข่งที่กระทบกำไรจริง ภาพก่อนหรือหลังประกาศงบ การเติบโตที่ทำซ้ำได้ catalyst แบบระบุวันที่ และจังหวะทางเทคนิค
7. **Investment synthesis** — insight หลัก, scenario แบบ bull/base/bear, thesis-builder, thesis-breaker และแผนแบบมีเงื่อนไข
8. **BF-Report** — เอกสารวิจัย HTML ที่ responsive บนมือถือและสมบูรณ์ในไฟล์เดียว
9. **Adversarial review** — ตรวจความสอดคล้องภายในและจงใจโจมตี thesis
10. **Decision journal** — บันทึกความเชื่อ ระดับความมั่นใจ เงื่อนไขความล้มเหลว และ trigger สำหรับทบทวนก่อนทราบผลลัพธ์

## การวิเคราะห์เต็มรูปแบบทำงานอย่างไร

<p align="center">
  <img alt="แพนด้า Midas เลือกหุ่นแนวคิดแบบ Minervini จากชั้นที่แบ่งหมวดเครื่องมือคิดของนักลงทุน" src="assets/midas-investor-module-lab.png" width="760">
</p>

workflow แบบเต็มเลือก “เครื่องมือคิด” ที่ต่างกันให้เหมาะกับงานแต่ละประเภท โดย `both-stock-analysis` ประสานงานตามลำดับนี้:

```text
Step 0: data snapshot
→ resolve market, exchange suffix, currency, and country risk
→ business narrative
→ business drivers
→ earnings quality
→ company valuation
→ impact peers
→ earnings setup/recap and growth catalysts
→ technical timing
→ investment synthesis
→ BF-Report
→ stock-grill
```

ขั้น construction มี **สิบเอ็ด sub-skills** โดย data layer ทำงานก่อน จากนั้น orchestrator ควบคุมลำดับ และ `stock-grill` โจมตีผลลัพธ์ที่เสร็จแล้วในภายหลัง หากต้องการเพียงบางส่วน เช่น valuation หรือ earnings quality คุณเรียกใช้ทักษะนั้นได้โดยไม่ต้องเดินทั้ง pipeline

## การวิเคราะห์การเติบโตทบต้นทำงานอย่างไร

เส้นการเติบโตทบต้นถามคนละคำถาม จึงเดินคนละลำดับ โดย `future-compounder` เป็นผู้ประสานงาน:

```text
Step 0: data snapshot (ทางเลือก ใช้ร่วมกับเส้นประเมินมูลค่า)
→ business identity and market scope   ตกลงก่อนว่านี่คือธุรกิจอะไรกันแน่
→ market and growth intelligence       การเติบโตมาจากไหน และใครเป็นคนได้กำไรไป
→ business economic engine             หนึ่งหน่วยของธุรกิจนี้ทำเงินได้อย่างไร
→ reinvestment and runway              เงินก้อนถัดไปได้ผลตอบแทนเท่าไร และทำซ้ำได้อีกนานแค่ไหน
→ compounder grill                     อะไรต้องเป็นจริงเรื่องนี้ถึงจะเวิร์ค และอะไรจะทำให้พัง
→ compounder BF-Report
```

แต่ละขั้นเป็น “ด่าน” ไม่ใช่แค่หัวข้อในรายงาน กล่าวคือ ต้องนิยามตลาดให้ถูกก่อน ข้อมูลตลาดถึงจะเชื่อถือได้ และต้องมีหลักฐานเรื่องตลาดก่อน จึงจะอ่านเศรษฐศาสตร์ภายในบริษัทได้ ถ้าหลักฐานที่เจอทีหลังขัดกับนิยามตอนต้น ระบบจะย้อนกลับไปตั้งกรอบใหม่ แทนที่จะเปลี่ยนนิยามเงียบๆ ระหว่างทาง

ผลลัพธ์แยกสามเรื่องที่การให้คะแนนตัวเดียวมักกลบรวมกันไว้ คือ โอกาสทบต้นใหญ่แค่ไหน · หลักฐานหนักแน่นถึงระดับไหนแล้ว · และเรามั่นใจได้แค่ไหน บริษัทอายุน้อยจึงสามารถได้ “โอกาสสูง” พร้อมกับ “หลักฐานยังอ่อน” ได้อย่างถูกต้อง

เส้นนี้ตั้งใจไม่รวม DCF มูลค่าที่เหมาะสม ราคาเป้าหมาย จังหวะเข้าซื้อ และขนาดพอร์ต หากต้องการเรื่องเหล่านี้ให้ใช้เส้นประเมินมูลค่า

## เลือกทักษะที่เหมาะสม

| คำถามของคุณ | ใช้ |
|---|---|
| “ฉันไม่รู้ว่าจะเริ่มตรงไหน” | `/midas` (`/midas-skills:midas` ถ้าติดตั้งแบบ plugin) |
| “ขอภาพรวมทั้งหมดและรายงานที่เสร็จสมบูรณ์” | `both-stock-analysis` |
| “บริษัทนี้จะโตทบต้นต่อได้อีกสิบปีไหม” | `future-compounder` |
| “จริงๆ แล้วบริษัทนี้อยู่ในธุรกิจอะไรกันแน่” | `business-identity-scope` |
| “ที่โตน่ะ มาจากตลาดโต แย่งส่วนแบ่ง หรือไปซื้อกิจการมา” | `market-growth-intelligence` |
| “หนึ่งสาขาหรือลูกค้าหนึ่งคนทำเงินได้ยังไง” | `business-economic-engine` |
| “เงินก้อนถัดไปที่เอากลับไปลงทุนได้ผลตอบแทนเท่าไร” | `reinvestment-runway` |
| “ลองหาจุดที่เรื่องการทบต้นนี้จะพังให้หน่อย” | `compounder-grill` |
| “ตลาดรู้เรื่องธุรกิจนี้แล้วหรือยัง” | `compounder-stage-chart` |
| “ผ่านแล้ว — ถ้าจะเก็บ ควรเก็บยังไง” | `compounder-accumulation-plan` |
| “เขียนงานวิจัยเรื่องการทบต้นออกมาเป็นเอกสาร” | `compounder-bf-report` |
| “ดึงข้อมูลครั้งเดียวและแสดงว่าเอามาจากไหน” | `har-to-api` |
| “อธิบายเรื่องราวของธุรกิจที่อยู่เบื้องหลังตัวเลข” | `business-narrative` |
| “อะไรขับเคลื่อนกำไรของบริษัทนี้จริงๆ” | `business-drivers` |
| “กำไรที่รายงานเป็นฐานประเมินมูลค่าที่เชื่อถือได้หรือไม่” | `earnings-quality` |
| “บริษัทมีมูลค่าเท่าไร” | `company-valuation` |
| “คู่แข่งรายใดส่งผลต่อกำไรอย่างมีนัยสำคัญได้” | `peer-impact` |
| “ควรรู้อะไรก่อนประกาศผลประกอบการครั้งต่อไป” | `earnings-preview` |
| “ผลประกอบการล่าสุดเปลี่ยนแปลงอะไร” | `earnings-recap` |
| “การเติบโตทำซ้ำได้หรือไม่ และ catalyst ใดมีวันที่ชัดเจน” | `growth-outlook` |
| “กราฟรายสัปดาห์และรายวันบอกอะไรเกี่ยวกับจังหวะ” | `bf-tech-analysis` |
| “รวมงานวิจัยเป็น thesis และแผนแบบมีเงื่อนไขหนึ่งชุด” | `investment-synthesis` |
| “สร้างงานวิจัยเป็นเอกสาร HTML แบบมืออาชีพ” | `bf-report` |
| “อธิบายใหม่ง่ายๆ หน่อย” / “ตัวเลขนี้แปลว่าอะไร” | `/easy` |
| “ลองทำลาย thesis ที่เสร็จแล้วนี้” | `stock-grill` |
| “เรียกใช้กระบวนการ Minervini SEPA” | `minervini-sepa` |
| “มี gamma squeeze ไหม” / “จะไปปักหมุดที่ไหนตอน expiry” | `option-flow` |

หากยังไม่คุ้นกับคำศัพท์: **DCF** ประเมินมูลค่าจากกระแสเงินสดที่คาดหวัง; **SOTP** ประเมินส่วนต่างๆ ของธุรกิจแยกกัน; **sensitivity grid** แสดงว่ามูลค่าเปลี่ยนอย่างไรเมื่อสมมติฐานเปลี่ยน; **provenance tier** ระบุคุณภาพหรือบทบาทของแหล่งข้อมูล; **Trend Template** และ **VCP** คือตัวกรองกราฟของ Minervini; **risk geometry** เปรียบเทียบจุดเข้า stop target และผลขาดทุนที่เป็นไปได้; และ **GEX** (gamma exposure) คือแรงกดดันเชิงกลไกที่ dealer ต้อง hedge ซึ่งฝังอยู่ใน option chain ของหุ้น

## รายการอ้างอิงทักษะ

ปัจจุบัน repository มี **29 skills** เริ่มที่ router เมื่อคุณไม่แน่ใจ ใช้ orchestrator ตัวใดตัวหนึ่งในสองตัวสำหรับงานตั้งแต่ต้นจนจบ หรือเข้าถึง construction skill โดยตรงเมื่อต้องการคำตอบเฉพาะด้านหนึ่ง

### เริ่มที่นี่

- **[midas](./skills/midas/SKILL.md)** — router ที่ผู้ใช้เรียกเองเพื่อเลือก workflow การลงทุนที่เหมาะสมจากคำขอภาษาปกติ เรียกด้วย `/midas` หรือ `/midas-skills:midas` ถ้าติดตั้งแบบ Claude Code plugin

### Data layer

- **[har-to-api](./skills/har-to-api/SKILL.md)** — ดึงข้อมูลการเงินพร้อม provenance บันทึก snapshot แบบระบุวันที่ และสร้าง client จาก traffic ของเว็บไซต์ที่บันทึกไว้เมื่อต้องเพิ่มแหล่งข้อมูลใหม่

### Workflow แบบเต็ม

- **[both-stock-analysis](./skills/pipeline/both-stock-analysis/SKILL.md)** — ประสานงาน workflow จาก ticker ไปถึงรายงานทั้งหมด รวม construction sub-skills สิบเอ็ดตัวและการทบทวนแบบ adversarial ขั้นสุดท้าย
- **[future-compounder](./skills/compounder/future-compounder/SKILL.md)** — ประสานงานการตรวจสอบเรื่องการเติบโตทบต้นผ่าน sub-skills หกตัว แล้วรายงานสามเรื่องแยกกัน คือ โอกาสทบต้นใหญ่แค่ไหน หลักฐานหนักแน่นถึงระดับไหน และมั่นใจได้แค่ไหน

### Construction: ทักษะเฉพาะด้านสิบเอ็ดตัว

- **[business-narrative](./skills/pipeline/business-narrative/SKILL.md)** — เปลี่ยนงานวิจัยบริษัทเป็นแผนที่เชื่อมเรื่องราวกับตัวเลข
- **[business-drivers](./skills/pipeline/business-drivers/SKILL.md)** — ระบุและวัดปัจจัยที่ขับเคลื่อนกำไร
- **[earnings-quality](./skills/pipeline/earnings-quality/SKILL.md)** — ปรับฐานกำไรให้เป็นปกติและทดสอบว่าการเติบโตที่รายงานเชื่อถือได้หรือไม่
- **[company-valuation](./skills/pipeline/company-valuation/SKILL.md)** — รวม DCF, relative valuation และ SOTP เมื่อเหมาะสม แล้วแสดง sensitivity
- **[peer-impact](./skills/pipeline/peer-impact/SKILL.md)** — ค้นหาคู่แข่งที่การกระทำสามารถส่งผลต่อกำไรของบริษัทผ่านการใช้ input หรือลูกค้ากลุ่มเดียวกัน หรือผ่านอำนาจในการกำหนดราคา
- **[earnings-recap](./skills/pipeline/earnings-recap/SKILL.md)** — เปรียบเทียบผลที่รายงานกับความคาดหวังและอธิบายสิ่งที่เปลี่ยนไป
- **[earnings-preview](./skills/pipeline/earnings-preview/SKILL.md)** — เตรียมพร้อมก่อนประกาศงบด้วย consensus ประวัติ และ positioning
- **[growth-outlook](./skills/pipeline/growth-outlook/SKILL.md)** — แยกแหล่งที่มาของการเติบโต ตัดสินความสามารถในการทำซ้ำ และบันทึก catalyst แบบระบุวันที่
- **[bf-tech-analysis](./skills/pipeline/bf-tech-analysis/SKILL.md)** — อ่านกราฟรายสัปดาห์และรายวันเพื่อหาจังหวะ ความเสี่ยง และระดับ invalidation แบบมีเงื่อนไข
- **[investment-synthesis](./skills/pipeline/investment-synthesis/SKILL.md)** — รวม narrative, valuation, earnings และ timing เป็น scenario กับแผนแบบมีเงื่อนไข
- **[bf-report](./skills/pipeline/bf-report/SKILL.md)** — สร้างงานวิจัยที่เสร็จแล้วเป็นเอกสาร HTML สมบูรณ์ในตัวเองสไตล์เอกสารยื่นตลาด

### การเติบโตทบต้น: ทักษะเฉพาะด้านแปดตัว

- **[business-identity-scope](./skills/compounder/business-identity-scope/SKILL.md)** — ตกลงให้ชัดก่อนว่าบริษัททำธุรกิจอะไรจริงๆ ก่อนที่จะเชื่อตัวเลขขนาดตลาด รายชื่อคู่แข่ง หรือพื้นที่เติบโตใดๆ โดยจัดชั้นแต่ละสนามธุรกิจว่าพิสูจน์แล้ว กำลังก่อตัว เป็นเพียงทางเลือกไว้ก่อน หรือเป็นแค่เรื่องเล่า
- **[market-growth-intelligence](./skills/compounder/market-growth-intelligence/SKILL.md)** — อธิบายการเติบโตจากมุมนอกบริษัท ทั้งความต้องการของหมวดสินค้า ใครเป็นคนได้กำไรไป การแย่งส่วนแบ่งเกิดจากอะไร และช่องทางใหม่ สาขาใหม่ หรือประเทศใหม่ เพิ่มยอดขายจริงหรือแค่ย้ายยอดขายเดิมไปมา
- **[business-economic-engine](./skills/compounder/business-economic-engine/SKILL.md)** — ประกอบภาพว่าธุรกิจหนึ่งหน่วยทำเงินได้อย่างไร แล้วไล่ต่อไปจนถึงกระแสเงินสดและผลตอบแทนต่อผู้ถือหุ้นหนึ่งหุ้น
- **[reinvestment-runway](./skills/compounder/reinvestment-runway/SKILL.md)** — วัดว่าเงินก้อนใหม่ได้ผลตอบแทนเท่าไร แทนที่จะดูค่าเฉลี่ยของเงินก้อนเก่า ประเมินว่ายังลงทุนเพิ่มได้อีกเท่าไร และงบดุลรับไหวหรือไม่ อัตราการลงทุนซ้ำ ผลตอบแทนส่วนเพิ่ม และการแยกการเติบโตที่ซื้อมาด้วยเงินก้อนใหม่ออกจากการเติบโตที่มาจากผลตอบแทนที่ดีขึ้น เป็นตัวเลขบังคับที่มีนิยามตายตัว
- **[compounder-grill](./skills/compounder/compounder-grill/SKILL.md)** — ท้าทายข้อสรุปเรื่องการทบต้นด้วยสถิติฐานของบริษัทกลุ่มเดียวกัน ชุดทดสอบเพื่อหาจุดพัง และการตรวจแบบย้อนกลับที่เริ่มจากผลลัพธ์แล้วถอยกลับมาดูว่าโลกต้องเป็นแบบไหนถึงจะเป็นไปได้ การให้เกรดใช้เกณฑ์ที่เขียนไว้ ไม่ใช่ดุลพินิจ — เส้นผลตอบแทนสองชั้น ห้าระดับ และด่านสามชั้นที่ตัดผลตอบแทนซึ่งคำนวณจากช่วงเวลาสั้นเกินไป ฐานทุนเล็กเกินไป หรือต่ำกว่าต้นทุนเงินทุนออก
- **[compounder-stage-chart](./skills/compounder/compounder-stage-chart/SKILL.md)** — อ่านราคาหุ้นบนกราฟรายเดือนและรายสัปดาห์ ระบุว่าอยู่ในช่วงไหนมาตั้งแต่เมื่อไร แล้วเอามาไขว้กับช่วงชีวิตของตัวธุรกิจเอง ทำให้กรณีที่ธุรกิจกำลังทบต้นแต่ราคาไม่ไปไหน กลายเป็นคำถามที่ต้องตอบ ไม่ใช่เรื่องบังเอิญ — ไม่มีจุดเข้า จุดตัดขาดทุน หรือราคาเป้าหมาย
- **[compounder-accumulation-plan](./skills/compounder/compounder-accumulation-plan/SKILL.md)** — ทำงานเฉพาะกับบริษัทที่ผ่านการตรวจเรื่องการทบต้นมาแล้ว และตอบว่าราคาวันนี้กำลังคาดหวังอะไรอยู่ แทนที่จะตอบว่าบริษัทควรมีมูลค่าเท่าไร โดยเทียบการเติบโตที่ฝังอยู่ในราคา กับการเติบโตที่ธุรกิจ แสดงให้เห็นแล้วว่าทำได้ ออกมาเป็นโซนราคาสามระดับและแผนแบบมีเงื่อนไข — ไม่มีมูลค่าที่เหมาะสม ไม่มีราคาเป้าหมาย และไม่มีคำสั่งให้ซื้อ
- **[compounder-bf-report](./skills/compounder/compounder-bf-report/SKILL.md)** — เขียนงานวิจัยออกมาโดยติดป้ายกำกับทุกข้อความว่าเป็นหลักฐานระดับใด ย้อนกลับไปหาแหล่งต้นทางได้ และคงข้อมูลที่ยังขาดไว้ให้เห็น

### อธิบายให้ง่าย

- **[easy](./skills/easy/SKILL.md)** — อธิบายทีละเรื่องให้นักลงทุนมือใหม่เห็นภาพ ทำงานเฉพาะเมื่อพิมพ์เรียกเอง `/easy` เฉยๆ อธิบายข้อความล่าสุด ส่วน `/easy รายได้ BAY`, `/easy ข้อ 2` หรือวางข้อความต่อท้าย จะอธิบายเรื่องนั้น ถ้าเป็นหัวข้อจะค้นตัวเลขล่าสุดก่อน และเช็กว่าสองช่วงที่เทียบนับบริษัทชุดเดียวกัน ถ้าเป็นรายงานทั้งเล่มให้ใช้ `report-storytelling`

### การทบทวนแบบ Adversarial

- **[stock-grill](./skills/stock-grill/SKILL.md)** — ตรวจรายงานที่เสร็จแล้วเพื่อหาข้อขัดแย้ง โจมตีสมมติฐานห้ารอบ และสร้าง decision journal ที่ลงทะเบียนความคิดไว้ล่วงหน้า

### ระบบเทคนิคแบบ Standalone

- **[minervini-sepa](./skills/minervini-sepa/SKILL.md)** — ใช้กระบวนการ SEPA สี่ด่าน: fundamentals, Trend Template, VCP setup และ risk geometry
- **[option-flow](./skills/option-flow/SKILL.md)** — อ่านแรงกดดัน gamma ที่ dealer ต้อง hedge (GEX) จาก option chain ของหุ้นสหรัฐฯ เพื่อบอกว่าตลาดตอนนี้เป็น sticky หรือ slippery และ stop ที่วางไว้อยู่นอก noise band ที่ option บอกไว้หรือไม่ ปฏิเสธที่จะออกผลลัพธ์ถ้า chain บางเกินไปจนเชื่อถือไม่ได้

## ข้อมูลที่ติดตามและเปิดซ้ำได้

data layer `har-to-api` คือ Step 0 ของการวิเคราะห์เต็มรูปแบบ ระบบดึงข้อมูลครั้งเดียวเพื่อให้ขั้นตอนต่อๆ ไปไม่ใช้ราคาหรือรอบรายงานที่ต่างกันโดยไม่บอก

กฎหลักคือ:

- ข้อมูลทุกตัวที่ดึงมาบันทึก **แหล่งที่มา วันที่ของข้อมูล URL และ provenance tier**
- ข้อมูลที่ขาดจะยังคงเป็นข้อมูลที่ขาด ระบบไม่ควรสร้างตัวเลขขึ้นมาเพื่อเติมตาราง
- แหล่งสำรอง เช่น yfinance จะถูกระบุเป็น `FALLBACK` พร้อมเหตุผล
- หากผู้ให้บริการสองรายให้ข้อมูลตัวเดียวกันต่างกันเกิน **2%** ระบบจะรายงานความต่างแทนการเลือกคำตอบหนึ่งอย่างเงียบๆ
- snapshot แบบระบุวันที่เปิดซ้ำได้ จึงช่วยแยกได้ว่า “ข้อมูลเปลี่ยน” หรือ “การวิเคราะห์เปลี่ยน”
- ข้อมูล segment ควรตรวจสอบกับเอกสาร filing หลักของบริษัทเสมอ

mapping `stockanalysis` ที่ให้มามี local-fixture coverage และเส้นทางที่ map ไว้หกเส้นทางสำหรับหลักทรัพย์ US และ Thai อย่างไรก็ตาม เส้นทางจริงบนเครือข่ายสามารถเปลี่ยนได้ และ live HTTP path รวมถึง provider profile อื่นนอกจาก `stockanalysis` ยังมีข้อจำกัดด้านการตรวจสอบที่บันทึกไว้ smoke check ระดับ repository นี้มีไว้สำหรับผู้ใช้ที่ต้องการตรวจ provider โดยตรง ไม่จำเป็นสำหรับการเปิดใช้ทักษะที่ติดตั้งแล้ว ให้ดาวน์โหลด repository checkout และรันใน Bash (Git Bash หรือ WSL บน Windows):

```bash
git clone https://github.com/b9b4ymiN/midas.git
cd midas
bash skills/har-to-api/tests/smoke_live.sh TU bkk
```

เคารพเงื่อนไขและ rate limit ของผู้ให้บริการ และตรวจตัวเลขสำคัญต่อการตัดสินใจกับ filing หลัก การ replay snapshot ที่บันทึกไว้จะทำซ้ำ input data ของการวิเคราะห์ครั้งก่อน ส่วนการดึงข้อมูลจาก live provider ใหม่คือการ capture ครั้งใหม่และอาจได้ข้อมูลที่เปลี่ยนไป

## ข้อจำกัดและการใช้งานอย่างรับผิดชอบ

- Midas ช่วยปรับโครงสร้างงานวิจัย แต่ไม่สามารถกำจัดความไม่แน่นอนหรือรับประกันผลลัพธ์
- ความพร้อมของแหล่งข้อมูล รูปแบบเว็บไซต์ ข้อมูลตลาด และประมาณการของนักวิเคราะห์สามารถเปลี่ยนแปลงได้
- valuation ขึ้นอยู่กับสมมติฐาน ให้อ่าน sensitivity grid ไม่ใช่ดูเฉพาะ fair value หลัก
- เส้นการเติบโตทบต้นตัดสินความทนทานของธุรกิจ ไม่ได้ตัดสินราคา บริษัทที่ผ่านเส้นนี้ยังอาจเป็นการลงทุนที่แย่ได้ถ้าราคาวันนี้แพงเกินไป ผลสรุปเรื่องการทบต้นจึงไม่ใช่สัญญาณให้เข้าซื้อด้วยตัวมันเอง
- ระดับทางเทคนิคเป็นตัวกำหนดความเสี่ยงแบบมีเงื่อนไข ไม่ใช่คำรับรองว่าราคาจะเคลื่อนไหวตามที่คาด
- persona และ methodology ที่มีชื่อเป็นเครื่องมือคิดอย่างมีโครงสร้าง ไม่ใช่การจำลองบุคคลเหล่านั้นอย่างแม่นยำหรือการรับรองจากบุคคลดังกล่าว
- รายงานสุดท้ายอาจมีข้อผิดพลาดหรือข้อมูลจากบุคคลที่สามที่ล้าสมัย ตรวจสอบข้อเท็จจริงสำคัญกับ filing และประกาศทางการ
- ผลลัพธ์คือแผนแบบมีเงื่อนไขและคำถามวิจัย ไม่ใช่คำสั่งให้ซื้อ ขาย หรือถือ

<details>
<summary><strong>รายละเอียดภายในระบบ</strong></summary>

### โครงสร้าง Repository

```text
skills/
├── midas/                  router
├── har-to-api/             traceable and replayable data layer
├── easy/                   short explanations for beginners (/easy)
├── pipeline/               valuation orchestrator plus 11 construction skills
├── compounder/             compounding orchestrator plus 6 construction skills
├── stock-grill/            adversarial review
├── minervini-sepa/         standalone SEPA system
└── option-flow/            standalone dealer-positioning (GEX) read
```

แต่ละทักษะเป็น folder ที่มี `SKILL.md` ซึ่งจำเป็น และอาจมี directory `references/`, `scripts/`, `assets/`, `agents/` หรือ `tests/` แต่ละทักษะทำงานได้ด้วยตัวเองเมื่อติดตั้ง

helper script ใช้ Python 3.8+ standard library เป็นหลัก ยกเว้น `option-flow` ที่คำนวณ Black-Scholes จึงต้องใช้ `numpy` และ `scipy` (และ `yfinance` แบบ lazy เฉพาะ live-fetch path เหมือนรูปแบบ fallback ของ `har-to-api`) ทักษะอื่นทุกตัวใช้แต่ stdlib Shell regression test ครอบคลุม data layer และ analytical helper หลายตัว แต่พฤติกรรมของ provider จริงยังต้องใช้ smoke check ตามที่บันทึกไว้ ส่วนเส้นการเติบโตทบต้นไม่มี script ตอน runtime เลย เพราะเป็นการให้เหตุผลไม่ใช่การคำนวณ แต่คำสั่ง `python skills/compounder/tests/validate_skills.py` จะตรวจว่าทักษะทั้งเจ็ดตัวยังคงโครงสร้าง สัญญาเรื่องหลักฐาน และข้อสงวนสิทธิ์ที่บังคับไว้ครบ

[`CONTEXT.md`](./CONTEXT.md) คือคำศัพท์มาตรฐานสำหรับการเขียนของ maintainer ทักษะที่ติดตั้งแล้วไม่พึ่งพา root file นี้ แต่ละทักษะมีคำจำกัดความที่ตัวเองต้องใช้ การตัดสินใจด้าน methodology ที่ย้อนกลับยากควรอยู่ใน `docs/adr/` ส่วน decision journal ของแต่ละหุ้นควรอยู่กับผลการวิเคราะห์หุ้นนั้น ไม่ใช่ใน repository นี้

deliverable หลักใช้ชื่อ `[TICKER]_BF-Report.html`: เป็นไฟล์สมบูรณ์ในตัวเองหนึ่งไฟล์ที่ agent นำเสนอให้ดาวน์โหลดและเปิดด้วย web browser ปกติได้ ส่วน data snapshot แบบระบุวันที่และ decision journal จะอยู่กับผลการวิเคราะห์หุ้นนั้น `stock-grill` อ่านรายงานที่ render แล้ว โดยควรแก้ consistency error ระดับสูงก่อนเริ่มห้ารอบการทดสอบเหตุผล ส่วนข้อค้นพบจาก grill และ journal จะยังเป็น analysis artifact แยกต่างหาก เว้นแต่ผู้ใช้ขอรายงานฉบับแก้ไข

</details>

## License

Midas ใช้งานได้ภายใต้ [MIT License](LICENSE)

## ข้อสงวนสิทธิ์

**เนื้อหาสำหรับการวิจัยและการศึกษาเท่านั้น ไม่ใช่คำแนะนำทางการเงิน** ไม่มีสิ่งใดใน repository นี้หรือ artifact ที่สร้างขึ้นเป็นคำแนะนำให้ซื้อ ขาย หรือถือหลักทรัพย์ใด โปรดตรวจตัวเลขสำคัญกับ filing หลักและตัดสินใจตามสถานการณ์กับขีดจำกัดความเสี่ยงของคุณเอง
