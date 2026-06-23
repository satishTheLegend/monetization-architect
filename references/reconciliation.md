# Reconciliation — Post-Change Readout, Verdict & Learnings (Phase 7)

Reference for **Phase 7 (Post-change readout & iterate)**. Load this the moment the user hands
you an `actuals.csv` after a live price change. This file owns the contract for
`scripts/reconcile.py`, the deterministic **hold / adjust / rollback** verdict tree, the metric
formulas reconciliation uses, the `reconciliation` and `learnings` ledger blocks, and the
hand-off that seeds the next pricing cycle.

**Governing rules (from SKILL.md golden rules 10, 11, and invariants I4–I6):**

- **The skill never reads the billing system.** Actuals enter only via the user-provided
  `workspace/actuals.csv` matching the Phase 6 schema. Every reconciled value is labeled
  `source: user_supplied`. If the file is missing, malformed, or empty, you do **not** invent
  numbers — you stop and ask for the export (I5, I6).
- **Reconcile against the *committed* model and the *frozen* thresholds — never against revised
  numbers (I4, golden rule 11).** `reconcile.py` reads `model.committed`, `migration.guardrails`,
  and `migration.rollback_trigger.threshold` *as frozen in `ledger.json`*. If someone edited a
  frozen threshold after launch to make a breach disappear, that is an I4 violation and the
  reconciliation is invalid.
- **The verdict is deterministic, not a vibe.** The same actuals + the same frozen ledger always
  produce the same verdict. A human (`decided_by`) *accepts* the verdict and owns the action; they
  do not get to argue the arithmetic.

**Phase 7 entry gate:** the user has provided `workspace/actuals.csv` whose columns match
`instrumentation.actuals_schema.columns` (default: `customer_id, cohort, plan_before, plan_after,
mrr_before, mrr_after, status, event_date`), AND the rollout monitoring `window_days` has elapsed
(or you are doing an explicit interim read — label it as interim).

**Phase 7 exit gate (gate_check.py --phase 7):** a `reconciliation.per_metric` table (≥1 metric)
computed from the ingested actuals; a `verdict ∈ {hold, adjust, rollback}`; a `verdict_rationale`
that cites which frozen threshold(s) were/weren't breached; a `decided_by` human owner; a
`decided_at` timestamp; and a `learnings.items` list (≥1) carried to the next cycle.

---

## 1. The reconciliation method (what `reconcile.py` does, step by step)

`reconcile.py --actuals workspace/actuals.csv --ledger workspace/ledger.json` performs a pure,
deterministic, stdlib-only computation. No network, no fabrication. The steps:

1. **Load the frozen contract.** Read from `ledger.json`:
   - the committed scenario `model.scenarios[model.committed]` → the **modeled** baselines
     (`churn`, `expansion`, `arpa`, `adoption`);
   - `migration.guardrails[]` → the frozen guardrail `{metric, baseline, threshold, comparator,
     window_days}`;
   - `migration.rollback_trigger` → the frozen `{metric, threshold, comparator, window_days}`;
   - `intake.margin_floor` and `cost_basis` → for the margin re-check.
2. **Validate the actuals file.** Confirm the header equals
   `instrumentation.actuals_schema.columns`. Drop rows with a malformed `event_date` or a missing
   `customer_id`, and **count** them (`rows_dropped`). If >5% of rows drop, emit a data-quality
   warning — a noisy export can fake or hide a breach.
3. **Window-filter.** Keep only rows whose `event_date` falls inside the monitoring window
   (`rollback_trigger.window_days` ending at the latest `event_date`, or a `--window-end` you
   pass). Reconciling outside the frozen window is comparing against the wrong thresholds.
4. **Aggregate the live metrics** from the rows (formulas in §2). Compute per cohort **and**
   pooled, because the rollback trigger condition often reads "in *any* live cohort" — a pooled
   number can mask a single cohort blowing up.
5. **Compute per-metric variance** vs. the committed model: `variance = actual − modeled`.
6. **Flag breaches** against the **frozen** thresholds using the frozen `comparator` (§3). A metric
   `breach: true` iff `comparator(actual, threshold)` is true in *any in-scope cohort* for that
   metric's scope.
7. **Apply the verdict decision tree** (§4) → `hold | adjust | rollback`.
8. **Write** `workspace/reconciliation.json` and print the table; you transcribe it into the
   `reconciliation` ledger block and add a `decision_history` entry.

`reconcile.py` **never** edits the ledger's frozen fields and **never** synthesizes a row. If it
cannot compute a metric (no rows for it), it reports `actual: null, breach: null` for that metric —
a null is not a pass.

---

## 2. Metric formulas (must match instrumentation.md and the scenario model)

These are the canonical definitions reconciliation uses. They must agree with the `definition`
strings in the `instrumentation.metrics[]` block and with how the committed scenario was modeled,
or you are comparing apples to oranges.

| Metric | Formula (over the window, per scope) | Modeled source | Notes |
| --- | --- | --- | --- |
| `gross_voluntary_churn` | `voluntary_cancels / active_at_window_start` | committed `scenario.churn` | Voluntary only — exclude involuntary (failed-card) churn; tag it separately. Counted from `status = "canceled"` rows that are not payment-failure. |
| `downgrade_rate` | `plan_down_moves / active_at_window_start` | (modeled as a fraction of the elasticity assumption) | A `plan_changed` row where `mrr_after < mrr_before`. Downgrades are the *quiet* failure mode of an increase — always reconcile them. |
| `arpa` | `sum(mrr_after of active) / count(active)` | committed `scenario.arpa` | Average revenue per account at window end. Rising ARPA with flat churn is the success signal. |
| `expansion_rate` / `nrr` | `(start_mrr + expansion − contraction − churn_mrr) / start_mrr` | committed `scenario.nrr` | NRR < 1 after an increase means the increase is being clawed back by downgrades/churn. |
| `conversion` | `new_paid / eligible` (new-customer scope only) | committed `scenario.adoption` | Only meaningful for `new_only` / new-customer cohorts; null for at-renewal existing-base reconciliations. |
| `realized_price_lift` | `mean(mrr_after / mrr_before) − 1` over accounts that took the new price | the intended % increase | Tells you whether the *list* increase actually landed (discounts/grandfathering erode it). |
| `gross_margin` | `(arpa − cogs_per_unit) / arpa` (blended over active) | committed `scenario.gross_margin` | Re-check vs `intake.margin_floor`; a discount-heavy save campaign can quietly breach the floor. |

**Scope discipline.** `gross_voluntary_churn`, `downgrade_rate`, `nrr`, `arpa`, and
`gross_margin` are computed for the **affected** cohorts (the ones who actually got the new price),
**excluding the hold-out cohort**. The hold-out is your counterfactual: report its churn/ARPA
**separately** as `holdout_*` so you can attribute the delta to the price change rather than to
seasonality. `conversion` is computed only for new-customer scope.

---

## 3. Comparator semantics (how a breach is decided)

A guardrail/trigger fires when `comparator(actual, threshold)` is **true**. The comparators match
the ledger enum and `gate_check.py`:

| `comparator` | Breach when | Typical metric |
| --- | --- | --- |
| `gt` | `actual > threshold` | churn, downgrade, contraction — "too high" is bad |
| `gte` | `actual >= threshold` | same, inclusive boundary |
| `lt` | `actual < threshold` | ARPA, NRR, conversion — "too low" is bad |
| `lte` | `actual <= threshold` | same, inclusive boundary |

**Boundary rule.** The boundary is decided *only* by the frozen `comparator`. If the trigger was
frozen as `gt 0.036`, then `actual = 0.036` is **not** a breach; `0.0361` is. Do not "round up to be
safe" — the threshold was frozen precisely so the call is unambiguous after the fact.

**Any-cohort rule.** If the rollback condition text says "in any live cohort," the breach is
evaluated per cohort and fires if **any** affected cohort breaches, even when the pooled number is
clean. Reconcile per cohort first, pooled second.

---

## 4. The verdict decision tree (deterministic)

Evaluate in order. Stop at the first matching rule. `R` = the frozen `rollback_trigger`; `G` = the
set of frozen `guardrails[]`.

```
START
 ├─ 1. Does the actual breach the ROLLBACK trigger R?
 │      (comparator_R(actual_R, threshold_R) == true, in any in-scope cohort)
 │        └─ YES → verdict = ROLLBACK     [stop]
 │
 ├─ 2. Does the actual breach ANY guardrail in G (but not R)?
 │        └─ YES → verdict = ADJUST       [stop]
 │
 ├─ 3. Is any committed-model metric materially worse than modeled
 │      but still inside all frozen thresholds?
 │      (|variance| beyond the "material" band in §4.1, no threshold breached)
 │        └─ YES → verdict = ADJUST       [stop]
 │
 ├─ 4. Did >5% of actuals rows drop, or is a guardrail metric uncomputable
 │      (actual == null) for an affected cohort?
 │        └─ YES → verdict = ADJUST (data-quality hold)   [stop]
 │              (do NOT call hold on unverifiable data; fix the export first)
 │
 └─ 5. Otherwise (all frozen thresholds clear, variances within band, data clean)
          → verdict = HOLD
```

### 4.1 The "material variance" band (rule 3)

Rule 3 catches the case where nothing has *breached* yet but the model is clearly wrong and you
should tune before the next cohort. Default material bands (override per cycle and record in
`decision_history` if you change them):

| Metric | Material if variance exceeds | Direction that matters |
| --- | --- | --- |
| `gross_voluntary_churn` | +0.5× the gap between baseline and threshold | worse (higher) |
| `downgrade_rate` | +0.5× the gap between baseline and threshold | worse (higher) |
| `arpa` | ±10% of modeled | lower = concern, higher = upside note |
| `nrr` | −2 percentage points vs modeled | lower |
| `realized_price_lift` | actual lift < 60% of intended lift | lower |

A breach (rules 1–2) **always** dominates a material-variance signal (rule 3). You never downgrade
a rollback to an adjust because "the trend looks fine."

### 4.2 What each verdict means operationally

| Verdict | Meaning | Required next action |
| --- | --- | --- |
| **HOLD** | The change is working within all frozen thresholds. | Continue the rollout to remaining cohorts. Keep monitoring through the full window. Log learnings. |
| **ADJUST** | A guardrail (not the rollback trigger) tripped, or the model was materially off, or data is unverifiable. | **Pause the next cohort.** Diagnose (which cohort, which segment). Options: extend grandfathering, soften the increase for the affected cohort, improve comms, or re-cut cohorts. Re-reconcile before resuming. Do **not** roll back the already-changed cohorts unless the rollback trigger fires. |
| **ROLLBACK** | The frozen rollback trigger breached. | Execute the rollback playbook in `price-migration.md` immediately: revert pricing for affected cohorts, send the rollback-comms template, restore grandfathering, halt remaining cohorts. The `rollback_trigger.owner` owns execution. Then capture learnings and decide whether to re-attempt with a smaller increase. |

---

## 5. The `reconciliation` ledger block (what you write)

After running `reconcile.py`, transcribe `reconciliation.json` into the ledger `reconciliation`
block (schema in `state-and-ledger.md` §3.9). Field-for-field:

```json
// reconciliation
{
  "per_metric": [
    {"metric": "gross_voluntary_churn", "modeled": 0.018, "actual": 0.024, "variance": 0.006, "breach": false},
    {"metric": "downgrade_rate",        "modeled": 0.020, "actual": 0.041, "variance": 0.021, "breach": false},
    {"metric": "arpa",                  "modeled": 2934.29, "actual": 2992, "variance": 57.71, "breach": false},
    {"metric": "nrr",                   "modeled": 0.994, "actual": 0.989, "variance": -0.005,"breach": false}
  ],
  "verdict": "hold",
  "verdict_rationale": "Churn 0.024 < rollback 0.036 and < guardrail 0.030; downgrade 0.041 < guardrail 0.060; ARPA above model; NRR within band. No frozen threshold breached → hold.",
  "decided_by": "VP Growth (J. Rivera)",
  "decided_at": "2026-09-30T16:30:00Z"
}
```

**Field rules:**

- `per_metric[].modeled` comes from the **committed** scenario, never a later edit.
- `per_metric[].actual` is `source: user_supplied`; if a metric was uncomputable, write
  `"actual": null, "breach": null` — do not omit the row and do not guess.
- `verdict` must equal the output of the §4 tree applied to this `per_metric` table. If your
  written verdict disagrees with the tree, the tree wins and you have a transcription bug.
- `verdict_rationale` must **name the specific frozen thresholds** and say breach or no-breach for
  each guardrail and the rollback trigger. "Looks fine" is not a rationale.
- `decided_by` is the human who accepts the verdict and owns the action — typically the
  `rollback_trigger.owner` for a rollback. Add a matching `decision_history` entry of type
  `decision` (or `override` if a human overrides the deterministic verdict — which requires an
  owner and an explicit reason; see §7).

---

## 6. Learnings capture (the `learnings` ledger block)

Reconciliation is worthless if the next cycle re-makes the same mistake. Persist what the actuals
taught you so they seed the next Phase 1 (metric) and Phase 4 (model). Each item:

```json
// learnings
{
  "items": [
    {"topic": "elasticity",  "observation": "Actual SMB churn lift (~6pts) was below the 8pt modeled assumption", "action_next_cycle": "Loosen the downside churn assumption to ~6% for SMB", "confidence": "medium"},
    {"topic": "comms",       "observation": "CSM-led cohort (C3) had the lowest downgrade rate", "action_next_cycle": "Front-load CSM outreach for high-ARR accounts next increase", "confidence": "medium"},
    {"topic": "value_metric","observation": "Data-source overage drove most expansion revenue", "action_next_cycle": "Re-score data-sources vs. seats at Phase 1; consider lowering the included allowance", "confidence": "low"}
  ]
}
```

**What to look for (a checklist of high-value learnings):**

| Learning topic | The question it answers | Where it seeds the next cycle |
| --- | --- | --- |
| `elasticity` | Was actual churn/downgrade above or below the modeled assumption? | Phase 4 — tighten/loosen the churn & adoption assumptions; correct the downside case. |
| `value_metric` | Did expansion/overage concentrate on the metric we chose, or another? | Phase 1 — re-score candidates; the market may be voting for a different metric. |
| `segmentation` | Did one segment churn far more than another at the same increase? | Phase 0/2 — re-cut segments; vary the increase by segment next time. |
| `comms` | Which channel/template cohort had the lowest churn & downgrade? | Phase 5 — reuse the winning comms; front-load it for high-ARR. |
| `grandfathering` | Did the grandfather window reduce churn enough to justify the deferred revenue? | Phase 5 — tune the grandfather duration. |
| `packaging` | Did customers downgrade to a specific tier (a fence leak)? | Phase 3 — fix the fence the downgraders escaped through. |
| `realized_price_lift` | How much of the list increase actually landed after discounts? | Phase 4 — model the *realized* lift, not the list lift. |

**Confidence discipline (golden rule 13):** one rollout is one data point. Label single-cycle
learnings `low`–`medium`; only after a metric repeats across cycles does it earn `high`. Never let
a `low`-confidence learning silently become a frozen assumption next cycle without re-validation.

---

## 7. Overriding the deterministic verdict (rare, owner-gated)

The verdict tree is deterministic, but a human owner may have context the data lacks (a known
billing-export bug, a one-off enterprise churn unrelated to price). An override is allowed **only**
under I4 discipline:

1. The override is recorded as a `decision_history` entry of type `override` **with an owner and a
   written reason**. No anonymous overrides.
2. The override **does not edit the frozen thresholds** to make the breach vanish — that is the I4
   violation reconciliation exists to prevent. The frozen numbers stay frozen; the override is a
   documented human judgment layered *on top of* the recorded breach.
3. You **cannot** override a `rollback` to a `hold` to ship anyway without remediating the cause.
   The most an owner may do is downgrade `rollback → adjust` while they execute a targeted fix
   (e.g. the churn was one enterprise logo lost to acquisition, confirmed out-of-band) — and the
   original `rollback` finding stays in the ledger.
4. If the override leans on data the skill cannot see, label that data `source: user_supplied,
   confidence: <level>` and say so in the rationale.

The default is to **trust the tree**. Overrides are the exception, are auditable forever, and never
rewrite history.

---

## 8. Next-cycle hand-off

When the user starts the next pricing cycle (a new `cycle_id`), the prior `learnings` block is the
warm start:

- **Carry `learnings.items` into the new cycle's Phase 0 `decision_history`** as `assumption`
  entries so the provenance is visible — e.g. "downside churn loosened to 6% per
  acme-2026-q3-increase learning."
- **Phase 1:** if a `value_metric` learning suggested the market is voting for a different metric,
  re-run the scoring rubric rather than carrying the old `chosen` forward unexamined.
- **Phase 4:** apply elasticity/realized-lift corrections to the modeled assumptions; the
  downside case should reflect what actually happened, not the prior optimism.
- **Phase 5:** reuse the winning comms template and the grandfather duration that worked; drop the
  fence the downgraders escaped through.
- **Confidence promotion:** a learning that repeats across two cycles may be promoted from
  `medium` to `high`. A learning contradicted by the new cycle is logged as a `correction`, not
  silently dropped.

Each cycle's reconciliation should make the next cycle's model tighter. If the same elasticity
surprise recurs, your model — not the market — is the problem.

---

## 9. Worked example A — actuals clear all thresholds → HOLD

**Setup.** The "Acme Reports" 20% increase (committed scenario `base`). Frozen contract:

- committed `churn = 0.018`, `arpa = 2934.29` (annualized; monthly price $246), `nrr = 0.994`;
- guardrails: `gross_voluntary_churn gt 0.030 / 30d`, `downgrade_rate gt 0.060 / 30d`;
- rollback trigger: `gross_voluntary_churn gt 0.036 / 30d` (2× baseline), owner VP Growth.

**Ingested actuals (window-filtered, affected cohorts, hold-out excluded):**

| Metric | Modeled | Actual | Variance | Frozen threshold | Breach? |
| --- | --- | --- | --- | --- | --- |
| gross_voluntary_churn | 0.018 | 0.024 | +0.006 | rollback gt 0.036 / guardrail gt 0.030 | no (0.024 < 0.030) |
| downgrade_rate | 0.020 | 0.041 | +0.021 | guardrail gt 0.060 | no (0.041 < 0.060) |
| arpa (annual) | 2934.29 | 2992 | +57.71 | — (success metric) | no |
| nrr | 0.994 | 0.989 | −0.005 | material band −0.02 | no (within band) |

**Verdict tree:** rule 1 (rollback) — no breach. Rule 2 (guardrails) — no breach. Rule 3
(material variance) — churn variance +0.006 is below 0.5× the (0.030−0.018)=0.012 gap → 0.006, so
it sits exactly at the edge but the *threshold* is not breached and ARPA/NRR are within band → no.
Rule 4 (data quality) — 2% rows dropped, clean. Rule 5 → **HOLD.**

**Action:** continue rollout to remaining cohorts; keep monitoring. Learnings: SMB churn lift was
below the modeled assumption (loosen the downside next cycle); the CSM cohort downgraded least.

---

## 10. Worked example B — churn breaches the rollback trigger → ROLLBACK

**Setup.** Same frozen contract as Example A. A more aggressive 25% increase was shipped to cohort
C1 first.

**Ingested actuals (cohort C1, 30-day window):**

| Metric | Modeled | Actual | Variance | Frozen threshold | Breach? |
| --- | --- | --- | --- | --- | --- |
| gross_voluntary_churn | 0.018 | 0.041 | +0.023 | rollback gt 0.036 / guardrail gt 0.030 | **YES** (0.041 > 0.036) |
| downgrade_rate | 0.020 | 0.072 | +0.052 | guardrail gt 0.060 | yes (0.072 > 0.060) |
| arpa (annual) | 2934.29 | 2910 | −24.29 | — | no |

**Verdict tree:** rule 1 — `gross_voluntary_churn` 0.041 `gt` the frozen rollback threshold 0.036
**in cohort C1** → **ROLLBACK.** Stop; the downgrade and ARPA results are moot for the verdict (the
rollback trigger dominates).

**`reconciliation` block:**

```json
// reconciliation
{
  "per_metric": [
    {"metric": "gross_voluntary_churn", "modeled": 0.018, "actual": 0.041, "variance": 0.023, "breach": true},
    {"metric": "downgrade_rate",        "modeled": 0.020, "actual": 0.072, "variance": 0.052, "breach": true},
    {"metric": "arpa",                  "modeled": 2934.29, "actual": 2910, "variance": -24.29, "breach": false}
  ],
  "verdict": "rollback",
  "verdict_rationale": "Cohort C1 gross_voluntary_churn 0.041 breaches the FROZEN rollback trigger (gt 0.036 / 30d). Downgrade 0.072 also breaches its guardrail (gt 0.060). Per the verdict tree, a rollback-trigger breach in any cohort = ROLLBACK; this dominates. Measured against frozen thresholds, not revised numbers.",
  "decided_by": "VP Growth (J. Rivera)",
  "decided_at": "2026-08-15T11:00:00Z"
}
```

**Action (rollback playbook, `price-migration.md`):** revert C1 to prior pricing, send the
rollback-comms template, restore grandfathering, halt cohorts C2/C3. Then **learnings:** a 25%
single-step increase exceeded SMB elasticity; re-attempt at a smaller step (e.g. 12% now, 12% next
year) or longer grandfathering.

**Anti-pattern guard:** the tempting "fix" here is to retro-edit the rollback threshold from 0.036
to 0.045 so it no longer breaches. That is an I4 violation and golden-rule-8 violation. The
threshold was frozen at `2026-07-12` precisely so this call cannot be argued away after the fact.

---

## 11. Worked example C — guardrail trips but rollback does not → ADJUST

**Setup.** Same frozen contract. Cohort C2 at the 20% increase.

**Ingested actuals (cohort C2, 30-day window):**

| Metric | Modeled | Actual | Frozen threshold | Breach? |
| --- | --- | --- | --- | --- |
| gross_voluntary_churn | 0.018 | 0.033 | rollback gt 0.036 / guardrail gt 0.030 | guardrail YES (0.033 > 0.030), rollback NO (0.033 < 0.036) |
| downgrade_rate | 0.020 | 0.048 | guardrail gt 0.060 | no |

**Verdict tree:** rule 1 — rollback not breached (0.033 < 0.036). Rule 2 — the **churn guardrail**
is breached (0.033 > 0.030) → **ADJUST.**

**Action:** pause cohort C3. Diagnose C2 (which segment churned?). Likely fixes: extend
grandfathering for the at-risk segment, soften the increase for C3, or improve the value
justification in comms. Re-reconcile C2 after the remediation before resuming. Do **not** roll back
C1/C2 — the rollback trigger has not fired; ADJUST is a *pause-and-tune*, not a revert.

```json
// reconciliation
{
  "per_metric": [
    {"metric": "gross_voluntary_churn", "modeled": 0.018, "actual": 0.033, "variance": 0.015, "breach": true},
    {"metric": "downgrade_rate",        "modeled": 0.020, "actual": 0.048, "variance": 0.028, "breach": false}
  ],
  "verdict": "adjust",
  "verdict_rationale": "Cohort C2 churn 0.033 breaches the guardrail (gt 0.030 / 30d) but is below the frozen rollback trigger (0.036). Verdict tree rule 2 → ADJUST: pause C3, remediate, re-reconcile. No rollback (trigger not breached).",
  "decided_by": "VP Growth (J. Rivera)",
  "decided_at": "2026-08-22T14:00:00Z"
}
```

---

## 12. Common reconciliation mistakes (detector → fix)

| Mistake | Why it's harmful | Detector | Fix |
| --- | --- | --- | --- |
| Reconciling against *revised* numbers | Hides a real breach; the whole point of freezing is defeated | `reconcile.py` compares only `model.committed` + frozen thresholds from `ledger.json`; if a threshold's `frozen_at` ≠ pre-launch, flag | Restore the frozen value; record any genuine change as an `override`, never a silent edit |
| Pooling away a cohort breach | A single cohort blowing up gets masked by clean cohorts | Compute per cohort **and** pooled; any-cohort rule in §3 | Report per-cohort; fire on any affected cohort for "any-cohort" triggers |
| Including the hold-out in affected metrics | Inflates or deflates the apparent price effect | Hold-out flagged `is_holdout` in `cohorts.csv`; metrics exclude it | Report `holdout_*` separately as the counterfactual |
| Counting involuntary churn as voluntary | Failed-card churn isn't a price reaction; faking a breach (or masking one) | Separate `status` payment-failure rows | Reconcile `gross_voluntary_churn` only; tag involuntary separately |
| Calling HOLD on unverifiable data | A clean verdict on a broken export is worse than no verdict | `rows_dropped > 5%` or `actual == null` → verdict tree rule 4 forces ADJUST | Fix the export, re-ingest, re-reconcile |
| Skipping `learnings` | The next cycle repeats the mistake; the "system" becomes a one-shot | Phase 7 gate requires `learnings.items ≥ 1` | Write ≥1 honest learning even on a clean HOLD |
| Fabricating an `actual` to fill the table | Violates I5/I6; the verdict is now fiction | Every `actual` must trace to a row in `actuals.csv`; uncomputable = `null` | Leave `null`; ask the user for the missing data |
| Treating a single rollout as proof | Over-fits next cycle's model to one data point | Single-cycle learnings labeled `low`–`medium` only | Promote to `high` only after the pattern repeats |

---

## 13. Phase 7 exit checklist (1:1 with gate_check.py --phase 7)

Before you may close the cycle (or loop to a new one):

1. `workspace/actuals.csv` is ingested, header-validated against `instrumentation.actuals_schema`,
   and `rows_dropped ≤ 5%` (else verdict was ADJUST for data quality).
2. `reconcile.py` ran against the **frozen** committed scenario + frozen guardrails/rollback
   trigger and produced `workspace/reconciliation.json`.
3. `reconciliation.per_metric` (≥1) is written to the ledger, every `actual` traceable to the CSV
   (or `null`).
4. `reconciliation.verdict ∈ {hold, adjust, rollback}` and **equals** the §4 tree output.
5. `reconciliation.verdict_rationale` names the specific frozen thresholds and states breach / no
   breach for each guardrail and the rollback trigger.
6. `reconciliation.decided_by` is a named human; a matching `decision_history` entry exists.
7. `learnings.items` has ≥1 honest, confidence-labeled item.
8. If the verdict is **rollback**, the `price-migration.md` rollback playbook is executed and
   logged; if **adjust**, the next cohort is paused and a remediation is recorded.
9. No frozen field was edited to change the outcome (I4); any genuine change is an owner-signed
   `override` entry, not a silent edit.
