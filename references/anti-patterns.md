# Anti-Patterns — the monetization mistakes that lose money or break trust

> Load this **at any phase** the moment something feels off, and **always before a
> phase exit gate**. This is the cross-cutting failure catalog. Where a more specific
> reference owns the deep treatment of a topic, this file points to it rather than
> duplicating it:
> - Packaging structure failures (tier sprawl, non-monotonic fences, claw-back add-ons,
>   overage surprise) — owned by `packaging-architecture.md` §7 + §10; summarized here.
> - Tactic/ethics failures (manipulative decoy, charm pricing, dishonest framing) —
>   owned by `pricing-psychology.md`; summarized here.
> - The state/gate contract every detector below references — owned by
>   `state-and-ledger.md` §3–§4.

Every entry uses the same shape so it is usable as a checklist, not prose:

- **Symptom** — what you observe in the work product or ledger.
- **Why it's harmful** — the revenue, churn, or trust cost.
- **Detector** — how to catch it: an *automated* check (a `gate_check.py` rule or a
  field/arithmetic test you can run on the ledger), or a *manual* read.
- **Remediation** — the concrete fix.
- **Gate** — `HARD` (blocks a phase exit in `gate_check.py`), `STRUCTURAL` (a
  field/count/arithmetic check a script can enforce), or `ADVISORY` (requires your
  judgement; not script-blockable but strongly enforced and logged).

A one-line index and the gate-mapping summary are in §13.

---

## 1. AP-01 — Skipping the value metric (jumping straight to a tier table)

- **Symptom.** The response opens with a Good-Better-Best table, or the `packaging`
  block is being written while `value_metric.chosen` is empty. The user asked "what
  should I charge" and got prices with no stated unit-of-value.
- **Why it's harmful.** The value metric is the axis every fence and tier is denominated
  in. Choosing it last means the tiers were designed around a guessed metric; you cannot
  defend the prices, the fences won't correlate with willingness to pay, and Phase 4
  modeling has nothing coherent to vary. This is the single most common one-shot-tool
  failure (golden rule 1).
- **Detector.** *Automated* — `gate_check.py --phase 3` fails if the `value_metric` block
  is incomplete; you cannot pass Phase 3 without having passed Phase 1. *Manual* — if any
  tier in your draft is priced before `value_metric.chosen` is set, you skipped it.
- **Remediation.** Stop. Run Phase 1: enumerate ≥3 candidate metrics, score each on
  alignment / predictability / scalability / understandability (rubric in
  `value-metrics.md`), pick one **with a rationale tied to the scores**, then return to
  packaging.
- **Gate.** HARD (Phase 1 is a prerequisite of Phase 3; `value_metric.chosen` + `rationale`
  required).

## 2. AP-02 — Asserting a value metric by guess (no scored alternatives)

- **Symptom.** `value_metric.candidates` has fewer than 3 entries, or the chosen metric
  has no `rationale`, or the rationale is a bare assertion ("seats are standard for SaaS")
  with no reference to the scores.
- **Why it's harmful.** "Per seat because everyone does" leaves money on the table for
  high-automation accounts and over-charges light teams; you never tested the alternatives.
  A metric chosen without comparison is indistinguishable from the metric you happened to
  think of first.
- **Detector.** *Automated* — `gate_check.py --phase 1` fails if `candidates.length < 3`,
  if any candidate is missing one of the 4 sub-scores, or if `rationale` is empty/placeholder
  (golden rule 2). *Manual* — read the rationale: does it cite a weak criterion the loser
  scored badly on? If not, it's an assertion.
- **Remediation.** Add the missing candidates, score all 4 criteria per candidate, and
  rewrite the rationale to reference the tie-break (e.g. "data-sources had no criterion
  below 4; seats scored 3 on alignment"). See the worked tie-break in `state-and-ledger.md` §5.
- **Gate.** STRUCTURAL (count + sub-score presence) + ADVISORY (rationale quality).

## 3. AP-03 — A value metric that punishes the behavior you want

- **Symptom.** The chosen metric meters something the customer should do *more* of, or
  that you want to encourage. Examples: charging per **viewer/collaborator** (punishes
  inviting the team), per **API call** on a product whose value is realized by integrating
  deeply (punishes adoption), per **user-seat** where many low-value viewers inflate the bill.
- **Why it's harmful.** The pricing fights the product. Customers ration the very usage
  that drives stickiness and expansion; activation drops; you cap your own NRR. The metric
  may score high on "scalability" while quietly destroying engagement.
- **Detector.** *Manual* — for the chosen metric ask: "If a happy customer uses this more,
  do they pay more *and* get more value, or do they just pay more?" If usage rises without
  proportional value, it punishes engagement. *Automated heuristic* — flag metrics whose
  `alignment` score ≥4 but where the unit is a known engagement driver (viewers, integrations,
  collaborators) for an explicit manual review note in the ledger.
- **Remediation.** Re-denominate on **realized value, not activity**: charge per active
  *editor* (viewers free), per *outcome/transaction*, or per *connected source* rather than
  per raw call. Free the engagement-driving unit and fence on something that scales with value.
  See the "viewers free" pattern in `packaging-architecture.md` §9.
- **Gate.** ADVISORY (logged in `value_metric` rationale + `decision_history`).

## 4. AP-04 — A value metric the buyer cannot predict (bill-shock metric)

- **Symptom.** The metric (e.g. `rows_processed`, `events`, `compute_seconds`) scores low
  on **predictability** but was chosen anyway because it scores high on alignment/scalability.
- **Why it's harmful.** Buyers cannot forecast their bill, so they cannot get budget approval,
  cannot trust the vendor, and churn after the first surprise invoice. A metric the buyer can't
  estimate at purchase time fails the "predictable for the buyer" test even if it's perfectly
  aligned to value.
- **Detector.** *Automated* — flag any `chosen` metric whose `scores.predictability ≤ 2`
  for a mandatory remediation note. *Manual* — "Could the buyer write down their expected
  monthly number before signing?" If no, it's a bill-shock metric.
- **Remediation.** Either (a) switch to a more predictable proxy metric, or (b) keep the
  metric but **wrap it in predictability mechanisms**: committed-use tiers with included
  quota, hard spend caps, soft alerts, and a pre-purchase estimator. Record the chosen
  mitigation in `packaging.notes` and wire the cap/alert into Phase 6 instrumentation.
- **Gate.** ADVISORY (must be acknowledged; mitigation logged).

## 5. AP-05 — Tier sprawl (too many tiers)

- **Symptom.** More than 4 visible self-serve tiers (the "Contact us" capstone excluded),
  or a long add-on menu that recreates tiers by another name.
- **Why it's harmful.** Choice paralysis collapses conversion; a crowded ladder signals you
  don't know your buyer; ARPA leaks because buyers default to the cheapest "good enough" tier
  (golden rule 14).
- **Detector.** *Automated* — `gate_check.py --phase 3` warns when `packaging.tiers.length > 4`
  (capstone excluded) and requires an explicit `decision_history` justification to proceed.
  Add-on sprawl: flag when `addons.length > 3`.
- **Remediation.** Collapse to ≤4; promote the 2–3 most-bought add-on bundles into tiers and
  push the long tail to sales. Full treatment in `packaging-architecture.md` §7 (check #1) and §10.
- **Gate.** STRUCTURAL (count) + ADVISORY (justification if exceeded).

## 6. AP-06 — Incoherent / non-monotonic fences

- **Symptom.** A higher tier drops a feature or quota present in a lower tier ("Pro" has
  more seats but fewer integrations than "Plus"); or fences mix axes so the buyer can't
  self-identify which tier they belong to.
- **Why it's harmful.** Buyers exploit the cheaper tier that accidentally has what they need;
  the ladder doesn't hold; quoting becomes an argument. A non-monotonic fence is a packaging bug.
- **Detector.** *Automated* — for each adjacent tier pair, assert Tier N+1 is a strict superset
  of Tier N on every fence axis (feature set ⊇, quota ≥). Any inversion is a STRUCTURAL fail.
  *Manual* — coherence (one dominant axis per step) per `packaging-architecture.md` §3 rules.
- **Remediation.** Make each step a strict superset; re-cut fences so one axis dominates each
  boundary. See `packaging-architecture.md` §7 (checks #2, #7).
- **Gate.** STRUCTURAL (monotonicity) + ADVISORY (coherence).

## 7. AP-07 — Gating core value to force an upsell

- **Symptom.** The entry tier (free or lowest paid) cannot reach the product's "aha" moment
  because a core capability is locked behind a higher tier.
- **Why it's harmful.** The funnel dies at activation. You gate the very experience that
  creates willingness to pay, so nobody climbs. You should fence **expansion and scale**, not
  **activation**.
- **Detector.** *Manual* — "Can the target segment of the entry tier achieve core value
  without upgrading?" If a fenced feature blocks that, you've gated activation
  (`packaging-architecture.md` §7 checks #6, #8).
- **Remediation.** Move the gate from activation to expansion: un-gate the core capability,
  fence on volume/advanced controls/support instead.
- **Gate.** ADVISORY.

## 8. AP-08 — Claw-back add-ons (strip a tier, resell the pieces)

- **Symptom.** A capability buyers reasonably expect at a tier is unbundled and sold back as
  a paid add-on, framed as "flexibility."
- **Why it's harmful.** Buyers read it as a stealth price increase; trust erodes; the add-on
  menu sprawls. Add-ons should be *incremental* value, never *clawed-back* value.
- **Detector.** *Manual* — for each add-on: "Did this used to be included, and would a buyer
  feel nickel-and-dimed to pay for it?" If yes, it's a claw-back (`packaging-architecture.md`
  §5 rule 1, §7 check #9).
- **Remediation.** Re-bundle the expected capability into the tier; reserve add-ons for genuinely
  optional extras a minority wants.
- **Gate.** ADVISORY.

## 9. AP-09 — Metered overage with no cap or alert (bill-shock by design)

- **Symptom.** A usage tier charges overage on the value metric with no spend cap, no soft
  alert, and no upgrade prompt.
- **Why it's harmful.** Surprise bills cause churn, disputes, and chargebacks — the most
  trust-destroying outcome in usage pricing.
- **Detector.** *Automated* — for every tier with a metered overage, require a `cap`, an
  `alert_threshold`, or an `upgrade_prompt` field; absence is a STRUCTURAL flag. The alert
  must also appear in Phase 6 instrumentation. *Manual* — `packaging-architecture.md` §5 rule 2.
- **Remediation.** Add a hard cap, a soft alert at e.g. 80% of included quota, and an
  in-product upgrade prompt; tie the alert to instrumentation (Phase 6).
- **Gate.** STRUCTURAL (presence of a safety mechanism) + ADVISORY.

## 10. AP-10 — No anchor / flat lineup

- **Symptom.** `packaging.anchor` is unset, set to a tier with no stated job, or the lineup
  is "flat" with no tier positioned as the obvious best value.
- **Why it's harmful.** Buyers default to the cheapest tier; ARPA collapses; you have no
  reference price to defend in Phase 4 or in sales conversations.
- **Detector.** *Automated* — `gate_check.py --phase 3` requires a non-empty `packaging.anchor`
  with a stated job/rationale (a bare `"anchor": "Pro"` fails the gate's intent). *Manual* —
  is the anchor priced inside the Phase 2 WTP range (between OPP and PME, or at/just below the
  Gabor-Granger revenue-max)?
- **Remediation.** Designate the anchor (usually the middle tier), price it to the WTP evidence,
  and record its job (target segment, expected mix, the reference it sets). See
  `packaging-architecture.md` §4.
- **Gate.** HARD (anchor field required at Phase 3) + ADVISORY (anchor priced to WTP).

## 11. AP-11 — Prices set with no WTP reference

- **Symptom.** Tier list prices appear with no link to a Van Westendorp range, a Gabor-Granger
  revenue-max, or a labeled proxy. The `wtp` block is empty or its results are not referenced
  in `packaging.notes`.
- **Why it's harmful.** Random pricing you can't defend; you may sit far below WTP (leaving
  money on the table) or above the point of marginal expensiveness (suppressing conversion).
  Phase 4 has nothing to anchor adoption assumptions to.
- **Detector.** *Automated* — Phase 3 is unreachable without a passed Phase 2 `wtp` block
  (results **or** a labeled `proxy` with `evidence_quality`). Cross-check that each anchor/list
  price sits within `wtp.results.vw.RAP_low..RAP_high` (or near `gg.rev_max_price`); flag
  out-of-range prices for an explicit note. *Manual* — read `packaging.notes` for the citation.
- **Remediation.** Anchor list prices to the Phase 2 range and cite the number; if WTP is a
  proxy, keep prices adjustable and let Phase 4 stress them (`wtp-methods.md` proxy section).
- **Gate.** HARD (Phase 2 prerequisite) + ADVISORY (in-range check).

## 12. AP-12 — Mislabeling the WTP method (the credibility killer)

- **Symptom.** "Van Westendorp" with the wrong questions; a single "what would you pay?"
  question called a study; Gabor-Granger described as Van Westendorp or vice versa; the four
  VW questions not all present (too-cheap, cheap/bargain, expensive, too-expensive).
- **Why it's harmful.** The numbers are meaningless and the whole evidence base is fraudulent.
  A reviewer who knows the methods instantly distrusts everything downstream (golden rule 3).
- **Detector.** *Automated* — validate the `wtp` instrument against the canonical question
  sets in `wtp-methods.md`; for `method=van_westendorp` require exactly the 4 directional
  questions and a `van_westendorp.py`-compatible CSV schema (`too_cheap, cheap, expensive,
  too_expensive`). *Manual* — does the method name match the actual question structure?
- **Remediation.** Use the exact instruments in `wtp-methods.md`; never rename a single
  willingness question as a "study." If only a single question is feasible, label it a proxy,
  not VW/GG.
- **Gate.** STRUCTURAL (instrument schema) + ADVISORY (method honesty).

## 13. AP-13 — Trusting an under-powered sample (silent thin-n)

- **Symptom.** A WTP result is reported with no sample-size justification, or `achieved_n`
  (especially per segment) is too small to support the segment-level claims being made.
- **Why it's harmful.** Point estimates from n=20 are noise dressed as evidence; segment-level
  pricing built on a thin cell is a guess with a decimal point (golden rule 4).
- **Detector.** *Automated* — `gate_check.py --phase 2` requires `sample.justification`; flag
  when `achieved_n` (or any `per_segment` cell) is below the method's minimum-n rule of thumb
  in `wtp-methods.md`. *Manual* — are segment claims made on cells too small to support them?
- **Remediation.** Collect more, or pool segments and **downgrade segment-level confidence to
  `low`** explicitly. Treat thin-n ranges as `low` confidence and widen the Phase 4 downside;
  never let a thin-n figure silently anchor a frozen field (`state-and-ledger.md` §6.1).
- **Gate.** STRUCTURAL (justification required) + ADVISORY (n adequacy).

## 14. AP-14 — Single point estimate (no scenarios, no downside)

- **Symptom.** Phase 4 presents one number — "this raises ARR by 18%" — with no scenario
  range, or `model.scenarios.length < 3`, or there is no downside scenario.
- **Why it's harmful.** A single estimate hides the risk that matters: what if adoption is
  lower and churn higher than hoped? Without a downside you cannot size the worst case or set
  honest guardrails (golden rule 5).
- **Detector.** *Automated* — `revenue_model.py` exits non-zero (and `gate_check.py --phase 4`
  fails) if fewer than 3 scenarios are supplied; require at least one scenario tagged as the
  downside (lower adoption / higher churn than base). *Manual* — is the "downside" genuinely
  conservative, or just the base with a haircut?
- **Remediation.** Model ≥3 scenarios — base, upside, downside — each with an explicit
  `elasticity` assumption and its `basis` confidence; construct the downside from a real
  conservative case (higher voluntary churn at the price delta). See `revenue-modeling.md`.
- **Gate.** STRUCTURAL (≥3 + downside) — enforced in `revenue_model.py` and Phase 4 gate.

## 15. AP-15 — Ignoring the margin floor (shipping a loss-leader unflagged)

- **Symptom.** A committed scenario or a specific tier breaches `intake.margin_floor` and it
  isn't surfaced; `model.margin_floor_pass=true` while `floor_breaches` is non-empty (a
  contradiction); or the floor was never captured at intake.
- **Why it's harmful.** You can grow revenue while losing money per unit. A tier below the
  gross-margin floor is a structural loss that scales with adoption (golden rule 6).
- **Detector.** *Automated* — `gate_check.py --phase 4` fails unless **every** tier in the
  committed scenario clears the floor: `margin_floor_pass=true` **and** `floor_breaches` empty.
  An internal contradiction (pass=true with non-empty breaches) is a STRUCTURAL fail.
  `revenue_model.py` computes the per-tier and blended gross margin. *Manual* — was the floor
  itself assumed? If so it should be `margin_floor_confidence: low` and flagged.
- **Remediation.** Re-price or re-package the breaching tier, or make a deliberate, **logged**
  loss-leader decision with the strategic rationale in `decision_history`. Never let a breach
  pass silently.
- **Gate.** STRUCTURAL/HARD (floor-pass required to exit Phase 4).

## 16. AP-16 — The reckless increase (no guardrails, no rollback) — THE hard gate

- **Symptom.** A live price increase/change to existing customers is proposed without named
  churn **and** downgrade guardrails (with numeric thresholds) and without an explicit,
  pre-frozen rollback trigger. The user says "just push it live, I don't need a rollback plan."
- **Why it's harmful.** This is the failure the entire skill exists to prevent. An un-reversible,
  un-measured price change can silently churn out the base before anyone notices; with no frozen
  trigger there is no objective signal to pull back, and the decision becomes politics under
  pressure. This is golden rule 7 — the non-negotiable.
- **Detector.** *Automated* — `gate_check.py --phase 5` returns **FAIL** unless **all** of the
  following hold (the encoded negative rule, verbatim from `state-and-ledger.md` §4):

  ```
  PASS(phase 5)  ⟺
      migration.rollback_trigger.condition   is non-empty string
    ∧ migration.rollback_trigger.metric      is non-empty string
    ∧ migration.rollback_trigger.threshold   is a number
    ∧ migration.rollback_trigger.comparator  ∈ {gt, lt, gte, lte}
    ∧ migration.rollback_trigger.window_days is a positive integer
    ∧ migration.rollback_trigger.owner       is non-empty string
    ∧ migration.rollback_trigger.frozen_at   is a valid iso8601 ≤ now
    ∧ migration.guardrails contains ≥1 churn metric AND ≥1 downgrade metric,
        each with a numeric threshold
    ∧ (migration.grandfathering.applies = true
         ∨ migration.grandfathering.override has both reason and owner)
  ```

  There is **no `--force` and no bypass**. *Manual* — none needed; this one is deterministic.
- **Remediation.** Build the Phase 5 plan in full (`price-migration.md`): grandfathering policy,
  cohort rollout with a hold-out, per-cohort comms, numeric churn + downgrade guardrails, and a
  frozen rollback trigger. If the user refuses, you refuse to mark the plan ship-ready — surface
  the churn/trust/legal risk and explain that Phase 5 cannot exit. Do **not** simply output the
  new numbers and bless the plan.
- **Gate.** HARD — the single most important gate in the skill.

## 17. AP-17 — Skipping grandfathering on existing customers (silent)

- **Symptom.** A live increase applies the new price to existing customers immediately with no
  grandfather window and no logged decision: `migration.grandfathering.applies=false` with no
  `override`.
- **Why it's harmful.** Existing customers signed up under a different deal; a forced, immediate
  increase reads as a bait-and-switch, spikes churn and chargebacks, and can breach contract
  terms (annual contracts, renewal-notice clauses) (golden rule 9).
- **Detector.** *Automated* — when `intake.current_pricing.has_existing_customers=true` and the
  goal is a live change, `gate_check.py --phase 5` requires `grandfathering.applies=true` **or**
  a `grandfathering.override` carrying both a `reason` and an `owner`. A silent `false` fails.
  *Manual* — check `intake.constraints` for contract/notice terms the increase must honor.
- **Remediation.** Offer grandfathering (who, duration, sunset rule) — typically apply the new
  price at renewal after a stated window. To skip it, require an explicit, owner-signed override
  logged in `decision_history`. See `price-migration.md` grandfathering decision table.
- **Gate.** HARD (grandfather-or-logged-override required at Phase 5).

## 18. AP-18 — A decoy that erodes trust (manipulative pricing)

- **Symptom.** A tier exists only to mislead — a phantom no one is meant to buy, or an
  asymmetric structure that would embarrass you on a "how their pricing tricks you" post.
  Charm pricing or framing used in a trust-sensitive/enterprise/regulated context without caution.
- **Why it's harmful.** A short-term conversion bump bought with long-term trust and elevated
  churn is net-negative. Enterprise procurement and regulated buyers punish perceived manipulation
  (golden rule 15).
- **Detector.** *Manual* — the "blog-post test" (`packaging-architecture.md` §4, §7 check #12):
  would this decoy/tactic embarrass you if a customer noticed it? *Automated* — if
  `packaging.decoy` is set, require a logged trust caution; if no decoy, require `decoy: none`.
- **Remediation.** Use only a **real, purchasable** decoy that some buyers genuinely choose, with
  the trust/cannibalization caution logged; otherwise `decoy: none`. Drop charm/framing tactics in
  trust-sensitive contexts. Full mechanism + ethics in `pricing-psychology.md`.
- **Gate.** ADVISORY (decoy/tactic caution must be logged) — with the `decoy` field STRUCTURAL.

## 19. AP-19 — Claiming the skill reads the billing system

- **Symptom.** Any statement, ledger value, or reconciliation that implies the skill observed
  live billing data, or actuals that aren't marked `source: user_supplied`. Inventing churn/ARPA
  numbers to fill a Phase 7 field.
- **Why it's harmful.** The skill cannot natively observe billing; pretending it can turns the
  "system" into an advice doc that fabricates its own evidence — the exact failure mode the design
  guards against. Fabricated actuals make the reconciliation verdict a lie (golden rules 10, 13;
  invariants I5, I6).
- **Detector.** *Automated* — every actuals value in the `reconciliation` block must trace to a
  row in the user-provided `workspace/actuals.csv` (matching the Phase 6 schema); `instrumentation.note`
  must state actuals are user-supplied. *Manual* — does any number lack a user-data source?
- **Remediation.** Emit the exact instrumentation spec and actuals CSV schema (Phase 6); ingest
  only what the user provides; label every actuals value `source: user_supplied`; if no actuals
  exist yet, you cannot run Phase 7 — say so. See `instrumentation.md` and `reconciliation.md`.
- **Gate.** STRUCTURAL (actuals provenance) — enforced via `reconcile.py` reading only the CSV.

## 20. AP-20 — Retro-editing the frozen rollback trigger (gaming the gate)

- **Symptom.** After launch, `migration.rollback_trigger.threshold` (or a guardrail threshold,
  or the committed scenario) is edited so an in-flight breach disappears, without an `override`
  entry. `frozen_at` is moved, or reconciliation runs against revised numbers instead of the
  frozen ones.
- **Why it's harmful.** It defeats the entire reversibility guarantee. If you can move the
  goalposts after the ball is in the air, the rollback trigger is theater. This is an invariant
  violation (I4) and breaks golden rules 8 and 11.
- **Detector.** *Automated* — `reconcile.py` always reads the **frozen** values from `ledger.json`
  and compares actuals against them; any change to a `frozen_at`-marked field after launch must
  appear as a `decision_history` `override` entry with an `owner`, and does **not** retroactively
  change what the current rollout window is measured against. A frozen field edited without an
  override entry is an integrity failure. *Manual* — diff the frozen fields against their values
  at freeze time.
- **Remediation.** Never edit a frozen field to dodge an outcome. A genuine, owner-approved change
  is logged as an `override` (with reason + owner) and applies only to the *next* window;
  reconciliation for the current window still uses the originally frozen threshold
  (`state-and-ledger.md` §6.3).
- **Gate.** HARD-by-construction (`reconcile.py` reads frozen values; override required) + ADVISORY.

## 21. AP-21 — Reconciling against revised numbers, not the committed model

- **Symptom.** Phase 7 compares actuals to a *re-optimized* scenario or a freshly chosen
  threshold rather than the `committed` scenario and the `frozen` guardrails, producing a rosier
  verdict than the frozen contract warrants.
- **Why it's harmful.** It launders a miss into a "hold." The whole point of pre-committing is to
  judge against the bet you actually made, not the bet you wish you'd made (golden rule 11).
- **Detector.** *Automated* — `reconcile.py` joins actuals to `model.committed` and the frozen
  `guardrails`/`rollback_trigger` only; the verdict decision tree (`reconciliation.md`) is keyed
  to frozen thresholds. *Manual* — confirm `verdict_rationale` cites the **frozen** numbers.
- **Remediation.** Always reconcile against the committed scenario and frozen thresholds; learnings
  (e.g. "elasticity assumption was too harsh") feed the *next* cycle's Phase 1/4, not the current
  verdict (`reconciliation.md` learnings section).
- **Gate.** STRUCTURAL (reconcile reads frozen) + ADVISORY.

## 22. AP-22 — Cohort rollout with no hold-out (you can't measure the effect)

- **Symptom.** The migration applies to 100% of affected customers at once with no untouched
  hold-out cohort; `migration.cohort_summary.holdout_pct` is 0 (or absent).
- **Why it's harmful.** Without a hold-out you cannot separate the price change's effect from
  seasonality and background churn — you'll see a churn number but not know whether the increase
  caused it, so the rollback decision is blind.
- **Detector.** *Automated* — `migration_planner.py` supports `--holdout-pct`; flag when the
  resulting `holdout_pct` is 0 on a non-trivial base, and require an explicit justification.
  *Manual* — is staged rollout used (cohorts over time) rather than a single big-bang?
- **Remediation.** Carve a hold-out cohort (commonly ~5–10%) and stage the rollout so early
  cohorts de-risk later ones; compare treated cohort churn against the hold-out baseline in
  Phase 7. See `price-migration.md` cohorting.
- **Gate.** ADVISORY (hold-out strongly recommended; logged if omitted).

## 23. AP-23 — Comms that hide the increase (no value justification / no notice)

- **Symptom.** The price-change email buries or omits the increase, gives no advance notice,
  omits the value justification, or skips the grandfather offer for eligible customers; a cohort
  has no comms template (`migration.comms` missing an affected cohort).
- **Why it's harmful.** Hidden or last-minute increases feel like betrayal, spike churn and
  disputes, and can breach notice clauses. The increase that's communicated well churns far less
  than the same increase sprung on customers.
- **Detector.** *Automated* — `gate_check.py --phase 5` requires ≥1 comms template per affected
  cohort with `required_elements_checked=true`. *Manual* — run each template against the
  required-elements checklist in `price-migration.md` (advance notice, what's changing, why /
  value justification, grandfather offer if eligible, effective date, support path).
- **Remediation.** Use the per-cohort templates in `price-migration.md`; give advance notice that
  honors contract terms; lead with value, state the change plainly, and surface the grandfather
  offer.
- **Gate.** STRUCTURAL (comms-per-cohort + checklist) at Phase 5.

## 24. AP-24 — Stale or out-of-sync ledger (Markdown ≠ JSON)

- **Symptom.** A decision was made in the response but no ledger block was written; or the
  Markdown narrative and the `ledger.json` mirror disagree; `meta.updated_at`/`current_phase`
  not bumped after a change.
- **Why it's harmful.** The gate reads JSON, the human reads Markdown — if they diverge, the
  "stateful system" is fiction and every gate result is suspect (invariant I2, golden rule 12).
- **Detector.** *Automated* — regenerate `ledger.json` from the Markdown blocks and diff; any
  mismatch means the ledger is invalid. `gate_check.py` operates on the JSON, so a stale mirror
  silently mis-gates. *Manual* — was a ledger block written for every decision this phase?
- **Remediation.** Write the ledger block at every phase exit; after any edit, re-sync the JSON
  mirror, bump `meta.updated_at` and `current_phase`, and add a `decision_history` entry. See
  the pre-advance checklist in `state-and-ledger.md` §7.
- **Gate.** HARD-by-construction (out-of-sync ⇒ ledger invalid ⇒ do not advance).

## 25. AP-25 — Placeholder values passing as "done"

- **Symptom.** A gate field holds `null`, `""`, `[]`, `"TODO"`/`"TBD"`/`"?"`/`"N/A"`, or a
  semantically-invalid `0` (e.g. `window_days: 0`, `sample.target_n: 0`).
- **Why it's harmful.** A placeholder is missing data wearing a value's clothes; treating it as
  present lets unfinished work slip past a gate (invariant I7).
- **Detector.** *Automated* — `gate_check.py` treats all of the above as **absent** and fails
  closed; missing ≠ "good enough" (`state-and-ledger.md` §6.4).
- **Remediation.** Fill the field with a real value, or — if genuinely unknown — assume, label
  `confidence: low`, log the assumption, and continue (except where a golden rule forces a stop,
  e.g. no rollback trigger). Never leave a placeholder in a required field.
- **Gate.** HARD (placeholder = fail closed).

## 26. AP-26 — Unlabeled confidence / fabricated data

- **Symptom.** WTP figures, elasticity assumptions, or benchmarks presented as fact with no
  `confidence` label, or numbers invented to fill a gap.
- **Why it's harmful.** A `low`-confidence proxy treated as `high` silently anchors frozen
  decisions on sand; fabricated data is worse — it manufactures false certainty (golden rule 13;
  invariant I5).
- **Detector.** *Automated* — every assumption/WTP/elasticity field carries a `confidence`
  (`high|medium|low`); flag any missing label. Benchmarks must be marked directional
  (`saas-benchmarks.md`). *Manual* — does any number lack a source (user data / script / labeled
  proxy)?
- **Remediation.** Label every assumption; source every number; for proxies set `evidence_quality`
  and widen the downside. Never fabricate; when unknown, assume + flag `low` + continue.
- **Gate.** ADVISORY (labeling) — but a fabricated figure in a frozen field compounds AP-19/AP-20.

## 27. AP-27 — Scope sprawl (reinventing generic product/GTM work)

- **Symptom.** The skill starts doing market sizing, ICP discovery, positioning, roadmap, or
  go-to-market strategy — work outside the pricing lifecycle.
- **Why it's harmful.** It bloats into a generic GTM suite (the failure mode of the 337-skill
  commercial repos), dilutes the focused pitch, and duplicates a general product tool poorly
  (golden rule 16).
- **Detector.** *Manual* — "Is this question about *what to charge / how to package / how to
  change price safely*?" If it's about *what to build / who to sell to / how to position*, it's
  out of scope.
- **Remediation.** Own only monetization; hand product/market/architecture discovery to a general
  product skill, then resume the pricing lifecycle with the answer as an input.
- **Gate.** ADVISORY (composition boundary; stated in the response).

## 28. AP-28 — No explicit next action (the conversation stalls)

- **Symptom.** A response ends with analysis but no stated next step or open question; the user
  doesn't know what they're being asked to do or which phase comes next.
- **Why it's harmful.** A stateful lifecycle that doesn't tell you where you are and what's next
  isn't a system — it's a wall of text. Momentum dies between phases (golden rule 18).
- **Detector.** *Manual* — does the last paragraph name the current phase, the open question, and
  the next action (including "run `gate_check.py --phase N`")?
- **Remediation.** End every response with: the phase just completed, the gate result, the single
  open question, and the explicit next action.
- **Gate.** ADVISORY.

---

## 13. Index & gate-mapping summary

| ID | Anti-pattern | Phase(s) | Primary detector | Gate |
| --- | --- | --- | --- | --- |
| AP-01 | Skip the value metric | 1→3 | Phase-1 prerequisite of Phase 3 | HARD |
| AP-02 | Guess the value metric (no scored alternatives) | 1 | `candidates ≥3` + scores + rationale | STRUCTURAL + ADVISORY |
| AP-03 | Metric punishes engagement | 1 | Manual "more use, more value?" | ADVISORY |
| AP-04 | Metric the buyer can't predict | 1,3 | `predictability ≤2` flag | ADVISORY |
| AP-05 | Tier sprawl (>4) | 3 | `tiers.length > 4` warning | STRUCTURAL + ADVISORY |
| AP-06 | Non-monotonic / incoherent fences | 3 | superset check per adjacent pair | STRUCTURAL + ADVISORY |
| AP-07 | Gate core value (activation) | 3 | Manual "aha reachable on entry?" | ADVISORY |
| AP-08 | Claw-back add-ons | 3 | Manual "used to be included?" | ADVISORY |
| AP-09 | Uncapped metered overage | 3,6 | require cap/alert/upgrade field | STRUCTURAL + ADVISORY |
| AP-10 | No anchor / flat lineup | 3 | `anchor` present + job | HARD + ADVISORY |
| AP-11 | Prices with no WTP reference | 2→3 | Phase-2 prerequisite + range check | HARD + ADVISORY |
| AP-12 | Mislabel the WTP method | 2 | instrument vs canonical questions | STRUCTURAL + ADVISORY |
| AP-13 | Under-powered sample | 2 | `sample.justification` + min-n flag | STRUCTURAL + ADVISORY |
| AP-14 | Single point estimate / no downside | 4 | `scenarios ≥3` + downside | STRUCTURAL (`revenue_model.py`) |
| AP-15 | Ignore the margin floor | 0,4 | `margin_floor_pass` + empty `floor_breaches` | STRUCTURAL/HARD |
| AP-16 | **Reckless increase (no guardrails/rollback)** | 5 | **Phase-5 hard gate** | **HARD** |
| AP-17 | Skip grandfathering (silent) | 5 | grandfather-or-logged-override | HARD |
| AP-18 | Trust-eroding decoy / tactic | 3 | blog-post test + logged caution | ADVISORY (`decoy` field STRUCTURAL) |
| AP-19 | Claim to read billing | 6,7 | actuals provenance = user CSV | STRUCTURAL |
| AP-20 | Retro-edit the frozen trigger | 5,7 | `reconcile.py` reads frozen; override required | HARD-by-construction |
| AP-21 | Reconcile vs revised numbers | 7 | reconcile keyed to committed/frozen | STRUCTURAL + ADVISORY |
| AP-22 | No hold-out cohort | 5 | `holdout_pct = 0` flag | ADVISORY |
| AP-23 | Comms hide the increase | 5 | comms-per-cohort + checklist | STRUCTURAL |
| AP-24 | Stale ledger (MD ≠ JSON) | all | regenerate + diff JSON mirror | HARD-by-construction |
| AP-25 | Placeholder passing as done | all | `gate_check.py` placeholder rule | HARD |
| AP-26 | Unlabeled / fabricated data | all | every figure has `confidence` + source | ADVISORY |
| AP-27 | Scope sprawl (generic GTM) | all | composition boundary read | ADVISORY |
| AP-28 | No explicit next action | all | last-paragraph check | ADVISORY |

### How to use this catalog

1. **At every phase exit,** scan the rows whose Phase column includes the phase you're
   leaving, plus the `all` rows. Fix every HARD/STRUCTURAL hit before you run
   `gate_check.py`; log any ADVISORY hit you accept (with rationale) in `decision_history`.
2. **The HARD rows are not negotiable.** AP-01, AP-10, AP-11, AP-15, AP-16, AP-17, AP-20,
   AP-24, AP-25 will block (or invalidate) a phase exit. AP-16 has **no bypass** — no live
   change ships without a frozen rollback trigger.
3. **Don't duplicate the owners.** For the deep treatment of packaging structure go to
   `packaging-architecture.md` §7/§10; for tactic ethics go to `pricing-psychology.md`; for
   the exact gate fields go to `state-and-ledger.md` §3–§4. This file is the cross-cutting
   index, not the source of truth for those contracts.
4. **Most anti-patterns are quiet.** The dangerous ones (AP-15, AP-16, AP-19, AP-20, AP-21,
   AP-24) don't announce themselves — they pass review and surface as a churn spike or a
   verdict you can't trust. Run the detectors; don't rely on the work "looking fine."
