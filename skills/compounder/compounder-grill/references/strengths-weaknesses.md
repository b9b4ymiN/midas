# Strengths, unproven numbers, weaknesses

Read this when the research is finished and before the verdict is written. It says how to show a reader what the company is facing, sort what the research found into three numbered lists, weigh the two sides, and carry the answer into the numbers.

Copies of this file and of `scripts/strengths_weaknesses.py`, which enforces it, ship on every midas research line and must stay identical. Each line keeps its own verdict words.

## The rule

**A strength is something that is still true in every scenario, the worst one included. A good number that the report's own risks could take away is not a strength; it still has to be proven. The two sides are weighed, never counted.**

## Step 1: what the company is facing

Say it in one to three sentences, then test the business in two to five scenarios on **one business measure**: profit per unit, a margin, return on equity for a bank. Not a price, and not a valuation input such as a discount rate. This is not the Bull/Base/Bear price path.

1. **Start from the latest reported period.** Start from anything longer only when one period cannot stand for the year (a strongly seasonal business), say why, and put the latest figure on the same footing beside it.
2. **List every material business risk the report itself found**, one line per cause. For each, ask how much is already inside the starting figure: none, part or all. Count only the part that is not in it yet.
3. **Size what is left** from the report's own figures, or from something that already happened to this company or a peer. An unconfirmed figure is never counted.
4. **Write the scenarios:**
   - `COPES`: the company handles it, wholly or partly. Relief such as passing a tax on goes here only, as `offset`, with who says so. Always include it, so the reader sees both directions.
   - `PRESSURE`, up to three: part of the risks land.
   - `WORST`: all the risks together, with no rescue.
5. **In `WORST`, answer every risk**: its effect, or `0` with the reason it costs nothing, or `null` with the reason it cannot be sized.

**A business that barely moves.** When `WORST` ends within 5% of the latest figure, that is either a resilient business or a test that stressed nothing. It is accepted when the test starts from the latest figure and every risk is sized and has a `reason` why so little is lost (a pass-through clause, a hedge, a long contract). Never make a risk harsher to get past the check.

*Hypothetical example, not a real company.* A coffee-machine maker earned 100 per machine last year and 80 in the latest quarter. A new tax costs 12 per machine and 3 of that is already in the quarter; a rival's price cuts could cost another 10. Wrong: 100 − 12 − 10 = 78, which starts from the old year and lands on today. Right: 80 − 9 − 10 = 61.

If nothing can be sized, set `test.status` to `UNRESOLVED` with a `reason`; the first list then stays empty.

## Step 2: sort every point into one list

| List | What belongs in it |
|---|---|
| **1. Strengths in every scenario** | Passes the test for its kind, below |
| **2. Good today, not proven** | True now, but fails that test, or a risk nobody could size bears on it. Say what would prove it: a measure, a level, and the report that will show it |
| **3. Weaknesses** | Already worse, still to come, or a standing fault. Every risk that costs something in `WORST`, or could not be sized, is carried by exactly one weakness |

| Kind of strength | It holds when |
|---|---|
| `LEVEL`: a return, a margin, a growth rate | It is still within 5% of today's level in `WORST`. A 40% return that falls to 25% fails, even if 25% is still good |
| `CUSHION`: net cash, low debt, long contracts | Something is left above the `limit` in `WORST`, and `limit_reason` says why the limit sits there |
| `POSITION`: size, low cost, a brand, a licence | The measure from Step 1 held within 5% the last time it was under pressure (`before`, `after`). Being the largest is a fact; if profit per unit fell anyway, size did not protect it |

- **One cause is one point.** Falling margin, falling return and falling growth from the same tax are one weakness. A risk sits under one weakness, a figure carries one strength.
- **What only management says** is never a strength.
- **The share price is on none of the lists**, multiples and dividend yield included. Cheap is not a strength of the business.
- **What the report does not know** is an open question, not a weakness.
- Do not balance the lists. If no strength survives, the first list says so.

## Step 3: weigh each point

- **Weight** is the effect on profit or on the tested measure: `LARGE` from about 20%, `MEDIUM` from about 5%, `SMALL` below that. A weakness that cannot be sized is `NOT_SIZED`. The script refuses a weight lower than what the weakness costs in `WORST`.
- **Timing**, for weaknesses: `HAPPENED` or `COMING`. Coming includes a risk that may not land; the claim says how likely.
- **Fatal**: could this point alone end the company, such as debt due that it cannot refinance or a licence it cannot operate without? Answer it for every weakness.

**Which side is heavier.** Name the side and the one point that decides it. A fatal weakness decides, whatever the strengths. Otherwise the deciding point must weigh at least as much as the heaviest point on the other side. An unproven number carries nothing. Nine small weaknesses do not outweigh one large strength by being nine.

## Step 4: carry it into the numbers, once

| The weakness | Where it goes | Never also |
|---|---|---|
| Can be sized | `MODEL`: growth, margin or another input, with `from` and `to` (`better_when: lower` for a cost or a loss ratio) | the safety margin, or a higher Bear probability for the same cause |
| Cannot be sized | `SAFETY`: more margin of safety, with `why_not_sized` | the model |

- `handoff.base_case_value` is the level of the measure the base case uses. When any risk is sized it is worse than the starting figure, no better than the `to` of a `model_input` on the same measure, and no worse than `WORST`. A company that is already improving may go above that, short of `COPES`, with `improvement_reason` naming what already shows it.
- `handoff.safety.points` is how much the unsized weaknesses add to the margin of safety the line already requires, in percentage points, with a reason. It is 0 when there are none. On the compounding line, which sets no price, it is a `GROWTH_CUSHION`: points taken off the growth the accumulation plan may lean on.
- If the verdict rests on list 2, go back to the step that owns the verdict and judge it again by that step's own rules. On a finished report, say that it needs judging again and leave it unchanged until the user agrees. The lists never change a verdict by themselves.

## Step 5: check, print, and check the report

Write the JSON below in the report's language, then:

```bash
python scripts/strengths_weaknesses.py lists.json --render th
python scripts/strengths_weaknesses.py lists.json --in-report report.html --lang th
```

On the compounding line the script is in `future-compounder/scripts/` and reads `compounder_thesis_pack.json` directly.

The first refuses the lists or prints them as Markdown. Carry the printed text over as it stands, headings and figures included; only evidence markers (a link such as `F01`) and list numbers may be added. The second finds every printed line in the finished report, whole and in order, and refuses anything added in between. Fix the research, not the JSON, when a check fails.

*Hypothetical example, not a real company:*

```json
{
  "company": "Example Coffee Machines",
  "as_of": "2026-12-20",
  "facing": "It sells more machines and earns less on each one, and a new tax is only partly in the figures.",
  "test": {
    "status": "RESOLVED",
    "measure": "profit per machine", "unit": "baht", "better_when": "higher",
    "latest_period": "2026-Q3", "latest_period_end": "2026-09-30", "latest_value": 80,
    "risks": [
      {"id": "tax", "risk": "new tax", "already_in_base": "part", "class": "ESTIMATE"},
      {"id": "rival", "risk": "rival price cuts", "already_in_base": "none", "class": "ESTIMATE"},
      {"id": "ban", "risk": "export ban", "already_in_base": "none", "class": "UNVERIFIED",
       "reason": "no profit split by country is disclosed"}
    ],
    "scenarios": [
      {"role": "COPES", "name": "Half the tax is passed on, better machine mix", "effects": {"tax": -4.5},
       "offset": 6, "value": 81.5, "basis": "mix gain seen in the last two quarters"},
      {"role": "PRESSURE", "name": "No tax is passed on", "effects": {"tax": -9}, "value": 71,
       "basis": "the nine months of tax not yet in the quarter"},
      {"role": "WORST", "name": "No tax is passed on and the rival cuts prices",
       "effects": {"tax": -9, "rival": -10, "ban": null}, "value": 61,
       "basis": "the rival's last price cut cost 10 per machine"}
    ]
  },
  "strengths": [
    {"name": "Net cash", "claim": "The company owes less than it holds", "class": "FACT", "weight": "LARGE",
     "closest_risk": "rival", "unsized_risks": "an export ban would have to cost 300 million before the cash is gone",
     "test": {"kind": "CUSHION", "figure": "net cash", "unit": "million baht", "today": 500, "worst": 300,
              "limit": 0, "limit_reason": "below zero it would need to borrow"}}
  ],
  "unproven": [
    {"name": "Return on capital", "claim": "40% today, about 30% in the worst scenario", "class": "DERIVED",
     "weight": "LARGE",
     "proven_by": {"measure": "return on capital", "level": "above 35%", "report": "FY2027 results, with the tax in full"}}
  ],
  "weaknesses": [
    {"name": "Tax not fully in yet", "claim": "Three quarters of it is still to come", "class": "ESTIMATE",
     "weight": "MEDIUM", "timing": "COMING", "fatal": false, "risks": ["tax"],
     "goes_to": "MODEL", "model_input": {"input": "profit per machine", "from": 80, "to": 71}},
    {"name": "Profit per machine is falling", "claim": "Down from 100 last year as rivals cut prices", "class": "FACT",
     "weight": "LARGE", "timing": "HAPPENED", "fatal": false, "risks": ["rival"],
     "goes_to": "MODEL", "model_input": {"input": "machine sales growth (%)", "from": 12, "to": 8}},
    {"name": "Export markets", "claim": "A ban is being discussed", "class": "UNVERIFIED",
     "weight": "NOT_SIZED", "timing": "COMING", "fatal": false, "risks": ["ban"],
     "goes_to": "SAFETY", "why_not_sized": "no profit split by country is disclosed"}
  ],
  "weighing": {"heavier": "WEAKNESSES", "deciding": "Profit per machine is falling",
               "why": "It has already happened and the return on capital rests on it. Nothing here ends the company.",
               "verdict": "Watch"},
  "handoff": {"base_case_value": 71, "base_case_reason": "the tax lands in full",
              "safety": {"kind": "MARGIN_OF_SAFETY", "points": 5, "reason": "the export ban cannot be sized"}},
  "watch": {"measure": "profit per machine", "level": "above 75", "report": "2027-Q1 results"}
}
```

`class` is the evidence class of today's figure. The reader sees it as a word:

| Class | English | Thai | A strength may carry it |
|---|---|---|---|
| `FACT` | fact | ข้อเท็จจริง | yes |
| `DERIVED` | calculated | คำนวณ | yes |
| `ESTIMATE` | estimate | ประมาณการ | yes |
| `ASSUMPTION`, `INFERENCE`, `MARKET_EXPECTATION` | estimate | ประมาณการ | no |
| `MANAGEMENT_CLAIM` | management says | ผู้บริหารพูด | no |
| `UNVERIFIED` | not confirmed | ยังไม่ยืนยัน | no |

Thai headings: **ข้อดีที่ยืนได้ทุกฉาก** · **ดีวันนี้ รอพิสูจน์** · **ข้อเสีย** · **ฝั่งไหนหนักกว่า**. English headings: **Strengths in every scenario** · **Good today, not proven** · **Weaknesses** · **Which side is heavier**.

## What the script cannot see

A reviewer still asks:

1. Is the latest figure really the latest, and is each figure true?
2. Is every material risk in the test, a quiet one included?
3. Do two risks with different names share one cause?
4. Is a cushion's `limit` honest, and does the claim agree with its own numbers?
5. Is a weakness marked not fatal really survivable?
6. Is a return that fell called a `CUSHION` to get past the `LEVEL` test?

Research and educational output only. Not financial advice.
