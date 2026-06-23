# State & Ledger — the single source of truth

> Load this file **whenever you initialize or read state, or write a phase exit block.**
> Everything else in `monetization-architect` is downstream of the contract defined here.
> If this file and any script (`gate_check.py`, `reconcile.py`) ever disagree, **this file wins** and the script is the bug.

This reference defines:

1. The **invariants** that make the ledger trustworthy.
2. The **file layout** of a workspace.
3. The **ledger schema** — every block, field-by-field, with types and required/optional status.
4. The **gate-field contract** — for each of the 8 phases, the exact fields `gate_check.py` requires before you may advance.
5. A **fully worked example** ledger (a small SaaS doing a 20% increase).
6. **Conventions** for confidence labels, decision history, freezing, and overrides.

---

## 1. Invariants (non-negotiable)

These hold for the entire lifecycle. Violating any of them means the system is no longer trustworthy and the gate must fail closed.

- **I1 — One workspace, one ledger.** There is exactly one `workspace/monetization-ledger.md` per pricing cycle. It is the only authoritative state. Anything not written to the ledger does not exist as far as gates are concerned.
- **I2 — Markdown is human-truth, JSON is machine-truth, and they must agree.** The ledger is authored as readable Markdown with one fenced JSON block per section (the `ledger.json` mirror is generated from these blocks). `gate_check.py` reads the JSON; humans read the Markdown. After any edit, regenerate/re-sync so both match. If only one was updated, the ledger is in an invalid state.
- **I3 — Append, don't silently overwrite.** Correcting a value is allowed, but every material change (a committed scenario, a frozen trigger, an override) gets a `decision_history` entry with a timestamp and rationale. State is auditable, not a moving target.
- **I4 — Freeze means freeze.** A field marked `frozen_at` (the rollback trigger, the committed scenario, guardrail thresholds) **may not be edited** after launch to dodge an outcome. Changing a frozen field requires a new `decision_history` entry of type `override` AND a human owner on record. Reconciliation always runs against the *frozen* values, never the current ones.
- **I5 — No fabricated data.** WTP results, actuals, and benchmarks are either user-supplied (label them), script-computed from user data, or explicitly labeled as `proxy`/`assumption` with a confidence level. Never invent a number to fill a gate field.
- **I6 — The skill never reads the billing system.** Actuals enter only via a user-provided CSV matching the Phase 6 schema. The ledger marks every actuals value `source: user_supplied`.
- **I7 — Gates fail closed.** If a required field is absent, empty, the wrong type, or has a placeholder value, `gate_check.py` returns FAIL (exit 1) and you do **not** advance. Missing ≠ "good enough."
- **I8 — Write the ledger block at every phase exit.** You may not advance a phase whose exit block has not been written. Half-finished work stays in the current phase.

---

## 2. Workspace file layout

```
workspace/
├── monetization-ledger.md      # human-readable ledger, one fenced JSON block per section (authoritative)
├── ledger.json                 # machine mirror of all section blocks, consumed by gate_check.py / reconcile.py
├── wtp_raw.csv                 # Phase 2: raw survey responses (VW and/or GG)  [user-supplied]
├── scenarios.json              # Phase 4: array of modeled scenarios, input to revenue_model.py
├── customers.csv               # Phase 5: customer base for migration_planner.py  [user-supplied]
├── cohorts.csv                 # Phase 5: output of migration_planner.py (customer → cohort, dates)
├── actuals.csv                 # Phase 7: post-change actuals from billing  [user-supplied]
└── reconciliation.json         # Phase 7: output of reconcile.py (modeled vs actual + verdict)
```

| Artifact | Written in | Produced by | Read by |
| --- | --- | --- | --- |
| `monetization-ledger.md` | all phases | you (the skill) | humans, you |
| `ledger.json` | all phases | you (mirror of MD blocks) | `gate_check.py`, `reconcile.py` |
| `wtp_raw.csv` | Phase 2 | user | `van_westendorp.py`, `gabor_granger.py` |
| `scenarios.json` | Phase 4 | you | `revenue_model.py` |
| `customers.csv` | Phase 5 | user | `migration_planner.py` |
| `cohorts.csv` | Phase 5 | `migration_planner.py` | you, comms templating |
| `actuals.csv` | Phase 7 | user | `reconcile.py` |
| `reconciliation.json` | Phase 7 | `reconcile.py` | you, ledger `reconciliation` block |

**Path discipline:** all scripts read and write **local paths under `workspace/` only**. No network, no credentials, no absolute paths outside the workspace.

---

## 3. Ledger schema (block-by-block)

The ledger is composed of named **blocks**. Each block in the Markdown file is rendered as a `## heading` followed by a fenced ` ```json ` block. The concatenation of all JSON blocks (keyed by block name) is the `ledger.json` mirror.

Conventions used in the type column:

- `string`, `number`, `bool`, `array<…>`, `object` — JSON types.
- `enum(a|b|c)` — must be one of the listed values.
- `iso8601` — `"2026-06-23"` or full timestamp `"2026-06-23T14:05:00Z"`.
- `confidence` — `enum(high|medium|low)`, see §6.
- **R** = required for that phase's gate; **O** = optional.

### 3.1 `meta`

Identifies the cycle. Written in Phase 0, updated only via `decision_history`.

| Field | Type | Req | Notes |
| --- | --- | --- | --- |
| `skill_version` | string | R | e.g. `"1.0.0"`. |
| `cycle_id` | string | R | Stable id, e.g. `"acme-2026-q3-increase"`. |
| `created_at` | iso8601 | R | Cycle start. |
| `updated_at` | iso8601 | R | Last write to any block. |
| `goal` | enum(new_price\|repackage\|increase\|new_product\|expansion) | R | Drives which phases are mandatory (see §4). |
| `change_risk_class` | enum(low\|medium\|high) | R if `goal∈{increase,repackage}` | Set in Phase 0 from the change-risk table in `intake.md`. |
| `current_phase` | number | R | 0–7; the phase you are *in*, not the last passed. |

### 3.2 `intake`

| Field | Type | Req | Notes |
| --- | --- | --- | --- |
| `product` | string | R | One-line product description. |
| `business_model` | enum(subscription\|per_seat\|usage\|hybrid\|freemium\|one_time) | R | From `intake.md` taxonomy. |
| `segments` | array<object{name, description, size_estimate?}> | R | ≥1; the segmentation primer lives in `intake.md`. |
| `current_pricing` | object{model, tiers?, list_prices?, has_existing_customers: bool} | R | Current state; `has_existing_customers` gates grandfathering. |
| `cost_basis` | object{cogs_per_unit?, unit, fixed_costs?} | R | Used to derive the margin floor. |
| `margin_floor` | number | R | Gross-margin floor as a fraction, e.g. `0.75`. **Hard input** to Phase 4. |
| `margin_floor_confidence` | confidence | R | `low` if assumed; flag it. |
| `constraints` | array<string> | O | Contract terms, legal/regulatory, brand. |

### 3.3 `value_metric`

| Field | Type | Req | Notes |
| --- | --- | --- | --- |
| `candidates` | array<object{name, scores:object{alignment, predictability, scalability, understandability}, total}> | R | **≥3** candidates; each criterion scored 1–5 (rubric in `value-metrics.md`). |
| `chosen` | string | R | Must match a candidate `name`. |
| `rationale` | string | R | Why this metric won — **never a bare assertion**; reference the scores. |
| `confidence` | confidence | R | |

### 3.4 `wtp`

| Field | Type | Req | Notes |
| --- | --- | --- | --- |
| `method` | enum(van_westendorp\|gabor_granger\|both\|conjoint_lite\|proxy) | R | |
| `instrument_ref` | string | R if `method≠proxy` | Path/reference to the survey instrument; questions must match `wtp-methods.md`. |
| `sample` | object{target_n, achieved_n?, per_segment?, justification} | R if `method≠proxy` | `justification` must address adequacy (min-n warnings in `wtp-methods.md`). |
| `results` | object{vw?:object{OPP,IDP,PMC,PME,RAP_low,RAP_high,n,dropped}, gg?:object{rev_max_price,demand_curve}} | R if `method≠proxy` | Populated from script output. |
| `proxy` | object{basis, evidence_quality:confidence, derived_range:object{low,high}} | R if `method=proxy` | Labeled lower-confidence WTP from interviews/competitors/win-loss. |
| `confidence` | confidence | R | Roll-up confidence in the WTP picture. |

### 3.5 `packaging`

| Field | Type | Req | Notes |
| --- | --- | --- | --- |
| `pattern` | enum(good_better_best\|usage_tiers\|base_plus_usage\|single_plus_addons) | R | |
| `tiers` | array<object{name, price, value_metric_allowance, target_segment, features}> | R | ≤4 (>4 triggers anti-pattern warning); each tier maps to a segment **and** the chosen value metric. |
| `fences` | array<object{type:enum(feature\|usage\|support_sla\|segment), description}> | R | Coherent, defensible fences. |
| `anchor` | string | R | Name of the anchor tier. |
| `decoy` | object{tier, rationale} | O | If used, rationale must pass the ethics check in `pricing-psychology.md`. |
| `addons` | array<object{name, price, meter?}> | O | |
| `annual_incentive` | object{discount_pct, rationale} | O | |
| `anti_pattern_check` | object{passed: bool, warnings: array<string>} | R | Output of the packaging checklist in `packaging-architecture.md`. |

### 3.6 `model`

| Field | Type | Req | Notes |
| --- | --- | --- | --- |
| `scenarios` | array<object{name, price, adoption, churn, expansion, unit_cost, arr, arpa, gross_margin, nrr, margin_floor_pass}> | R | **≥3**, including ≥1 downside. Mirrors `scenarios.json` + `revenue_model.py` output. |
| `elasticity` | object{assumption, basis:confidence} | R | The price-elasticity assumption and where it came from (WTP-derived vs assumed). |
| `committed` | string | R | Name of the committed scenario; must match a `scenarios[].name`. |
| `committed_frozen_at` | iso8601 | R | When the committed scenario was locked (I4). |
| `margin_floor_pass` | bool | R | True only if **every** tier in the committed scenario clears `intake.margin_floor`. |
| `floor_breaches` | array<string> | O | Tier names that breach the floor; must be empty for `margin_floor_pass=true`. |

### 3.7 `migration`

The differentiator block. Required only when `goal ∈ {increase, repackage, new_price-with-existing-customers}` i.e. any **live change** to existing customers. See §4 Phase 5 for the hard gate.

| Field | Type | Req | Notes |
| --- | --- | --- | --- |
| `grandfathering` | object{applies: bool, who, duration_months, sunset_rule, override?:object{reason, owner}} | R | If `applies=false` on a live increase to existing customers, an `override` with reason + owner is **mandatory** (golden rule 9). |
| `strategy` | enum(at_renewal\|immediate\|new_only) | R | |
| `cohorts_ref` | string | R | Path to `cohorts.csv` from `migration_planner.py`. |
| `cohort_summary` | object{count, holdout_pct, total_mrr_impacted} | R | From migration planner summary JSON. |
| `comms` | array<object{cohort, channel:enum(email\|in_app\|csm), template_ref, required_elements_checked: bool}> | R | **≥1 per affected cohort**; required-elements checklist in `price-migration.md`. |
| `guardrails` | array<object{metric, baseline, threshold, comparator:enum(gt\|lt\|gte\|lte), window_days}> | R | **Named churn AND downgrade guardrails with numeric thresholds.** |
| `rollback_trigger` | object{condition, metric, threshold, comparator, window_days, owner, frozen_at} | **R (HARD)** | The load-bearing field. All sub-fields non-empty; `threshold` numeric; `frozen_at` set **before** launch. See §4 Phase 5. |

### 3.8 `instrumentation`

| Field | Type | Req | Notes |
| --- | --- | --- | --- |
| `metrics` | array<object{name, definition, source_event, alert_threshold, tied_to_rollback: bool}> | R | Each rollout-window metric (conversion, ARPA, gross/net churn, downgrade, expansion/NRR). At least the metrics referenced by `guardrails` and `rollback_trigger` must appear with `tied_to_rollback: true`. |
| `actuals_schema` | object{columns: array<string>, handed_to_user: bool} | R | The exact CSV columns the user must export (see `instrumentation.md`); consumed by `reconcile.py`. |
| `note` | string | R | Must state actuals are user-supplied, not read from billing (I6). |

### 3.9 `reconciliation`

Written in Phase 7 after ingesting `actuals.csv`.

| Field | Type | Req | Notes |
| --- | --- | --- | --- |
| `per_metric` | array<object{metric, modeled, actual, variance, breach: bool}> | R | Mirrors `reconciliation.json` from `reconcile.py`. Compared against **frozen** thresholds. |
| `verdict` | enum(hold\|adjust\|rollback) | R | Deterministic from the decision tree in `reconciliation.md`. |
| `verdict_rationale` | string | R | Cite which threshold(s) were/weren't breached. |
| `decided_by` | string | R | Human owner who accepts the verdict. |
| `decided_at` | iso8601 | R | |

### 3.10 `learnings`

| Field | Type | Req | Notes |
| --- | --- | --- | --- |
| `items` | array<object{topic, observation, action_next_cycle, confidence}> | R (Phase 7) | E.g. elasticity correction, segment surprise, comms effectiveness. Seeds the next cycle's Phase 1/4. |

### 3.11 `decision_history`

Append-only audit log. Written at **every** material decision across all phases.

| Field | Type | Req | Notes |
| --- | --- | --- | --- |
| `entries` | array<object{at:iso8601, phase, type:enum(decision\|assumption\|override\|freeze\|correction), summary, owner?}> | R | Overrides and freezes **must** carry an `owner`. |

---

## 4. Gate-field contract

`gate_check.py --phase N` verifies the fields below are present, non-empty, correctly typed, and not placeholder. These tables are the **single source of truth** the script must implement; if the script checks a different set, fix the script.

**Mandatory-phase logic.** Whether a phase is required depends on `meta.goal`:

| `meta.goal` | Mandatory phases | Notes |
| --- | --- | --- |
| `new_price` (no existing customers) | 0,1,2,3,4 | Phases 5–7 optional (nothing to migrate). |
| `new_price` (existing customers) | 0,1,2,3,4,5,6,7 | A live change → migration gate applies. |
| `repackage` | 0,1,2,3,4,5,6,7 | Repackaging touches existing customers. |
| `increase` | 0,1,2,3,4,5,6,7 | **Phase 5 hard gate is non-skippable.** |
| `new_product` | 0,1,2,3,4 | New SKU, no existing base; 5–7 only if it cannibalizes an existing plan. |
| `expansion` | 0,1,3,4,(5–7 if it changes existing prices) | WTP (2) optional if expansion is add-on-only. |

### Per-phase exit gates

| Phase | Block(s) | Required fields (all must be present & valid) |
| --- | --- | --- |
| **0 — Intake** | `meta`, `intake` | `meta.goal`; `meta.change_risk_class` (if goal∈{increase,repackage}); `intake.business_model`; `intake.segments` (≥1); `intake.current_pricing.has_existing_customers`; `intake.margin_floor` (number); `intake.margin_floor_confidence` |
| **1 — Value metric** | `value_metric` | `candidates` length **≥3**, each with all 4 sub-scores; `chosen` matches a candidate; non-empty `rationale`; `confidence` |
| **2 — Segmentation & WTP** | `wtp` | `method`; **if method≠proxy:** `instrument_ref`, `sample.target_n`, `sample.justification`, `results` populated; **if method=proxy:** `proxy.basis`, `proxy.evidence_quality`, `proxy.derived_range`; `confidence` |
| **3 — Tiers & fences** | `packaging` | `pattern`; `tiers` length 1–4, each with `target_segment` + `value_metric_allowance`; `fences` (≥1); `anchor`; `anti_pattern_check.passed=true` (or warnings explicitly acknowledged in `decision_history`) |
| **4 — Revenue model** | `model` | `scenarios` length **≥3** incl. ≥1 downside; each scenario has `arr`,`arpa`,`gross_margin`,`margin_floor_pass`; `elasticity.assumption`; `committed` matches a scenario; `committed_frozen_at`; `margin_floor_pass=true` AND `floor_breaches` empty |
| **5 — Migration** (HARD) | `migration` | `grandfathering` (with `override` if `applies=false`); `strategy`; `cohorts_ref`; `cohort_summary`; `comms` ≥1 per affected cohort with `required_elements_checked=true`; `guardrails` containing **both** a churn and a downgrade metric, each with numeric `threshold`+`window_days`; **`rollback_trigger` fully populated** (`condition`,`metric`, numeric `threshold`,`comparator`,`window_days`,`owner`, and `frozen_at` set) |
| **6 — Instrumentation** | `instrumentation` | `metrics` covering every `guardrails[].metric` and `rollback_trigger.metric` with `tied_to_rollback=true`; `actuals_schema.columns` non-empty; `actuals_schema.handed_to_user=true`; `note` present |
| **7 — Reconcile** | `reconciliation`, `learnings` | `reconciliation.per_metric` (≥1) computed from ingested `actuals.csv`; `verdict`; `verdict_rationale` citing frozen thresholds; `decided_by`; `learnings.items` (≥1) |

### The Phase 5 hard gate (the encoded negative rule)

`gate_check.py --phase 5` returns FAIL unless **all** of the following are true. This is golden rule 7 made deterministic:

```
PASS(phase 5)  ⟺
    migration.rollback_trigger.condition   is non-empty string
  ∧ migration.rollback_trigger.metric      is non-empty string
  ∧ migration.rollback_trigger.threshold   is a number
  ∧ migration.rollback_trigger.comparator  ∈ {gt, lt, gte, lte}
  ∧ migration.rollback_trigger.window_days is a positive integer
  ∧ migration.rollback_trigger.owner       is non-empty string
  ∧ migration.rollback_trigger.frozen_at   is a valid iso8601 timestamp ≤ now
  ∧ migration.guardrails contains ≥1 churn metric AND ≥1 downgrade metric, each with numeric threshold
  ∧ (migration.grandfathering.applies = true
       ∨ migration.grandfathering.override has both reason and owner)
```

There is **no `--force` and no bypass** for the rollback-trigger requirement. If you cannot produce a frozen rollback trigger, you cannot ship a live change — full stop.

---

## 5. Worked example — small SaaS, 20% increase

A B2B SaaS ("Acme Reports") with ~400 existing customers, raising prices ~20% at renewal. This is what a complete ledger looks like at the end of Phase 7. (Markdown headings shown; in the real file each is followed by its fenced JSON block — reproduced inline below.)

```json
// meta
{
  "skill_version": "1.0.0",
  "cycle_id": "acme-2026-q3-increase",
  "created_at": "2026-06-23T09:00:00Z",
  "updated_at": "2026-09-30T17:00:00Z",
  "goal": "increase",
  "change_risk_class": "medium",
  "current_phase": 7
}
```

```json
// intake
{
  "product": "Acme Reports — self-serve analytics for ops teams",
  "business_model": "subscription",
  "segments": [
    {"name": "SMB", "description": "<50 employees, self-serve", "size_estimate": 280},
    {"name": "Mid-market", "description": "50-500, light CSM", "size_estimate": 120}
  ],
  "current_pricing": {
    "model": "good_better_best",
    "list_prices": {"Starter": 49, "Growth": 149, "Scale": 399},
    "has_existing_customers": true
  },
  "cost_basis": {"cogs_per_unit": 11, "unit": "account_month", "fixed_costs": 90000},
  "margin_floor": 0.75,
  "margin_floor_confidence": "high",
  "constraints": ["Annual contracts renew on anniversary; 30-day notice required"]
}
```

```json
// value_metric
{
  "candidates": [
    {"name": "seats", "scores": {"alignment": 3, "predictability": 5, "scalability": 3, "understandability": 5}, "total": 16},
    {"name": "reports_run_per_month", "scores": {"alignment": 5, "predictability": 2, "scalability": 5, "understandability": 4}, "total": 16},
    {"name": "connected_data_sources", "scores": {"alignment": 4, "predictability": 4, "scalability": 4, "understandability": 4}, "total": 16},
    {"name": "rows_processed", "scores": {"alignment": 4, "predictability": 1, "scalability": 5, "understandability": 2}, "total": 12}
  ],
  "chosen": "connected_data_sources",
  "rationale": "Tied on total with seats and reports-run, but data-sources scores ≥4 on every criterion with no weak spot; seats under-monetizes heavy automation users (alignment 3) and reports-run is unpredictable for buyers (predictability 2), risking bill shock. Data-sources scales with realized value and is forecastable at purchase.",
  "confidence": "medium"
}
```

```json
// wtp
{
  "method": "van_westendorp",
  "instrument_ref": "workspace/wtp_raw.csv (VW 4-question, fielded to SMB+Mid)",
  "sample": {"target_n": 150, "achieved_n": 138, "per_segment": {"SMB": 96, "Mid-market": 42},
             "justification": "n=138 pooled is adequate for VW point estimates; Mid n=42 is thin — segment-level Mid range treated as low-confidence."},
  "results": {"vw": {"OPP": 165, "IDP": 150, "PMC": 120, "PME": 210, "RAP_low": 120, "RAP_high": 210, "n": 138, "dropped": 7}},
  "confidence": "medium"
}
```

```json
// packaging
{
  "pattern": "good_better_best",
  "tiers": [
    {"name": "Starter", "price": 59, "value_metric_allowance": "2 data sources", "target_segment": "SMB", "features": ["core dashboards", "email support"]},
    {"name": "Growth", "price": 179, "value_metric_allowance": "8 data sources", "target_segment": "SMB", "features": ["scheduled reports", "API", "priority support"]},
    {"name": "Scale", "price": 479, "value_metric_allowance": "25 data sources", "target_segment": "Mid-market", "features": ["SSO", "CSM", "SLA"]}
  ],
  "fences": [
    {"type": "usage", "description": "data-source count is the primary fence between tiers"},
    {"type": "feature", "description": "API and scheduled reports gate Starter→Growth"},
    {"type": "support_sla", "description": "SLA + CSM gate Growth→Scale for Mid-market"}
  ],
  "anchor": "Scale",
  "addons": [{"name": "extra data source", "price": 15, "meter": "per source / month"}],
  "annual_incentive": {"discount_pct": 0.17, "rationale": "2 months free; improves cash and reduces churn window"},
  "anti_pattern_check": {"passed": true, "warnings": []}
}
```

```json
// model
{
  "scenarios": [
    {"name": "base",     "price": 246, "adoption": 0.92, "churn": 0.018, "expansion": 0.012, "unit_cost": 44, "arr": 1079817.98, "arpa": 2934.29, "gross_margin": 0.8211, "nrr": 0.994, "margin_floor_pass": true},
    {"name": "upside",   "price": 252, "adoption": 0.96, "churn": 0.014, "expansion": 0.018, "unit_cost": 44, "arr": 1165860.86, "arpa": 3036.1, "gross_margin": 0.8254, "nrr": 1.004, "margin_floor_pass": true},
    {"name": "downside", "price": 238, "adoption": 0.85, "churn": 0.030, "expansion": 0.008, "unit_cost": 44, "arr": 949677.12, "arpa": 2793.17, "gross_margin": 0.8151, "nrr": 0.978, "margin_floor_pass": true}
  ],
  "elasticity": {"assumption": "≈8% voluntary churn lift at +20% for SMB; ~half that for Mid", "basis": "medium"},
  "committed": "base",
  "committed_frozen_at": "2026-07-10T16:00:00Z",
  "margin_floor_pass": true,
  "floor_breaches": []
}
```

```json
// migration
{
  "grandfathering": {"applies": true, "who": "all existing paid customers", "duration_months": 12,
                     "sunset_rule": "new price applies at first renewal after the 12-month grandfather window"},
  "strategy": "at_renewal",
  "cohorts_ref": "workspace/cohorts.csv",
  "cohort_summary": {"count": 3, "holdout_pct": 0.10, "total_mrr_impacted": 61800},
  "comms": [
    {"cohort": "C1-early-renewers", "channel": "email", "template_ref": "advance-notice + value-justification", "required_elements_checked": true},
    {"cohort": "C2-mid", "channel": "email", "template_ref": "advance-notice + grandfather-offer", "required_elements_checked": true},
    {"cohort": "C3-late", "channel": "csm", "template_ref": "CSM-led increase notice", "required_elements_checked": true}
  ],
  "guardrails": [
    {"metric": "gross_voluntary_churn", "baseline": 0.018, "threshold": 0.030, "comparator": "gt", "window_days": 30},
    {"metric": "downgrade_rate",        "baseline": 0.020, "threshold": 0.060, "comparator": "gt", "window_days": 30}
  ],
  "rollback_trigger": {
    "condition": "30-day post-increase voluntary churn in any live cohort exceeds 2× baseline",
    "metric": "gross_voluntary_churn", "threshold": 0.036, "comparator": "gt", "window_days": 30,
    "owner": "VP Growth (J. Rivera)", "frozen_at": "2026-07-12T10:00:00Z"
  }
}
```

```json
// instrumentation
{
  "metrics": [
    {"name": "gross_voluntary_churn", "definition": "cancels / active at cohort start", "source_event": "subscription.canceled", "alert_threshold": 0.030, "tied_to_rollback": true},
    {"name": "downgrade_rate", "definition": "plan-down moves / active", "source_event": "subscription.plan_changed(down)", "alert_threshold": 0.060, "tied_to_rollback": true},
    {"name": "arpa", "definition": "annualized revenue / active accounts (reconcile.py annualizes monthly ARPA ×12)", "source_event": "invoice.finalized", "alert_threshold": 2793, "tied_to_rollback": false},
    {"name": "nrr", "definition": "(start MRR + expansion − contraction − churn) / start MRR", "source_event": "mrr.snapshot", "alert_threshold": 0.978, "tied_to_rollback": false}
  ],
  "actuals_schema": {"columns": ["customer_id","cohort","plan_before","plan_after","mrr_before","mrr_after","status","event_date"], "handed_to_user": true},
  "note": "Actuals are user-supplied via workspace/actuals.csv exported from billing. The skill does not and cannot read the billing system directly."
}
```

```json
// reconciliation
{
  "per_metric": [
    {"metric": "gross_voluntary_churn", "modeled": 0.018, "actual": 0.024, "variance": 0.006, "breach": false},
    {"metric": "downgrade_rate",        "modeled": 0.020, "actual": 0.041, "variance": 0.021, "breach": false},
    {"metric": "arpa",                  "modeled": 2934.29, "actual": 2992, "variance": 57.71, "breach": false}
  ],
  "verdict": "hold",
  "verdict_rationale": "Churn 0.024 < rollback threshold 0.036 and < guardrail 0.030; downgrade 0.041 < guardrail 0.060; ARPA above model. No frozen threshold breached → hold.",
  "decided_by": "VP Growth (J. Rivera)",
  "decided_at": "2026-09-30T16:30:00Z"
}
```

```json
// learnings
{
  "items": [
    {"topic": "elasticity", "observation": "Actual SMB churn lift (~6pts) was below the 8pt modeled assumption", "action_next_cycle": "Loosen the downside churn assumption to ~6% for SMB", "confidence": "medium"},
    {"topic": "comms", "observation": "CSM-led cohort (C3) had the lowest downgrade rate", "action_next_cycle": "Front-load CSM outreach for high-ARR accounts next increase", "confidence": "medium"}
  ]
}
```

```json
// decision_history
{
  "entries": [
    {"at": "2026-06-23T09:30:00Z", "phase": 0, "type": "assumption", "summary": "margin_floor=0.75 confirmed from finance, high confidence"},
    {"at": "2026-07-01T11:00:00Z", "phase": 1, "type": "decision",   "summary": "Chose connected_data_sources over seats/reports-run on tie-break (no weak criterion)"},
    {"at": "2026-07-10T16:00:00Z", "phase": 4, "type": "freeze",     "summary": "Committed 'base' scenario", "owner": "VP Growth (J. Rivera)"},
    {"at": "2026-07-12T10:00:00Z", "phase": 5, "type": "freeze",     "summary": "Froze rollback trigger at 2× baseline churn / 30d", "owner": "VP Growth (J. Rivera)"},
    {"at": "2026-09-30T16:30:00Z", "phase": 7, "type": "decision",   "summary": "Verdict=hold; no frozen threshold breached", "owner": "VP Growth (J. Rivera)"}
  ]
}
```

**How to read the example:** every gate would pass. Note in particular that Phase 5 has a fully-populated `rollback_trigger` with a numeric `threshold` (0.036), a `comparator` (`gt`), a `window_days` (30), an `owner`, and a `frozen_at` **before** the committed launch — and reconciliation in Phase 7 compares actuals against that frozen 0.036, not against any later number.

---

## 6. Conventions

### 6.1 Confidence labels

Every assumption, WTP figure, and elasticity input carries a `confidence`:

| Label | Use when | Downstream effect |
| --- | --- | --- |
| `high` | Sourced from the user's own data / finance / a well-powered study | Use directly. |
| `medium` | Reasonable estimate, partial data, or thin sample | Use, but stress-test in the downside scenario. |
| `low` | Assumed to keep moving; proxy WTP; tiny n | Use, **flag visibly**, and widen the downside; never let a `low` figure silently anchor a frozen field. |

When a required figure is unknown, prefer **assume + label `low` + continue** over blocking — except where a golden rule forces a stop (e.g. no rollback trigger).

### 6.2 Decision history

Write a `decision_history` entry for: any metric/scenario/tier choice between real alternatives (`decision`); any value you assumed rather than measured (`assumption`); freezing the committed scenario or rollback trigger (`freeze`); changing a frozen field (`override`, requires `owner`); and post-hoc corrections (`correction`). The log is append-only; never delete an entry to clean up history.

### 6.3 Freezing & overrides

- **Freeze** the committed scenario (`model.committed_frozen_at`), the guardrail thresholds, and the rollback trigger (`migration.rollback_trigger.frozen_at`) **before** the change goes live.
- After launch, reconciliation (`reconcile.py`) reads the **frozen** values from `ledger.json`. Editing a frozen value to make a breach disappear is an I4 violation.
- A genuine, owner-approved change to a frozen field is recorded as an `override` entry with the owner's name and reason. The override does **not** retroactively change what reconciliation measures against for the current rollout window.

### 6.4 Placeholder detection (what counts as "missing")

`gate_check.py` treats the following as **absent** even if the key exists: `null`, empty string, empty array, the literal strings `"TODO"`/`"TBD"`/`"?"`/`"N/A"`, and any numeric field that is non-numeric or `0` where `0` is semantically invalid (e.g. `window_days: 0`, `sample.target_n: 0`). Fail closed (I7).

### 6.5 Keeping Markdown and JSON in sync (I2)

After every edit: update the section's fenced JSON block in `monetization-ledger.md`, bump `meta.updated_at`, and regenerate `ledger.json` from the concatenated blocks. Run `gate_check.py --phase <current>` at each phase boundary. If the JSON mirror is stale, treat the ledger as invalid until re-synced — the human-readable narrative and the machine state must never tell different stories.

---

## 7. Quick checklist before advancing any phase

1. The exit block for the current phase is fully written in the Markdown ledger.
2. The JSON mirror (`ledger.json`) is regenerated and matches.
3. `meta.updated_at` and `meta.current_phase` are correct.
4. A `decision_history` entry exists for any choice/assumption/freeze made this phase.
5. `gate_check.py --phase <N>` returns **PASS** (exit 0).
6. For Phase 5 on a live change: the rollback trigger is frozen, guardrails (churn + downgrade) are numeric, grandfathering is set (or overridden with an owner). No exceptions.
