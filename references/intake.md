# references/intake.md — Phase 0: Monetization Intake

> Loaded when you enter **Phase 0** (Monetization intake). This file gives you the
> intake questionnaire, the business-model taxonomy and its metric/risk decision table,
> how to capture and derive a `margin_floor`, how to classify the `goal` (which decides
> what downstream phases are mandatory), the change-risk classification table, a
> lightweight segmentation primer, and the exact `intake` ledger block you must write
> before `gate_check.py --phase 0` will pass.
>
> **Purpose of Phase 0:** capture enough to choose a value metric, never so much that you
> stall. Missing answers are filled with *labeled assumptions*, not blocked on. The one
> thing you may not fabricate or skip is the `margin_floor` and the `goal` — those are the
> hard exit-gate fields.

---

## 0. PHASE-0 EXIT GATE (what `gate_check.py --phase 0` requires)

`gate_check.py` reads `workspace/monetization-ledger.md` (or `ledger.json`) and FAILS
Phase 0 unless the `intake` block has all of these present and non-empty:

| Ledger field | Type | Required | Notes |
| --- | --- | --- | --- |
| `intake.product` | string | yes | One-line product description. |
| `intake.business_model` | enum | yes | One of the taxonomy values in §2. |
| `intake.current_pricing` | object/string | yes | Current model; `"none"` is valid for greenfield. |
| `intake.segments` | array | yes | ≥1 segment (even a single labeled "all customers"). |
| `intake.margin_floor` | number (0–1) | **yes** | Gross-margin floor no tier may breach. If unknown, assume + flag (see §3). |
| `intake.margin_floor_confidence` | enum | yes | `high` / `medium` / `low` / `assumed`. |
| `intake.goal` | enum | **yes** | One of: `new_price`, `repackage`, `increase`, `new_product`, `expansion`. |
| `intake.change_risk_class` | enum | conditional | REQUIRED when `goal ∈ {increase, repackage}` touching existing customers. One of `low`/`medium`/`high`. |
| `intake.legal_constraints` | string | yes | Contract/notice constraints, or `"none known"`. |
| `intake.assumptions` | array | yes | Every assumed value, each with a confidence label. |

**Hard rule:** if `goal` implies a live change to existing customers (`increase`, or a
`repackage`/`new_price` that re-prices current accounts), `change_risk_class` MUST be set
in Phase 0, because it controls guardrail strictness all the way out in Phase 5.

---

## 1. THE INTAKE QUESTIONNAIRE

Do **not** dump this as a form on the user. Pull what you can from the prompt, attached
files (pricing page, customer CSV, competitor list, prior ledger), and obvious inference.
Ask only the questions whose answers would *change the value metric or the margin floor*
(see SKILL.md §6 Clarification Policy). For everything else, assume a default, label it
`assumed`, and move on.

### Group A — Product & company
- **A1. What is the product, in one line?** (→ `product`)
- **A2. What stage / scale?** rough customer count, MRR/ARR band, team size. (Calibrates
  benchmark selection and how much rigor the WTP study warrants.)
- **A3. Who buys vs. who uses?** economic buyer, champion, end user. (Buyer ≠ user changes
  the value metric — you charge on what the *buyer* can predict and defend internally.)
- **A4. What is the core value the customer gets?** the outcome, in their words. (This is
  the seed for Phase 1 value-metric discovery — write it down verbatim.)

### Group B — Segments
- **B1. What distinct customer groups exist?** by size (SMB / mid-market / enterprise),
  use case, vertical, or behavior. (→ `segments`)
- **B2. Do segments differ in willingness to pay or value derived?** If yes, they may need
  different tiers/fences later. (Feeds Phase 2 segmentation.)
- **B3. Customer concentration:** does any single customer or handful exceed ~10% of
  revenue? (A concentration factor in the change-risk table — §5.)

### Group C — Current pricing
- **C1. How do you price today?** model, tiers, list prices, contract length. `"none"` for
  greenfield. (→ `current_pricing`)
- **C2. What is the current value metric** (what the price scales on), if any?
- **C3. Discounting reality:** typical discount depth, who approves it, % of deals discounted.
- **C4. Current ARPA / ACV** if known. (Anchors the revenue model in Phase 4.)

### Group D — Costs & margins
- **D1. Gross margin today**, or COGS per unit/seat/usage. (→ derives `margin_floor`, §3)
- **D2. What is the variable cost that scales with usage?** (infra, payment fees, support,
  third-party API pass-through, COGS of goods). Critical for usage-based models where a
  badly chosen metric can sell below marginal cost.
- **D3. Is there a hard floor below which a tier is unprofitable?** If the user states one,
  use it; otherwise derive it (§3).

### Group E — Business model
- **E1. Subscription / per-seat / usage-based / hybrid / freemium / one-time?** (→
  `business_model`; see taxonomy §2)
- **E2. Recurring vs. one-time mix.**
- **E3. Self-serve vs. sales-led vs. hybrid motion.** (Sales-led tolerates more tiers and
  custom pricing; self-serve demands ≤3–4 legible tiers.)

### Group F — Goal & constraints
- **F1. What are you trying to do?** new price / repackage / price increase / new-product
  pricing / expansion (upsell/cross-sell). (→ `goal`; classification in §4)
- **F2. If it is a live change: what magnitude, on whom, and by when?** % increase, all
  customers vs. new-only, at-renewal vs. immediate, target date.
- **F3. Contractual / legal constraints:** annual-contract price-lock terms, MSA notice
  periods (e.g. 30/60/90-day price-change notice), price-protection clauses, regional law
  (consumer-protection notice rules). (→ `legal_constraints`)
- **F4. What does success look like, numerically?** (Becomes the committed-scenario target
  in Phase 4 and the reconciliation benchmark in Phase 7.)

---

## 2. BUSINESS-MODEL TAXONOMY (decision table)

Map the answer to E1 onto one of these. The model dictates the *candidate* value metrics
(handed to Phase 1) and the *intake risks* you must flag now.

| Model | Definition | Typical value metrics | Typical `margin_floor` shape | Intake risks to flag |
| --- | --- | --- | --- | --- |
| **subscription** (flat recurring) | Fixed recurring fee for access, independent of usage | feature tier, "active project", company size band | High, stable GM; floor ~75–85% SaaS | Value/price decouple from cost over time; heavy users subsidized by light users |
| **per-seat** | Price × number of seats/users | seats, active seats, named vs. concurrent | High GM; per-seat marginal cost ≈ support | Seat-sharing / under-licensing; punishes adding users (caps expansion) |
| **usage-based** | Price × consumption (API calls, GB, transactions, compute) | API calls, GB stored/egress, transactions, compute-hours, rows processed | **Per-unit COGS is load-bearing** — floor must be a per-unit margin, not blended | Unpredictable bills erode trust; a metric below marginal cost = selling at a loss; revenue volatility |
| **hybrid** (base + usage / platform fee + metered) | Recurring base plus metered overage | base tier + overage metric | Floor on *both* the base and the per-unit overage | Double-counting value; opaque bills; overage shock |
| **freemium** | Free tier + paid upgrade | conversion-gated feature/usage limit | Free tier must have a *bounded* COGS; paid floor as subscription | Free-tier COGS can dominate; weak upgrade trigger = no conversion |
| **one-time / perpetual** | Single purchase (± maintenance) | units, license, capacity | GM per unit; maintenance as recurring | No recurring revenue; expansion only via re-purchase/maintenance |

**How to use:** record the model in `intake.business_model`, and copy that row's
"typical value metrics" into the ledger as **candidate seeds** for Phase 1 (do not pick
one yet — Phase 1 scores them). Copy the "intake risks" into `intake.assumptions` /
notes so they are surfaced before tier design.

### Disambiguation rules (when the user is unclear)
- Bills scale with *consumption the buyer cannot pre-commit* → **usage-based**.
- Bills scale with *people who log in* → **per-seat**.
- A fixed platform fee *plus* metered consumption → **hybrid** (do not call it usage-based;
  the base fee changes the floor and the migration math).
- A meaningful free tier that exists to drive conversion → **freemium** layered on whichever
  paid model applies (record both: `freemium` + the paid base model in a note).

---

## 3. MARGIN & FLOOR CAPTURE

The `margin_floor` is the gross-margin percentage below which **no tier may be priced**.
It is a hard input to Phase 4 (every tier is checked against it) and a Phase 0 exit-gate
field. You may never leave it blank — if you cannot get it, you assume it and label it.

### 3.1 Definition
```
gross_margin = (price - variable_cost_to_serve) / price
margin_floor = the minimum gross_margin any tier is allowed to clear
```
For usage-based models the floor is **per unit**, not blended:
```
unit_gross_margin = (unit_price - unit_cogs) / unit_price
```

### 3.2 How to derive it when the user gives partial data

| What the user gives you | How to set `margin_floor` | Confidence to log |
| --- | --- | --- |
| An explicit target margin/floor | Use it verbatim | `high` |
| Current overall gross margin | Set floor a few points below current GM (e.g. current 82% → floor 75%) so a new low tier can't crater blended margin | `medium` |
| COGS per unit/seat/usage only | Compute GM at intended price; set floor to protect a sensible buffer over unit COGS | `medium` |
| Nothing, but it's typical B2B SaaS | **Assume 75% gross-margin floor** (the conventional healthy-SaaS line) and flag it loudly | `assumed` |
| Nothing, usage-heavy infra product | **Assume a per-unit floor that keeps unit margin ≥ ~50–60%** given infra COGS; flag it | `assumed` |
| Nothing, one-time / hardware-attached | Do **not** assume 75% — ask, because hardware/COGS-heavy floors are far lower; if forced, assume per-unit GM ≥ 40% and flag | `assumed` |

### 3.3 Worked floor derivations

**Example A — flat SaaS, COGS known.**
Hosting + support cost to serve one customer ≈ $18/mo; planned entry tier $99/mo.
GM at $99 = (99 − 18)/99 = **82%**. Set `margin_floor = 0.75` (`medium`) so the entry tier
has headroom and any future low tier still clears the line. A $29 tier would be
(29 − 18)/29 = **38%** → breaches the floor → must be flagged in Phase 4.

**Example B — usage-based API, per-unit floor.**
Marginal cost per 1k API calls (compute + egress + third-party) ≈ $0.40. Planned price
$1.20 per 1k. Unit GM = (1.20 − 0.40)/1.20 = **67%**. Set per-unit `margin_floor = 0.55`
(`medium`). A promotional $0.80 tier = (0.80 − 0.40)/0.80 = **50%** → breaches → flag.

> **Anti-pattern (cross-ref `anti-patterns.md`):** "ignoring the margin floor." A skill
> that designs a slick low tier that loses money on every account is worse than no tier.
> The floor exists so Phase 4 can catch this deterministically.

---

## 4. GOAL CLASSIFICATION (decides which downstream phases are mandatory)

Set `intake.goal` to exactly one value. The goal determines which later phases are
*required* — this is how Phase 0 enforces the back-half differentiator.

| `goal` value | Means | Mandatory downstream phases | Notes |
| --- | --- | --- | --- |
| `new_price` | First-ever price for a new/un-priced product (greenfield) | 1 → 2 → 3 → 4. **Phase 5 only if** re-pricing accounts that were on a beta/free plan. | No existing paying base ⇒ usually no migration. |
| `repackage` | Restructure tiers/fences without (or with) a headline price change | 1 → 2 → 3 → 4. **Phase 5 REQUIRED** if existing customers' plans change. | Repackaging that moves customers between plans IS a live change — set `change_risk_class`. |
| `increase` | Raise prices on (some/all) existing customers | 1 (revalidate metric) → 3 → 4 → **5 (HARD GATE)** → 6 → 7 | Always a live change. Rollback trigger + guardrails are non-negotiable. |
| `new_product` | Price a brand-new SKU/add-on for the existing base | 1 → 2 → 3 → 4. Phase 5 only if it changes existing customers' bills. | Often expansion-adjacent; model cannibalization in Phase 4. |
| `expansion` | Drive upsell/cross-sell/NRR within the current base | 1 (expansion metric) → 3 (add-ons/overage) → 4 (NRR modeling) | Migration mainly for converting existing customers onto add-ons. |

**Decision rule for "is Phase 5 mandatory?"**
> If the change alters what an **existing paying customer is charged or how their plan is
> structured**, Phase 5 is REQUIRED and `change_risk_class` MUST be set now. New-customer-only
> pricing does not trigger the Phase 5 hard gate (but still benefits from instrumentation).

---

## 5. CHANGE-RISK CLASSIFICATION TABLE

When `goal` implies a live change, set `intake.change_risk_class` ∈ {`low`, `medium`,
`high`}. This single field drives **guardrail strictness** in Phase 5 (grandfathering
length, rollout pacing, rollback threshold tightness). Score each factor, then take the
**highest** band any factor lands in (risk is a max, not an average — one high factor makes
the change high-risk).

| Factor | Low | Medium | High |
| --- | --- | --- | --- |
| **% price increase** | ≤ 10% | 11–25% | > 25% |
| **Who is affected** | New customers only | A cohort of existing customers | All existing customers at once |
| **Contract terms** | Month-to-month, no price-lock | Mixed; some annual | Many annual/multi-year with price-protection or required notice |
| **Customer concentration** | No customer > 5% of revenue | Top customer 5–10% | Any customer/handful > 10% of revenue |
| **NPS / relationship health** | Strong (NPS > 40) | Neutral (0–40) | Weak/negative or recent churn spike |
| **Comms readiness** | Advance notice + value story ready | Partial | No advance notice planned |
| **Regulatory exposure** | None | Some consumer-protection notice rules | Strict notice/consent regimes |

**How risk class maps forward (preview of Phase 5 — `price-migration.md`):**

| `change_risk_class` | Grandfathering default | Rollout pacing | Rollback threshold tightness |
| --- | --- | --- | --- |
| `low` | Optional but offered | 2 cohorts, fast | Standard (e.g. churn > baseline + 50%) |
| `medium` | Required, 6–12 mo | 3+ cohorts, staged, hold-out | Tighter (e.g. churn > baseline + 30%, voluntary-downgrade watch) |
| `high` | Required, 12+ mo or permanent legacy plan; at-renewal only | 4+ cohorts, slow, mandatory hold-out, exec sign-off | Tightest (e.g. churn > baseline + 20%, immediate alerting, named owner on call) |

> Record the *driving factor* in the ledger, e.g.
> `change_risk_class: high (driver: 30% increase + 2 customers >10% revenue + annual contracts)`.
> This makes the Phase 5 strictness auditable rather than arbitrary.

### Worked risk classification
> "Raise prices 25% on all existing customers next quarter; mostly annual contracts; top
> customer is 14% of revenue; NPS ~25."
> - % increase 25% → medium (boundary)
> - All existing at once → **high**
> - Annual contracts w/ notice → **high**
> - Customer > 10% → **high**
> - NPS 25 → medium
> ⇒ **`change_risk_class = high`** (max wins). Phase 5 will demand 12+ mo grandfathering or
> legacy plan, at-renewal rollout, a hold-out cohort, the tightest rollback threshold, and
> exec sign-off.

---

## 6. LIGHTWEIGHT SEGMENTATION PRIMER

Full segmentation analysis (for the WTP study) lives in `wtp-methods.md`. In intake you
just need *good-enough* segments to seed Phase 1 and 2. Capture ≥1; capture more only if
the segments plausibly differ in WTP or value derived.

### Three lenses (pick what's load-bearing; don't over-segment)
- **Value-based** — segment by the *outcome value* the product creates (e.g. "teams that
  bill clients by the hour" vs. "internal ops teams"). *Best lens for choosing a value
  metric*, because WTP tracks value derived. Prefer this when you can.
- **Firmographic** — segment by company size / industry / geography (SMB vs. mid vs.
  enterprise). Easy to operationalize for sales and tiering; weak proxy for value.
- **Behavioral** — segment by usage intensity, feature adoption, or tenure. Useful for
  expansion (`expansion` goal) and for cohorting in Phase 5 migration.

### Rules
- **Start with ≤3 segments.** More segments than tiers is a smell. If you can't name a
  different value story or a different WTP for a segment, fold it in.
- **Each segment must eventually map to a tier** (Phase 3 requires it). If a segment maps
  to no plausible tier, it isn't a pricing segment.
- **Note WTP direction even without data:** "enterprise likely 3–5× SMB WTP" is a labeled
  assumption that usefully shapes the study and tiers.

### Worked 3-segment example (a project-management SaaS)
| Segment | Lens | Who | Likely value metric | WTP signal (assumed) | Future tier |
| --- | --- | --- | --- | --- | --- |
| Solo / freelancer | firmographic | 1 user, client work | active projects | low; price-sensitive | Starter |
| Growing team | value + behavioral | 5–25 users, collaboration is the value | seats + active projects | medium | Team (anchor) |
| Enterprise | firmographic | 100+ users, needs SSO/audit/SLA | seats + admin/security | high; values control & compliance | Enterprise (custom) |

Record this as `intake.segments` with the assumption labels intact; Phase 2 will validate
the WTP signals, Phase 3 will bind each segment to a tier.

---

## 7. COMPOSITION HAND-OFF NOTE

`monetization-architect` owns the *monetization* lifecycle only (SKILL.md §1 composition
boundary). During intake you will sometimes hit questions that are really **product or
market discovery**, not pricing:

- "Should we even build this feature / is there demand for the product?"
- "What's our ICP / positioning / go-to-market channel strategy?"
- "What's our overall company strategy / roadmap?"

**Do not answer these in depth.** Capture the *pricing-relevant slice* (e.g. "buyer is the
VP of Eng" is pricing-relevant; "how to run the eng roadmap" is not), label what you
assumed, and **hand the rest to a general product skill** (e.g. an idea-watcher / PM
skill). Note the hand-off explicitly so the user knows the boundary, then continue the
monetization lifecycle with the inputs you have. Never stall Phase 0 waiting on a product
question you can proceed past with a labeled assumption.

---

## 8. THE `intake` LEDGER BLOCK (what to write)

Write this block into `workspace/monetization-ledger.md` before running
`gate_check.py --phase 0`. Use the exact field names (the gate and `state-and-ledger.md`
agree on these). Confidence labels: `high` / `medium` / `low` / `assumed`.

### Template
```markdown
## intake
- product: <one-line product description>
- stage: <customers / MRR band / team size>
- buyer_vs_user: <economic buyer | champion | end user>
- core_value: "<the outcome, in the customer's words>"
- business_model: <subscription | per_seat | usage_based | hybrid | freemium | one_time>
- current_pricing: <description or "none (greenfield)">
- current_value_metric: <what price scales on today | "none">
- current_arpa: <number | unknown>
- segments:
    - name: <segment>; lens: <value|firmographic|behavioral>; wtp_signal: <hi|med|lo (confidence)>; candidate_tier: <name>
    - ...
- variable_cost_to_serve: <per unit/seat/usage, or blended>  # (confidence)
- margin_floor: <0–1>            # e.g. 0.75
- margin_floor_basis: <explicit | derived-from-current-GM | per-unit | assumed-default>
- margin_floor_confidence: <high | medium | low | assumed>
- goal: <new_price | repackage | increase | new_product | expansion>
- live_change: <true | false>   # true if existing paying customers are re-priced/re-planned
- change_risk_class: <low | medium | high | n/a>   # REQUIRED if live_change == true
- change_risk_driver: "<the factor(s) that set the class>"
- legal_constraints: "<annual price-locks / notice periods / regional law | none known>"
- candidate_value_metrics: [<seeded from the business-model taxonomy row>]
- assumptions:
    - "<assumed value> — confidence: <assumed|low>"
    - ...
- next_action: "<the explicit next step, e.g. proceed to Phase 1 value-metric scoring>"
```

### Filled example (a SaaS doing a 25% increase — ties into the high-risk worked example)
```markdown
## intake
- product: "Project-management SaaS for client-services teams"
- stage: "~600 paying accounts, ~$1.1M ARR, 12-person team"
- buyer_vs_user: "Team lead buys; whole team uses"
- core_value: "Keep client projects on time and billable without spreadsheet chaos"
- business_model: per_seat
- current_pricing: "$12/seat/mo flat, month-to-month and annual mix"
- current_value_metric: seats
- current_arpa: "$430/account/mo"
- segments:
    - name: Solo/freelancer; lens: firmographic; wtp_signal: lo (assumed); candidate_tier: Starter
    - name: Growing team; lens: value; wtp_signal: med (medium); candidate_tier: Team
    - name: Enterprise; lens: firmographic; wtp_signal: hi (assumed); candidate_tier: Enterprise
- variable_cost_to_serve: "$2.10/seat/mo (hosting+support)"  # (medium)
- margin_floor: 0.75
- margin_floor_basis: derived-from-current-GM
- margin_floor_confidence: medium
- goal: increase
- live_change: true
- change_risk_class: high
- change_risk_driver: "25% increase + all existing at once + annual contracts + top customer 14% of revenue"
- legal_constraints: "Annual plans require 60-day advance price-change notice per MSA"
- candidate_value_metrics: [seats, active_seats, active_projects, company_size_band]
- assumptions:
    - "Enterprise WTP ~3–5x SMB — confidence: assumed"
    - "Solo segment is price-sensitive — confidence: assumed"
- next_action: "Proceed to Phase 1: score the four candidate value metrics; revalidate that 'seats' is still the right metric before modeling the 25% increase."
```

---

## 9. PHASE-0 CHECKLIST (run before advancing)

- [ ] `product`, `business_model`, `current_pricing`, `segments` captured (≥1 segment).
- [ ] `margin_floor` set as a number with a `basis` and a `confidence` label (assumed is OK
      if flagged — never blank).
- [ ] `goal` set to exactly one enum value.
- [ ] If the change re-prices/re-plans existing customers: `live_change: true` AND
      `change_risk_class` set with a stated driver.
- [ ] `legal_constraints` recorded (or explicitly "none known").
- [ ] Every assumed value appears in `assumptions` with a confidence label.
- [ ] Candidate value metrics seeded from the taxonomy row (for Phase 1 — do not pick yet).
- [ ] `next_action` written.
- [ ] `intake` ledger block written to `workspace/monetization-ledger.md`.
- [ ] `gate_check.py --phase 0` returns PASS.

> If `gate_check.py` FAILs, it lists the missing/empty required fields. Treat that as a
> stop, not a hint (SKILL.md §5 rule 17): fill the fields — assuming-and-labeling is
> allowed for everything except an absent `goal` — then re-run. Do **not** proceed to
> Phase 1 on a FAIL.
