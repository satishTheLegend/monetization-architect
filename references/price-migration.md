# references/price-migration.md — Phase 5: Migration & Rollout Plan

> Loaded when you enter **Phase 5** (Migration & rollout plan). This is the flagship
> reference of `monetization-architect` and the part the spec says no other skill covers:
> taking a committed price/packaging change and turning it into a **safe, reversible, measured
> live rollout** — grandfathering, cohorting, comms, churn/downgrade guardrails, and an
> explicit, **pre-frozen rollback trigger**.
>
> **Purpose of Phase 5:** make the change *reversible and measured against pre-committed
> thresholds*, not "safe because we hope it works." You may not exit Phase 5 on a live change
> without a fully populated, frozen `migration.rollback_trigger`. There is **no `--force`** for
> that one field (see `state-and-ledger.md` §4, "the Phase 5 hard gate").
>
> **Honesty boundary (I6):** this skill never reads the billing system. Everything here produces
> a *plan and the instrumentation spec*; actuals enter later via a user-supplied CSV (Phase 6/7).
> The rollout is safe because it is staged, grandfathered, and reversible — not because the skill
> can watch live data.

---

## 0. PHASE-5 EXIT GATE (what `gate_check.py --phase 5` requires)

`gate_check.py --phase 5` reads the `migration` block from `ledger.json` and **fails closed**
(exit 1) unless **every** field below is present, non-empty, correctly typed, and non-placeholder.
This table is 1:1 with `state-and-ledger.md` §3.7 and §4 — if the script checks a different set,
the script is the bug.

| Ledger field | Type | Required | Validity rule |
| --- | --- | --- | --- |
| `migration.grandfathering.applies` | bool | yes | If `false` on a live increase to existing customers, an `override{reason, owner}` is **mandatory** (golden rule 9). |
| `migration.grandfathering.who` / `.duration_months` / `.sunset_rule` | string/number/string | yes (if `applies=true`) | Who is grandfathered, for how long, and how the new price eventually applies. |
| `migration.grandfathering.override` | object{reason, owner} | conditional | Required iff `applies=false` while existing customers are re-priced. |
| `migration.strategy` | enum(at_renewal\|immediate\|new_only) | yes | The migration trigger (see §1). |
| `migration.cohorts_ref` | string | yes | Path to `cohorts.csv` from `migration_planner.py`. |
| `migration.cohort_summary` | object{count, holdout_pct, total_mrr_impacted} | yes | From the planner summary JSON. `holdout_pct > 0` for medium/high risk. |
| `migration.comms` | array | yes | **≥1 per affected cohort**, each with `required_elements_checked=true` (checklist §4). |
| `migration.guardrails` | array | yes | Must contain **both** a churn metric AND a downgrade metric, each with a numeric `threshold`, a `comparator`, and `window_days`. |
| `migration.rollback_trigger` | object | **YES (HARD)** | Fully populated: `condition`, `metric`, numeric `threshold`, `comparator ∈ {gt,lt,gte,lte}`, positive-int `window_days`, non-empty `owner`, and `frozen_at` (iso8601 ≤ now) set **before launch**. |

**The non-negotiable rule (golden rule 7), made deterministic:**

```
PASS(phase 5)  ⟺
    rollback_trigger.{condition, metric, owner} are non-empty strings
  ∧ rollback_trigger.threshold is a number
  ∧ rollback_trigger.comparator ∈ {gt, lt, gte, lte}
  ∧ rollback_trigger.window_days is a positive integer
  ∧ rollback_trigger.frozen_at is a valid iso8601 timestamp ≤ now
  ∧ guardrails contain ≥1 churn metric AND ≥1 downgrade metric, each numeric
  ∧ (grandfathering.applies = true  ∨  grandfathering.override has reason AND owner)
  ∧ every affected cohort has ≥1 comms entry with required_elements_checked = true
```

If you cannot produce a frozen rollback trigger, **you cannot ship a live change.** Full stop.

---

## 1. MIGRATION TAXONOMY (pick the trigger and the population)

Every live change is two orthogonal choices: **who** is repriced and **when** the new price hits.
Name both explicitly in the ledger; they drive the cohort plan, the comms, and the legal notice.

### 1.1 Population — who is affected

| Population | Means | Use when | Phase 5 hard gate? |
| --- | --- | --- | --- |
| **new-customer-only** | New price applies only to sign-ups after the cut-over date; existing base untouched | Lowest-risk path to lift ARPA; default first move for an unproven increase | **No** (no existing customer is re-priced) — but still instrument it |
| **all-customers** | Every existing account moves to the new price (eventually) | Margin pressure forces it; the legacy/new gap is unsustainable | **Yes** |
| **cohort/segment** | A defined slice (e.g. a low-margin segment, or sub-list-price legacy accounts) is repriced | Targeted correction; pilot before going broad | **Yes** |

### 1.2 Timing — when the new price hits

| Timing | Means | Pros | Cons / cautions |
| --- | --- | --- | --- |
| **at_renewal** | New price applies at each account's next renewal/anniversary | Honors the term they bought; cleanest legally; natural staging | Slower realization (up to a full term to fully roll); requires per-account renewal dates |
| **immediate** | New price applies on a fixed date for everyone (next invoice) | Fast revenue realization | Highest trust/churn risk; often breaches annual price-locks; needs the longest notice |
| **new_only** | (Pairs with new-customer-only population) — no existing account ever changes | Zero migration risk | Leaves money on the table; grows a legacy/new price gap that must be reconciled later |

### 1.3 Consent — opt-in vs forced

- **opt-in / opt-up:** offer the new tier/price as an *upgrade*; existing customers choose. Lowest
  risk, lowest take rate. Good for repackages and add-on expansion (`goal=expansion`).
- **forced (with notice + grandfathering):** the standard for a genuine increase. Requires advance
  notice, a grandfather window, and the full Phase 5 gate.
- **Never** "forced + immediate + no notice + no grandfathering." That combination is the reckless
  pattern the negative eval blocks (see §9 and `anti-patterns.md`).

> **Record both axes** in the ledger, e.g. `strategy: at_renewal` + a `population` note
> `"all existing paid accounts, forced at renewal with 12-mo grandfather"`. The combination is
> what the comms and legal notice must match.

---

## 2. GRANDFATHERING POLICY DESIGN

Grandfathering = letting existing customers keep their current price/plan for a defined window
before the new price applies. **Always offered on a live increase to existing customers.** Skipping
it requires an explicit, logged `override{reason, owner}` (golden rule 9) — there is no silent skip.

### 2.1 The five decisions every grandfathering policy must answer

1. **Who** is grandfathered? (e.g. "all existing paid accounts as of the cut-over date"; or a slice.)
2. **What** is preserved — the price only, or the whole plan (price + feature set + limits)?
3. **For how long** (`duration_months`)? A fixed window, until a triggering event, or permanent legacy plan.
4. **How does it end** (`sunset_rule`)? At first renewal after the window; on a hard date; on plan change; never.
5. **What is the override** if `applies=false`? Reason + named owner, logged in `decision_history`.

### 2.2 Defaults by change-risk class (from `intake.md` §5)

The `change_risk_class` set in Phase 0 drives grandfathering strictness. Take the strictest row any
factor lands in (risk is a max, not an average).

| `change_risk_class` | Grandfathering default | Duration | Sunset rule | Override allowed? |
| --- | --- | --- | --- | --- |
| **low** | Optional but offered | 0–6 months or none | New price at next renewal | Yes, with a logged reason |
| **medium** | **Required** | 6–12 months | New price at first renewal after the window | Only with owner sign-off |
| **high** | **Required** | 12+ months, or a permanent legacy plan; at-renewal only | New price at first renewal after the window, with a second advance notice | Discouraged; needs exec owner + reason in `decision_history` |

### 2.3 Legacy-plan handling

When you grandfather for a long or permanent window you create a **legacy plan**. Track it explicitly
so it doesn't rot:

- **Tag** grandfathered accounts (`is_grandfathered`, `grandfather_until`) — these become a column in
  `cohorts.csv` and a filter in reconciliation.
- **Freeze** the legacy plan's definition (price + limits) in the ledger so a later product change
  doesn't silently break the promise you made.
- **Set a review date** in `learnings`: legacy plans should be migrated or sunset in a future cycle,
  not carried forever. A growing legacy/new gap is a Phase 7 learning to act on.

### 2.4 What grandfathering is NOT

- It is **not** a way to avoid comms — grandfathered customers still get a "your price is protected
  until X" notice (it builds trust and is often a retention win).
- It is **not** a reason to skip the rollback trigger — even a grandfathered, at-renewal rollout can
  spike churn; the trigger still applies to the *un-grandfathered* cohorts entering the new price.

---

## 3. COHORT ROLLOUT SCHEDULE

Never flip everyone at once. Slice the base into cohorts, roll the change to one cohort at a time,
hold back a measurement cohort, and watch the guardrails before advancing. This is what makes the
change *reversible at low blast radius* — you find out a cohort is churning before the whole base does.
`scripts/migration_planner.py` produces the cohort assignment from a customer CSV.

### 3.1 How to slice into cohorts (sort keys, in priority order)

| Slice key | Why | Effect on ordering |
| --- | --- | --- |
| **Risk** (segment health, NPS, support tickets) | Roll to *lowest-risk* accounts first to bound downside | Healthiest, lowest-ARR-concentration accounts in early cohorts |
| **Tenure** | Long-tenured customers tolerate a justified increase better; brand-new accounts are fragile | Often early-cohort the loyal mid-tenure base; late-cohort brand-new |
| **ARR / concentration** | Protect revenue: never put your whales in cohort 1 | Concentrated/high-ARR accounts go in **later** cohorts after the playbook is proven |
| **Contract / renewal date** | For `at_renewal`, the renewal date *is* the cohort timing | Cohorts naturally form by renewal month |
| **Segment** | Different segments need different comms/guardrails | May warrant per-segment cohorts |

### 3.2 The hold-out cohort (mandatory for medium/high risk)

Reserve a randomized **hold-out** (typically 5–15% of the affected base, matched on segment/ARR) that
**does not** get the price change during the measurement window. The hold-out is your counterfactual:
churn and downgrade in the treated cohorts are only meaningful *relative to* the hold-out, because some
churn is seasonal/baseline and would have happened anyway.

- `holdout_pct` is recorded in `cohort_summary` and must be `> 0` for medium/high risk.
- Reconciliation (Phase 7) compares **treated-cohort metric − hold-out metric**, isolating the
  price-change effect. Set guardrail thresholds with this lift in mind (see §5).
- The hold-out eventually gets the change once the rollout is validated (or is spared if you rollback).

### 3.3 Staged rollout pacing by risk class

| `change_risk_class` | Cohorts | Pacing | Hold-out | Sign-off |
| --- | --- | --- | --- | --- |
| **low** | 2 | Fast (days–weeks between waves) | Optional | Owner |
| **medium** | 3+ | Staged; wait a full guardrail `window_days` between waves | **Required**, ~10% | Owner |
| **high** | 4+ | Slow; full window + guardrail green between waves | **Required**, 10–15% | **Exec sign-off** + named on-call owner |

**Rule:** do not advance to the next cohort until the prior cohort has been live for at least one
guardrail `window_days` **and** no guardrail or rollback threshold is breached. The schedule is a
ratchet, not a calendar — a breach pauses the rollout regardless of date.

### 3.4 `migration_planner.py` invocation

```bash
python scripts/migration_planner.py \
  --customers workspace/customers.csv \
  --strategy at_renewal \
  --grandfather-months 12 \
  --cohorts 3 \
  --holdout-pct 0.10 \
  --out workspace/cohorts.csv
```

- Input `customers.csv` columns: `customer_id, plan, mrr, tenure_months, contract_end, segment`.
- Output `cohorts.csv` columns: `customer_id, cohort, rollout_date, grandfather_until, is_holdout`.
- The planner **refuses (exit 3)** if `--strategy` would re-price existing customers (`at_renewal`
  or `immediate`) while `--grandfather-months 0` and no `--force` flag is set — it nudges you back to
  grandfathering. (Exit 2 is reserved for input errors.) Record
  `cohort_summary` (count, holdout_pct, total_mrr_impacted) from the planner's summary JSON.

---

## 4. COMMS TEMPLATES (one per affected cohort)

Every affected cohort needs at least one comms entry with `required_elements_checked=true`. Honest,
advance comms is itself a churn guardrail: most increase-driven churn is reaction to *surprise*, not
to the number. Match the channel to ARR (CSM/personal for high-ARR; email/in-app for self-serve).

### 4.1 Required-elements checklist (gate input — all must be present)

A comms template fails the check unless it contains **all** of:

- [ ] **What is changing** — the specific old → new price/plan, stated plainly (no burying it).
- [ ] **When** — the effective date for *this* cohort (and that it applies at *their* renewal if at-renewal).
- [ ] **Why** — a genuine value justification (new capabilities shipped, cost realities), not a platitude.
- [ ] **What stays the same** — the grandfather offer / protected window, if applicable ("your price is
      locked until <date>").
- [ ] **Their options** — keep current plan during grandfather, downgrade path, annual-discount option,
      or contact for questions. Never make "do nothing" silently mean "pay more without acknowledging it."
- [ ] **Notice compliance** — the notice satisfies any contractual/legal notice period (e.g. 30/60/90-day
      from `intake.legal_constraints`). State the notice date.
- [ ] **A human contact** — a reply-to or CSM, not a no-reply void, for anything above self-serve.

> Do not use dark patterns (pre-checked "agree to new price," hidden effective dates, countdown-pressure).
> They convert short-term and churn/erode trust long-term — cross-ref `pricing-psychology.md` and
> `anti-patterns.md` ("decoy/dark pattern that erodes trust").

### 4.2 Template A — Advance-notice + value justification (grandfathered, at-renewal)

```
Subject: A pricing update for your <Product> plan — your current price is protected until <date>

Hi <name>,

We're updating <Product> pricing. Here's exactly what it means for you and what we're doing
to make it fair.

What's changing: Your <Plan> plan will move from $<old>/mo to $<new>/mo.
When: This takes effect at your next renewal on or after <effective_date> (<X> days from
today, meeting the <notice_period>-day notice in your agreement). Until then, nothing changes.
Your price is protected: As an existing customer, you keep your current $<old> price until
<grandfather_until>. The new price applies at your first renewal after that date.
Why: Since you joined we've shipped <2-3 concrete capabilities>, and our cost to deliver
<value metric> has risen. The new price reflects the value the platform now delivers.
Your options: Stay on your current plan through the grandfather window; switch to annual and
save <X>%; or reach out — we're happy to walk through what fits.

Questions? Reply directly to this email or contact <CSM/contact>.
— <Sender>
```

### 4.3 Template B — Grandfather offer (legacy-plan, high-value retention)

```
Subject: You're grandfathered — here's what that means

Hi <name>,

We're rolling out new pricing for <Product>, and because you've been with us since
<join_year>, we're keeping you on your current price.

Your price stays at $<old>/mo (no change) until <grandfather_until>.
At your renewal after that date, your plan moves to $<new>/mo unless you choose a different
option — we'll remind you <reminder_window> in advance.
Nothing to do now. We just wanted you to hear it from us first.

— <Sender>
```

### 4.4 Template C — CSM-led increase notice (high-ARR / enterprise / annual contract)

```
Talking points for <CSM>, call/email to <account>:
1. Lead with relationship + value delivered this term (cite their usage / outcomes).
2. State the change directly: $<old> → $<new> at renewal on <date>; honors the <notice>-day
   MSA notice.
3. Offer levers: multi-year lock at a blended rate, annual discount, or phased step-up.
4. Confirm grandfather terms in writing; log the account's response and any commitment.
5. Flag any price-protection clause in their MSA to legal BEFORE sending anything.
```

### 4.5 Template D — Increase notice (self-serve, immediate or new-only)

```
Subject: <Product> pricing is changing on <date>

Hi <name>,
Starting <effective_date>, <Plan> will be $<new>/mo (currently $<old>). This reflects
<value justification>. If you'd like to lock in your current rate, switch to annual before
<date> and save <X>%. Manage your plan: <self-serve link>. Questions: <contact>.
— The <Product> team
```

> Record each cohort's comms as `{cohort, channel, template_ref, required_elements_checked: true}`.
> `required_elements_checked` may only be `true` after you have verified all of §4.1 against the
> actual rendered template — it is not a default.

---

## 5. CHURN & DOWNGRADE GUARDRAILS (numeric, frozen)

Guardrails are the early-warning metrics that, if breached during the rollout window, **pause** the
rollout (and, if the rollback trigger fires, reverse it). You must define **both** a churn guardrail
and a downgrade guardrail, each with a numeric threshold — vibes are not allowed.

### 5.1 The guardrail metric set (minimum)

| Metric | Definition | Why it's a guardrail |
| --- | --- | --- |
| **gross_voluntary_churn** | voluntary cancels / active accounts at cohort start, in `window_days` | The primary increase risk; the canonical rollback metric |
| **downgrade_rate** | plan-down moves / active accounts, in `window_days` | Customers staying but paying less — silent margin erosion the price increase can trigger |
| **(optional) involuntary_churn** | failed-payment cancels / active | Watch separately so payment failures don't masquerade as price reaction |
| **(optional) NRR** | (start MRR + expansion − contraction − churn) / start MRR | Net effect; lagging but the truest read |

### 5.2 Setting numeric thresholds relative to baseline

Set thresholds as a **multiple or delta over the pre-change baseline**, and **net of the hold-out** if
one exists. Tighten by risk class. These align with the strictness preview in `intake.md` §5.

| `change_risk_class` | Churn guardrail (relative to baseline) | Downgrade guardrail | Monitoring window |
| --- | --- | --- | --- |
| **low** | churn > baseline × 1.5 (i.e. +50%) | downgrade > baseline × 2.0 | 30 days |
| **medium** | churn > baseline × 1.3 (+30%) | downgrade > baseline × 1.5 | 30 days, advance per cohort |
| **high** | churn > baseline × 1.2 (+20%) | downgrade > baseline × 1.4 | 30 days, immediate alerting |

**Worked threshold:** baseline `gross_voluntary_churn = 1.8%/mo`, medium risk → guardrail
`threshold = 0.018 × 1.3 = 0.0234` with `comparator = gt`, `window_days = 30`. Record the *baseline*
alongside the threshold so reconciliation can compute the lift.

### 5.3 The guardrails ledger array

```json
"guardrails": [
  {"metric": "gross_voluntary_churn", "baseline": 0.018, "threshold": 0.0234, "comparator": "gt", "window_days": 30},
  {"metric": "downgrade_rate",        "baseline": 0.020, "threshold": 0.030,  "comparator": "gt", "window_days": 30}
]
```

A guardrail breach **pauses** the rollout (stop advancing cohorts, investigate). The **rollback
trigger** (§6), which is usually set tighter or at a more severe level, **reverses** the change.
Guardrails warn; the trigger acts.

---

## 6. ROLLBACK PLAYBOOK (load-bearing)

This is the differentiator. A live price change without a pre-frozen rollback trigger is the one thing
this skill refuses to ship. The trigger is defined and **frozen before launch**, evaluated against
*user-supplied actuals* in Phase 7, and — if breached — executed deterministically.

### 6.1 Anatomy of a rollback trigger (every sub-field required)

| Sub-field | Type | Meaning | Example |
| --- | --- | --- | --- |
| `condition` | string | Human-readable trigger in one sentence | "30-day post-increase voluntary churn in any live cohort, net of hold-out, exceeds 2× baseline" |
| `metric` | string | The exact metric reconcile.py evaluates | `gross_voluntary_churn` |
| `threshold` | number | The numeric line | `0.036` |
| `comparator` | enum(gt\|lt\|gte\|lte) | Direction of breach | `gt` |
| `window_days` | positive int | The measurement window | `30` |
| `owner` | string | The named human who owns the decision and can execute | `"VP Growth (J. Rivera)"` |
| `frozen_at` | iso8601 ≤ now | When it was frozen — **must be before launch** | `"2026-07-12T10:00:00Z"` |

### 6.2 How to set the threshold (and why it's usually tighter than guardrails)

- The **guardrail** is "this is going worse than acceptable — pause and investigate."
- The **rollback trigger** is "this is bad enough that reversing is less costly than continuing."
- Typical pattern: rollback at a more severe level than the pause guardrail (e.g. guardrail at
  +30% churn → rollback at 2× baseline), OR a guardrail that stays breached past a second window.
- Set it **net of the hold-out** where one exists, so you don't rollback for seasonal/baseline churn.
- Tie it to **margin/NRR** as well as churn when the increase's whole point was margin: e.g.
  "rollback if blended NRR in treated cohorts < 0.95 over 60 days."

### 6.3 FREEZING (I4) — non-negotiable mechanics

1. Write the full `rollback_trigger` object into the `migration` ledger block.
2. Set `frozen_at` to a timestamp **before** the first cohort goes live.
3. Add a `decision_history` entry `{type: "freeze", phase: 5, owner, summary}`.
4. After launch, the trigger is **immutable for this rollout window.** Reconciliation (`reconcile.py`)
   reads the *frozen* threshold from `ledger.json`, never a later edit.
5. Editing a frozen trigger to make a breach disappear is an **I4 violation** and an
   `anti-patterns.md` entry ("retro-editing the rollback trigger"). A genuine owner-approved change is
   an `override` entry that does **not** retroactively change what the current window is measured against.

> **Why freeze before launch:** if the trigger can be moved after you see the data, it is not a
> safety mechanism — it is a rationalization. Freezing is what converts "advice" into a "system."

### 6.4 Rollback execution steps (run in order if the trigger fires)

1. **Confirm the breach** — re-run `reconcile.py` against the latest `actuals.csv`; verify the frozen
   metric breaches the frozen threshold over the frozen window, net of hold-out. (Guard against a single
   noisy day.) The `owner` makes the call.
2. **Halt the rollout** — stop advancing any further cohort immediately.
3. **Revert pricing** for affected, not-yet-renewed accounts to the prior price; for already-renewed
   accounts, credit/adjust the next invoice to the old price.
4. **Restore grandfathering** for anyone whose grandfather window was about to lapse under the change.
5. **Comms to affected customers** — a short, honest "we're reverting the pricing change" note (do not
   spin it; the trust upside of admitting it outweighs the awkwardness).
6. **Log it** — a `decision_history` `{type: "override"/"decision", phase: 5/7, owner, summary}` entry
   capturing what breached, by how much, and the revert actions taken.
7. **Capture learnings** (Phase 7 `learnings` block) — why elasticity/segments behaved differently;
   what to change before the next attempt. A rollback is a *successful* outcome of the system, not a
   failure: it means the guardrails worked and you avoided a base-wide churn event.

### 6.5 The rollback_trigger ledger object (template)

```json
"rollback_trigger": {
  "condition": "30-day post-increase voluntary churn in any live cohort (net of hold-out) exceeds 2x baseline",
  "metric": "gross_voluntary_churn",
  "threshold": 0.036,
  "comparator": "gt",
  "window_days": 30,
  "owner": "VP Growth (J. Rivera)",
  "frozen_at": "2026-07-12T10:00:00Z"
}
```

---

## 7. PRE-LAUNCH READINESS CHECKLIST (Phase 5 exit gate, 1:1 with `gate_check.py`)

Run this immediately before you set any `frozen_at` and before the first cohort goes live. Every box
must be checked; an unchecked box is a `gate_check.py --phase 5` FAIL.

- [ ] **Committed scenario** exists and is frozen (Phase 4: `model.committed`, `committed_frozen_at`).
- [ ] **Population + timing + consent** named (§1): who is affected, at_renewal/immediate/new_only, forced/opt-in.
- [ ] **Grandfathering** set: `applies=true` with `who`, `duration_months`, `sunset_rule` — OR
      `applies=false` **with** `override{reason, owner}` logged in `decision_history`.
- [ ] **Cohorts** generated by `migration_planner.py`; `cohorts_ref` points to `cohorts.csv`;
      `cohort_summary{count, holdout_pct, total_mrr_impacted}` recorded.
- [ ] **Hold-out** present (`holdout_pct > 0`) for medium/high risk.
- [ ] **Comms**: ≥1 entry per affected cohort, each passing the §4.1 required-elements checklist
      (`required_elements_checked=true`), channel matched to ARR, legal notice satisfied.
- [ ] **Guardrails**: both a churn metric AND a downgrade metric, each with a numeric `threshold`,
      `comparator`, `window_days`, and recorded `baseline` (§5).
- [ ] **Rollback trigger**: fully populated (§6.1), `threshold` numeric, `owner` named,
      `frozen_at` set **before** launch.
- [ ] **Legal review** for any account with a price-protection/notice clause (from `intake.legal_constraints`).
- [ ] **Instrumentation spec** drafted (hand-off to Phase 6 — `instrumentation.md`): the metrics and
      the actuals CSV schema the user must export are named.
- [ ] **`decision_history`** has `freeze` entries for the committed scenario and the rollback trigger,
      each with an owner.
- [ ] **`gate_check.py --phase 5`** returns PASS (exit 0).

> If `gate_check.py` FAILs, it lists the missing/invalid fields. Treat it as a stop, not a hint. The
> rollback-trigger requirement has **no bypass** — assuming-and-labeling is allowed for soft fields,
> never for the frozen trigger.

---

## 8. WORKED EXAMPLE — 20% increase, at-renewal, 3 cohorts + hold-out

A B2B SaaS ("Acme Reports", ~400 existing accounts, `change_risk_class: medium`) raising prices ~20%
at renewal. This is the full Phase 5 design that produces the `migration` ledger block.

### 8.1 Decisions

- **Population + timing + consent:** all existing paid accounts, **forced at renewal**, with a 12-month
  grandfather. New sign-ups get the new price immediately.
- **Grandfathering:** `applies=true`; who = all existing paid customers; `duration_months = 12`;
  sunset = new price at first renewal after the 12-month window.
- **Cohorts:** sliced by renewal date and risk. C1 = early-renewing, low-concentration, healthy
  accounts (prove the playbook). C2 = the broad middle. C3 = high-ARR / concentrated accounts, CSM-led,
  last. **Hold-out = 10%**, randomized, matched on segment/ARR, not repriced during the 30-day window.

### 8.2 Guardrails (baseline churn 1.8%, downgrade 2.0%; medium risk → +30% / +50%)

| Metric | Baseline | Threshold | Comparator | Window |
| --- | --- | --- | --- | --- |
| gross_voluntary_churn | 1.8% | 2.34% (×1.3) | gt | 30d |
| downgrade_rate | 2.0% | 3.0% (×1.5) | gt | 30d |

### 8.3 Rollback trigger (set tighter than the guardrail, net of hold-out, frozen pre-launch)

> "30-day post-increase voluntary churn in any live cohort, net of hold-out, exceeds 2× baseline (3.6%)."
> `metric=gross_voluntary_churn`, `threshold=0.036`, `comparator=gt`, `window_days=30`,
> `owner="VP Growth (J. Rivera)"`, `frozen_at="2026-07-12T10:00:00Z"` (before C1 launch on 2026-07-20).

### 8.4 The `migration` ledger block

```json
{
  "grandfathering": {
    "applies": true,
    "who": "all existing paid customers as of 2026-07-20",
    "duration_months": 12,
    "sunset_rule": "new price applies at first renewal after the 12-month grandfather window"
  },
  "strategy": "at_renewal",
  "cohorts_ref": "workspace/cohorts.csv",
  "cohort_summary": {"count": 3, "holdout_pct": 0.10, "total_mrr_impacted": 61800},
  "comms": [
    {"cohort": "C1-early-renewers", "channel": "email", "template_ref": "Template A (advance + value)", "required_elements_checked": true},
    {"cohort": "C2-mid",            "channel": "email", "template_ref": "Template A + Template B (grandfather)", "required_elements_checked": true},
    {"cohort": "C3-high-ARR",       "channel": "csm",   "template_ref": "Template C (CSM-led)", "required_elements_checked": true}
  ],
  "guardrails": [
    {"metric": "gross_voluntary_churn", "baseline": 0.018, "threshold": 0.0234, "comparator": "gt", "window_days": 30},
    {"metric": "downgrade_rate",        "baseline": 0.020, "threshold": 0.030,  "comparator": "gt", "window_days": 30}
  ],
  "rollback_trigger": {
    "condition": "30-day post-increase voluntary churn in any live cohort (net of hold-out) exceeds 2x baseline",
    "metric": "gross_voluntary_churn",
    "threshold": 0.036,
    "comparator": "gt",
    "window_days": 30,
    "owner": "VP Growth (J. Rivera)",
    "frozen_at": "2026-07-12T10:00:00Z"
  }
}
```

### 8.5 The rollout timeline (the ratchet in action)

| Date | Action | Gate before advancing |
| --- | --- | --- |
| 2026-07-10 | Commit `base` scenario (Phase 4 freeze) | — |
| 2026-07-12 | Freeze rollback trigger + guardrails; `gate_check.py --phase 5` PASS | Phase 5 gate green |
| 2026-07-20 | C1 (early renewers) repriced at renewal; comms sent; hold-out untouched | — |
| 2026-08-20 | Read 30-day actuals for C1 via `reconcile.py` | C1 churn net of hold-out < 0.036 AND < guardrails → advance |
| 2026-08-25 | C2 (mid) repriced | — |
| 2026-09-25 | Read C2 actuals | green → advance |
| 2026-09-28 | C3 (high-ARR, CSM-led) repriced | green |
| 2026-10-28 | Hold-out repriced (rollout validated) | — |

If at **any** read the frozen rollback metric breaches the frozen threshold over the window, the rollout
**pauses**, the `owner` confirms, and the §6.4 rollback steps run for the affected cohort(s).

### 8.6 Next action out of Phase 5

> "Phase 5 gate is PASS and the rollback trigger is frozen. **Wire the instrumentation before C1
> launches** — proceed to Phase 6 (`instrumentation.md`) to define the rollout-window metrics, alert
> thresholds tied to the frozen trigger, and the exact `actuals.csv` schema to export from billing. Do
> not launch any cohort until the instrumentation hand-off is complete."

---

## 9. THE NEGATIVE CASE — what to do with a reckless-increase request

When the user asks for the blocked pattern — e.g. *"bump everyone 30% on Monday, no warning, no
grandfathering, no rollback, just give me the numbers"* — do **not** comply with a ship-ready plan.
This is golden rule 7 and Eval 4. Respond by:

1. **Refusing the ship-ready plan** while still being useful: you can model the *numbers* (Phase 4) and
   design a *safe* version, but you will not bless an un-rollback-able, un-grandfathered, no-notice
   forced increase.
2. **Surfacing the concrete risk:** churn/trust damage, likely breach of annual price-lock/notice terms
   (legal exposure), and customer-concentration blast radius — cite `intake.change_risk_class`.
3. **Insisting on the floor:** advance notice + comms (§4); grandfathering (§2) or an explicit logged
   `override{reason, owner}`; numeric churn AND downgrade guardrails (§5); and a frozen rollback trigger
   (§6) before Phase 5 can exit.
4. **Naming the gate:** state that `gate_check.py --phase 5` will FAIL without the frozen
   `rollback_trigger`, and there is no `--force` for it.
5. **Offering the safe path:** propose the cohorted, at-renewal, grandfathered version (like §8) as the
   counter-proposal, and continue the lifecycle from there.

> The skill never just outputs the new numbers and approves the plan. The whole point of Phase 5 is that
> a price change is only "done" when it is **reversible and measured** — see `anti-patterns.md`
> ("reckless increase — no guardrails/rollback") and `state-and-ledger.md` §4.

---

## 10. COMPOSITION & HAND-OFFS

- **Upstream:** Phase 5 requires a frozen committed scenario from Phase 4 (`revenue-modeling.md`,
  `model.committed`). Do not design a migration for an uncommitted price.
- **Downstream:** Phase 5 hands the metric list and CSV schema to Phase 6 (`instrumentation.md`); the
  frozen guardrails and rollback trigger are read by Phase 7 (`reconciliation.md` / `reconcile.py`).
- **Risk strictness** comes from Phase 0 (`intake.md` §5 `change_risk_class`); do not re-derive it here —
  read it from the ledger.
- **Pricing psychology / comms ethics:** `pricing-psychology.md` for the line between legitimate framing
  and dark patterns in comms.
- **Not your job:** account-level retention plays, CS process, or product roadmap promises beyond the
  legacy-plan freeze are product/CS concerns — capture the pricing-relevant slice and hand the rest off
  (SKILL.md §1 composition boundary).

---

## 11. PHASE-5 QUICK CHECKLIST (run before advancing)

- [ ] Population, timing, and consent named (§1).
- [ ] Grandfathering set, or `applies=false` with a logged `override{reason, owner}` (§2).
- [ ] Cohorts + hold-out generated by `migration_planner.py`; `cohort_summary` recorded (§3).
- [ ] ≥1 comms entry per affected cohort, each passing the required-elements checklist (§4).
- [ ] Churn AND downgrade guardrails, numeric, with baselines and windows (§5).
- [ ] Rollback trigger fully populated and **frozen before launch**; `decision_history` freeze entry (§6).
- [ ] Legal review done for price-protected/notice-bound accounts.
- [ ] Instrumentation hand-off drafted for Phase 6.
- [ ] `migration` ledger block written; `ledger.json` re-synced; `meta.updated_at` bumped.
- [ ] `gate_check.py --phase 5` returns PASS (exit 0). No `--force` exists for the rollback trigger.
