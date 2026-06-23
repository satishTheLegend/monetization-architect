# references/revenue-modeling.md

**Phase 4 — Revenue & elasticity modeling.** Load this the moment you enter Phase 4. The
deliverable is a set of **at least three** modeled scenarios — base, an upside, and at least
one **downside** — each tying a price change to adoption, churn, expansion, and cost, then
rolling up to ARR, ARPA, gross margin, and NRR; one of those scenarios is **committed and
frozen**; and **every tier in the committed scenario clears the declared margin floor**. The
phase exit gate (`gate_check.py --phase 4`) reads the `model` ledger block and **fails** if
there are fewer than three scenarios, if no downside is present, if any scenario is missing
`arr`/`arpa`/`gross_margin`/`margin_floor_pass`, if `elasticity.assumption` is empty, if no
`committed` scenario is set, if `committed_frozen_at` is unset, or if `margin_floor_pass` is
false / `floor_breaches` is non-empty (Golden Rules 5 and 6).

A revenue model is not a forecast. You are not predicting the future to three significant
figures — you are **bounding** it. The job is to answer two questions deterministically:
(1) *Does the proposed pricing clear the margin floor under a believable downside?* and
(2) *How much does the answer move when adoption and churn move?* A single point estimate is
banned (Golden Rule 5) precisely because it hides the only number that matters — the spread.
Model the spread, commit to the point inside it you are willing to defend, freeze it, and move
on. The model is an input to a decision, not the decision.

> **Composition boundary.** This phase models *pricing* outcomes given a tier structure and a
> demand picture. It does not build a full company financial model, a cap table, or a fundraising
> projection. If the user needs CAC/LTV unit economics, a P&L, or a cash-runway model, note it and
> defer to a general product/finance skill — `monetization-architect` owns the price → revenue →
> margin link, not the whole business model.

---

## 1. The scenario object — the input contract

Each scenario is one row of `workspace/scenarios.json` and one object in the `model.scenarios`
ledger array. It is consumed verbatim by `scripts/revenue_model.py`. The schema is fixed; do not
invent fields the script will ignore.

| Field | Type | Meaning | Typical range / units |
| --- | --- | --- | --- |
| `name` | string | Scenario label; must be unique. One must contain a downside. | `"base"`, `"upside"`, `"downside"` |
| `price` | number | **Absolute monthly price per account** (or per value-metric unit) at the proposed new price point. `revenue_model.py` treats `price` as the absolute per-account monthly price — there is **no multiplier convention** in the script. If you are modeling a +20% increase off a $205 base, set `price = 246` (205 × 1.20) yourself and put the derivation in `elasticity.assumption`. | `$/account/mo` |
| `adoption` | number | Fraction of the modeled population that ends up paying at the new price after the change (1.0 = no one drops at all). For a price *increase* on existing customers, this is `1 − attrition`. | `0`–`1` |
| `churn` | number | **Monthly** gross voluntary churn rate applied over the modeled window. State the window. | `0.005`–`0.05` |
| `expansion` | number | **Monthly** expansion (upsell + seat/usage growth) as a fraction of starting MRR. | `0`–`0.04` |
| `unit_cost` | number | COGS per billing unit per period, in the same unit as `intake.cost_basis`. Drives `gross_margin`. | `$/account/mo` etc. |

**Output fields** the script computes and writes back into each scenario object (so the ledger
mirrors the script):

| Field | Type | How it is computed |
| --- | --- | --- |
| `arr` | number | Annualized recurring revenue = `paying_accounts × arpa_month × 12`. See §3. |
| `arpa` | number | **Annualized** revenue per paying account = `arpa_month × 12`. NOTE: the script's `arpa` output is the *annual* figure, not the monthly `price`. See §3.2. |
| `gross_margin` | number | `(price − unit_cost) ÷ price`, as a fraction. |
| `nrr` | number | Net revenue retention = `1 − churn + expansion` (single-period). See §3.3. |
| `margin_floor_pass` | bool | True iff `gross_margin ≥ intake.margin_floor` for this scenario **and** every tier within it. |

`revenue_model.py` **errors with a non-zero exit if fewer than three scenarios are supplied** —
the "≥3 scenarios" rule is enforced in code, not just in prose. It is also an error to supply zero
scenarios named or flagged as a downside; construct one per §4 before running.

### 1.1 Example `scenarios.json`

```json
[
  {"name": "base",     "price": 246, "adoption": 0.92, "churn": 0.018, "expansion": 0.012, "unit_cost": 44},
  {"name": "upside",   "price": 252, "adoption": 0.96, "churn": 0.014, "expansion": 0.018, "unit_cost": 44},
  {"name": "downside", "price": 238, "adoption": 0.85, "churn": 0.030, "expansion": 0.008, "unit_cost": 44}
]
```

(`price` is the absolute new monthly price per account: 246 = a +20% increase off a $205 base.)

Run:

```
python scripts/revenue_model.py \
  --scenarios workspace/scenarios.json \
  --base-customers 400 \
  --margin-floor 0.75 \
  --committed base \
  --out workspace/model_out.csv \
  --json workspace/model_out.json
```

The only required flags are `--base-customers` and `--margin-floor`; `--committed`, `--out`, and
`--json` are optional. There is **no** `--base-arpa` and **no** `--window-months` flag — the window
is fixed at 12 months (the annualization factor) and ARPA is derived from `price`, not a base.

Or expand a sweep instead of hand-writing scenarios (the script auto-builds the grid and still
enforces the ≥3 rule):

```
python scripts/revenue_model.py \
  --prices 226,246,266 --adoptions 0.95,0.90,0.85 --churns 0.018,0.025,0.030 \
  --expansion 0.012 --unit-cost 44 --base-customers 400 --margin-floor 0.75
```

Grid prices are also absolute per-account monthly prices. `--expansion` and `--unit-cost` are
single values applied across the whole grid (default 0 each).

---

## 2. The modeling workflow (step by step)

1. **Pull the anchors from the ledger.** Read `intake.margin_floor`, `intake.cost_basis`,
   `packaging.tiers` (price + target_segment + value_metric_allowance), and the WTP picture
   (`wtp.results` or `wtp.proxy.derived_range`). The model must be built on the *committed
   packaging*, not on hypothetical prices.
2. **Establish the baseline.** Today's paying customers, today's blended ARPA, today's churn.
   This is your zero point; everything is measured as a delta from it.
3. **Set the elasticity assumption (§5).** This is the single most important and most contestable
   input. Write it down with a `basis` confidence. Every scenario's `adoption` and `churn`
   derive from it.
4. **Build base / upside / downside (§4).** Vary adoption, churn, and expansion around the
   elasticity assumption. Keep `price` and `unit_cost` constant across the three unless you are
   explicitly modeling a different price point.
5. **Run `revenue_model.py`.** Get ARR, ARPA, gross margin, NRR, and `margin_floor_pass` per
   scenario.
6. **Run the margin-floor check (§6)** at the blended *and* per-tier level. Surface any tier that
   breaches even if the blend passes.
7. **Commit one scenario (§7)** — almost always `base`, never `upside`. Freeze it
   (`committed_frozen_at`) and log a `decision_history` `freeze` entry.
8. **Write the `model` ledger block** and run `gate_check.py --phase 4`.

---

## 3. The arithmetic (so the model is reproducible, not a black box)

All formulas below are what `revenue_model.py` implements. They are deterministic; given the same
inputs the script and a hand calculation must agree to rounding.

### 3.1 Population after the change

```
paying_accounts = base_customers × adoption
```

`adoption` already absorbs the attrition caused by the price change. For a new-customer-only
change, `adoption` applies to *new* logos and the existing base is modeled separately (or held
flat in a `legacy` scenario).

### 3.2 Revenue, ARPA, ARR

`price` is the absolute monthly price per account. The script nets churn and adds expansion into a
per-account monthly figure, then annualizes:

```
arpa_month = price × (1 − churn) + price × expansion
arr        = paying_accounts × arpa_month × 12
arpa       = arpa_month × 12                # the script's `arpa` output is ANNUAL, not the monthly price
```

So the `arpa` column the script prints is the annualized per-account revenue (e.g. monthly
`price` 246 → `arpa` ≈ 2934), **not** the monthly price you fed in. If you are modeling a price
*increase*, compute the new absolute price yourself (old × multiplier) and pass that as `price`.

### 3.3 Net revenue retention (NRR) over the window

NRR captures the dynamic effect of churn and expansion on the *existing* book. The script reports a
**single-period** NRR (it does not compound over the window):

```
nrr = 1 − churn + expansion
```

So `churn = 0.018`, `expansion = 0.012` → `nrr = 0.994` (the value the script emits). NRR < 1.0
means the book is shrinking on a same-customer basis; NRR > 1.0 means expansion outruns churn (the
goal). If you want a compounded multi-month view, compute `(1 − churn + expansion)^m` by hand for
your own narrative, but note the script's `nrr` field is the single-period figure above. For a
price increase, a transient NRR dip in the first window is expected; the model should show it
recovering, and the *downside* should show how deep the dip goes.

### 3.4 Gross margin

```
gross_margin = (price − unit_cost) ÷ price
```

The script computes this directly from the per-account `price` and `unit_cost` (equivalently
`(mrr − paying_accounts × unit_cost) ÷ mrr`, since the account count cancels). With `price = 246`
and `unit_cost = 44`, `gross_margin = (246 − 44)/246 = 0.8211`.

Gross margin must be computed **per tier** as well as blended, because a low-priced tier with the
same unit cost can breach the floor while the blend passes (§6).

### 3.5 Worked single-scenario hand calculation (the `base` row)

Inputs: `base_customers = 400`, `price = 246` (absolute monthly $/account), `adoption = 0.92`,
`churn = 0.018/mo`, `expansion = 0.012/mo`, `unit_cost = 44`, window = 12 (fixed).

```
paying_accounts = 400 × 0.92                       = 368
arpa_month      = 246 × (1 − 0.018) + 246 × 0.012  = 244.524
arr             = 368 × 244.524 × 12               = 1,079,817.98   (script: arr = 1079817.98)
arpa            = 244.524 × 12                      = 2934.29        (script's annualized `arpa`)
gross_margin    = (246 − 44) / 246                  = 0.8211
nrr             = 1 − 0.018 + 0.012                 = 0.994
```

These are the exact values `revenue_model.py` emits for the `base` row (see §9). The script's
`arpa` field is the **annualized** per-account revenue (2934.29), not the monthly `price` (246);
do not confuse the two when transcribing into the ledger.

---

## 4. The three scenarios (base / upside / downside)

You must run **at least three**, and **at least one must be a genuine downside** (Golden Rule 5).
Two optimistic scenarios and a "base" do not count.

### 4.1 Base — what you actually expect

The most likely outcome given your elasticity assumption at its central estimate. This is almost
always the scenario you commit. Adoption and churn sit at the midpoint of your believable range.

### 4.2 Upside — if elasticity is gentler than feared

Buyers are less price-sensitive than assumed: higher adoption, lower churn, stronger expansion.
Useful for sizing the prize, **never** for committing — committing to upside is how teams ship a
price change that craters when reality lands on base or below.

### 4.3 Downside — the one that protects you (construct it deliberately)

The downside is not "base minus 5%." It is a coherent **pessimistic-but-plausible** world:

- **Adoption:** apply roughly **2× the attrition** of base. If base assumes 8% drop at +20%,
  downside assumes ~16%.
- **Churn:** lift monthly churn to the top of your believable range (commonly **1.5–2× baseline**
  for the rollout window).
- **Expansion:** cut it (price-shocked customers don't expand; some contract).
- **Hold price and unit_cost constant** so the downside isolates *demand* risk, not cost risk.

The downside's job is to answer: *if this goes worse than expected, do we still clear the margin
floor and is the revenue still acceptable?* If the downside breaches the floor, the pricing is not
ready — re-tier or re-price, do not "hope for base."

### 4.4 Downside construction decision table

| Change-risk class (`meta.change_risk_class`) | Downside attrition vs. base | Downside churn vs. baseline | Downside expansion |
| --- | --- | --- | --- |
| `low` | ~1.5× base attrition | ~1.5× baseline churn | base × 0.75 |
| `medium` | ~2× base attrition | ~1.8× baseline churn | base × 0.5 |
| `high` | ~2.5× base attrition | ~2× baseline churn | base × 0.25 (or 0) |

Higher change-risk ⇒ harsher downside ⇒ a more demanding margin-floor test before you are allowed
to ship. This is intentional: the riskier the change, the more conservative the case it must
survive.

---

## 5. Elasticity — the load-bearing assumption

Price elasticity of demand `ε` measures how quantity demanded responds to price:

```
ε = (% change in quantity) ÷ (% change in price)
```

`ε` is negative (raise price → demand falls). `|ε| > 1` = elastic (revenue falls when you raise
price); `|ε| < 1` = inelastic (revenue rises when you raise price). Most B2B SaaS with a sticky,
mission-critical product is **inelastic in the short run** (`|ε|` ≈ 0.2–0.6), which is *why* price
increases usually raise revenue despite some churn — but the elasticity is segment-specific and
non-linear (it bends sharply once you cross a buyer's WTP ceiling).

### 5.1 How to set the elasticity assumption — in priority order

1. **WTP-derived (preferred, highest confidence).** If Phase 2 produced a Van Westendorp or
   Gabor-Granger result, derive adoption directly from the demand curve. The fraction of
   respondents who accept the new price *is* your adoption estimate; the slope of acceptance vs.
   price near your point estimate *is* your local elasticity. Set `elasticity.basis = "high"` or
   `"medium"` depending on sample size.
2. **Analogy / prior-cycle (medium).** Use a documented elasticity from a comparable prior price
   change (yours or a close competitor's). The `learnings` block from a previous cycle is the best
   source — last time's actual churn lift is this time's elasticity prior.
3. **Assumed (low — flag it).** When you have neither, assume a churn lift and label it `low`
   confidence. A defensible default for sticky B2B SaaS: **a +20% price increase produces a
   5–10% one-time voluntary-churn lift over the rollout window, concentrated in the most
   price-sensitive segment.** State it, flag it `low`, and **widen the downside** (use the
   `high`-risk row in §4.4) to compensate for the uncertainty.

> **Never** let a `low`-confidence elasticity silently anchor a committed scenario without a
> harsher downside. The whole point of confidence labels is that uncertainty must show up as a
> wider modeled spread, not as false precision.

### 5.2 Translating elasticity into adoption and churn

Given an assumed churn lift `Δ` for a price move of `+p%`:

```
downside_adoption ≈ 1 − (Δ_high)          # Δ_high = top of your churn-lift range
base_adoption     ≈ 1 − (Δ_mid)
upside_adoption   ≈ 1 − (Δ_low)
```

Segment the lift when segments differ materially (SMB is usually ~2× as price-sensitive as
mid-market/enterprise). Model the blended attrition as the size-weighted average, and **note the
worst segment separately** — a blended pass can hide a segment that is hemorrhaging.

### 5.3 Sensitivity sweep

Beyond the three named scenarios, run a sweep to find the breaking points the committed decision
must respect:

- **Adoption sweep:** at what adoption does the committed scenario breach the margin floor? Below
  what adoption does ARR fall under today's ARR (i.e. the increase *loses* money)?
- **Churn sweep:** at what monthly churn does NRR fall below 1.0 / below an acceptable floor?

Use `--adoptions` / `--churns` grid flags to generate the sweep table. The sweep does not commit
anything; it tells you how much headroom the committed scenario has, which directly informs the
**guardrail thresholds** you will freeze in Phase 5. (The adoption/churn level at which the model
goes red is a natural candidate for the rollback trigger threshold.)

---

## 6. The margin-floor check (Golden Rule 6 — a hard gate input)

**Every tier must clear `intake.margin_floor`, not just the blend.** This is the most common way a
revenue model passes review and still loses money: the blended margin looks fine because a fat
enterprise tier carries a thin entry tier that is actually underwater.

### 6.1 Procedure

1. Compute `gross_margin` **per tier** at the committed scenario's price and adoption.
2. Compare each tier's margin to `intake.margin_floor`.
3. Any tier with `tier_margin < margin_floor` is a **breach**: add its name to
   `model.floor_breaches`.
4. `model.margin_floor_pass = true` **only if** `floor_breaches` is empty.
5. If there is a breach, you may **not** advance Phase 4. Options: raise the breaching tier's
   price, raise its value-metric allowance (so usage cost is covered), reduce its COGS, or remove
   the tier. Re-tiering loops back to Phase 3.

### 6.2 Per-tier margin worked check (Acme example)

Floor = 0.75. Unit cost = $11/account/month. Allocated/blended fixed cost pushes effective COGS
higher on cheap tiers.

| Tier | Price | Effective COGS/acct | Gross margin | vs. floor 0.75 |
| --- | ---: | ---: | ---: | --- |
| Starter | $59 | $11 | (59−11)/59 = **0.81** | PASS |
| Growth | $179 | $13 (more usage) | (179−13)/179 = **0.93** | PASS |
| Scale | $479 | $30 (CSM + SLA load) | (479−30)/479 = **0.94** | PASS |

All three clear 0.75 → `margin_floor_pass = true`, `floor_breaches = []`. Had Starter been priced
at $39 with the same $11 COGS plus a $4 support load, its margin would be (39−15)/39 = **0.62** — a
breach that blocks the phase regardless of how healthy Growth and Scale look.

> **Watch the support-heavy entry tier.** The classic breach is a cheap self-serve tier that
> nonetheless generates human support tickets. Either fence support out of the entry tier or price
> it to cover the real cost.

---

## 7. Discounting, expansion, and NRR effects

The headline price is not the realized price. Model the leakage and the upside.

### 7.1 Discounting

- **Annual incentive** (`packaging.annual_incentive.discount_pct`): a 2-months-free annual plan is
  ~17% off list. Model it as a reduction to realized ARPA for the fraction of accounts on annual.
  It trades margin for cash and a longer churn window — usually net-positive on retention, but it
  *does* lower realized ARPA, so reflect it.
- **Sales discounting:** if reps discount, the realized price is below list. Model a realistic
  **average discount** (e.g. 10–15% on mid/enterprise) rather than list price, or the model will
  systematically over-state revenue. Put the discount assumption in `elasticity.assumption` /
  `decision_history`.

### 7.2 Expansion and NRR

Expansion is the engine that makes a chosen value metric pay off (the whole point of scoring metrics
on *scalability* in Phase 1). Model it as a monthly fraction of starting MRR. A healthy committed
scenario should show NRR trending toward / above 1.0 once the post-increase shock passes; the
downside should still show NRR not collapsing below an acceptable floor. If your committed NRR is
below 1.0 with no path back above it, the increase is buying short-term revenue at the cost of a
shrinking book — flag it.

---

## 8. Committing and freezing a scenario (Golden Rules 5, and I4 in state-and-ledger)

- **Commit `base`, not `upside`.** The committed scenario is the one you will be held to and the one
  Phase 7 reconciliation measures actuals against. Committing optimism guarantees a "miss."
- **Set `model.committed` to the scenario name** and **`model.committed_frozen_at` to a timestamp**.
- **Log a `decision_history` `freeze` entry** with the owner who accepts the commitment.
- After freezing, the committed scenario's modeled values are what `reconcile.py` compares actuals
  to in Phase 7 (per I4 in `state-and-ledger.md`). You may not edit the frozen scenario to make a
  later variance disappear; a genuine change is an `override` with an owner and does not retro-change
  what the current rollout reconciles against.

---

## 9. Worked example — Acme Reports, +20% increase (full three scenarios)

Consistent with the worked ledger in `state-and-ledger.md`. Baseline: 400 customers, blended ARPA
$205/mo today, baseline monthly churn 0.018, expansion 0.012, unit cost $44/account/mo, margin floor
0.75, window 12 months, change-risk = `medium`. The +20% increase makes the new absolute base price
$246/mo (205 × 1.20); upside/downside vary the realized price slightly with discount/mix.

**Elasticity assumption (`medium` basis, partly WTP-derived):** "+20% produces ≈8% voluntary churn
lift for SMB and ~4% for Mid over the 12-month rollout; blended ≈ 8% attrition at base. VW RAP_high
of $210 sits above the new top-tier price, supporting limited attrition."

The table below is the actual `revenue_model.py` output (run with `--base-customers 400
--margin-floor 0.75 --committed base`). `price` is the absolute monthly $/account; `ARPA` and `ARR`
are the script's annualized figures:

| Scenario | price | adoption | churn/mo | expansion/mo | ARPA (annual) | paying | ARR | gross_margin | NRR | margin pass |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| base | 246 | 0.92 | 0.018 | 0.012 | 2934.29 | 368 | 1,079,817.98 | 0.8211 | 0.994 | PASS |
| upside | 252 | 0.96 | 0.014 | 0.018 | 3036.10 | 384 | 1,165,860.86 | 0.8254 | 1.004 | PASS |
| downside | 238 | 0.85 | 0.030 | 0.008 | 2793.17 | 340 | 949,677.12 | 0.8151 | 0.978 | PASS |

**Reading it:**
- Downside applies ~2× base attrition (16% drop → adoption 0.85) and ~1.7× baseline churn, per the
  `medium`-risk row of §4.4. Its ARR (~$950K) lands *just below* today's book (400 × $205 × 12 ≈
  $984K) — the increase is still margin-defensible (gross margin 0.8151 > 0.75) but the downside
  shows the increase can be revenue-neutral-to-slightly-negative if demand really disappoints, which
  is exactly the spread the model exists to surface.
- Every scenario clears the margin floor; `floor_breaches = []`.
- **Commit `base`**, freeze it at `2026-07-10T16:00:00Z`, log the freeze.
- The downside's churn level (0.030/mo) and the adoption breaking point from the sweep directly seed
  the Phase 5 **guardrail** (churn > 0.030 → alert) and **rollback trigger** (churn > 0.036 ≈ 2×
  baseline → revert). The model is not just a revenue picture — it is where the guardrail numbers
  come from.

### 9.1 Resulting `model` ledger block

```json
// model
{
  "scenarios": [
    {"name": "base",     "price": 246, "adoption": 0.92, "churn": 0.018, "expansion": 0.012, "unit_cost": 44, "arr": 1079817.98, "arpa": 2934.29, "gross_margin": 0.8211, "nrr": 0.994, "margin_floor_pass": true},
    {"name": "upside",   "price": 252, "adoption": 0.96, "churn": 0.014, "expansion": 0.018, "unit_cost": 44, "arr": 1165860.86, "arpa": 3036.1, "gross_margin": 0.8254, "nrr": 1.004, "margin_floor_pass": true},
    {"name": "downside", "price": 238, "adoption": 0.85, "churn": 0.030, "expansion": 0.008, "unit_cost": 44, "arr": 949677.12, "arpa": 2793.17, "gross_margin": 0.8151, "nrr": 0.978, "margin_floor_pass": true}
  ],
  "elasticity": {"assumption": "+20% → ≈8% voluntary churn lift SMB / ~4% Mid over 12mo; blended ~8% attrition at base; VW RAP_high $210 supports limited attrition", "basis": "medium"},
  "committed": "base",
  "committed_frozen_at": "2026-07-10T16:00:00Z",
  "margin_floor_pass": true,
  "floor_breaches": []
}
```

---

## 10. Phase 4 exit checklist (1:1 with `gate_check.py --phase 4`)

Run through this before advancing; the gate enforces every line.

1. `model.scenarios` has **≥3** entries.
2. At least one scenario is a genuine **downside** (harsher adoption/churn per §4.4), not base-minus.
3. Each scenario has `arr`, `arpa`, `gross_margin`, `nrr`, and `margin_floor_pass`.
4. `elasticity.assumption` is non-empty and carries a `basis` confidence; if `low`, the downside was
   widened to compensate.
5. Per-tier margin check done; `model.margin_floor_pass = true` **and** `model.floor_breaches` is empty.
6. `model.committed` names a real scenario (almost always `base`), and `committed_frozen_at` is set.
7. A `decision_history` `freeze` entry exists with an owner.
8. The Markdown ledger block and `ledger.json` mirror agree (I2); `meta.updated_at` and
   `meta.current_phase` bumped.
9. `gate_check.py --phase 4` returns **PASS** (exit 0).

If `goal` involves a live change to existing customers, the next stop is **Phase 5** — and you may
not stop before its rollback-trigger hard gate. The downside churn level and sweep breaking points
you just computed are the inputs to the guardrails and rollback threshold you will freeze there.
Load `references/price-migration.md`.
