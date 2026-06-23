<a name="top"></a>

<div align="center">

<img src="assets/banner.svg" alt="Monetization Architect - Claude Code Skill" width="100%" />

<br/>
<br/>

[![Claude Code Skill](https://img.shields.io/badge/Claude%20Code-Skill-6E56CF?style=for-the-badge&logo=anthropic&logoColor=white)](https://github.com/satishTheLegend/monetization-architect)
[![License: MIT](https://img.shields.io/badge/License-MIT-2ea44f?style=for-the-badge)](https://github.com/satishTheLegend/monetization-architect/blob/main/LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-ff69b4?style=for-the-badge)](https://github.com/satishTheLegend/monetization-architect/pulls)
[![Domain: Pricing & GTM](https://img.shields.io/badge/Domain-Pricing%20%26%20GTM-10b981?style=for-the-badge)](https://github.com/satishTheLegend/monetization-architect)

[![Stars](https://img.shields.io/github/stars/satishTheLegend/monetization-architect?style=flat-square)](https://github.com/satishTheLegend/monetization-architect/stargazers)
[![Forks](https://img.shields.io/github/forks/satishTheLegend/monetization-architect?style=flat-square)](https://github.com/satishTheLegend/monetization-architect/network/members)
[![Issues](https://img.shields.io/github/issues/satishTheLegend/monetization-architect?style=flat-square)](https://github.com/satishTheLegend/monetization-architect/issues)
[![Last Commit](https://img.shields.io/github/last-commit/satishTheLegend/monetization-architect?style=flat-square)](https://github.com/satishTheLegend/monetization-architect/commits)

<br/>

[![⭐ Star this repo](https://img.shields.io/badge/⭐%20Star%20this%20repo-2ea44f?style=for-the-badge)](https://github.com/satishTheLegend/monetization-architect/stargazers)
[![🍴 Fork](https://img.shields.io/badge/🍴%20Fork-1f6feb?style=for-the-badge)](https://github.com/satishTheLegend/monetization-architect/fork)
[![🐛 Report a bug](https://img.shields.io/badge/🐛%20Report%20a%20bug-d73a49?style=for-the-badge)](https://github.com/satishTheLegend/monetization-architect/issues/new)

<br/>

**[Purpose](#-purpose) · [What it does](#-what-it-does) · [Installation](#-installation) · [How it works](#-how-it-works) · [Usage](#-usage-examples) · [Structure](#️-skill-structure) · [Contributing](#-contributing)**

</div>

---

## 🎯 Purpose

Most "pricing" tools are one-shot generators: you ask a question, they hand back a Good-Better-Best table, and walk away. But real monetization is a multi-phase, evidence-driven **system** — pick the right value metric, segment by willingness-to-pay, design tiers and fences, model revenue and elasticity, then execute a **safe, reversible** live price change.

**Monetization Architect** carries the work from discovery all the way through a tracked, rollback-able rollout and a post-change readout. It leads hard on the part everyone fears and no other skill covers: the **live price migration** — grandfathering, cohort rollout, comms templates, churn guardrails, and a pre-frozen rollback trigger — then reconciles actuals against the model so founders stop leaving money on the table *and* stop breaking trust with botched increases.

It is built for **founders, monetization/GTM leads, and PMs** at SaaS and usage-based startups who are setting initial pricing, repackaging, or running a price increase.

---

## ✨ What it does

- **Stateful, end-to-end system** — discovery → WTP study → tiers → revenue model → live migration → reconciliation. Not a one-shot tier table.
- **Scored value-metric discovery** — enumerates ≥3 candidate metrics and scores each on alignment, predictability, scalability, and ease-of-understanding before choosing one *with rationale*.
- **Real WTP study scaffolding** — designs a methodologically valid Van Westendorp + Gabor-Granger study (correct four questions, GG price ladder, sample sizing) and ships executable analysis scripts, not just method names.
- **Tier & fence architecture** — Good-Better-Best or usage tiers with coherent fences, anchor/decoy logic, add-ons, and annual incentives, screened against a packaging anti-pattern checklist (including the ≤4-tier rule).
- **Revenue & elasticity modeling** — runs ≥3 scenarios (price × adoption × churn, including a downside) against a declared **margin floor** before any change ships.
- **Safe live price-migration playbook** — grandfathering rules, cohort schedule, comms templates, named churn/downgrade guardrails with numeric thresholds, and an explicit, pre-frozen **rollback trigger**. A hard gate blocks any live change that lacks one.
- **Instrumentation & post-change reconciliation** — defines the metrics to watch, emits the actuals CSV schema, then reconciles modeled-vs-actual and returns a verdict: hold, adjust, or rollback.
- **File-backed ledger** — every decision persists to `workspace/monetization-ledger.md` so gates are deterministic and the work survives across turns and pricing cycles.

---

## 📋 Metadata

| Field | Value |
| --- | --- |
| **Skill name** | `monetization-architect` |
| **Command** | `/monetization-architect` |
| **Type** | Stateful monetization lifecycle orchestrator |
| **Format** | Claude Code Skill (`SKILL.md` + references + Python scripts) |
| **License** | MIT |

---

## 📦 Installation

Clone into your Claude Code skills directory. Either the user-level location (available in every project) or the project-level location works.

**User-level (global):**

```bash
git clone https://github.com/satishTheLegend/monetization-architect.git ~/.claude/skills/monetization-architect
```

**Project-level (this repo only):**

```bash
git clone https://github.com/satishTheLegend/monetization-architect.git .claude/skills/monetization-architect
```

**As a git submodule** (keeps the skill versioned inside your project):

```bash
git submodule add https://github.com/satishTheLegend/monetization-architect.git .claude/skills/monetization-architect
git submodule update --init --recursive
```

Restart Claude Code (or reload skills) and the skill will be available as `/monetization-architect`.

---

## 🚀 How it works

The skill **auto-activates** — you do not need to invoke it explicitly. Claude Code loads it the moment your message touches pricing or packaging.

**Activation triggers include:**

- `pricing strategy`, `pricing tiers`, `packaging`, `how should I price`, `set my price`, `what should I charge`
- `price increase`, `repricing`, `repackage`, `value metric`, `willingness to pay`, `Van Westendorp`, `Gabor-Granger`
- `freemium`, `free trial`, `usage-based pricing`, `seat-based`, `monetization`, `ARPA`, `expansion revenue`

Once active, it runs a **phase-gated lifecycle**. Each phase has an entry gate and an exit gate, and `scripts/gate_check.py` blocks advancement until the required ledger fields exist:

```text
Intake → Value Metric → Segmentation+WTP → Tiers+Fences → Revenue Model
       → Migration Plan → Instrumentation → Reconcile → (loop to next cycle)
```

Two rules are non-negotiable: it **always engages for any live price change** so a rollback trigger and churn guardrails exist *before* the change ships, and it **never claims to read your billing system** — it ingests only user-supplied actuals and labels them as such.

---

## 💡 Usage examples

### Setting initial pricing for a new SaaS

> "I'm launching a project-management SaaS for small agencies. How should I price it?"

Rather than handing back a bare tier table, the skill runs **intake** (business model, costs, margin floor, goal), then **scores ≥3 candidate value metrics** (e.g. seats vs. active projects vs. managed budget) and picks one with a written rationale. It designs a Van Westendorp + Gabor-Granger WTP study with sample sizing, builds **Good-Better-Best tiers with coherent fences and anchor logic**, and models ≥3 revenue scenarios against your margin floor — all persisted to the ledger.

### Running a safe price increase on an existing base

> "We want to raise prices 20% across our existing customers next quarter."

The skill **refuses to design the increase without guardrails**. It produces a **grandfathering policy**, a **cohort rollout schedule**, **comms templates** per affected cohort, named **churn and downgrade guardrails with numeric thresholds**, and a **pre-frozen rollback trigger** (condition + metric + threshold + window + owner). Phase 5's hard gate blocks the plan from shipping until all of these exist.

### Reconciling actuals after a rollout

> "Here's the billing CSV from the first 30 days after our price change — did it work?"

The skill ingests your **user-supplied actuals**, reconciles them **modeled-vs-actual per metric** against the *frozen* thresholds (never revised ones), and returns an explicit verdict — **hold, adjust, or rollback** — plus a `learnings` block carried into the next pricing cycle.

---

## 🗂️ Skill structure

```text
monetization-architect/
├── SKILL.md                          # Skill definition, activation, phase-gated lifecycle
├── README.md
├── assets/
│   └── banner.svg
├── references/
│   ├── state-and-ledger.md           # Ledger schema, artifact paths, gate contracts
│   ├── intake.md                     # Intake, business-model taxonomy, margin capture
│   ├── value-metrics.md              # Scoring rubric, metric catalog, anti-patterns
│   ├── wtp-methods.md                # Van Westendorp / Gabor-Granger, sample sizing
│   ├── packaging-architecture.md     # Tiers, fences, anchor/decoy, add-ons
│   ├── pricing-psychology.md         # Anchoring, charm, framing, decoy + cautions
│   ├── revenue-modeling.md           # Scenario/elasticity structure, margin-floor checks
│   ├── price-migration.md            # Grandfathering, cohorts, comms, rollback playbook
│   ├── instrumentation.md            # Metric defs, alert thresholds, actuals CSV schema
│   ├── reconciliation.md             # Modeled-vs-actual method, verdict decision tree
│   ├── saas-benchmarks.md            # Conversion/churn/expansion/discount benchmarks
│   └── anti-patterns.md              # Monetization mistakes mapped to gates
├── scripts/
│   ├── gate_check.py                 # Enforces phase entry/exit gates
│   ├── van_westendorp.py             # VW price points + acceptable range from CSV
│   ├── gabor_granger.py              # Demand curve + revenue-maximizing price
│   ├── revenue_model.py              # price × adoption × churn scenario table
│   ├── migration_planner.py          # Cohort grandfathering schedule from customer CSV
│   └── reconcile.py                  # Modeled-vs-actual reconciliation
└── evals/
    └── evals.json                    # Behavioral evaluations
```

---

## 🤝 Contributing

Contributions are welcome. If you have a sharper WTP method, a better migration template, a packaging anti-pattern worth detecting, or a benchmark refresh:

1. Fork the repo
2. Create a feature branch (`git checkout -b feature/your-improvement`)
3. Commit your changes (`git commit -m 'Add your improvement'`)
4. Push the branch (`git push origin feature/your-improvement`)
5. Open a [Pull Request](https://github.com/satishTheLegend/monetization-architect/pulls)

Bug reports and ideas are equally valued — open an [issue](https://github.com/satishTheLegend/monetization-architect/issues/new).

---

## ⭐ Show your support

If this skill helped you price with confidence, please consider starring the repo — it helps others discover it.

[![⭐ Star this repo](https://img.shields.io/badge/⭐%20Star%20this%20repo-2ea44f?style=for-the-badge)](https://github.com/satishTheLegend/monetization-architect/stargazers)

---

## 📄 License

Released under the **MIT License**. See [LICENSE](https://github.com/satishTheLegend/monetization-architect/blob/main/LICENSE) for details.

---

<div align="center">

Made with 💜 for the Claude Code community

[⬆ Back to top](#top)

</div>
