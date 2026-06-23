# references/value-metrics.md

**Phase 1 — Value-metric discovery.** Load this the moment you enter Phase 1. The
deliverable of this phase is a single chosen **value metric** (the unit you charge on),
backed by a scored comparison of at least three candidates and a written rationale.
The phase exit gate (`gate_check.py --phase 1`) reads the `value_metric` ledger block and
**fails** if there are fewer than three scored candidates, if no `chosen` metric is set,
or if `rationale` is empty. Never emit a tier table before this block is complete (Golden
Rule 1).

A value metric is not the same as a price. The price is a number; the value metric is the
*thing the number is multiplied by* — per seat, per 1,000 API calls, per GB stored, per
booking, per 1% of payment volume. Choosing the wrong unit is the most expensive and
hardest-to-reverse pricing mistake there is, because it is baked into contracts, billing
infrastructure, and customer mental models. You can change a price in an afternoon; you
cannot change "we charge per seat" to "we charge per workflow run" without re-papering
every account. Spend the effort here.

---

## 1. What makes a good value metric

A value metric is good to the degree it satisfies **four** properties. These are the four
scoring criteria in §2; internalize the definitions first.

### 1.1 Aligned with the value the customer receives
The metric should rise as the customer gets more value, and stay flat when they don't.
The single best test: *"When the customer succeeds, does the meter go up?"* If a customer
who is thriving on your product pays roughly the same as one who barely uses it, the metric
is misaligned and you are leaving expansion revenue on the table. Conversely, if the meter
goes up when the customer is *suffering* (e.g. charging per support ticket, per failed job,
per error logged), the metric is actively hostile — it taxes the customer for your product's
shortcomings or for their bad days. The ideal is a metric that is a faithful proxy for the
outcome the customer is buying.

### 1.2 Predictable for the buyer
A buyer must be able to look at the metric and forecast their bill *before* they sign, and
not get a shock invoice later. Predictability has two enemies: **volatility** (the metric
spikes for reasons outside the buyer's control — a viral event, a traffic bot, a batch job)
and **opacity** (the buyer cannot see or count the units themselves). Unpredictable metrics
cause procurement to balk, finance to refuse open-ended commitments, and churn after the
first surprise bill. Predictability is what lets a buyer say yes. It is in direct tension
with alignment (the most perfectly aligned metric — pure outcome/value-share — is often the
least predictable), and resolving that tension is the core craft of this phase.

### 1.3 Scalable with account value (it grows with the account)
A good metric expands naturally as a customer's usage, team, or business grows, so that
revenue per account climbs *without a renegotiation*. This is the engine of net revenue
retention (NRR): land at a small number of units, expand as the customer succeeds. A flat
metric (e.g. "one price, unlimited everything") caps your upside and forces you to win
growth entirely through new logos. A metric that scales too aggressively (super-linear in
something the customer can't control) reintroduces the predictability problem. You want
**monotonic, roughly linear** growth in something correlated with the customer's own growth.

### 1.4 Easy to understand and explain
A salesperson must be able to explain the metric in one sentence, and a buyer must grasp it
without a spreadsheet. Complexity here is a silent killer: it lengthens sales cycles, breeds
distrust ("what am I actually paying for?"), and makes self-serve impossible. "Per user per
month" wins deals partly because everyone already understands it. A metric that requires a
calculator, a glossary, or a footnote is a metric your reps will quietly route around by
discounting.

> **The core tension.** Alignment and scalability pull toward usage/outcome metrics.
> Predictability and understandability pull toward flat, simple, seat-like metrics. The
> right answer is almost never the extreme on either axis — it is the metric that is *good
> enough* on predictability and understandability while capturing most of the alignment and
> scalability upside. Hybrid metrics (a platform fee + a usage component, or seats + a usage
> cap) exist precisely to buy back the property the pure metric sacrificed.

---

## 2. The scoring rubric (decision table)

Score **every candidate** on all four criteria, 1–5, using the anchor descriptions below.
You must score **at least three** candidates (Golden Rule 2). Record the scores in the
ledger. Do **not** average blindly — apply the weighting and tie-break rules in §2.2.

### 2.1 Anchor descriptions per score

| Score | Aligned with value | Predictable for buyer | Scalable with account | Easy to understand |
| :---: | --- | --- | --- | --- |
| **5** | Meter moves almost 1:1 with the customer outcome; paying more always means getting more value | Buyer can forecast the bill to within ~5% before signing; near-zero surprise risk | Grows smoothly and monotonically with the customer's own growth; strong NRR engine | One sentence; a buyer grasps it instantly with no examples |
| **4** | Strong correlation with value; minor cases where cost and value diverge | Forecastable within ~15%; rare, explainable surprises | Grows with the account in most cases; a few flat segments | One sentence plus a quick example |
| **3** | Loosely correlated; value and the meter often move together but not reliably | Forecastable within ~30%; occasional surprise bills the buyer can rationalize | Grows for some customers, flat for others; partial expansion engine | Needs a short explanation or a pricing-page table to land |
| **2** | Weak or inconsistent link to value; sometimes charges more for the same outcome | Hard to forecast; surprise bills are common and resented | Mostly flat, or grows in a way unrelated to customer value | Requires a worked calculation; reps must explain it carefully |
| **1** | Anti-aligned: meter goes up when the customer fails, suffers, or for reasons they don't control | Effectively unforecastable; open-ended invoice risk | Caps revenue or shrinks as customers optimize against it | Confusing; needs a glossary or a calculator; buyers distrust it |

### 2.2 Weighting and tie-break rules

- **Default weighting.** Weight **alignment ×2**; predictability, scalability, and
  understandability ×1 each. Alignment is doubled because the wrong unit is the only choice
  here you cannot cheaply reverse later. Maximum weighted score = 25 (alignment 10 + the
  other three 15).
- **Adjust the weighting by motion, and record the override.** For a **self-serve / PLG**
  product, raise **understandability** to ×2 (a confused visitor never converts). For an
  **enterprise / sales-led** product, raise **predictability** to ×2 (procurement and
  finance must commit to a forecastable number). Never change a weighting silently — log the
  weighting actually used in the ledger.
- **Hard floor (the veto).** Any candidate that scores **1 on alignment** is disqualified
  regardless of total — an anti-aligned metric (you profit when the customer fails) is never
  the right unit even if it scores well elsewhere. Flag it explicitly as vetoed.
- **Tie-break order.** If two candidates are within 2 weighted points: prefer (1) higher
  alignment, then (2) the metric that is *already instrumented* in the product today (you can
  meter it), then (3) the metric your **competitors and your buyers already use** (lower
  buyer education cost), then (4) higher predictability.
- **Confidence.** Tag each score with a confidence note when it rests on an assumption
  ("alignment=4, assumed; we have not validated that API calls track value — confirm in WTP
  interviews"). Never present a guessed score as a measured one (Golden Rule 13).

### 2.3 Scoring worksheet template

```
Candidate: <metric name>
  Aligned with value      [1-5]  — why: <one line>
  Predictable for buyer   [1-5]  — why: <one line>
  Scalable with account   [1-5]  — why: <one line>
  Easy to understand      [1-5]  — why: <one line>
  Weighting used: alignment x__, predictability x__, scalability x__, understand x__
  Weighted total: __ / 25
  Vetoed? <yes/no — reason>
  Confidence: <high|medium|low — what is assumed>
```

---

## 3. Metric catalog by business model

Use this as the candidate-generation seed: for the user's business model, the rows below
are the metrics worth scoring. Always generate at least three candidates; if the model only
suggests two obvious ones, add a hybrid or a competitor's metric as the third.

### 3.1 Universal metric catalog

| Metric | Charges per… | Best fit | Pros | Cons / watch-out |
| --- | --- | --- | --- | --- |
| **Per seat / user** | Named or active user | Collaboration, CRM, productivity, internal tools | Trivially understandable; predictable; easy to meter | Misaligns when value ≠ headcount; invites seat-sharing and password-sharing; punished by "do more with fewer people" buyers |
| **Per active user (MAU/WAU)** | Engaged user in period | Products where dormant seats are common | More aligned than named seats; rewards real usage | Less predictable (active count fluctuates); definition of "active" must be airtight |
| **Per API call / request** | Unit of programmatic work | Developer infra, API-first products | Very aligned with usage; granular; scales | Volatile (retries, bots, batch jobs); needs spend caps; can punish polling |
| **Per transaction / event** | Each business action processed | Payments, messaging, e-commerce, logistics | Aligned with the customer's own business activity; scales with their growth | Volatile with seasonality; thin margin per unit at scale invites volume discounts |
| **Per GB stored / transferred** | Data volume | Storage, CDN, observability, backup | Aligned with the resource consumed; meters cleanly | Commoditized (race to the bottom); buyers optimize hard against it; storage grows even when value doesn't |
| **Per compute / GB-hour / job run** | Resource-time | Data platforms, CI/CD, ML inference | Tightly tied to cost; scales with workload | Hard for buyers to forecast; needs cost controls and budgets |
| **Per record / contact / row** | Entity under management | Marketing platforms, data tools, CRMs | Scales with the customer's database growth (NRR engine) | Punishes data hygiene (deleting stale records lowers the bill — perverse); can balloon unexpectedly |
| **% of GMV / payment volume / spend** | Money flowing through | Marketplaces, fintech, payments, ad platforms | Perfectly aligned with customer's monetary success; huge expansion | Buyers resent paying a "tax" as they scale; pressures you to discount large accounts; can be the most predictable *or* least, depending on the customer's volatility |
| **Per outcome / result** | A delivered outcome (qualified lead, resolved ticket, completed booking) | Performance / outcome-based products | The most aligned metric possible; easy to justify ROI | Hardest to meter and attribute; disputes over what "counts"; least predictable |
| **Flat per workspace / org / site** | The account itself | Simple tools, small teams, early products | Maximally predictable and simple | No expansion engine; caps NRR; leaves money on the table for large accounts |
| **Tiered feature access (no usage meter)** | Capability level | Products where value is in features, not volume | Simple; packages well as Good-Better-Best | Not a usage metric at all; expansion only via upsell, not organic growth |

### 3.2 Model → recommended candidate set

| Business model | Generate and score these candidates | Typical winner | Risk to flag |
| --- | --- | --- | --- |
| **Subscription SaaS (team tool)** | per seat; per active user; flat per workspace | per seat (PLG) or per active user (if dormant seats common) | seat metric misaligns if value isn't headcount-driven |
| **Developer / API infra** | per API call; per compute-unit; tiered request quotas; hybrid (platform fee + usage) | hybrid: base platform fee + metered calls above an included quota | raw per-call is volatile — pair with spend caps and included volume |
| **Usage / consumption platform** | per GB; per job-run/compute; per record; hybrid base + usage | hybrid with a committed-use floor | pure usage frightens procurement — add a commitment tier |
| **Marketplace** | % of GMV; per transaction; per listing; subscription for sellers | % of GMV (with a per-transaction floor) | large sellers will demand rate cards / volume discounts |
| **Fintech / payments** | % of payment volume (bps); per transaction; per account; per active card | bps of volume + per-transaction fee (interchange-plus style) | regulatory + interchange constraints; predictability for the merchant |
| **Data / analytics** | per record/row; per query/compute; per connected source; per active dashboard | per record under management, or per query for compute-heavy | per-record punishes data hygiene — exclude archived/soft-deleted rows |
| **Freemium / PLG consumer** | flat per workspace; per seat; per feature tier; per usage quota | feature tier + per-seat above the free band | free tier must demonstrate value but fence the expansion trigger |
| **One-time / perpetual license** | per seat; per device; per site; per major version | per seat or per site + paid major-version upgrades | no recurring engine — consider a maintenance/support subscription |

---

## 4. Worked examples

Each example shows ≥3 candidates scored with the rubric, the weighting used, and the chosen
metric with rationale. These are the shape the `value_metric` ledger block should take.

### 4.1 Worked example — a CRM for SMB sales teams

**Context.** Subscription SaaS, sales-assisted-but-light, gross margin ~80%. Value is "more
deals closed." Buyers are 5–50-person sales teams. Competitors all charge per seat.

| Candidate | Align ×2 | Predict | Scale | Understand | Weighted /25 | Notes |
| --- | :---: | :---: | :---: | :---: | :---: | --- |
| **Per seat** | 3 (×2=6) | 5 | 4 | 5 | **20** | Value isn't purely headcount, but it's the buyer's mental model and competitors set the anchor |
| **Per contact/record managed** | 4 (×2=8) | 2 | 5 | 3 | **18** | Scales beautifully with NRR but punishes data hygiene and surprises buyers as their DB grows |
| **Per deal closed (outcome)** | 5 (×2=10) | 2 | 5 | 3 | **20** | Perfectly aligned but hard to meter, disputable, and unpredictable for a forecast |
| **Flat per workspace** | 2 (×2=4) | 5 | 1 | 5 | **15** | Dead simple but no expansion engine — capped NRR |

**Weighting:** alignment ×2, others ×1 (default; sales-assisted but not enterprise-heavy).

**Decision — per seat (chosen), with a contact-volume fence as a secondary expansion lever.**
Per seat and per-deal tie at 20, but the tie-break favors per seat: it is already
instrumented, it matches the buyer's mental model, and every competitor uses it (near-zero
education cost). Per-deal-closed is the most aligned but loses on predictability and meter-
ability — attribution disputes would poison renewals. We capture some of per-deal's alignment
upside by adding a **contacts-under-management fence** between tiers (so heavy users expand)
without making contacts the primary meter (which would punish data hygiene). Per-record as the
*primary* metric is rejected for the same reason.

**Rationale (one line for the ledger):** "Per seat — matches buyer mental model and competitor
anchor (predictable=5, understand=5), with a contacts fence to recover the NRR upside a flat
metric would forfeit; per-deal rejected for unmeterable/disputable attribution."

### 4.2 Worked example — a usage-based API product for developers

**Context.** API-first developer infra, gross margin ~70%, cost scales with calls. Buyers are
engineers and engineering managers who must forecast a budget. This is the canonical
"per call vs per seat vs per GB" question from Eval 0.

| Candidate | Align ×2 | Predict | Scale | Understand | Weighted /25 | Notes |
| --- | :---: | :---: | :---: | :---: | :---: | --- |
| **Per API call** | 5 (×2=10) | 2 | 5 | 4 | **21** | Tightly tied to value and cost; scales perfectly; but raw per-call is volatile (retries/bots) and frightens finance |
| **Per seat / developer** | 2 (×2=4) | 5 | 2 | 5 | **16** | Predictable and simple, but a 3-engineer team can drive 100M calls — wildly misaligned and caps revenue |
| **Per GB processed** | 3 (×2=6) | 3 | 4 | 3 | **16** | Some alignment, but payload size is a poor proxy for value and is commoditized |
| **Hybrid: platform fee + metered calls above an included quota** | 5 (×2=10) | 4 | 5 | 4 | **23** | Recovers per-call's alignment + scale while buying back predictability via the included quota and a spend cap |

**Weighting:** alignment ×2, others ×1. (Developer self-serve would argue for understand ×2,
but this product is sales-assisted at the top — kept default; noted.)

**Decision — hybrid (chosen): a fixed platform fee that includes a generous call quota, then
metered overage per 1,000 calls, with a configurable hard spend cap.** Pure per-call wins on
alignment and scale but its predictability of 2 is a deal-killer for finance — open-ended
invoice risk. The hybrid keeps alignment=5 and scalability=5 while raising predictability to 4
(the included quota anchors the expected bill; the spend cap removes catastrophic-surprise
risk). Per-seat is rejected outright: it is severely misaligned (a tiny team can consume
enormous volume) and caps revenue — it scores only 16 and fails alignment hard. Per-GB is a
weaker proxy than per-call and is commoditized.

**Rationale (one line for the ledger):** "Hybrid platform-fee + metered calls over an included
quota — keeps per-call's alignment (5) and scale (5) while a quota + spend cap raise
predictability to 4; per-seat vetoed as misaligned (a 3-dev team can drive 100M calls)."

> This is the model answer to the activation prompt *"should I charge per API call, per seat,
> or per GB?"* — you do not pick one of the three offered options by gut; you score all three
> **plus a hybrid**, then justify the choice.

### 4.3 Worked example — a fintech payments product

**Context.** Embedded payments for online merchants. Margin is interchange-plus (thin per
transaction, large at volume). Buyers are merchant finance teams who live and die by
predictable take-rates. Regulatory and interchange constraints apply.

| Candidate | Align ×2 | Predict | Scale | Understand | Weighted /25 | Notes |
| --- | :---: | :---: | :---: | :---: | :---: | --- |
| **% of payment volume (bps)** | 5 (×2=10) | 4 | 5 | 4 | **23** | Perfectly aligned with the merchant's success; scales with their growth; bps is an industry-standard, understood unit |
| **Flat per transaction (cents)** | 4 (×2=8) | 5 | 4 | 5 | **22** | Highly predictable per unit and trivially understood; slightly less aligned (a $5 and a $5,000 sale cost the same) |
| **Monthly subscription per merchant** | 2 (×2=4) | 5 | 1 | 5 | **15** | Predictable but no scale; large merchants would underpay massively |
| **Interchange-plus: bps + fixed per-transaction fee** | 5 (×2=10) | 4 | 5 | 4 | **23** | Industry-standard hybrid; aligns on volume, the fixed fee covers per-transaction cost floor |

**Weighting:** predictability ×2 (enterprise/finance buyer — they must commit to a take-rate),
alignment ×2 → recomputed totals reflected above with both doubled. Logged as an override.

**Decision — interchange-plus (chosen): X bps of volume + a fixed Y¢ per transaction.** The bps
component and the interchange-plus hybrid tie at 23, but interchange-plus is the merchant
industry's default mental model (near-zero education cost) and the fixed per-transaction fee
guarantees the unit-economics floor on small-ticket transactions, where pure bps would not
cover cost. Pure bps is the runner-up and remains viable for high-average-ticket merchants.
Flat subscription is rejected — it has no scalability (score 1) and would dramatically
underprice high-volume merchants, the most valuable segment.

**Rationale (one line for the ledger):** "Interchange-plus (bps + fixed per-txn fee) — industry-
standard, aligned (5) and scalable (5), with the fixed fee guaranteeing margin on small-ticket
transactions where pure bps breaks even; subscription vetoed for zero scalability."

---

## 5. Value-metric anti-patterns (detectors)

Screen the chosen metric against these. Each is a fast detector you can run mentally; if it
trips, re-open the scoring. (Cross-reference `references/anti-patterns.md` for the full
catalog and remediations.)

| Anti-pattern | Detector question | Why it's harmful | Fix |
| --- | --- | --- | --- |
| **Vanity / non-value metric** | "If this number goes up, did the customer actually get more value?" — if no, it's vanity | You charge for noise; buyers feel nickel-and-dimed | Switch to a metric that tracks the customer outcome |
| **Punishes engagement** | "Does a customer who uses us *more deeply* (more logins, more queries to debug, more retries) pay more for the *same* outcome?" | Discourages the exact behavior that drives retention and stickiness | Meter the outcome, not the effort/activity; exclude retries and internal traffic |
| **Punishes good hygiene** | "Does deleting stale data, deactivating ex-employees, or cleaning up lower the customer's bill?" (per-record, per-seat) | Creates a perverse incentive; customers game the meter; trust erodes | Exclude archived/inactive entities from the meter, or pick a different unit |
| **Unpredictable for the buyer** | "Could the buyer be surprised by an invoice they can't explain?" | Procurement won't sign open-ended; first surprise bill → churn | Add included volume, a spend cap, or a commitment floor; move toward a hybrid |
| **Anti-aligned (taxes failure)** | "Does the meter go up when the customer fails, errors, or has a bad day?" (per support ticket, per failed job, per error) | You profit from the customer's pain — the worst possible incentive | Veto it (Rule 2.2 hard floor); never charge on a failure event |
| **Caps your own upside** | "If this customer 10x's their business, does our revenue grow at all?" (flat per-org) | No expansion engine; NRR ceiling; growth depends entirely on new logos | Add a usage or seat dimension that scales with the account |
| **Too clever to explain** | "Can a rep explain it in one sentence and a buyer repeat it back?" | Long sales cycles, distrust, reps discount around it, self-serve impossible | Simplify the unit, or wrap a complex usage meter in simple named tiers |
| **Decoupled from your cost** | "At high volume, does this metric still cover the marginal cost to serve?" (flat all-you-can-eat on a costly resource) | Heavy users become unprofitable; margin floor breached at scale | Add a metered component above an included band; defer to `revenue-modeling.md` for the floor check |

---

## 6. Phase 1 exit checklist and ledger hand-off

### 6.1 Exit checklist (must all be true before advancing to Phase 2)
- [ ] At least **three** candidate metrics generated (seeded from §3 for the business model).
- [ ] Every candidate scored 1–5 on all four criteria with a one-line justification each.
- [ ] The **weighting used** is recorded (default, or an override with its reason).
- [ ] Any candidate scoring **1 on alignment** is explicitly vetoed, not silently dropped.
- [ ] A **single chosen metric** is named (a hybrid counts as one metric — name both
      components).
- [ ] A **written rationale** explains the choice *and* why the runner-up lost (tie-breaks
      applied where relevant).
- [ ] Each score that rests on an unvalidated assumption is tagged with its **confidence**
      and a note on what Phase 2 (WTP) should validate.
- [ ] The chosen metric is **meter-able** today (or a note records what instrumentation is
      needed before billing on it).

This checklist is the human-readable form of what `gate_check.py --phase 1` enforces on the
ledger. If any box is unchecked, the gate fails — do not write the tier table.

### 6.2 `value_metric` ledger block — write this verbatim into `workspace/monetization-ledger.md`

```markdown
## value_metric
- weighting_used: { alignment: 2, predictability: 1, scalability: 1, understandability: 1 }   # note any override + reason
- candidates:
    - name: <metric A>
      scores: { aligned: <1-5>, predictable: <1-5>, scalable: <1-5>, understandable: <1-5> }
      weighted_total: <0-25>
      vetoed: <true|false>          # true if aligned == 1
      confidence: <high|medium|low>
      note: <one line — what is assumed, what to validate in WTP>
    - name: <metric B>
      scores: { ... }
      weighted_total: <...>
      vetoed: <...>
      confidence: <...>
      note: <...>
    - name: <metric C>              # at least three candidates — gate fails with fewer
      scores: { ... }
      weighted_total: <...>
      vetoed: <...>
      confidence: <...>
      note: <...>
- chosen: <the single chosen metric — name both components if a hybrid>
- chosen_components: [<base>, <metered>]    # only if hybrid; else omit
- rationale: >
    <2-4 sentences: why the winner won, why the runner-up lost, which tie-breaks applied,
     and which scores still need WTP validation>
- meterable_today: <true|false>
- instrumentation_needed: <none | what must be wired up before billing on this metric>
- next_action: Design the WTP study for the chosen metric (Phase 2; see references/wtp-methods.md)
```

**Confidence and assumptions.** If WTP evidence does not yet exist, the alignment and
scalability scores are *hypotheses*. Mark them `confidence: medium|low` and list the
validation in `note`. Phase 2's WTP study (especially Gabor-Granger run against the chosen
unit) is where those hypotheses get tested — never let a guessed score harden into a
"validated" one (Golden Rule 13).

### 6.3 Hand-off to Phase 2
The chosen metric is the **unit the WTP study must price**. Carry `chosen` (and
`chosen_components` for a hybrid) into `references/wtp-methods.md`: the Van Westendorp
questions and the Gabor-Granger price ladder must be denominated in the chosen unit (e.g.
"per 1,000 API calls", not "per month") so the willingness-to-pay you measure maps directly
onto the meter you will bill on. A WTP study run on the wrong unit is wasted — this is why
the value metric is chosen *first*.
