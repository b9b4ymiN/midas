---
name: midas
description: Ask which investment skill in this repo fits your situation. A router over the skills — read this when you don't remember which skill to reach for, or when the user asks "which skill should I use".
disable-model-invocation: true
---

# Midas

Pick the skill that answers the request, open its SKILL.md and follow it.

## Which line

| Line | The one question it answers |
|---|---|
| `both-stock-analysis` | What is it worth today, and what is the plan? |
| `future-compounder` | Can the business keep compounding for many years? |
| `quality-equity-research` | Does this quality business pass my own return target at today's price, studied stage by stage with my approval at each gate? |

A plan to hold for 3-10 years is a `future-compounder` question.

**The request names a stock but fits more than one line or none** ("analyze PTT", "should I invest in CPALL"): ask this one question, in the user's language, and start nothing until they answer. A wrong line costs a whole run and answers a question they did not ask.

> Do you want to know what it is worth now, whether the business can keep compounding for years, or to study it stage by stage and approve each stage against your own return target?

**They clearly ask two of these questions at once:** one run per line, each with its own `route.json` and report. Never merge the verdicts. A good compounder can be a bad price, and one blended verdict hides that.

**They want one slice, or already have a report or thesis:** go straight to the skill whose description fits; do not start a line. A full line takes many steps to answer a question one skill settles. Attack a finished thesis or an open position with `stock-grill`, rewrite a finished report with `report-storytelling`, time a trade with `minervini-sepa`, read dealer gamma with `option-flow` (US-listed only).

## Document language

Every line run, and `report-storytelling` started on its own (`"line": "report-storytelling"`), first writes `route.json` in its run directory. Later steps and gates read the line and language from it and refuse a run without it.

```json
{"schema": "midas-route-v1", "line": "both-stock-analysis", "language": "th",
 "question": "<the user's words>", "reason": "<why this line>"}
```

`language` is `th` or `en`: the one the user asked for, else the one they wrote in. Never the stock's market. The reader needs the report in their language, wherever the company is listed.

Research and educational output only. Not financial advice: give a conditional plan, never a buy or sell command.
