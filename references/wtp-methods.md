# WTP Methods — Willingness-to-Pay Study Design, Analysis & Proxies

Reference for **Phase 2 (Segmentation & WTP study design)**. Load this the moment you enter
Phase 2. It owns the contracts for `scripts/van_westendorp.py` and `scripts/gabor_granger.py`,
the survey instruments you hand to the user, sample-sizing rules, proxy methods for when no
survey is feasible, and the analysis walkthrough that turns a CSV into the `wtp` ledger block.

**Governing rule (from SKILL.md golden rules 3 and 4):** use the methodologically correct
question wording, never mislabel a method, and always justify sample size. If you cannot run a
real study, you MUST declare a labeled `proxy` with an honest evidence-quality grade — never
fabricate WTP numbers and present them as measured.

**Phase 2 exit gate (must be true before Phase 3):** a valid instrument (correct VW 4 questions
OR a GG price ladder, ideally both), a sample-size justification, AND either a path to collected
data OR an explicit `proxy {method, evidence_quality}` declaration. `gate_check.py --phase 2`
reads `wtp.method`, `wtp.instrument`, `wtp.sample`, and one of `wtp.results | wtp.proxy`.

---

## 1. Method selector (decision table)

Pick the method by what you can collect, not by what is fanciest. Most B2B pricing work uses VW
+ GG together on the same panel; conjoint and proxies are fallbacks.

| Method | What it answers | Data you must collect | Min usable n (per segment) | Effort | Use when… | Don't use when… |
| --- | --- | --- | --- | --- | --- | --- |
| **Interviews (qual)** | The *language* of value, which metric resonates, rough price reactions | 8–15 structured calls per segment | n/a (qual, saturation ~8–12) | Med | Early; you don't yet know the value metric or the price *range* | You need a defensible point price |
| **Van Westendorp (PSM)** | Acceptable price *range* + a sweet-spot anchor | 4 open price points per respondent | 40 (rough), 75+ (decent), 150+ (segment-level) | Low–Med | You have a metric and need a credible range fast | The product is genuinely novel and respondents can't price it |
| **Gabor-Granger** | Demand curve + **revenue-maximizing price** at specific points | yes/no buy decision at a shown price ladder | 30 per price point shown, or 100+ total randomized | Med | You have 4–7 candidate prices and want the revenue-optimal one | You have no plausible price candidates yet (run VW first) |
| **Conjoint-lite (max-diff / bundle ranking)** | *Relative* value of features → packaging & fences | forced trade-off rankings over feature bundles | 150+ (conjoint is data-hungry) | High | Feature/tier trade-offs dominate (Phase 3 fence design) | You only need a single product price |
| **Competitor / market proxy** | A defensible *anchor*, not true WTP | published competitor pricing, win/loss notes | n/a | Low | No survey is feasible and you need a starting anchor | You can run even a 40-person VW (prefer the real study) |
| **Usage / value-equivalence proxy** | WTP implied by the dollar value the product creates | customer-reported time/cost saved, ROI math | 5–10 ROI cases | Med | The product has a quantifiable, attributable ROI | The value is diffuse or unattributable |

**Default recommendation:** run **VW for the range, then GG anchored on that range** for the
revenue-optimal point. VW alone gives a range with no demand weighting; GG alone needs candidate
prices VW provides. Together they are the de facto SaaS standard and feed both scripts.

**Sequencing rule:** never run GG before you have a price range. Use VW (or competitor proxy) to
set the GG ladder bounds, otherwise the ladder is arbitrary and the "optimum" is an artifact of
the points you happened to choose.

---

## 2. Van Westendorp Price Sensitivity Meter — instrument contract

### 2.1 The exact four questions (do not paraphrase the intent)

Show the respondent the product (or the specific tier/feature set being priced) **first**, then
ask, in this order, with a free-numeric or laddered-price answer for each:

1. **Too cheap** — "At what price would this be so low that you would question its quality / feel
   something must be wrong with it?"
2. **Cheap / bargain** — "At what price would you consider this a *bargain* — a great buy for the
   money?"
3. **Expensive** — "At what price would you start to consider this *expensive* — you'd have to
   think about it but might still buy?"
4. **Too expensive** — "At what price is this *so expensive* that you would not consider buying
   it?"

**Wording discipline (golden rule 3):** "too cheap" is about *quality suspicion*, not "cheapest
I'd pay." "Cheap" is *bargain/good-value*. "Expensive" is *give-pause-but-possible*. "Too
expensive" is *hard no*. Mislabeling these (e.g. asking "lowest you'd pay" for "too cheap")
silently corrupts every output point. If a competitor's instrument does this, flag it.

### 2.2 Response design

- **Format:** free numeric entry is most accurate but produces messy data; a **price ladder**
  (e.g. $0, $5, $10 … up to ~2× your guessed ceiling) is easier to clean and recommended for
  self-serve surveys. Match the ladder granularity to your real billing increments.
- **Anchoring control:** present the questions in the fixed order above (too-cheap → too-
  expensive). Do NOT randomize VW order — the cumulative logic depends on the ascending sense of
  the four concepts.
- **Per-respondent validity (monotonicity):** a valid respondent must satisfy
  `too_cheap ≤ cheap ≤ expensive ≤ too_expensive`. Rows violating this are confused or
  inattentive and are **dropped** by the script (reported in `dropped_non_monotonic`). Expect to
  lose 5–20%; if you lose >30%, the instrument or panel is broken — fix and re-field.

### 2.3 The four output points + the range (definitions matched to the script)

`scripts/van_westendorp.py` builds cumulative curves and finds intersections:

| Point | Full name | Intersection of curves | Interpretation |
| --- | --- | --- | --- |
| **PMC** | Point of Marginal Cheapness | "too cheap" vs "expensive" | Lower bound: below this, quality doubts cost you more buyers than the low price wins |
| **PME** | Point of Marginal Expensiveness | "cheap/bargain" vs "too expensive" | Upper bound: above this, "too expensive" rejections dominate |
| **OPP** | Optimal Price Point | "too cheap" vs "too expensive" | Price minimizing total *resistance* (equal numbers find it too cheap and too expensive) |
| **IDP** | Indifference Price Point | "cheap/bargain" vs "expensive" | The "normal/expected" price; where equal numbers call it cheap vs expensive — a sane anchor |
| **RAP** | Range of Acceptable Pricing | the band **PMC → PME** | The defensible price corridor; pick the final number inside this band using GG + margin |

**How to read it:** RAP is the corridor; OPP is the resistance-minimizing center; IDP is the
market's "fair" anchor. WTP studies give you a **range, not a single price** — never report only
OPP as "the price." Hand the RAP to Gabor-Granger to find the revenue-optimal point inside it,
then check that point against the margin floor (Phase 4).

### 2.4 CSV schema → `van_westendorp.py`

Write collected responses to `workspace/wtp_raw.csv`. One row per respondent. Currency-agnostic
numbers (no `$`, no commas).

```
too_cheap,cheap,expensive,too_expensive
8,15,40,60
5,12,35,55
10,20,45,70
```

Optional `segment` column to run the analysis per segment (`--segment-col segment`). Run:

```
python scripts/van_westendorp.py --in workspace/wtp_raw.csv --out workspace/vw_result.json
# optional curve: --plot workspace/vw_curves.png  (no-ops with a message if matplotlib absent)
```

Output JSON (representative of a full ~129-respondent survey, not the 3-row excerpt above; write the
key numbers into the `wtp.results` ledger block). The exact keys/shape are what the script emits —
note `currency` is the literal string `"unspecified"` (the script is currency-agnostic; record the
real currency yourself in the ledger):

```json
{
  "n": 118, "dropped_non_monotonic": 11,
  "PMC": 18.0, "PME": 49.0, "OPP": 29.0, "IDP": 34.0,
  "RAP": [18.0, 49.0], "currency": "unspecified"
}
```

---

## 3. Gabor-Granger — instrument contract

### 3.1 The question

For a single respondent shown price **P**: "At **$P** per [value-metric unit / month], would you
buy [this product/tier]? (Yes / No)." Optionally iterate: if Yes, show a higher price; if No,
show a lower one — but the **simplest, least-biased design is to randomly assign one price per
respondent** from the ladder and ask once. Iterative laddering inflates acceptance via commitment
bias; single-shot randomized is cleaner and is what the script assumes.

### 3.2 Ladder design

- **Bounds:** anchor the ladder on the VW **RAP** (or competitor band). Span roughly
  `0.6 × PMC` to `1.5 × PME` so you bracket the optimum on both sides.
- **Points:** 4–7 price points. Use real, charm-or-round prices you'd actually charge ($19, $29,
  $49, $79, $99), not arbitrary increments — the result is only as meaningful as the points.
- **Randomize** which price each respondent sees; balance assignment so each price gets ~equal n.

### 3.3 Outputs (matched to the script)

`scripts/gabor_granger.py` aggregates by price and computes:

- **Acceptance rate** at each price = yes / total shown that price.
- **Demand index** = acceptance rate (proportional to expected buyers).
- **Expected revenue index** = `price × acceptance_rate` (relative; not absolute revenue).
- **Revenue-maximizing price** = the price with the highest expected-revenue index (argmax).

Acceptance should be **monotonically non-increasing** as price rises. If it isn't, you have noise
or too-small per-price n — the script flags non-monotonic acceptance; widen n or smooth before
trusting the optimum.

### 3.4 CSV schemas → `gabor_granger.py`

**Per-respondent form** (`gg_raw.csv`): one row per respondent, the price they were shown and
their yes/no (1/0):

```
price,yes
19,1
29,1
49,0
79,0
```

**Aggregated form** (if you only have tallies):

```
price,n_yes,n_total
19,84,100
29,71,100
49,46,100
79,22,100
99,9,100
```

Run:

```
python scripts/gabor_granger.py --in workspace/gg_raw.csv --out workspace/gg_result.json
# optional: --plot workspace/gg_curves.png
```

Output JSON (excerpt → `wtp.results`):

```json
{
  "n": 500,
  "points": [
    {"price": 19, "acceptance": 0.84, "rev_index": 15.96},
    {"price": 29, "acceptance": 0.71, "rev_index": 20.59},
    {"price": 49, "acceptance": 0.46, "rev_index": 22.54},
    {"price": 79, "acceptance": 0.22, "rev_index": 17.38},
    {"price": 99, "acceptance": 0.09, "rev_index": 8.91}
  ],
  "revenue_max_price": 49,
  "monotonic": true
}
```

**Reconcile VW + GG:** the GG `revenue_max_price` should sit inside the VW `RAP`. If GG's optimum
is *above* PME, demand is more elastic than the range suggested — trust GG's revenue logic but
note the tension in the ledger. If it's *below* PMC, you may be leaving money on the table; widen
the ladder upward and re-field. The committed price is the GG optimum clamped to RAP, then passed
to Phase 4 margin checks.

---

## 4. Conjoint-lite (feature/bundle trade-off)

When the question is "which features belong in which tier" rather than "what's the one price,"
run a lightweight trade-off study instead of full conjoint (which needs 150+ respondents and a
design matrix).

- **Max-diff lite:** show sets of 4 features; ask "most valuable" and "least valuable" in each
  set. Tally net scores. Top-scoring features anchor the **Better/Best** tiers; low-scoring ones
  are commodity (Good-tier or table-stakes). Feeds Phase 3 fence design directly.
- **Bundle ranking:** present 3–4 candidate bundles at indicative prices; ask respondents to rank
  by purchase intent. The winning bundle informs the default/anchor tier.
- **Output:** a ranked feature-value list → packaging-architecture.md fences. Note in the ledger
  that this is `method: conjoint_lite` with the feature scores, not a price study.

Conjoint-lite informs *packaging*, not the price level — still run VW/GG (or a proxy) for the
price itself.

---

## 5. Sample sizing — rules of thumb and warnings

WTP studies are about *direction and range*, not p<0.05 significance. Use these floors and label
confidence honestly (golden rule 4).

| n (per segment you'll act on) | Confidence label for the ledger | What you may do |
| --- | --- | --- |
| < 30 | **very low** — directional only | Treat as interview-grade; do not commit a price on this alone; pair with a proxy |
| 30–74 | **low** | Use the *range*, not a point; widen guardrails in Phase 5 |
| 75–149 | **moderate** | Defensible range; OPP/IDP usable as anchors |
| 150–299 | **good** | Segment-level analysis becomes credible |
| 300+ | **high** | Reliable per-segment optima; standard for a major repricing |

**Critical warnings to surface:**

- **Pooled vs segment-level.** A pooled n of 120 across 3 segments is really ~40/segment — often
  too thin to price segments differently. State whether numbers are pooled or per-segment. If the
  user can only get pooled data, price one tier structure and use fences (not separate prices)
  to capture segment differences.
- **GG per-price n.** With 5 ladder points and n=100 total, each price has only ~20 respondents
  → noisy acceptance, unstable optimum. Want ≥30 per price point shown.
- **Source bias.** Surveying only current customers measures retention WTP, not acquisition WTP;
  surveying only churned/free users understates it. Note the panel composition in `wtp.sample`.
- **Survey overstatement.** Stated WTP typically overstates real WTP by 10–30% (hypothetical
  bias). Treat the GG optimum as a *ceiling-leaning* estimate; the conservative Phase 4 downside
  scenario should price below it.

Always write `wtp.sample = {n, per_segment, source, fielded_window, confidence}` into the ledger.

---

## 6. Proxy methods (when no survey is feasible)

If a real study can't be run in the available time/budget, you MUST still produce a *labeled*
proxy with an explicit evidence-quality grade — never present a guess as measured WTP (golden
rule 13). Write `wtp.proxy = {method, evidence_quality, inputs, derived_range}`.

| Proxy method | How to derive a range | Evidence quality | Caveat |
| --- | --- | --- | --- |
| **Competitor anchoring** | Collect 4–6 comparable products' published prices; position relative to the closest substitute by value delta | **low–moderate** | Their prices reflect *their* costs/segments, not your WTP; list prices ≠ realized prices (discounts) |
| **Value-equivalence / ROI** | Estimate the dollar value the product creates per period (time saved × loaded rate, revenue lifted, cost avoided); price at a defensible share (commonly 10–25%) of created value | **moderate** (if ROI is attributable & verified) | Garbage in if ROI is self-reported or diffuse; verify with 5–10 real cases |
| **Win/loss analysis** | Parse closed-won vs closed-lost by quoted price to find the price band where win-rate holds | **moderate–good** (your own realized data) | Confounded by sales skill, segment mix, discount latitude |
| **Existing-customer behavior** | Current ARPA, discount depth, upgrade/downgrade points, plan distribution | **good** (real money, but only for current model) | Tells you about the *current* price, not the headroom of a new one |
| **Smoke test / fake-door** | Run a real pricing page at candidate prices; measure click/checkout intent | **good** (revealed, not stated) | Needs traffic; intent ≠ payment unless you actually charge |

**Honesty rule:** in the ledger and in user-facing output, label every proxy-derived number with
its method and grade (e.g. "range $25–$45, *competitor-anchored proxy, low-moderate confidence —
not a study*"). Downstream Phase 5 guardrails must be **stricter** when WTP rests on a proxy than
on a 300-respondent study; note this in `change_risk_class`.

---

## 7. Analysis walkthrough — CSV to ledger

1. **Collect & clean.** Export survey responses to `workspace/wtp_raw.csv` (VW) and/or
   `workspace/gg_raw.csv` (GG) using the schemas in §2.4 and §3.4. Strip currency symbols and
   thousands separators; ensure one row per respondent.
2. **Run VW.** `python scripts/van_westendorp.py --in workspace/wtp_raw.csv --out
   workspace/vw_result.json`. Read `n`, `dropped_non_monotonic`, PMC/PME/OPP/IDP, RAP. If
   `dropped_non_monotonic / n > 0.30`, stop and re-field — the instrument is suspect.
3. **Set the GG ladder** from RAP (§3.2) and field GG; run `python scripts/gabor_granger.py --in
   workspace/gg_raw.csv --out workspace/gg_result.json`. Read `revenue_max_price` and the demand
   curve; confirm `monotonic: true`.
4. **Reconcile** (§3.4): the committed price candidate = GG optimum clamped into the VW RAP. If
   they conflict, document why and lean conservative.
5. **Write the ledger.** Populate the `wtp` block (template in §8). Include the confidence label
   from §5. If you used a proxy instead, write `wtp.proxy` per §6 and leave `wtp.results` null.
6. **Hand off to Phase 3/4.** The price *range* and anchor go to packaging-architecture.md (tier
   anchoring); the committed candidate price goes to revenue-modeling.md for the margin-floor and
   ≥3-scenario check. WTP gives the range; the *final* committed price is decided in Phase 4, not
   here.

---

## 8. `wtp` ledger block template

Write this to `workspace/monetization-ledger.md` at Phase 2 exit (schema owned by
`references/state-and-ledger.md`; `gate_check.py --phase 2` checks the starred fields).

```yaml
wtp:
  method: van_westendorp+gabor_granger   # * one of: interviews | van_westendorp | gabor_granger | conjoint_lite | proxy (or combos)
  instrument:                            # * the fielded questions / ladder
    vw_questions: [too_cheap, cheap, expensive, too_expensive]
    gg_ladder: [19, 29, 49, 79, 99]
  sample:                                # *
    n: 500
    per_segment: {smb: 300, mid: 200}
    source: "current trial users + cold panel"
    fielded_window: "2026-05-01..2026-05-21"
    confidence: moderate                 # very_low | low | moderate | good | high (per §5)
  results:                               # * one of results | proxy required
    vw: {PMC: 18.0, PME: 49.0, OPP: 29.0, IDP: 34.0, RAP: [18.0, 49.0], dropped_non_monotonic: 11}
    gg: {revenue_max_price: 49, monotonic: true}
    committed_price_candidate: 49        # GG optimum clamped to RAP -> Phase 4
    currency: USD
  proxy: null                            # * OR, if no study: {method: competitor_anchoring, evidence_quality: low, derived_range: [25,45]}
  notes: "Stated WTP likely overstates by ~15%; downside scenario prices at $39."
```

---

## 9. Worked example — small VW + GG study

**Context:** a self-serve SaaS (project tool), value metric = active seats, surveying 118 SMB
trial users. Currency USD, per-seat/month.

**VW raw (excerpt of `wtp_raw.csv`):**

```
too_cheap,cheap,expensive,too_expensive
4,9,22,35
6,12,25,40
3,8,20,32
8,15,30,45
```

**VW result:** `n=118, dropped_non_monotonic=9 (7.6% — healthy)`, PMC=$11, PME=$28, OPP=$17,
IDP=$19, **RAP = $11–$28.**

→ Range is $11–$28; "fair" anchor (IDP) ≈ $19; resistance-minimizing (OPP) ≈ $17.

**GG ladder** set from RAP, bracketed: $9, $15, $19, $25, $29. Single-shot randomized,
n≈100/price.

**GG result:**

| price | acceptance | rev_index (price×acc) |
| --- | --- | --- |
| $9 | 0.79 | 7.11 |
| $15 | 0.66 | 9.90 |
| $19 | 0.54 | 10.26 |
| $25 | 0.33 | 8.25 |
| $29 | 0.20 | 5.80 |

`monotonic: true`, **revenue_max_price = $19** (rev_index peaks at $19).

**Reconciliation:** GG optimum ($19) sits inside RAP ($11–$28) and equals the VW IDP anchor —
strong agreement. **Committed price candidate = $19/seat/mo**, confidence *moderate* (n=118,
SMB-only, stated-WTP caveat).

**Ledger note + hand-off:** "Commit $19/seat as the Better-tier anchor. Stated WTP likely high
by ~15%; Phase 4 downside scenario should test $15. Per-segment n too thin to price mid-market
separately — capture mid-market via fences/add-ons, not a separate price." Hand RAP and the $19
anchor to packaging-architecture.md; hand $19 (and the $15 downside) to revenue-modeling.md for
the ≥3-scenario margin-floor check.

---

## 10. Method anti-patterns (flag and fix)

| Anti-pattern | Why it corrupts the study | Fix |
| --- | --- | --- |
| Mislabeling VW questions ("lowest you'd pay" for *too cheap*) | Silently shifts every output point | Use the exact §2.1 wording; verify the four concepts |
| Randomizing VW question order | Breaks the ascending cumulative logic | Fixed order too-cheap → too-expensive |
| GG ladder pulled from thin air | "Optimum" is an artifact of arbitrary points | Anchor the ladder on VW RAP / competitor band |
| Iterative GG laddering | Commitment bias inflates acceptance | Single-shot randomized one price per respondent |
| Reporting OPP as "the price" | WTP yields a *range*, not a point | Report RAP + use GG to choose within it; confirm vs margin |
| Pooling segments then pricing them differently | Per-segment n is too thin to support it | State pooled vs per-segment; use fences if n is thin |
| Presenting proxy numbers as measured WTP | Fabrication risk; misleads downstream gates | Label `proxy` with method + evidence grade; tighten guardrails |
| Surveying only current customers for an acquisition price | Measures retention WTP, not new-buyer WTP | Match panel to the decision (acquisition vs retention) |
| Ignoring monotonicity drops | Confused respondents poison the curves | Drop non-monotonic rows; if >30% dropped, re-field |
| Treating stated WTP as real WTP | Hypothetical bias overstates 10–30% | Price the downside scenario below the GG optimum |

---

**Next action after Phase 2:** with the committed price range + anchor and the labeled confidence
in the ledger, proceed to Phase 3 (load `references/packaging-architecture.md`) to design tiers
and fences around the metric and range — then run `gate_check.py --phase 2` to confirm the exit
gate before advancing.
