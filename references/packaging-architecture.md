# Packaging Architecture (Phase 3)

> Load this the moment you enter **Phase 3 — Tier & fence architecture**. It turns the
> chosen value metric (Phase 1) and the WTP evidence (Phase 2) into a concrete tier
> structure with coherent fences, a deliberate anchor, optional add-ons, and an annual
> incentive — then validates it against the anti-pattern checklist that is the Phase 3
> exit gate.
>
> **Phase 3 exit gate (what `gate_check.py --phase 3` requires in the `packaging` ledger
> block):** `tiers[]` (≥1, each mapped to a `segment` and to the chosen `value_metric`),
> `fences[]` (coherent, defensible), a named `anchor` tier, and — if used — `decoy` logic.
> The design must pass the **packaging anti-pattern checklist** in §7, including the
> **≤4 visible self-serve tiers** rule (Golden Rule 14).

Packaging is the *grammar* that connects the value metric to revenue. The value metric
decides what you charge **on**; packaging decides what you charge **for** at each level,
who each level is for, and what makes a buyer climb. A correct metric with incoherent
packaging still leaks revenue and confuses buyers. Do not skip the fence and anchor work
just because the tiers "look fine."

---

## 1. Inputs you must already have (do not start Phase 3 without them)

| Input | Source phase | Used for |
| --- | --- | --- |
| Chosen value metric + rationale | Phase 1 (`value_metric` block) | The axis every usage fence and tier is denominated in |
| Segments (≥2 usually) | Phase 0 / Phase 2 (`intake.segments`) | Each tier must map to exactly one primary segment |
| WTP evidence (VW range / GG revenue-max, or labeled proxy) | Phase 2 (`wtp` block) | Setting list prices and the anchor; sanity-checking gaps |
| Margin floor | Phase 0 (`intake.margin_floor`) | A pre-check before Phase 4; no tier should obviously breach it |
| Business model | Phase 0 (`intake.model`) | Selecting the tier pattern in §2 |

If WTP is a proxy (lower confidence), say so in the `packaging.notes` and keep prices
adjustable — Phase 4 modeling will stress them. If the margin floor is unknown, flag it;
do not silently assume a tier is profitable.

---

## 2. Tier-pattern decision table

Pick **one** primary pattern from the business model and buyer sophistication. Do not mix
patterns within the visible self-serve lineup (a base+usage hybrid is itself one pattern).

| Pattern | Best when | Structure | Value metric fit | Watch out |
| --- | --- | --- | --- | --- |
| **Good-Better-Best (GBB)** | Multi-segment SaaS, feature-differentiated, self-serve + sales-assist | 3 named tiers, feature fences, a sales-led top tier | Seats, accounts, or flat per-org | The default. ~3 tiers anchor the middle; needs real feature deltas, not artificial gating |
| **Pure usage tiers** | Usage-based product where value scales smoothly (API, infra, messaging) | Included quota per tier + overage rate, or pure metered | API calls, GB, events, transactions | Buyers fear unpredictable bills; always cap or alert; offer a committed-use discount |
| **Hybrid base + usage** | Platform with a fixed-value core *and* variable consumption | Platform fee (seats/org) + metered consumption on the value metric | Seats for access + usage for consumption | Two axes confuse buyers; make the base buy something tangible, meter the rest |
| **Single tier + add-ons** | Narrow product, one buyer type, few feature deltas | One list price + a la carte modules | Flat or per-seat | Easy to start; revenue ceiling unless add-ons are real. Risk of nickel-and-diming |
| **Per-seat with packs** | Collaboration / team tools where seats = value | Per-seat price, volume bands, optional feature tiers on top | Seats / active users | Seat-based punishes adding light users; consider active-seat or viewer roles |
| **Freemium → paid** | Wide top-of-funnel, viral/PLG motion, low marginal cost | Free tier with a hard upgrade trigger + paid GBB above | Any; the free fence is the lever | Free must convert, not just retain freeloaders; see §3 free-tier fence rules |
| **Enterprise / "Contact us"** | Top tier with custom terms, SSO, SLA, procurement | Sales-led, undisclosed price, anchors the public ladder | Org-level + negotiated usage | Always anchor the public ladder; never let the highest *public* tier be the ceiling |

**Default for most B2B SaaS:** Good-Better-Best with the **middle tier as the anchor/target**
and an enterprise "Contact us" capstone. Deviate only with a stated reason in `packaging.notes`.

---

## 3. Fence design

A **fence** is the rule that keeps a buyer who values more from paying for less. Fences are
what make a tier ladder *hold* — without them, everyone buys the cheapest tier that "works."
Every paid tier delta must be justified by at least one fence type below. A fence is
**coherent** when (a) the buyer can self-identify which side they are on, (b) the fence
correlates with willingness to pay, and (c) it does not punish the behavior you want.

| Fence type | Mechanism | Good example | Anti-pattern to avoid |
| --- | --- | --- | --- |
| **Feature fence** | A capability only higher tiers get | SSO/SAML, audit logs, advanced roles, API access | Gating a *core* feature that the segment below needs to get value (kills activation) |
| **Usage / capacity fence** | A quota on the value metric per tier | 10k / 100k / unlimited API calls; 3 / 10 / unlimited projects | A quota set so low the entry tier can't reach the "aha" moment |
| **Support / SLA fence** | Response time, uptime guarantee, named CSM | Email vs. priority vs. 99.9% SLA + dedicated CSM | Selling a basic-functionality bug fix as a "premium support" upsell |
| **Segment fence** | Eligibility by who the buyer is | Startup/non-profit discount; per-region pricing | Charging the *same* buyer different prices with no defensible rationale (trust risk) |
| **Volume / scale fence** | Price bands by seats, accounts, or volume | Per-seat bands 1–10 / 11–50 / 51+ | Discontinuities where adding 1 seat spikes the bill — smooth the bands |
| **Time fence** | Commitment length unlocks price | Annual cheaper than monthly; multi-year discount | Locking a customer into annual on a product they haven't validated |

**Fence-coherence rules:**
1. **One axis of differentiation should dominate.** Mixing feature + usage + support fences
   across the same tier boundary is fine; mixing them *incoherently* (Pro has more seats but
   fewer features than Basic) is a fail. Each step up must be a strict superset of value.
2. **Fences must climb monotonically.** Tier N+1 ⊇ Tier N on every fence axis. A higher tier
   that drops a feature or quota is a packaging bug. The checklist (§7) checks this.
3. **The entry tier must reach the "aha".** The lowest *paid* (or free) tier must let the
   target segment achieve the product's core value, or the ladder never starts. Gate
   *expansion* and *scale*, not *activation*.
4. **Fence on what scales with value, not on what's cheap to deny.** Gating a zero-marginal-cost
   feature purely because it's easy to gate erodes trust if buyers perceive it as artificial.

**Free-tier fence (when freemium is the pattern):** the free tier needs a deliberate
**upgrade trigger** — the precise moment value outgrows the free quota. State it explicitly
(e.g. "free up to 3 seats / 1 project; upgrade triggered when a 4th collaborator is invited").
A free tier with no upgrade trigger is a cost center, not a funnel.

---

## 4. Anchor & decoy structure

### Anchor

The **anchor** is the tier you *want* most buyers to choose and against which the others are
judged. It is a required field in the ledger (`packaging.anchor`). Set it deliberately:

- **Standard play:** make the **middle tier** the anchor in a 3-tier ladder. Price and
  feature it so it is the obvious best value; the cheap tier makes it look complete and the
  expensive tier makes it look reasonable.
- **Position the anchor to your WTP evidence.** The anchor's list price should sit inside the
  acceptable range from Phase 2 — for Van Westendorp, between OPP (optimal price point) and
  PME (point of marginal expensiveness); for Gabor-Granger, at or just below the
  revenue-maximizing price. Cite the number in `packaging.notes`.
- **The "Contact us" capstone anchors upward.** An undisclosed enterprise tier above the
  highest public price makes the highest public tier feel like a deal, without you having to
  publish an inflated number.
- **State the anchor's job.** In the ledger, record *why* this tier is the anchor (target
  segment, expected mix, the reference it sets). A bare "anchor: Pro" fails the gate's intent.

### Decoy (optional, use with care)

A **decoy** is a tier deliberately structured to make the adjacent (target) tier look like
the better deal — classic asymmetric-dominance: the decoy is dominated by the target on
price-per-value so buyers shift toward the target.

- **Legitimate decoy:** a real, purchasable tier that some buyers genuinely choose, priced so
  the target tier is obviously better value (the canonical "digital-only vs. print+digital at
  nearly the same price" structure). It must be a *real* option, not a phantom.
- **Manipulative decoy (do not ship):** a tier that exists only to mislead, that no one is
  meant to buy, or that degrades trust when buyers notice the trick. If the decoy would
  embarrass you on a "how their pricing tricks you" blog post, cut it.
- **Cross-reference `pricing-psychology.md`** for the mechanism and the trust/cannibalization
  caution. Per Golden Rule 15, any decoy or charm tactic must carry that caution in the ledger.
- **Record decoy logic explicitly.** If `packaging.decoy` is set, state which tier is the
  decoy, which tier it steers toward, and the trust caution. If you use no decoy, set
  `decoy: none` — that is a valid, often preferable, choice.

---

## 5. Add-ons & metered overages

Add-ons keep the core tiers clean while capturing WTP from buyers who need specific extras.
Decide per capability: **bundle into a tier**, **break out as an add-on**, or **meter as
overage**.

| Decision | Use when | Example |
| --- | --- | --- |
| **Bundle into the tier** | The capability is core to the tier's segment and most buyers in it use it | Collaboration features in a Team tier |
| **Break out as an add-on** | Only a minority wants it; it has its own clear value and price; it cuts across tiers | Extra storage pack, premium support, an integrations add-on, additional environments |
| **Meter as overage** | Consumption above the included quota on the value metric | $X per 1k API calls over the included 100k |

**Add-on rules:**
1. **Don't strip a tier to sell its pieces back.** Unbundling something buyers expect at a tier
   to re-sell it as an add-on reads as a price increase and erodes trust. Add-ons should be
   *incremental*, not *clawed-back* value.
2. **Cap or alert on overages.** Usage overages must have a spend cap, a soft alert, or a
   prompt to upgrade — surprise bills cause churn and chargebacks. Tie alerts to the
   instrumentation in Phase 6.
3. **Keep add-ons few and legible.** A long add-on menu recreates tier sprawl by another name.
   If buyers must assemble >2–3 add-ons to get a coherent package, that package should be a tier.
4. **Map add-on margin too.** An add-on is still subject to the margin floor; flag any that
   isn't clearly above it for Phase 4 to model.

---

## 6. Annual incentives

Offering annual (or multi-year) plans trades a discount for cash up front and lower churn.

| Plan term | Typical discount vs. monthly | Trade-off |
| --- | --- | --- |
| Monthly | 0% (baseline) | Max flexibility for buyer; highest churn exposure |
| Annual (prepaid) | **~15–20%** (commonly framed as "2 months free") | Cash up front, ~lower involuntary churn, but discounts ARPA |
| Multi-year | 20–30%+ | Locks revenue; risk of locking buyer onto stale pricing/product |

**Annual-incentive rules:**
1. **Discount range:** annual discounts cluster at **15–20%** for SaaS; deeper than ~25% on a
   1-year term usually signals desperation or a weak monthly price. Treat these as directional —
   verify against `saas-benchmarks.md`, never as hard truth.
2. **Frame as months free, not a percentage**, where it converts better — but note this is a
   psychological framing (cross-ref `pricing-psychology.md`); the economics are identical.
3. **Model the cash-flow vs. revenue trade-off in Phase 4.** Annual lowers ARPA and NRR
   arithmetic but improves churn and CAC payback; it is not free. Don't push annual on a
   product the buyer hasn't validated (raises refund/dispute risk — a time-fence anti-pattern).
4. **Don't lock buyers onto pricing you're about to change.** If a price migration is on the
   roadmap (Phase 5), be deliberate about whether new annual contracts get the old or new
   price; record it so grandfathering rules in Phase 5 are consistent.

---

## 7. Packaging anti-pattern checklist (Phase 3 exit gate)

Run this checklist before writing the `packaging` ledger block. **Every item must be
PASS** (or carry an explicit, logged justification) for the phase to exit. These map 1:1 to
what reviewers and `gate_check.py` expect; the structural ones (tier count, monotonic
fences, anchor present, segment+metric mapping) are the gate, the rest are advisory but
strongly enforced.

| # | Check | PASS criterion | If FAIL |
| --- | --- | --- | --- |
| 1 | **Tier count** | ≤ 4 visible self-serve tiers (Contact-us capstone excluded) | Collapse tiers; sprawl signals indecision (Golden Rule 14) |
| 2 | **Monotonic fences** | Each higher tier is a strict superset on every fence axis | Fix the inverted/dropped feature or quota |
| 3 | **Anchor present & deliberate** | One named anchor tier with a stated job and a WTP-justified price | Choose and justify an anchor; usually the middle tier |
| 4 | **Segment mapping** | Every tier maps to exactly one primary segment | Merge or re-scope tiers serving no distinct segment |
| 5 | **Value-metric mapping** | Every tier denominated in / consistent with the chosen value metric | Re-align tier units to the Phase 1 metric |
| 6 | **Entry tier reaches "aha"** | Lowest paid/free tier lets its segment hit core value | Move the gate from activation to expansion |
| 7 | **Coherent differentiation** | One dominant axis of value increase per step; no incoherent mixes | Re-cut fences so each step is a clean value increase |
| 8 | **No core-feature gating** | No segment is blocked from baseline value to force an upsell | Un-gate the core capability |
| 9 | **No claw-back add-ons** | Add-ons are incremental, not stripped-and-resold | Re-bundle the clawed-back value |
| 10 | **Overage safety** | Every metered overage has a cap/alert/upgrade prompt | Add a cap or alert before launch |
| 11 | **Clear upgrade trigger** | Each tier boundary has an identifiable "you've outgrown this" moment | Define the trigger; a fence with no trigger is dead weight |
| 12 | **Decoy integrity** | Any decoy is a real option with the trust caution logged; else `decoy: none` | Remove a phantom/manipulative decoy |
| 13 | **Margin sanity** | No tier obviously breaches the margin floor before modeling | Flag for Phase 4; don't ship an obvious loss-leader unflagged |
| 14 | **Defensible, not deceptive** | The whole lineup survives a "how their pricing tricks you" read | Cut the trick |

Detectors for the structural items (tier count, monotonicity, mapping completeness) can be
run against the `packaging` ledger block; the judgment items (#6, #7, #11, #14) require your
read. Record the checklist result in `packaging.checklist` with PASS/FAIL per item.

---

## 8. Tier → segment → metric mapping template

Fill this for every tier before writing the ledger. It is the artifact that proves checks
#4 and #5. The "value metric" column shows the *unit and quota* in the chosen metric.

```
| Tier        | Primary segment      | Value metric (unit + quota) | List price        | Key fences (what unlocks)                  | Role        |
| ----------- | -------------------- | --------------------------- | ----------------- | ------------------------------------------ | ----------- |
| <Free/Entry>| <segment>            | <metric> up to <quota>      | $0 / $X /mo       | <core features only>                       | funnel      |
| <Middle>    | <segment>            | <metric> up to <quota>      | $Y /mo (anchor)   | + <feature/usage fence>                    | ANCHOR      |
| <Top public>| <segment>            | <metric> up to <quota>      | $Z /mo            | + <advanced fence, support fence>          | expansion   |
| <Enterprise>| <segment>            | negotiated <metric>         | Contact us        | + SSO/SLA/CSM, custom terms                | capstone    |
```

---

## 9. Worked example — 3-tier B2B SaaS (collaborative analytics tool)

**Context (from prior phases):**
- **Business model:** subscription, per-org with seat-based fences (Phase 0).
- **Segments:** (1) *Small teams* (2–10 people, self-serve), (2) *Growth teams* (10–50,
  self-serve + light sales), (3) *Enterprise* (50+, procurement, SSO/SLA).
- **Chosen value metric (Phase 1):** **active editor seats** (scored above "viewers,"
  "dashboards," and "data rows" — aligns with value, predictable, scales, easy to understand;
  viewers are free to avoid punishing collaboration).
- **WTP (Phase 2, Van Westendorp on n=140 growth-team buyers):** OPP ≈ $24/seat/mo, acceptable
  range ≈ $18–$36/seat/mo; Gabor-Granger revenue-max ≈ $29/seat/mo.
- **Margin floor (Phase 0):** 80% gross margin.

**Pattern chosen:** Good-Better-Best + enterprise capstone. Anchor = middle ("Team").

**Mapping:**

```
| Tier       | Primary segment | Value metric (unit + quota)        | List price            | Key fences (what unlocks)                          | Role      |
| ---------- | --------------- | ---------------------------------- | --------------------- | -------------------------------------------------- | --------- |
| Free       | Small teams     | up to 3 active editor seats        | $0                    | core editing, 1 workspace, viewers unlimited       | funnel    |
| Team       | Growth teams    | per active editor seat (no cap)    | $24/seat/mo (ANCHOR)  | + unlimited workspaces, scheduled reports, roles   | ANCHOR    |
| Business   | Growth/large    | per active editor seat (no cap)    | $39/seat/mo           | + advanced permissions, API access, priority support| expansion |
| Enterprise | Enterprise 50+  | negotiated per-seat + volume bands | Contact us            | + SSO/SAML, audit logs, 99.9% SLA, named CSM       | capstone  |
```

**Fences (coherent, monotonic):**
- *Feature fences:* viewers free at every tier (never punish collaboration); roles + scheduled
  reports unlock at Team; API + advanced permissions at Business; SSO/audit/SLA at Enterprise.
- *Usage fence:* the only hard quota is the **3-seat cap on Free** — the upgrade trigger is
  inviting a 4th editor. Paid tiers are uncapped on seats (the value metric), differentiated by
  features, not by starving usage.
- *Support fence:* community → priority (Business) → named CSM + SLA (Enterprise).

**Anchor logic:** Team at **$24/seat/mo** sits at the Van Westendorp OPP and just below the
Gabor-Granger revenue-max ($29), targeted at the largest segment (growth teams). Free makes
Team look complete; Business (+$15/seat for API + advanced controls) makes Team look like the
sensible default; Enterprise "Contact us" anchors the ceiling upward. **Anchor job logged:**
"Team is the volume tier; expected ~60% of paid logo mix; sets the $24 reference."

**Decoy:** `none`. The three paid tiers are all genuinely chosen by distinct segments; no
phantom tier is needed. (Setting `decoy: none` is a deliberate, logged choice.)

**Add-ons:** one — *Additional environments pack* ($10/env/mo) for teams needing staging/prod
separation; incremental (not clawed back), above the 80% floor. No metered overage (seats are
uncapped on paid tiers, so no surprise-bill risk).

**Annual incentive:** annual = **2 months free (~17% off)**, framed as "2 months free."
Multi-year offered only to Enterprise via sales. Cash-flow vs. ARPA trade-off flagged for
Phase 4 modeling.

**Anti-pattern checklist result:** all 14 PASS. Tier count = 3 public + 1 capstone (≤4 ✓);
fences monotonic ✓; anchor present + WTP-justified ✓; every tier maps to a segment and to
the active-seat metric ✓; Free reaches "aha" at 3 seats ✓; no core-feature gating (viewers
always free) ✓; add-on incremental ✓; no overage risk ✓; clear upgrade triggers (4th editor →
Team; API/SSO needs → Business/Enterprise) ✓; decoy = none ✓; margins sane pending Phase 4 ✓.

**Ledger `packaging` block this produces:**

```json
{
  "packaging": {
    "pattern": "GBB + enterprise capstone",
    "value_metric": "active editor seats",
    "tiers": [
      {"name": "Free",       "segment": "Small teams",       "metric_quota": "3 active editor seats", "price": 0,  "fences": ["core editing", "1 workspace", "unlimited viewers"], "role": "funnel"},
      {"name": "Team",       "segment": "Growth teams",      "metric_quota": "uncapped seats",        "price": 24, "fences": ["unlimited workspaces", "scheduled reports", "roles"], "role": "anchor"},
      {"name": "Business",   "segment": "Growth/large",      "metric_quota": "uncapped seats",        "price": 39, "fences": ["advanced permissions", "API access", "priority support"], "role": "expansion"},
      {"name": "Enterprise", "segment": "Enterprise 50+",    "metric_quota": "negotiated + volume bands", "price": null, "fences": ["SSO/SAML", "audit logs", "99.9% SLA", "named CSM"], "role": "capstone"}
    ],
    "fences": [
      {"type": "usage",   "axis": "active editor seats", "rule": "Free capped at 3; paid uncapped"},
      {"type": "feature", "axis": "controls/integrations", "rule": "roles@Team, API@Business, SSO/audit@Enterprise"},
      {"type": "support", "axis": "support/SLA", "rule": "community → priority → CSM+SLA"}
    ],
    "anchor": {"tier": "Team", "price": 24, "justification": "at VW OPP, below GG rev-max ($29); largest segment; sets reference"},
    "decoy": "none",
    "addons": [{"name": "Additional environments pack", "price": 10, "unit": "env/mo", "incremental": true}],
    "annual_incentive": {"discount_pct": 17, "framing": "2 months free", "multi_year": "enterprise only"},
    "checklist": "all 14 PASS",
    "notes": "Prices anchored to VW (n=140); margins to be confirmed in Phase 4 against 80% floor."
  }
}
```

---

## 10. Common failure modes (quick reference)

| Symptom | Why it leaks revenue / breaks trust | Fix |
| --- | --- | --- |
| 5+ self-serve tiers | Choice paralysis; signals you don't know your buyer | Collapse to ≤4; let sales handle the long tail |
| "Pro" has more seats but fewer features than "Plus" | Non-monotonic fences; buyers exploit the cheaper tier | Make each tier a strict superset |
| Core feature behind the top tier | Entry segment never activates; funnel dies | Gate expansion/scale, not activation |
| No anchor; flat lineup | Buyers default to cheapest; ARPA collapses | Designate and justify an anchor (usually the middle) |
| Decoy that no one is meant to buy | Trust erosion when noticed; cannibalization risk | Use a real, chosen tier or `decoy: none` |
| Long add-on menu | Tier sprawl in disguise; quoting friction | Promote frequent bundles to tiers; keep add-ons ≤3 |
| Metered overage with no cap | Surprise bills → churn + chargebacks | Add cap/alert/upgrade prompt (Phase 6 instrumentation) |
| Highest public tier is the ceiling | Leaves enterprise WTP on the table | Add a "Contact us" capstone |
| Prices set with no WTP reference | Random pricing; can't defend in Phase 4 | Anchor list prices to the Phase 2 range |

For the full catalog with detectors and gate mapping, see `references/anti-patterns.md`.
For the psychology behind anchoring, decoys, and annual framing, see
`references/pricing-psychology.md`. For modeling each tier against the margin floor and the
≥3 scenarios, proceed to Phase 4 (`references/revenue-modeling.md`).

---

## 11. Phase 3 exit — what to write and what's next

1. Fill the **tier → segment → metric mapping** (§8) and the **anti-pattern checklist** (§7).
2. Write the `packaging` ledger block (see §9 example) with `tiers[]`, `fences[]`, `anchor`,
   `decoy` (or `none`), add-ons, annual incentive, and the checklist result.
3. Run `python scripts/gate_check.py --phase 3`. It blocks exit if `tiers[]` is empty, any
   tier lacks a `segment` or `metric` mapping, `anchor` is unset, or `decoy` is unset.
4. On PASS, hand the tiers and prices to **Phase 4 — Revenue & elasticity modeling**
   (`references/revenue-modeling.md`) to confirm every tier clears the margin floor across
   ≥3 scenarios including a downside.

**Next action is always explicit:** state which tier is the anchor, name the open question
(usually "do all tiers clear the 80% margin floor under the downside scenario?"), and move to
Phase 4.
