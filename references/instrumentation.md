# Instrumentation & Guardrails — wiring the rollout window so it can be measured

Reference for **Phase 6 (Instrumentation & guardrails)**. Load this the moment you enter Phase 6
— i.e. after the migration plan is frozen (Phase 5 PASS) and **before** the change ships. This
file owns the bridge between the *plan* (Phase 5: guardrails + frozen rollback trigger) and the
*verdict* (Phase 7: `reconcile.py` reading actuals). It defines:

1. The **metric dictionary** for the rollout window — precise definitions and the source event each one needs.
2. **Alert thresholds** and how to derive them from the frozen guardrails / rollback trigger (never re-invent them here).
3. The **actuals CSV schema** — the exact columns you hand to the user, consumed by `reconcile.py`.
4. The **`instrumentation` ledger block** contract (mirrors `state-and-ledger.md` §3.8) and the Phase 6 exit gate.
5. The **honesty note** — the skill specifies what to wire up; it does not and cannot read billing.
6. A **mapping appendix** (Stripe / Chargebee / generic warehouse) and a **fully worked example**.

> **Governing rules (from SKILL.md golden rules 7, 10, 11):**
> Every metric named in a guardrail or the rollback trigger MUST appear here with `tied_to_rollback: true`.
> Actuals are user-supplied and labeled as such — never claim live billing access.
> Thresholds here are *copies of the frozen Phase 5 values*; if you find yourself choosing a new
> number in Phase 6, stop — you are editing a frozen field, which is an I4 violation.

**Phase 6 entry gate:** Phase 5 PASS — `migration` block frozen, including a fully-populated
`rollback_trigger` and both a churn and a downgrade guardrail with numeric thresholds.

**Phase 6 exit gate (must be true before Phase 7):** an `instrumentation` block whose `metrics[]`
cover **every** `guardrails[].metric` and the `rollback_trigger.metric` (each `tied_to_rollback: true`),
a non-empty `actuals_schema.columns`, `actuals_schema.handed_to_user: true`, and a `note` stating
actuals are user-supplied. `gate_check.py --phase 6` checks exactly these (see §5).

---

## 1. What Phase 6 is for (and what it is NOT)

Phase 6 does **not** invent new strategy. By the time you are here, the numbers that matter are
already frozen in the ledger:

- the **guardrail thresholds** (`migration.guardrails[]`) — the "this is going worse than we'll tolerate" lines,
- the **rollback trigger** (`migration.rollback_trigger`) — the single "pull the change" line,
- the **committed scenario** (`model.committed` → its modeled metrics) — the "this is what we predicted" baseline.

Phase 6's only job is to make those measurable in the real world:

1. **Name each metric precisely** so two people compute it the same way from the same export.
2. **Bind each metric to a source event** the user's billing/analytics system already emits.
3. **Restate the alert threshold** for each guardrail/rollback metric — *copied* from Phase 5, not re-derived.
4. **Specify the actuals CSV** the user must export, with exact columns, so `reconcile.py` can join it to the committed model in Phase 7.

If you cannot bind a guardrail metric to an obtainable source event, that is a **planning failure
to surface now**, before launch — not after, when the guardrail is silently un-measurable. A
guardrail you cannot measure is not a guardrail.

---

## 2. Metric dictionary (the rollout-window metrics)

These are the canonical definitions. Use the exact `name` strings below in the ledger so the
guardrail, instrumentation, and reconciliation blocks all key on the same identifier and
`reconcile.py` can join them. Pick a single **measurement window** (`window_days`) per metric,
matching the frozen guardrail/rollback window — do not mix a 30-day churn guardrail with a 7-day
churn metric.

| `name` (canonical) | Definition (compute exactly this) | Numerator / Denominator | Source event(s) | Typical window | Direction that is BAD |
| --- | --- | --- | --- | --- | --- |
| `gross_voluntary_churn` | Customer-initiated cancels in the window ÷ accounts active at window start | cancels (self-serve + requested) / active@start | `subscription.canceled` (reason ≠ payment_failure) | 30 / 60 / 90d | **up** |
| `gross_revenue_churn` | MRR lost to voluntary cancels ÷ MRR active at window start | lost MRR / start MRR | `subscription.canceled` + `mrr.snapshot` | 30 / 90d | **up** |
| `involuntary_churn` | Cancels due to failed payment ÷ active@start | payment-failure cancels / active@start | `invoice.payment_failed` → `subscription.canceled` | 30d | up (but isolate — not price-driven) |
| `downgrade_rate` | Accounts moving to a *lower* plan ÷ active@start | plan-down moves / active@start | `subscription.plan_changed(direction=down)` | 30 / 60d | **up** |
| `net_dollar_downgrade` | (downgrade MRR − upgrade MRR) ÷ start MRR | (contraction − expansion) / start MRR | `subscription.plan_changed` + `mrr.snapshot` | 30 / 90d | up |
| `arpa` | MRR ÷ active accounts (the realized average revenue the change was meant to move) | MRR / active accounts | `invoice.finalized` / `mrr.snapshot` | snapshot @ +30/90d | **down** (vs modeled) |
| `nrr` | (start MRR + expansion − contraction − churn) ÷ start MRR, same cohort | retained+expanded MRR / start MRR | `mrr.snapshot` (cohort start vs end) | 90d (revenue cohorts are slow) | down |
| `trial_to_paid` | New paid conversions ÷ trials started (new-customer pricing only) | conversions / trials_started | `trial.started`, `subscription.created` | by trial-cohort (e.g. 14/30d) | down |
| `checkout_conversion` | Paid signups ÷ pricing-page sessions (new-customer pricing) | new subs / pricing sessions | analytics `pricing_page_view` + `subscription.created` | 7 / 30d | down |
| `expansion_rate` | Upgrade/add-on MRR added ÷ start MRR | expansion MRR / start MRR | `subscription.plan_changed(up)`, `addon.added` | 90d | down |
| `grandfather_optout` | Grandfathered accounts that proactively churned/downgraded ÷ grandfathered count | grandfathered exits / grandfathered@start | `subscription.canceled` ⨝ cohort=grandfathered | 30 / 90d | up (trust signal) |

### 2.1 Definition discipline (so numbers are reproducible)

- **Voluntary vs involuntary churn must be separated.** A price increase does not cause failed-card
  churn; lumping them hides the price signal and can fake a rollback. Always exclude
  `involuntary_churn` from the `gross_voluntary_churn` numerator and report it as its own line.
- **Active@start is fixed at window open**, not recomputed daily. Late joiners during the window do
  not enter the denominator for that window (they belong to the next cohort window). This makes the
  rate stable and comparable to the modeled rate.
- **Cohort-scope every metric.** Each metric is computed **per migration cohort** (and a pooled
  "all-live" view), because the rollback trigger fires on "*any live cohort*" breaching — a pooled
  average can stay green while one cohort is on fire. `reconcile.py` aggregates by `cohort`.
- **Hold-out is measured too.** The hold-out cohort (no change) gives you the *counterfactual* churn.
  Report `gross_voluntary_churn` for the hold-out so a market-wide churn spike is not misread as
  price-driven (this is what makes the verdict defensible).
- **Revenue cohorts are slow.** ARPA/NRR/expansion need ≥90d to be meaningful; don't gate a rollback
  on a 7-day ARPA reading. Use the fast churn/downgrade metrics for the rollback window and the slow
  revenue metrics for the Phase 7 hold/adjust verdict.

---

## 3. Alert thresholds — copy, don't re-derive

The threshold for each guardrail/rollback metric is **already frozen** in `migration.guardrails[]`
and `migration.rollback_trigger`. Phase 6 *restates* them as alert thresholds so monitoring and
reconciliation key on the same numbers. The relationship is fixed:

```
alert_threshold(metric)  :=  the frozen Phase-5 threshold for that metric
tied_to_rollback         :=  true   if the metric is the rollback metric OR a guardrail metric
                             false  for context-only metrics (arpa, nrr, expansion)
```

### 3.1 The guardrail / rollback / alert ladder

There are three escalating lines on the same metric. Keep them ordered and never let the alert sit
above the rollback line.

| Line | Set in | Meaning | What happens when crossed |
| --- | --- | --- | --- |
| **Watch / soft guardrail** | Phase 5 `guardrails[]` | "worse than we like" | Investigate; notify owner; do NOT auto-rollback |
| **Rollback trigger** | Phase 5 `rollback_trigger` | "stop the change" | Execute the rollback playbook (`price-migration.md`) |
| **Monitoring alert** | Phase 6 `metrics[].alert_threshold` | the value monitoring fires at | Page the owner so the human decision happens *before* Phase 7 reconciliation |

**Ordering invariant (verify before exit):** for a "bad = up" metric,
`watch_threshold ≤ rollback_threshold`, and the monitoring `alert_threshold` should equal the
**watch** line (you want to be paged at the soft guardrail so there's time to react before the
rollback line). For Acme: watch churn `0.030`, rollback churn `0.036` — alert fires at `0.030`,
giving the owner room before `0.036` forces a rollback. An alert set at `0.036` would fire only
*after* the change already had to be reverted — too late.

### 3.2 Setting the alert relative to baseline (sanity, not new numbers)

You are not choosing new thresholds — but you should *sanity-check* the frozen ones against the
modeled baseline so an obviously mis-set guardrail is caught now:

- Rollback line should be a meaningful multiple of baseline (commonly **~2× baseline** voluntary churn
  over a 30-day window) — tight enough to protect trust, loose enough not to fire on normal noise.
- For a small cohort, even one cancel can swing a rate. Note the **minimum cohort size for the rate to
  be trustworthy** (rule of thumb: a rate is noisy below ~50 accounts in the denominator). If a cohort
  is smaller, fire on **absolute counts** as a secondary alert (e.g. "≥3 cancels in C1 in 14 days")
  and say so in the metric `note`. A 4-account cohort hitting 25% churn is one cancel, not a trend.

If a frozen threshold looks wrong (alert above rollback, or a rollback line below baseline noise),
do **not** quietly fix it here — surface it and route back to Phase 5 with a `decision_history`
`override` entry and an owner. Phase 6 must not be where frozen numbers get rewritten.

---

## 4. The actuals CSV schema (the hand-off to the user)

This is the deliverable the user wires up. It is the **single contract** that `reconcile.py`
consumes in Phase 7. Hand the user these exact columns; do not improvise column names per-engagement
or the reconciliation script's join will silently mismatch.

### 4.1 Canonical schema — `workspace/actuals.csv`

| Column | Type | Required | Allowed values / format | Notes |
| --- | --- | --- | --- | --- |
| `customer_id` | string | yes | stable billing id | Join key; must match `customers.csv` used by `migration_planner.py`. |
| `cohort` | string | yes | a cohort name from `cohorts.csv` (incl. `holdout`) | Drives per-cohort aggregation; the rollback fires per cohort. |
| `plan_before` | string | yes | plan name pre-change | |
| `plan_after` | string | yes | plan name post-change (= `plan_before` if unchanged) | |
| `mrr_before` | number | yes | monthly recurring revenue, pre-change, in account currency | Normalize annual contracts to monthly (annual ÷ 12). |
| `mrr_after` | number | yes | MRR post-change (0 if churned) | `0` here + `status=canceled` ⇒ a churn event. |
| `status` | enum | yes | `active` \| `canceled` \| `downgraded` \| `upgraded` \| `unchanged` | The classified outcome; `reconcile.py` keys churn/downgrade off this. |
| `event_date` | iso8601 date | yes | `YYYY-MM-DD` | Date the outcome occurred (renewal/cancel/plan-change date). |
| `is_holdout` | bool | optional | `true`/`false` | Redundant with `cohort=holdout` but explicit; lets you A/B churn. |
| `currency` | string | optional | ISO 4217, e.g. `USD` | Required only if multi-currency; convert to a single reporting currency before reconcile. |

**Minimal required set** (what `reconcile.py` strictly needs):
`customer_id, cohort, plan_before, plan_after, mrr_before, mrr_after, status, event_date`.
This is the column list that goes into `instrumentation.actuals_schema.columns`.

### 4.2 How each metric is derived from these columns (so the schema is provably sufficient)

`reconcile.py` does not need raw event streams — it reconstructs the rollout-window metrics from
one row per affected customer:

| Metric | Derivation from `actuals.csv` |
| --- | --- |
| `gross_voluntary_churn` | `count(status=canceled & reason≠payment) / count(rows in cohort)` per cohort |
| `downgrade_rate` | `count(status=downgraded) / count(rows in cohort)` |
| `net_dollar_downgrade` | `(Σ contraction mrr − Σ expansion mrr) / Σ mrr_before` |
| `arpa` (after) | `Σ mrr_after / count(status≠canceled)` |
| `nrr` | `(Σ mrr_after) / (Σ mrr_before)` per cohort (status-aware) |
| `expansion_rate` | `Σ max(mrr_after − mrr_before, 0) / Σ mrr_before` |

Because every guardrail/rollback metric is derivable from these eight columns, the schema is
*complete* for reconciliation. If a guardrail you wrote in Phase 5 is **not** derivable from this
schema, you must either (a) add a column here (and update `actuals_schema.columns`), or (b) fix the
guardrail in Phase 5. Do not ship a guardrail with no path to data.

### 4.3 Validation rules to tell the user (cheap errors caught before reconcile)

State these as acceptance criteria when you hand over the schema:

- One row per affected customer per outcome; no duplicate `customer_id` within a cohort window.
- `status=canceled` ⇒ `mrr_after = 0`. `status=unchanged` ⇒ `mrr_after = mrr_before`.
- Every `cohort` value appears in `cohorts.csv`; `holdout` rows present (you need the counterfactual).
- `event_date` within the rollout window (rows outside are dropped and counted, not silently kept).
- Currency normalized to one reporting currency; MRR (not ARR), monthly-normalized.
- Voluntary vs involuntary distinguished — if the export can't tag failed-payment cancels, add a
  `cancel_reason` column so involuntary churn can be excluded from the price signal.

---

## 5. The `instrumentation` ledger block (contract + Phase 6 gate)

This block mirrors `state-and-ledger.md` §3.8 exactly. Write it as a fenced JSON block in
`monetization-ledger.md` and regenerate `ledger.json`.

| Field | Type | Req | Notes |
| --- | --- | --- | --- |
| `metrics` | array<object{name, definition, source_event, alert_threshold, tied_to_rollback: bool}> | R | Must cover every `guardrails[].metric` and `rollback_trigger.metric` with `tied_to_rollback: true`; context metrics (`arpa`, `nrr`) may be `false`. |
| `actuals_schema` | object{columns: array<string>, handed_to_user: bool} | R | Exact CSV columns from §4.1; `handed_to_user` true only after you have actually given the user the schema. |
| `note` | string | R | MUST state actuals are user-supplied, not read from billing (invariant I6 / golden rule 10). |

### 5.1 What `gate_check.py --phase 6` enforces

```
PASS(phase 6)  ⟺
    instrumentation.metrics is a non-empty array
  ∧ for every m in migration.guardrails[].metric:
        ∃ x in instrumentation.metrics with x.name == m AND x.tied_to_rollback == true
  ∧ ∃ r in instrumentation.metrics with r.name == migration.rollback_trigger.metric
        AND r.tied_to_rollback == true
  ∧ every metric has non-empty name, definition, source_event, and a numeric alert_threshold
  ∧ instrumentation.actuals_schema.columns is non-empty
        AND ⊇ {customer_id, cohort, plan_before, plan_after, mrr_before, mrr_after, status, event_date}
  ∧ instrumentation.actuals_schema.handed_to_user == true
  ∧ instrumentation.note is non-empty AND asserts actuals are user-supplied
```

**Common Phase 6 gate failures and the fix:**

| FAIL message | Cause | Fix |
| --- | --- | --- |
| `rollback metric not instrumented` | `rollback_trigger.metric` not in `metrics[]` | Add it with `tied_to_rollback: true`. |
| `guardrail metric X not tied_to_rollback` | metric present but flag false | Set `tied_to_rollback: true` for guardrail/rollback metrics. |
| `alert_threshold non-numeric` | placeholder / "TBD" | Copy the frozen Phase-5 threshold (a number). |
| `actuals_schema missing required columns` | columns ⊉ minimal set | Add the missing minimal columns (§4.1). |
| `handed_to_user != true` | you wrote the spec but never gave it to the user | Hand over the CSV schema, then set the flag. |
| `note missing billing-honesty statement` | empty or boilerplate note | State plainly: actuals are user-supplied, skill does not read billing. |

---

## 6. The honesty note (non-negotiable framing)

The skill **does not and cannot read the billing system.** This is not a limitation to paper over —
it is what makes the rollout *safe and auditable*: the change is governed by pre-frozen thresholds
checked against user-supplied actuals, not by a black box claiming live access. State this verbatim
intent in `instrumentation.note` and to the user:

> Instrumentation defines *what to wire up*. You (the user) export the actuals CSV from your billing
> system (Stripe, Chargebee, a warehouse, etc.) on the schema above. The skill ingests that CSV and
> reconciles it against the frozen model. It never connects to or reads billing directly, and every
> actuals value is labeled `source: user_supplied` in the ledger.

**Never:**
- claim a live dashboard, real-time read, or auto-pull from billing;
- present a number as "current churn" when no actuals CSV has been ingested;
- compute a verdict before actuals exist (Phase 7 entry gate requires the CSV).

**Always:**
- tell the user the *exact* events/columns to export and on what cadence (typically a snapshot at
  the rollback window close, e.g. +30d, and again at +90d for the revenue verdict);
- label ingested data as user-supplied with its export date.

---

## 7. Monitoring cadence & ownership (operationalizing the window)

Instrumentation that nobody looks at is not a guardrail. Specify, alongside the metrics:

- **Cadence.** Fast metrics (`gross_voluntary_churn`, `downgrade_rate`) checked at least at the
  rollback window close for each live cohort; ideally a mid-window read (e.g. day 15 of a 30-day
  window) so a breach is caught with time to act. Slow revenue metrics (`arpa`, `nrr`) at +90d.
- **Owner.** The `rollback_trigger.owner` is the human paged when an alert fires. Name them here too
  so monitoring and the rollback decision share one accountable person.
- **The "act before reconcile" rule.** The monitoring alert exists so the owner makes the rollback
  call *during* the window if the line is crossed. Phase 7 reconciliation is the *formal* readout, but
  you do not wait for it to pull a change that is clearly past the rollback line — you act, then record
  the rollback verdict with the audit trail.

```
Day 0      change ships to cohort
Day ~15    mid-window read  → alert if watch line crossed → owner investigates
Day 30     rollback-window close → if rollback line crossed → execute rollback playbook
Day 90     revenue read (ARPA/NRR/expansion) → Phase 7 hold/adjust verdict
```

---

## 8. Source-event mapping appendix (billing systems → canonical events)

The metric dictionary uses generic source-event names. Map them to the user's system so the export
is unambiguous. (Hand the user the row matching their stack.)

| Canonical source event | Stripe (Billing) | Chargebee | Generic warehouse / event table |
| --- | --- | --- | --- |
| `subscription.created` | `customer.subscription.created` | `subscription_created` | row in `subscriptions` with `created_at` |
| `subscription.canceled` | `customer.subscription.deleted` (+ `cancellation_details.reason`) | `subscription_cancelled` (+ `cancel_reason`) | `status` → `canceled`, `canceled_at`, `cancel_reason` |
| `subscription.plan_changed` | `customer.subscription.updated` (compare `items.price`) | `subscription_changed` | diff of `plan_id` / `mrr` between snapshots |
| `invoice.payment_failed` | `invoice.payment_failed` | `payment_failed` | `invoices.status = uncollectible` |
| `invoice.finalized` | `invoice.finalized` | `invoice_generated` | `invoices` with `total`, `period` |
| `mrr.snapshot` | derive from active subs × prices | `mrr` report export | scheduled MRR snapshot table |
| `trial.started` | `customer.subscription.trial_will_end` precursor / `trial_start` | `subscription_trial_start` | `trial_start_at` column |

**Direction of a plan change** (`up`/`down`) is derived by comparing `mrr_after` vs `mrr_before` (or
plan rank), not read from a flag — most systems don't emit direction natively. That comparison is
exactly what `actuals.csv` columns `mrr_before`/`mrr_after` + `status` capture, which is why the CSV
schema, not raw events, is the hand-off.

---

## 9. Worked example — Acme Reports 20% increase

Continuing the running example (B2B SaaS, ~400 customers, +20% at renewal, 3 live cohorts + 10%
hold-out). The frozen Phase 5 values are: churn watch `0.030` / rollback `0.036` (gt, 30d), downgrade
watch `0.060` (gt, 30d), rollback metric `gross_voluntary_churn`, owner "VP Growth (J. Rivera)".

### 9.1 The instrumentation spec handed to Acme

| Metric | Definition | Source event | Alert @ | Tied to rollback | Cadence | Note |
| --- | --- | --- | --- | --- | --- | --- |
| `gross_voluntary_churn` | voluntary cancels / active@cohort-start, **per cohort** | `subscription.canceled` (reason≠payment) | **0.030** (watch) | **yes** | day 15 + day 30 | Rollback line 0.036; fire on ≥3 cancels in any cohort <50 accts as backup. |
| `downgrade_rate` | plan-down moves / active@start, per cohort | `subscription.plan_changed(down)` | **0.060** | **yes** | day 15 + day 30 | direction from mrr_after<mrr_before. |
| `involuntary_churn` | failed-payment cancels / active@start | `invoice.payment_failed`→`canceled` | n/a (context) | no | day 30 | Excluded from price signal; tracked to avoid misreading churn. |
| `arpa` | MRR / active accounts | `invoice.finalized` | 238 (modeled floor) | no | day 90 | Revenue read; not a rollback metric. |
| `nrr` | retained+expanded / start MRR, per cohort | `mrr.snapshot` | 0.978 | no | day 90 | Slow; informs hold/adjust. |
| `grandfather_optout` | grandfathered exits / grandfathered@start | `subscription.canceled` ⨝ grandfathered | n/a (trust) | no | day 30 + 90 | Watch for trust damage even with grandfathering. |
| `gross_voluntary_churn` (holdout) | same, hold-out cohort | `subscription.canceled` | — | no | day 30 | Counterfactual; subtract to isolate price effect. |

### 9.2 The actuals CSV schema handed to Acme

Columns (the minimal required set):
`customer_id, cohort, plan_before, plan_after, mrr_before, mrr_after, status, event_date`
plus `cancel_reason` (so involuntary churn can be excluded). Cadence: export a snapshot at each
cohort's day-30 window close, and a second at day-90 for the revenue verdict. Cohort values:
`C1-early-renewers`, `C2-mid`, `C3-late`, `holdout`.

Example rows the user would produce:

```
customer_id,cohort,plan_before,plan_after,mrr_before,mrr_after,status,event_date,cancel_reason
cus_0142,C1-early-renewers,Growth,Growth,149,179,unchanged,2026-08-03,
cus_0188,C1-early-renewers,Growth,Starter,149,59,downgraded,2026-08-05,
cus_0201,C1-early-renewers,Scale,,399,0,canceled,2026-08-09,too_expensive
cus_0233,C2-mid,Starter,Starter,49,59,unchanged,2026-08-20,
cus_0301,holdout,Growth,Growth,149,149,unchanged,2026-08-22,
cus_0356,C3-late,Scale,,399,0,canceled,2026-09-01,payment_failed
```

Note `cus_0356` is `payment_failed` — it is counted in `involuntary_churn`, **not** in
`gross_voluntary_churn`, so it does not push toward the rollback line.

### 9.3 The `instrumentation` ledger block written for Acme

```json
// instrumentation
{
  "metrics": [
    {"name": "gross_voluntary_churn", "definition": "voluntary cancels (reason!=payment) / active accounts at cohort start, computed per cohort", "source_event": "subscription.canceled", "alert_threshold": 0.030, "tied_to_rollback": true},
    {"name": "downgrade_rate", "definition": "accounts moving to a lower plan / active at cohort start, per cohort", "source_event": "subscription.plan_changed(down)", "alert_threshold": 0.060, "tied_to_rollback": true},
    {"name": "involuntary_churn", "definition": "failed-payment cancels / active at start (excluded from price signal)", "source_event": "invoice.payment_failed", "alert_threshold": 0.020, "tied_to_rollback": false},
    {"name": "arpa", "definition": "annualized revenue / active accounts (reconcile.py annualizes monthly ARPA ×12)", "source_event": "invoice.finalized", "alert_threshold": 2793, "tied_to_rollback": false},
    {"name": "nrr", "definition": "(start MRR + expansion - contraction - churn) / start MRR, per cohort", "source_event": "mrr.snapshot", "alert_threshold": 0.978, "tied_to_rollback": false}
  ],
  "actuals_schema": {
    "columns": ["customer_id","cohort","plan_before","plan_after","mrr_before","mrr_after","status","event_date"],
    "handed_to_user": true
  },
  "note": "Actuals are user-supplied via workspace/actuals.csv exported from Stripe at each cohort's day-30 close (and day-90 for revenue). The skill does not and cannot read the billing system directly; every ingested value is labeled source: user_supplied."
}
```

This block passes `gate_check.py --phase 6`: both guardrail metrics (`gross_voluntary_churn`,
`downgrade_rate`) and the rollback metric (`gross_voluntary_churn`) are present with
`tied_to_rollback: true`, every metric has a numeric `alert_threshold`, the schema includes all
eight required columns, `handed_to_user` is true, and the note asserts the no-billing-access honesty
rule. Phase 7 (`reconcile.py`) will join `actuals.csv` to the committed `base` scenario and the
frozen thresholds (churn 0.036, downgrade 0.060) to produce the hold/adjust/rollback verdict.

---

## 10. Phase 6 checklist (1:1 with the exit gate)

Before declaring Phase 6 complete and advancing to Phase 7:

1. Every `migration.guardrails[].metric` appears in `instrumentation.metrics` with `tied_to_rollback: true`.
2. `migration.rollback_trigger.metric` appears in `instrumentation.metrics` with `tied_to_rollback: true`.
3. Each metric has a precise `definition`, a real `source_event`, and a **numeric** `alert_threshold` copied from the frozen Phase-5 value (no re-derived numbers, no placeholders).
4. Alert thresholds are ordered correctly: monitoring alert = watch line ≤ rollback line.
5. Small-cohort backup alerts (absolute counts) are specified where any cohort denominator < ~50.
6. Each metric is computed **per cohort**, and the hold-out is instrumented for the counterfactual.
7. `actuals_schema.columns` includes the eight required columns; the user has actually been given the schema → `handed_to_user: true`.
8. The user knows the export cadence (day-30 close for churn/downgrade; day-90 for ARPA/NRR).
9. `note` states actuals are user-supplied and the skill does not read billing.
10. The `instrumentation` block is written in the Markdown ledger, `ledger.json` is regenerated, `meta.updated_at`/`meta.current_phase` updated, and `gate_check.py --phase 6` returns PASS.

When all ten hold, you have turned the frozen plan into something measurable — and Phase 7 can render
a deterministic verdict against the frozen thresholds rather than against vibes.
