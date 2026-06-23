# Pricing Psychology — Tactics, Mechanisms, and Cautions

> **Loaded during Phase 3 (Tier & fence architecture).** This file governs how
> behavioral-pricing tactics are applied to a packaging design. It is the
> *advisory* companion to `packaging-architecture.md` (which owns the structural
> tier/fence work). Every tactic here is paired with its **mechanism** (why it
> works), its **caution** (how it backfires), and a **recommended-context** rule.
>
> **Golden rule #15 is in force the moment you open this file:** never apply a
> psychological tactic (decoy, charm, anchoring stunt) *without* noting its
> trust- and cannibalization-risk in the response and, where it changes the tier
> structure, in the `packaging.psychology_notes` ledger field. Tactics that lift
> conversion but raise churn or erode trust are **net-negative** and must be
> flagged, not silently shipped.

---

## 0. The governing principle: durable revenue beats a conversion spike

Pricing psychology is real and measurable, but almost every tactic trades on a
small information asymmetry between you and the buyer. That asymmetry has a
half-life. The questions to ask before applying *any* tactic:

1. **Does it survive scrutiny?** If a sophisticated buyer (or a journalist, or a
   competitor's sales rep) reverse-engineers the tactic, does it look like smart
   packaging or like a trick? Anchoring with a real enterprise tier survives.
   A decoy tier that exists only to make another look good does not.
2. **Does it survive repetition?** Self-serve SaaS buyers see your pricing page
   many times and compare across vendors. One-shot retail tactics (charm pricing,
   doorbuster anchors) decay fast in a relationship-based, renewing business.
3. **Does it move the metric you actually care about?** Optimize for **LTV and
   net revenue retention**, not first-touch conversion. A tactic that converts a
   poor-fit customer who churns in month 2 is a loss after CAC.

> **Decision default:** when a tactic raises conversion but you cannot show it is
> LTV-neutral-or-positive, treat it as **off** until proven. The burden of proof
> is on the tactic.

---

## 1. Master quick-reference table

`Risk` is the trust/churn/regulatory downside. `Lift` is the typical direction
of effect on the chosen success metric (directional, not a benchmark). `Default`
is the recommended posture for a renewing B2B/SaaS context unless the row says
otherwise.

| Tactic | Mechanism (one line) | Primary lift | Risk | Good contexts | Default |
| --- | --- | --- | --- | --- | --- |
| **Anchoring** | First number seen frames all later judgments | Higher mid-tier take rate; higher willingness to consider top tier | Low *if* anchor is a real tier; high if fabricated | All; especially 3-tier GBB | ON (with a real anchor) |
| **Center-stage / middle-option bias** | Buyers gravitate to the middle of a set | Steers volume to your target margin tier | Low | 3-tier GBB | ON |
| **Decoy (asymmetric dominance)** | A dominated option makes a target look superior | Shifts choice toward target tier | High (manipulative if decoy is non-viable) | Rare; only if decoy is a genuinely sold plan | OFF by default |
| **Charm / odd pricing ($X9, $X.99)** | Left-digit effect makes price feel lower | Marginal conversion lift in self-serve, low-consideration | Medium (signals "consumer/cheap"; weak in enterprise) | Low-ASP self-serve, prosumer | Conditional |
| **Prestige / round pricing ($500, not $499)** | Round numbers signal quality and confidence | Higher perceived quality; faster enterprise close | Low | Enterprise, premium, services | ON for premium/enterprise |
| **Framing (per-unit / per-day / per-seat)** | Smaller denominator feels cheaper | Reduces sticker shock | Low–Medium (deceptive if it hides the real bill) | Any, when honest total is also shown | Conditional |
| **Annual-vs-monthly framing** | Monthly-equivalent display + discount nudges to annual | Better cash flow, lower churn | Low (if both prices shown) | Subscription | ON |
| **Bundling** | One price for a set raises perceived value, hides component cost | Higher ARPA, simpler decision | Medium (cannibalizes add-on revenue; obscures value) | When components are complements | Conditional |
| **Unbundling / à la carte** | Pay only for what you use; lowers entry price | Lower entry friction, expansion path | Medium (decision fatigue, nickel-and-dime feel) | Usage-based, platforms | Conditional |
| **Reference pricing ("was $X, now $Y")** | A higher reference makes the price feel like a deal | Conversion lift | High (regulated; FTC/EU rules on fictitious "was" prices) | Time-boxed, genuine promotions only | OFF unless reference is real |
| **Loss aversion (in increases)** | Losses loom ~2x larger than gains; framing a change as avoiding loss or preserving a benefit | Smoother increases | High (manipulative if it manufactures fake scarcity) | Price increases, grandfather sunsets | Conditional — handle via `price-migration.md` |
| **Scarcity / urgency (limited seats, deadline)** | Fear of missing out accelerates decisions | Faster close | High (false scarcity is fraud; erodes trust on repeat) | Genuine cohort/launch limits only | OFF unless real |
| **Price endings signaling tier ($9 vs $10 vs $12)** | Endings carry brand connotations | Positioning, not lift | Low | Aligning price to brand tier | Conditional |

> **How to read "Default":** ON = apply unless a specific reason not to. OFF =
> do not apply unless a specific, logged reason to. Conditional = depends on the
> context rule in that tactic's section below; you must state which case applies.

---

## 2. Tactics in depth

Each tactic: **mechanism → evidence basis → how to apply → caution → context
rule → ledger note (if any).**

### 2.1 Anchoring

- **Mechanism.** The first price a buyer encounters becomes the reference point
  against which every other price is judged (Tversky & Kahneman, anchoring &
  adjustment). A visible high tier raises the *range* of acceptable prices and
  makes the middle tier feel reasonable.
- **How to apply (legitimately).**
  - Put a **real, sellable high/enterprise tier** at the top of the page (or
    left-most in a left-to-right reading culture, since the eye anchors on the
    first item). It does not have to be the volume driver — it has to be real.
  - Let the high tier's price set the frame for the target (usually middle) tier.
  - In sales-led motions, open the conversation with the higher-value package
    before discussing the entry package.
- **Caution.** Anchoring with a tier that does not exist, that you would never
  actually deliver, or that is priced absurdly to manipulate is a **decoy**, not
  an anchor — see 2.3. A fabricated anchor that buyers detect erodes trust in
  every other number on the page.
- **Context rule.** ON in essentially all packaging. The anchor tier should be
  the one mapped to your highest-value segment in the tier-to-segment map.
- **Ledger note.** Record the anchor tier in `packaging.anchor` (already a
  required field) and, if its existence is partly motivated by anchoring,
  note that in `packaging.psychology_notes`.

### 2.2 Center-stage / middle-option bias

- **Mechanism.** When shown a set of options, buyers disproportionately choose
  the middle one — a compromise effect (avoid the "cheap" extreme and the
  "expensive" extreme). In a 3-tier set this is the single strongest legitimate
  steering tool.
- **How to apply.** Design tiers so your **target-margin tier is the middle of
  three**, visually highlighted ("Most popular" / recommended badge — only if
  it is, in fact, the most popular, or you have a defensible reason). Two tiers
  give buyers no compromise option; five+ tiers dilute the effect and induce
  choice overload (see anti-patterns: too many tiers).
- **Caution.** A "Most popular" label that is false is a reference-pricing-class
  deception. Use "Recommended for [segment]" if you cannot truthfully say
  "most popular."
- **Context rule.** ON for any Good-Better-Best design. Three tiers is the
  sweet spot precisely because it activates this effect.

### 2.3 Decoy effect (asymmetric dominance)

- **Mechanism.** Adding a third option that is *dominated* by (strictly worse on
  every axis than) a target option makes the target look superior and pulls
  choice toward it. The classic Economist example: print-only $125, web-only
  $59, print+web $125 — the print-only "decoy" exists only to make print+web
  look like a steal.
- **Why it is OFF by default here.** A decoy is an option you do not actually
  want anyone to buy and that delivers poor value at its price. In a renewing
  relationship business, three failure modes apply:
  1. **Someone buys the decoy.** Now you have a customer on a deliberately bad
     plan, primed to churn — a direct LTV loss.
  2. **Buyers reverse-engineer it.** SaaS buyers comparison-shop; a transparently
     manipulative tier signals that the whole pricing page is adversarial.
  3. **It crowds out a real tier** you could have used to serve a segment.
- **When a "decoy-shaped" tier is legitimate.** If the dominated-looking tier is
  a **genuinely sold, fairly-priced plan** that some real segment chooses (e.g.
  a stripped legacy plan, a compliance-only SKU), it is not a decoy — it is just
  a tier. The test: *would you be comfortable if a customer bought it and stayed?*
  If yes, it is a real tier; if you would feel you tricked them, it is a decoy.
- **Caution / context rule.** OFF by default. If you propose anything
  decoy-shaped, you MUST: (a) confirm it is a real, fairly-priced, sellable plan,
  (b) state the segment it serves, and (c) log it in `packaging.psychology_notes`
  with the trust rationale. Never recommend a non-viable decoy.

### 2.4 Charm / odd pricing ($29, $99, $9.99)

- **Mechanism.** The left-digit effect: buyers encode $29.99 closer to "$29" than
  to "$30" because they truncate rather than round. Prices ending in 9 also carry
  a learned "this is a deal / consumer price" association.
- **How to apply.** Use $9/$29/$49/$99-style endings in **low-ASP, self-serve,
  low-consideration** contexts (prosumer tools, individual plans) where the buyer
  decides fast and price sensitivity is high.
- **Caution.**
  - In **enterprise / high-consideration** deals, charm pricing signals
    "consumer-grade" and can *undercut* perceived quality. $50,000 reads as more
    serious and trustworthy than $49,999.
  - Charm effects are weak and noisy; do not over-invest. They are a tiebreaker,
    not a strategy.
- **Context rule.** Conditional — ON for low-ASP self-serve; OFF for
  enterprise/premium (use prestige pricing instead).

### 2.5 Prestige / round-number pricing

- **Mechanism.** Round numbers ($500, $2,000, $50,000) are processed more fluently
  and signal confidence and quality; they read as "considered" rather than
  "optimized to squeeze a sale." For premium and enterprise buyers, fluency and
  confidence reduce perceived risk.
- **How to apply.** Use round numbers for premium tiers, enterprise contracts,
  and services. Pair with value justification, not discount framing.
- **Caution.** Round pricing leaves a little conversion on the table in
  price-sensitive self-serve — that is the intended trade for positioning.
- **Context rule.** ON for premium/enterprise/services; OFF for low-ASP
  self-serve.

### 2.6 Framing: per-unit, per-day, per-seat

- **Mechanism.** A smaller denominator reduces sticker shock ("$1/day" feels far
  cheaper than "$365/year") even when the total is identical. This is the
  "pennies-a-day" effect.
- **How to apply (honestly).** You may *display* a smaller-unit figure for
  comprehension — but the **actual billed amount and cadence must be shown with
  equal or greater prominence**. "$12/user/month" is fine when the buyer can see
  the seat count and the resulting total.
- **Caution.** Framing crosses into deception when the smaller unit *hides the
  real bill*: advertising "$1/day" while billing $400 annually up-front with no
  clear total is a dark pattern and, in many jurisdictions, an unfair commercial
  practice. The honest total must never be harder to find than the framed unit.
- **Context rule.** Conditional — ON when the true total and cadence are equally
  visible; OFF when the framing is the only price shown.

### 2.7 Annual-vs-monthly framing

- **Mechanism.** Showing the **monthly-equivalent of the annual plan** alongside
  the true monthly plan ("$20/mo billed annually" vs "$25/mo billed monthly")
  makes the annual commitment feel cheap per month while securing a year of cash
  and lower churn.
- **How to apply.** Default the toggle to annual; show the monthly equivalent of
  annual as the headline number with the billing cadence in clear secondary text;
  show the savings explicitly ("Save 2 months").
- **Caution.** Both the monthly and annual *total* must be visible. Do not
  present the annual monthly-equivalent as if it were the monthly-billed price.
- **Context rule.** ON for subscription. Discount depth is a *modeling* decision,
  not a psychology one — set it in Phase 4 against the margin floor and the
  cash-flow/churn trade-off in `revenue-modeling.md`. Typical annual discounts
  run ~10–20% (two months free); larger discounts trade margin for cash and can
  signal weak monthly value.

### 2.8 Bundling vs unbundling

- **Mechanism.**
  - *Bundling* raises perceived value (the whole feels worth more than the parts)
    and simplifies the decision, but it **obscures the value of components** and
    can cannibalize stand-alone add-on revenue.
  - *Unbundling* lowers the entry price and creates an expansion path, but adds
    decision fatigue and a "nickel-and-dime" feel if overdone.
- **How to apply.** Bundle **complements** that are almost always used together
  and whose individual value is hard to assess (e.g. support + SLA + onboarding).
  Unbundle **independent, high-variance-usage** items (extra storage, premium
  add-ons, overage) so light users are not subsidizing heavy ones.
- **Caution.** Bundling to *hide* a weak component (so buyers cannot tell they are
  paying for something low-value) is the deceptive case. Mixed bundling (offer
  both the bundle and the components) usually maximizes total revenue but adds
  page complexity — weigh against choice overload.
- **Context rule.** Conditional; decide per item using the complement vs
  independent test. Cross-reference `packaging-architecture.md` §add-ons.

### 2.9 Reference pricing ("was $X, now $Y")

- **Mechanism.** A higher reference price makes the current price feel like a
  gain. Strong conversion lever in retail.
- **Why it is OFF by default and high-risk.** Fictitious or perpetual "was"
  prices are **regulated**:
  - **US:** FTC guidance on deceptive pricing prohibits former-price claims
    unless the item was offered in good faith at that price for a reasonable
    period.
  - **EU/UK:** the Unfair Commercial Practices framework and price-indication
    rules (and the EU Omnibus Directive) require a genuine prior price —
    typically the lowest price applied in the 30 days before the reduction.
- **How to apply (if at all).** Only with a **genuine, time-boxed** prior price
  that was actually charged. Never a permanent "was" price, never a fabricated
  list price you never sold at.
- **Context rule.** OFF unless the reference is real and the promotion is
  time-boxed. In recurring SaaS this is rarely worth the regulatory and trust
  risk; prefer honest tier anchoring (2.1) instead.

### 2.10 Loss aversion (in price changes)

- **Mechanism.** Losses loom roughly twice as large as equivalent gains
  (prospect theory). In pricing, this cuts both ways: a price increase is felt
  as a loss (drives churn), and framing can soften it ("lock in your current
  rate before the change," "keep your grandfathered plan").
- **How to apply (honestly).** When communicating an increase, frame the
  *preserved benefit* truthfully — grandfathering, advance-notice window, a
  one-time lock-in offer that genuinely exists. This reduces the felt loss
  without manufacturing pressure.
- **Caution.** Loss-aversion framing tips into manipulation when it manufactures
  **false scarcity or urgency** ("only 3 days to lock in!" when there is no real
  deadline). That is the scarcity dark pattern (2.11).
- **Context rule.** Conditional, and **this case is owned by Phase 5** — increase
  comms, grandfathering, and the loss-aversion framing of an increase are
  designed in `price-migration.md`, under the rollback/guardrail gate. Do not
  design increase psychology here in Phase 3.

### 2.11 Scarcity / urgency

- **Mechanism.** Fear of missing out accelerates decisions and reduces
  deliberation.
- **Why it is OFF by default.** In a renewing business the same buyer sees your
  funnel repeatedly; manufactured urgency that proves false ("limited spots" that
  never run out, a countdown that resets) is the most trust-corrosive of the dark
  patterns and is increasingly **regulated** (FTC dark-pattern enforcement; EU
  consumer rules on fake countdowns and false stock claims).
- **When legitimate.** Genuine, finite constraints only: a real founding-customer
  cohort with a real cap, a real launch window, true inventory limits.
- **Context rule.** OFF unless the scarcity is real and verifiable. Never fabricate.

---

## 3. Context decision table — when NOT to use psychological tactics

Map your buyer/context to the posture. When a row says **suppress**, prefer
transparent, value-based pricing over the tactic even at a conversion cost.

| Context | Anchoring | Center-stage | Decoy | Charm | Prestige | Scarcity/urgency | Reference "was/now" |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Self-serve, low-ASP, prosumer | Use | Use | Avoid | Use | Avoid | Real only | Real only |
| Mid-market SaaS | Use | Use | Avoid | Tiebreaker | Mixed | Real only | Avoid |
| **Enterprise / sales-led** | Use (real tier) | N/A (negotiated) | **Suppress** | **Suppress** | **Use** | **Suppress** | **Suppress** |
| **Regulated** (fintech, health, gov) | Use | Use | **Suppress** | Caution | Use | **Suppress** | **Suppress** |
| **Trust-sensitive / mission-driven / dev tools** | Use (real tier) | Use | **Suppress** | Caution | Use | **Suppress** | **Suppress** |
| **Existing customers / price increase** | N/A | N/A | **Suppress** | N/A | N/A | **Suppress** | **Suppress** — handle in Phase 5 |

**General suppression triggers (any one ⇒ default the manipulative tactics OFF):**

- The buyer is **sophisticated and comparison-shops** (enterprise procurement,
  developers, other PMs).
- The category is **trust-sensitive** (security, finance, healthcare, anything
  where the buyer is buying *reliability*).
- The change touches **existing customers** — loss aversion and scarcity against
  your own base is the fastest way to manufacture churn.
- There is **regulatory exposure** (reference pricing, fake scarcity, hidden
  totals are actively enforced in the US and EU/UK).

---

## 4. Ethics & durability guardrail (the net-negative test)

Before shipping any tactic, run it through this three-question filter. If it
fails any one, flag it as net-negative and recommend the transparent alternative.

1. **Transparency test.** If the buyer fully understood the tactic, would they
   still feel fairly treated? (Anchoring with a real tier: yes. Fake "was" price:
   no.)
2. **Repetition test.** Does the tactic still work — and still feel fair — the
   tenth time this buyer or a comparison-shopper sees it? (Center-stage: yes.
   Resetting countdown timer: no.)
3. **LTV test.** Is the tactic LTV-neutral-or-positive, accounting for the
   customers it converts who are a poor fit and churn fast? If you cannot show
   it, treat conversion lift as suspect.

**Tactics that fail the filter are net-negative even if they lift first-touch
conversion.** Document the flag in the response and, where relevant, in
`packaging.psychology_notes`.

> **Dark-pattern hard line (never recommend, regardless of context):**
> fabricated reference/"was" prices · false scarcity or stock claims · resetting
> or fake countdown timers · hidden mandatory fees revealed only at checkout
> (drip pricing) · framing that conceals the true total/cadence · "decoy" tiers
> you would never honor · auto-renewal traps with obscured cancellation. These
> are not aggressive tactics — they are deceptive practices with regulatory
> exposure (FTC, EU UCPD/Omnibus, UK CMA) and direct churn cost.

---

## 5. Worked example — applying psychology to a 3-tier SaaS design

**Setup.** Mid-market B2B analytics SaaS. Value metric: tracked data sources.
Three tiers already structured in `packaging-architecture.md`:

| Tier | Price (annual, /mo equiv) | Target segment |
| --- | --- | --- |
| Starter | $49/mo | Solo / very small teams |
| **Growth** | $199/mo | Mid-market (target margin tier) |
| Enterprise | "Contact us" / ~$1,500/mo | Large orgs |

**Psychology layer applied:**

1. **Anchoring (ON):** Enterprise is a *real* sold tier and sits at the top of
   the page so it frames the range. Growth at $199 reads as reasonable against a
   ~$1,500 anchor. Logged: `anchor = Enterprise`.
2. **Center-stage (ON):** Growth is the visual middle, badged "Recommended for
   growing teams" (truthful — it is the modal plan), steering volume to the
   target-margin tier.
3. **Decoy (OFF):** No dominated tier introduced. Starter is a genuinely useful
   plan for solo users, not a decoy — it passes the "comfortable if they stay"
   test.
4. **Charm vs prestige (mixed, deliberate):** Starter and Growth use $49/$199
   (light charm — acceptable at mid-ASP self-serve). Enterprise uses round
   "Contact us"/negotiated round numbers (prestige — appropriate for sales-led).
5. **Annual framing (ON):** Toggle defaults to annual; "$199/mo billed annually"
   headline with the true monthly ($239/mo billed monthly) shown beside it and
   "Save 2 months" called out. Both totals visible — passes the framing honesty
   test.
6. **Bundling (conditional):** Support + onboarding bundled into Growth and
   Enterprise (complements, hard to value separately). Extra data-source packs
   unbundled as overage (independent, high-variance usage).
7. **Scarcity / reference pricing (OFF):** None used — renewing relationship
   business, sophisticated buyers; the regulatory and trust risk is not worth a
   marginal conversion bump.

**`packaging.psychology_notes` ledger entry:**

```
psychology_notes: |
  Anchor = Enterprise (real, sold tier; sets range for Growth).
  Center-stage = Growth, badged "Recommended" (truthful, modal plan).
  No decoy. Annual framing shows both /mo-equiv and true monthly + total.
  Charm pricing on self-serve tiers; prestige/round on Enterprise.
  Scarcity & reference pricing intentionally OFF (trust-sensitive, sophisticated buyers).
  All tactics pass transparency/repetition/LTV filter.
```

---

## 6. Phase-3 psychology checklist (advisory; feeds the packaging gate)

Run before declaring Phase 3 complete. Each item is pass/flag, not pass/fail —
a flag must be surfaced to the user and logged, not silently resolved.

- [ ] **Anchor is a real tier**, not a fabricated number. (Fail ⇒ it is a decoy.)
- [ ] **No more than the structurally-justified tiers** (psychology does not
      justify a 5th tier; see anti-patterns: too many tiers / choice overload).
- [ ] **Any decoy-shaped tier** is confirmed genuinely sellable and segment-mapped,
      or removed.
- [ ] **Charm vs prestige** matches the buyer context (self-serve vs enterprise).
- [ ] **Every framed/per-unit price** shows the true total and cadence with equal
      prominence.
- [ ] **Annual framing** shows both monthly-equivalent and true monthly + savings.
- [ ] **No dark patterns** present (false scarcity, fictitious reference price,
      hidden fees, drip pricing, decoy you would not honor).
- [ ] **Increase-related psychology deferred to Phase 5** (loss-aversion framing of
      an increase belongs in `price-migration.md`, under the rollback gate).
- [ ] **Every applied tactic passes the transparency/repetition/LTV filter**; any
      that does not is flagged as net-negative.
- [ ] **`packaging.psychology_notes` written** to the ledger.

---

## 7. Composition & hand-offs

- **Structure (which tiers, which fences, which add-ons)** is owned by
  `packaging-architecture.md`. This file only governs the *psychological framing*
  of an already-sound structure. Never use psychology to paper over an incoherent
  tier or fence design.
- **Anchoring vs decoy boundary** is also discussed in
  `packaging-architecture.md` §anchor/decoy; this file is the authority on the
  ethics line between them.
- **Discount depth and annual-incentive economics** are a Phase-4 *modeling*
  decision (`revenue-modeling.md`), not a psychology decision — set discounts
  against the margin floor, not against the conversion lift alone.
- **All increase/migration psychology** (loss aversion, grandfather framing,
  comms tone, any legitimate cohort scarcity) is owned by Phase 5
  (`price-migration.md`) and is subject to the rollback/guardrail hard gate.
- **Detector entries** for the manipulative failure modes (decoy that erodes
  trust, hidden totals) live in `anti-patterns.md`.
