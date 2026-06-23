# SaaS Benchmarks — Directional Priors for Sanity-Checking Pricing Numbers

Load this **whenever you need to sanity-check a number** the user gives you or that your own
model produces — a conversion rate, a churn assumption, an NRR target, a discount depth, a
trial-conversion rate, an ARPA growth figure. It is not tied to a single phase. You will reach
for it most in Phase 0 (validating intake numbers), Phase 4 (validating modeling assumptions),
Phase 5 (setting churn-guardrail thresholds relative to a credible baseline), and Phase 7
(judging whether actuals are normal or alarming).

**What this file is for.** To give you a *prior* — a rough, defensible range that a typical
SaaS business falls into — so you can flag when a user's input or your model is implausible.
"Your assumed 2% monthly churn for an SMB self-serve product is optimistic; SMB self-serve
typically runs 3–7% monthly" is a far more useful intervention than silently modeling on a
number that was guessed.

**What this file is NOT.** It is **not truth, not a target, and not a substitute for the user's
own data.** Every business is a distribution of one. These ranges are aggregated from public
SaaS benchmark reporting (industry surveys, public-company filings, and widely-cited operator
datasets through ~2023–2024); they vary enormously by segment, vintage, GTM motion, and the
exact definition each source used. Use them to ask better questions, never to overrule a number
the user can actually measure.

> ## Caveat box — read before quoting any number below
> 1. **Vintage.** These reflect roughly 2021–2024 SaaS benchmark reporting. Macro conditions
>    shift these (e.g. NRR and expansion compressed materially in the 2022–2023 downturn).
>    State the vintage when you cite a number; do not present a 2021 NRR median as current truth.
> 2. **Definition drift.** "Churn" can mean logo churn or revenue churn, gross or net, monthly
>    or annual. "Conversion" can mean visitor→trial, trial→paid, or visitor→paid. A 10-point
>    swing is usually a definition difference, not a real one. **Always confirm the definition
>    before comparing.** §1 fixes the definitions this file uses.
> 3. **Segment dominates.** SMB/self-serve, mid-market, and enterprise live in different
>    universes on nearly every metric. A blended company number is a weighted average of these
>    and is rarely comparable to anything.
> 4. **These are priors, not floors or ceilings.** A number outside the range is a *flag to
>    investigate*, not proof of error. Great companies beat these; struggling ones miss them.
> 5. **Confidence labels.** Each table carries a confidence tag: **[firm]** (well-corroborated
>    across many sources, narrow range), **[soft]** (corroborated but wide variance), or
>    **[directional]** (commonly cited but source-dependent; treat as a rough order of
>    magnitude). When you cite a [directional] number, say so.

---

## 1. Metric definitions used in this file (fix these before comparing)

Every benchmark below is meaningless without its denominator. These are the definitions this
file uses; they match `references/instrumentation.md` and `references/reconciliation.md`. If the
user measures a metric differently, normalize first or do not compare.

| Metric | Definition used here | Common confusions to rule out |
| --- | --- | --- |
| **Visitor→trial/signup rate** | unique visitors who start a trial or free signup ÷ unique visitors | "visitors" = sessions vs. uniques; bot traffic inflates the denominator |
| **Trial→paid conversion** | trials that convert to a *paying* plan ÷ trials started, measured at end of a fixed window (e.g. 30 days) | counting credit-card-required vs. opt-out trials together (they differ ~3×) |
| **Freemium free→paid conversion** | free accounts that become paying ÷ all free accounts (cumulative, often measured at 12 months) | mixing this with trial→paid — they are not the same metric (see §3) |
| **Gross revenue churn (monthly)** | MRR lost to cancellations + contractions ÷ MRR at period start. **Excludes** expansion | confusing with *net* churn (which subtracts expansion) |
| **Net revenue churn (monthly)** | (MRR lost − MRR expansion) ÷ MRR at start. Can be **negative** (good) | quoting net when you mean gross makes churn look artificially low |
| **Logo (customer) churn** | customers lost ÷ customers at start | logo churn ≠ revenue churn; small accounts churn more, so logo churn > revenue churn usually |
| **GRR (Gross Revenue Retention)** | 1 − annual gross revenue churn; capped at 100% (no expansion credit) | GRR includes downgrades; do not confuse with logo retention |
| **NRR / NDR (Net Revenue Retention)** | (start MRR + expansion − contraction − churn) ÷ start MRR, over a cohort, annualized. >100% = expansion exceeds losses | measuring on new logos (wrong) vs. an existing cohort (right) |
| **ARPA** | total recurring revenue ÷ number of accounts, for a period (monthly or annual — state which) | per-account vs. per-seat vs. per-user; pick one |
| **Annual-plan adoption** | accounts (or revenue) on annual billing ÷ total | by account count vs. by revenue — revenue-weighted is usually higher |
| **Discount depth** | (list price − net price) ÷ list price, on closed deals | blended discount vs. discount-on-discounted-deals only |
| **CAC payback** | fully-loaded S&M cost to acquire ÷ new monthly gross-margin recurring revenue, in months | gross vs. net (of churn) payback; gross-margin-adjusted vs. not |

> **Rule:** before you tell a user their number is high or low, confirm which definition above
> they are using. Ledger every benchmark comparison with the definition and the confidence tag.

---

## 2. Acquisition & conversion benchmarks

### 2.1 Funnel conversion by motion **[soft]**

| Funnel stage | Self-serve / PLG | Sales-assisted / SMB | Enterprise (sales-led) |
| --- | --- | --- | --- |
| Visitor → free trial / signup | 2–5% | 1–3% | <1% (demand-gen → MQL instead) |
| Trial → paid (**opt-in**, no card) | 8–20% | 10–25% | n/a (POC-based) |
| Trial → paid (**opt-out**, card required) | 40–60% | 50–70% | n/a |
| Free → paid (freemium, cumulative) | 2–5% | 3–7% | n/a |
| Demo/POC → closed-won | n/a | 20–35% | 20–30% |

**How to use.** The opt-in vs. opt-out gap is the single biggest lever and the most common place
a user's number is "wrong" — a 50% trial conversion is normal for a card-required trial and
implausible for a no-card trial. Confirm the trial type before reacting. If a user reports 35%
free→paid on a true freemium, that is exceptional (or a definition error — they likely mean
trial→paid).

### 2.2 Trial length sanity check **[directional]**

| Trial length | Typical fit | Watch-out |
| --- | --- | --- |
| 7 days | Simple, fast-time-to-value self-serve | Too short for products needing data/integration setup |
| 14 days | The PLG default; most B2B SaaS | Fine unless onboarding takes >1 week |
| 30 days | Complex products, team adoption needed | Longer trials do **not** reliably raise conversion; they often just delay the decision |
| 60–90 days / POC | Enterprise, security review required | Treat as a sales cycle, not a trial; instrument as a deal stage |

**Rule of thumb:** extending a trial rarely lifts conversion; aligning trial length to
time-to-first-value does. If a user wants a longer trial to "give people more time," push back —
the fix is usually faster activation, not more days.

---

## 3. Freemium vs. free-trial decision benchmarks

This is a packaging decision (cross-ref `references/packaging-architecture.md`), but the numbers
live here because the choice is benchmark-driven.

| Dimension | Free trial | Freemium |
| --- | --- | --- |
| Typical conversion | 8–60% of trials (see §2.1) | 2–5% of free users **[firm]** |
| Best when | High/fast time-to-value; clear "aha" inside the window | Network effects, viral loops, or very low marginal cost per free user |
| Cost to serve free users | Bounded (time-boxed) | **Ongoing and unbounded** — must be modeled as COGS |
| Revenue model dependency | Works at any scale | Needs huge top-of-funnel (rule of thumb: you need ~20–50× the free users to match a trial's paid output at 3% conversion) |
| Main failure mode | "Tire-kickers" never activate | "Good-enough free tier" cannibalizes paid; serving costs exceed conversion value |

**Sanity check for freemium economics.** Free→paid conversion (2–5%) × LTV must exceed the
fully-loaded cost to serve a free user over their lifetime. If a user proposes a generous free
tier with a low-conversion product and meaningful per-user COGS, model the free-tier cost
explicitly in Phase 4 — this is the classic freemium trap (cross-ref `references/anti-patterns.md`).

---

## 4. Churn & retention benchmarks

The most-misquoted family of metrics. Confirm the definition (§1) every time. All "monthly"
figures here are **gross revenue churn** unless stated; all "annual" figures are annualized.

### 4.1 Gross revenue churn by segment **[firm for direction, soft for exact values]**

| Segment / motion | Monthly gross rev. churn | Annual gross rev. churn (≈) | Annual GRR (≈) |
| --- | --- | --- | --- |
| SMB / self-serve | 3–7% | 30–58% | 42–70% |
| SMB / sales-assisted | 2–4% | 22–40% | 60–78% |
| Mid-market | 1–2% | 11–22% | 78–89% |
| Enterprise | 0.5–1% | 6–11% | 89–94% |
| **Best-in-class enterprise** | <0.5% | <6% | >94% |

**How to use.** SMB self-serve churn is *structurally* higher — small businesses fail, switch,
and go dormant. A founder modeling 1% monthly churn on an SMB self-serve product is almost
certainly too optimistic; flag it and re-run the downside scenario at 4–5%. Conversely, 5%
monthly churn on an enterprise product signals a serious retention problem, not a normal rate.

> **Annualizing churn correctly.** Annual churn ≠ monthly × 12. Use `1 − (1 − m)^12`. At 5%
> monthly that is ~46% annual, not 60%. Many founder spreadsheets get this wrong and overstate
> survival. The reverse: monthly = `1 − (1 − a)^(1/12)`.

### 4.2 Net Revenue Retention (NRR / NDR) **[soft — heavily vintage-dependent]**

| Tier | NRR (annual) | Read |
| --- | --- | --- |
| Concerning | <90% | Net shrinking cohorts; expansion not covering churn |
| Acceptable (SMB) | 90–100% | Common for SMB even when healthy; expansion is hard at small accounts |
| Good | 100–110% | Expansion roughly offsets churn; durable |
| Strong | 110–120% | The widely-cited "good SaaS" band |
| Best-in-class | 120–130%+ | Usage-based / land-and-expand leaders; rarer post-2022 |

**Vintage warning [directional]:** median public-SaaS NRR sat near ~110–120% in 2021 and
compressed toward ~100–110% through 2023 as budgets tightened. Do not anchor a 2026 plan on a
2021 median. **Segment matters more than the headline:** usage-based products skew higher (the
meter grows with the customer); pure-seat SMB products skew lower.

### 4.3 Logo vs. revenue churn relationship **[directional]**

Logo churn is typically **higher** than revenue churn because the accounts that leave are
disproportionately small. If a user reports *logo* churn below *revenue* churn, that is unusual
and worth investigating (it implies large accounts are churning while small ones stay — a danger
sign). A common healthy pattern: logo churn 1.5–2× revenue churn in SMB; closer to 1× in
enterprise where account sizes are more uniform.

---

## 5. Expansion, ARPA & pricing-power benchmarks

### 5.1 Expansion as a share of new ARR **[soft]**

| Maturity | Expansion (upsell/cross-sell) as % of new ARR | Read |
| --- | --- | --- |
| Early (<$5M ARR) | 10–20% | New-logo dominated; expansion engine not yet built |
| Scaling ($5–50M) | 20–40% | Expansion motion forming; NRR rising |
| Mature ($50M+) | 30–50%+ | Best companies generate most net-new from the installed base |

**How to use.** If a mature company gets <15% of new ARR from expansion, its value metric or
packaging likely doesn't scale with the account (cross-ref `references/value-metrics.md` §1.3 —
scalability). This is a packaging/metric problem surfacing as a growth problem.

### 5.2 Annual price-increase norms **[directional]**

| Increase type | Typical magnitude | Notes |
| --- | --- | --- |
| Routine annual list increase | 3–10% | Often CPI-linked or "list creep"; existing customers frequently grandfathered or capped |
| Value-justified repricing | 10–20% | Requires a clear new-value narrative; expect elevated churn-save activity |
| Aggressive / corrective | 20–40%+ | High-risk; **must** have cohorting + rollback (Phase 5 hard gate). Treat any single increase >15–20% on existing customers as high change-risk |

> **Guardrail-setting use (Phase 5).** Use §4.1 baselines to set churn guardrails *relative to
> normal*. Example: SMB self-serve baseline monthly churn ~4%; a reasonable post-increase
> guardrail might be "abort if 30-day cohort churn exceeds baseline × 1.5 (≈6%)." Never set a
> guardrail without a credible baseline — and prefer the user's own measured baseline over these
> priors when it exists.

### 5.3 ARPA growth from a successful repricing **[directional]**

A well-executed price/packaging change typically lifts blended ARPA by **5–25%** within 2–4
quarters, *net* of the churn it induces. If your Phase 4 model projects a 60% ARPA lift with no
incremental churn, that is implausible — pressure-test the elasticity and churn assumptions
(cross-ref `references/revenue-modeling.md`).

---

## 6. Discounting benchmarks

### 6.1 Discount depth by motion **[soft]**

| Motion | Typical blended discount off list | Watch-out |
| --- | --- | --- |
| Self-serve / PLG | 0–10% | Heavy discounting here signals weak willingness-to-pay or a list-price problem |
| SMB sales-assisted | 10–20% | Annual-prepay and multi-year are the main legitimate levers |
| Mid-market | 15–30% | Discount discipline starts to erode; require approval tiers |
| Enterprise | 20–40%+ | Large but should buy something (multi-year, volume, logo rights) |

**Red flag:** blended discount >40% in any motion usually means **list price is wrong** (too high
relative to true WTP) and reps are using discounts to find the real price. The fix is a pricing
study (Phase 2), not more discount approvals. Flag this whenever discount depth is structurally
high.

### 6.2 Annual-vs-monthly incentive **[firm]**

| Lever | Typical range | Trade-off |
| --- | --- | --- |
| Annual prepay discount | 15–20% off (≈ "2 months free") | Improves cash flow + reduces churn; over-discounting (>25%) erodes margin without proportional retention gain |
| Multi-year discount | additional 5–15% | Locks in revenue; raises grandfathering complexity at the next increase |
| Annual-plan adoption (revenue-weighted) | 50–80% in healthy B2B | <40% suggests the annual incentive is too weak or billing friction is high |

**Cash-flow vs. churn vs. margin.** The standard "two months free" (≈17%) annual discount is the
default because it materially cuts churn and pulls cash forward at an acceptable margin cost. If a
user proposes a 30%+ annual discount, question it: the marginal retention benefit above ~20%
flattens while the margin hit is linear.

---

## 7. Unit-economics guardrails (for the Phase 4 margin-floor sanity check)

These are the rails your `revenue_model.py` outputs should respect. They are not pricing
benchmarks per se but they catch a model that produces a "great" price that breaks the business.

| Metric | Healthy SaaS rule of thumb | Hard-flag if… **[firm]** |
| --- | --- | --- |
| Gross margin (subscription) | 70–85% | <60% — the model is closer to a services/infra business; revisit the margin floor |
| Gross margin (usage/infra-heavy) | 50–70% | <50% — every tier must still clear the declared floor |
| LTV : CAC | 3:1 or better | <1:1 — you lose money per customer; pricing or CAC is broken |
| CAC payback | <12 months (SMB <6, ent. <18–24) | >24 months — growth is uneconomic at this price |
| Rule of 40 (growth % + FCF margin %) | ≥40 | <20 — neither growing nor profitable enough |
| Magic number (net new ARR ÷ prior-Q S&M) | >0.75 | <0.5 — GTM is inefficient; price may be too low |

> **Cross-ref.** The per-tier and blended margin-floor check lives in
> `references/revenue-modeling.md` and is enforced by `revenue_model.py` (`margin_floor_pass`).
> Use the table above to challenge the *margin floor itself* if a user declares one (e.g. a 40%
> floor) that is below the segment norm — that may be the real problem, not the price.

---

## 8. How to use these benchmarks in each phase (workflow)

| Phase | What to sanity-check | The benchmark to reach for |
| --- | --- | --- |
| 0 — Intake | The user's stated churn, conversion, margin, ARPA | §1 definitions, §4.1 churn, §7 margins — flag implausible inputs immediately |
| 2 — WTP | Whether a survey-implied price is wildly off competitors | §5.2 (increase norms), §6.1 (discount → real-WTP signal) |
| 4 — Modeling | Adoption, churn, NRR, ARPA-lift assumptions in scenarios | §2.1 conversion, §4 churn/NRR, §5.3 ARPA lift, §7 unit economics |
| 5 — Migration | Setting churn/downgrade **guardrail thresholds** vs. baseline | §4.1 baseline churn × a multiplier; §5.2 increase risk bands |
| 7 — Reconcile | Whether observed actuals are normal or alarming | §4 churn ranges, §4.2 NRR — but the **verdict uses the frozen thresholds, not these priors** |

> **Critical boundary for Phase 7.** When reconciling actuals against the model, the
> hold/adjust/rollback **verdict is decided by the frozen guardrail/rollback thresholds in the
> ledger — never by these benchmarks.** Benchmarks may help you *interpret* a number ("6% churn
> is high for enterprise") but they must not override a pre-committed threshold. Using a
> benchmark to retroactively excuse a breach is the retro-edit-the-rollback anti-pattern
> (cross-ref `references/anti-patterns.md` and Golden Rule 8/11).

---

## 9. Worked example — catching three implausible numbers in an intake

**User says (Phase 0):** "We're SMB self-serve, 14-day no-card trial. We convert 55% of trials
to paid, monthly churn is 1.5%, and I want to raise prices 35% on everyone next month. Gross
margin is 45%."

**Benchmark-driven flags you should raise, with the table cited:**

1. **55% trial→paid on a no-card trial is implausible (§2.1).** Opt-in/no-card trials typically
   convert 8–20%; 40–60% is the *opt-out/card-required* band. Either the trial actually requires
   a card (re-classify it) or the 55% is measured against a non-trial denominator. *Confidence:
   [soft] — confirm the trial type before modeling.* This matters because Phase 4 adoption is
   built on this number.

2. **1.5% monthly churn is optimistic for SMB self-serve (§4.1).** The segment runs 3–7% monthly.
   Modeling at 1.5% will badly overstate survival, especially compounded over a year
   (`1−(1−.015)^12 ≈ 17%` vs. a realistic `1−(1−.04)^12 ≈ 39%`). *Action:* keep the user's number
   as the base case **only if they can measure it**, but force the downside scenario to 4–5%.

3. **45% gross margin is below the subscription norm and below a typical floor (§7).** At 45% the
   business behaves more like services/infra; every tier must still clear the declared floor, and
   a 75% floor assumption elsewhere in the model would be inconsistent. *Action:* reconcile the
   margin floor with reality before modeling.

4. **A 35% increase on existing customers is high change-risk (§5.2).** This is in the
   "aggressive/corrective" band — it triggers the Phase 5 hard gate: cohorting, grandfathering,
   numeric churn guardrails, and a frozen rollback trigger are mandatory. Using the SMB baseline
   (§4.1), a defensible guardrail might be "abort if 30-day cohort gross churn > baseline × 1.5."

**Net intervention:** none of these numbers is *wrong* with certainty — but all four are outside
their priors, so each becomes an explicit, confidence-labeled assumption in the ledger rather
than a silent input. That is the entire purpose of this file: turn unexamined numbers into
flagged, sourced assumptions.

---

## 10. Citing benchmarks responsibly (the rules)

1. **Always state the confidence tag** ([firm] / [soft] / [directional]) when you quote a range.
2. **Always state the vintage** for vintage-sensitive metrics (NRR, expansion, discount depth).
3. **Always confirm the definition** (§1) before declaring a user's number high or low.
4. **Prefer the user's own measured data** over any prior here — benchmarks are for when the user
   has no data, or to challenge a number that *looks* guessed.
5. **Never use a benchmark to override a frozen threshold** in Phase 5/7 (see §8 boundary).
6. **Never present a benchmark as a target.** "Best-in-class is 130% NRR" is not an instruction to
   model 130%; it is context for judging plausibility.
7. **Log every benchmark comparison** to the ledger with the table cited, the definition used, and
   the confidence tag — so the assumption is auditable in the next cycle.

> **One-line summary to carry into every phase:** benchmarks tell you whether a number is
> *surprising*, not whether it is *correct*. They earn their place by making you ask the right
> follow-up question — never by replacing the user's measurement or a pre-committed threshold.
