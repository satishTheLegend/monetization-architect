#!/usr/bin/env python3
# migration_planner.py — cohort grandfathering / rollout schedule generator.
#
# PURPOSE
#   Turn a customer CSV into a staged cohort rollout plan for a live price change:
#   assign each customer to a cohort, a rollout date, a grandfather-until date, and
#   a hold-out flag. Emits cohorts.csv + a summary JSON (counts, holdout size, MRR
#   impacted). Nudges grandfathering: REFUSES (non-zero exit) when a strategy would
#   touch existing customers with --grandfather-months 0 unless --force is set
#   (encodes golden rule 9; --force still requires a logged override in the ledger).
#
# USAGE
#   python3 migration_planner.py --customers workspace/customers.csv \
#       --strategy at_renewal --grandfather-months 12 --cohorts 3 \
#       --holdout-pct 0.10 [--start-date 2026-09-01] \
#       [--out workspace/cohorts.csv] [--summary workspace/cohort_summary.json]
#
#   customers.csv columns:
#       customer_id,plan,mrr,tenure_months,contract_end,segment
#       (contract_end is ISO YYYY-MM-DD; used for at_renewal scheduling)
#
#   --strategy: at_renewal | immediate | new_only
#       new_only   -> existing customers are untouched (grandfathered indefinitely)
#       immediate  -> all existing customers move on the rollout date
#       at_renewal -> each customer moves on/after its contract_end
#
# OUTPUT
#   cohorts.csv: customer_id, cohort, rollout_date, grandfather_until, is_holdout
#   summary JSON: per-cohort counts + MRR, holdout size, total MRR impacted.
#   Exit 0 success; 2 input error; 3 grandfathering nudge (no --force).
#
# METHOD: sort by risk inputs (ascending tenure & MRR first => lowest-risk cohorts
#   roll out earliest), slice into K cohorts, stagger rollout dates ~30 days apart,
#   randomly* mark a holdout share. *Deterministic hash-based holdout so runs are
#   reproducible without a seed and without network/credentials.
#
# SAFETY: local files only; no network/credentials; non-destructive (writes only
#   --out / --summary). No live system is modified — this only produces a plan.

import argparse
import csv
import hashlib
import json
import sys
from datetime import date, datetime, timedelta

VALID_STRATEGIES = ("at_renewal", "immediate", "new_only")


def parse_date(s, default=None):
    s = (s or "").strip()
    if not s:
        return default
    for fmt in ("%Y-%m-%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return default


def load_customers(path):
    rows = []
    try:
        with open(path, newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            if reader.fieldnames is None:
                raise ValueError("empty CSV (no header row)")
            if "customer_id" not in reader.fieldnames:
                raise ValueError("missing required column 'customer_id'")
            for raw in reader:
                cid = (raw.get("customer_id") or "").strip()
                if not cid:
                    continue
                try:
                    mrr = float(raw.get("mrr") or 0)
                except ValueError:
                    mrr = 0.0
                try:
                    tenure = float(raw.get("tenure_months") or 0)
                except ValueError:
                    tenure = 0.0
                rows.append({
                    "customer_id": cid,
                    "plan": (raw.get("plan") or "").strip(),
                    "mrr": mrr,
                    "tenure_months": tenure,
                    "contract_end": parse_date(raw.get("contract_end")),
                    "segment": (raw.get("segment") or "").strip(),
                })
    except FileNotFoundError:
        raise ValueError("customers file not found: %s" % path)
    return rows


def is_holdout(customer_id, holdout_pct):
    if holdout_pct <= 0:
        return False
    h = hashlib.sha256(customer_id.encode("utf-8")).hexdigest()
    bucket = int(h[:8], 16) / 0xFFFFFFFF  # deterministic [0,1)
    return bucket < holdout_pct


def assign(customers, strategy, cohorts_k, grandfather_months, holdout_pct,
           start_date):
    # Lowest-risk first: low tenure churns less on increase? In practice high-MRR /
    # long-tenure accounts are highest risk -> roll out to low-MRR, low-tenure first.
    ordered = sorted(customers, key=lambda c: (c["mrr"], c["tenure_months"],
                                               c["customer_id"]))
    n = len(ordered)
    per = max(1, -(-n // cohorts_k)) if cohorts_k > 0 else n  # ceil division
    results = []
    for idx, c in enumerate(ordered):
        cohort_num = min(cohorts_k, idx // per + 1) if cohorts_k > 0 else 1
        base_rollout = start_date + timedelta(days=30 * (cohort_num - 1))

        if strategy == "new_only":
            rollout = None  # existing customers untouched
            gf_until = "indefinite"
        elif strategy == "immediate":
            rollout = base_rollout
            gf_until = ""
        else:  # at_renewal
            renew = c["contract_end"] or base_rollout
            rollout = max(renew, base_rollout)
            gf_until = ""

        if grandfather_months and rollout is not None and strategy != "new_only":
            gf_until = (rollout + timedelta(days=int(30 * grandfather_months))).isoformat()

        holdout = is_holdout(c["customer_id"], holdout_pct)
        results.append({
            "customer_id": c["customer_id"],
            "cohort": "C%d" % cohort_num if strategy != "new_only" else "grandfathered",
            "rollout_date": rollout.isoformat() if isinstance(rollout, date) else (rollout or ""),
            "grandfather_until": gf_until,
            "is_holdout": "1" if holdout else "0",
            "_mrr": c["mrr"],
        })
    return results


def summarize(results, strategy):
    by_cohort = {}
    total_mrr = 0.0
    holdout_count = 0
    impacted = 0
    for r in results:
        co = r["cohort"]
        slot = by_cohort.setdefault(co, {"count": 0, "mrr": 0.0, "holdout": 0})
        slot["count"] += 1
        slot["mrr"] += r["_mrr"]
        if r["is_holdout"] == "1":
            slot["holdout"] += 1
            holdout_count += 1
        if co != "grandfathered":
            total_mrr += r["_mrr"]
            impacted += 1
    return {
        "strategy": strategy,
        "total_customers": len(results),
        "total_impacted": impacted,
        "total_mrr_impacted": round(total_mrr, 2),
        "holdout_count": holdout_count,
        "holdout_pct_actual": round(holdout_count / len(results), 4) if results else 0,
        "by_cohort": {
            co: {"count": v["count"], "mrr": round(v["mrr"], 2), "holdout": v["holdout"]}
            for co, v in sorted(by_cohort.items())
        },
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="Migration cohort/rollout planner (stdlib only)")
    ap.add_argument("--customers", required=True, help="customers CSV")
    ap.add_argument("--strategy", required=True, choices=VALID_STRATEGIES)
    ap.add_argument("--grandfather-months", dest="grandfather_months", type=int, default=0,
                    help="months existing customers keep the old price")
    ap.add_argument("--cohorts", type=int, default=3, help="number of rollout cohorts")
    ap.add_argument("--holdout-pct", dest="holdout_pct", type=float, default=0.0,
                    help="fraction held out for measurement, e.g. 0.10")
    ap.add_argument("--start-date", dest="start_date",
                    help="rollout start (YYYY-MM-DD); default today")
    ap.add_argument("--out", help="write cohorts to this CSV path")
    ap.add_argument("--summary", help="write summary JSON to this path")
    ap.add_argument("--force", action="store_true",
                    help="proceed even if a live change has 0 grandfather months "
                         "(still requires a logged ledger override)")
    args = ap.parse_args(argv)

    if not 0 <= args.holdout_pct < 1:
        sys.stderr.write("error: --holdout-pct must be in [0,1)\n")
        return 2
    if args.cohorts < 1:
        sys.stderr.write("error: --cohorts must be >= 1\n")
        return 2

    touches_existing = args.strategy in ("at_renewal", "immediate")
    if touches_existing and args.grandfather_months == 0 and not args.force:
        sys.stderr.write(
            "error: strategy '%s' changes prices for EXISTING customers but "
            "--grandfather-months is 0. Golden rule 9 requires offering "
            "grandfathering. Set --grandfather-months > 0, or pass --force AND "
            "log an explicit override (with an owner) in the ledger.\n" % args.strategy
        )
        return 3

    try:
        customers = load_customers(args.customers)
    except ValueError as e:
        sys.stderr.write("error: %s\n" % e)
        return 2
    if not customers:
        sys.stderr.write("error: no usable customer rows in %s\n" % args.customers)
        return 2

    start_date = parse_date(args.start_date, default=date.today())
    results = assign(customers, args.strategy, args.cohorts,
                     args.grandfather_months, args.holdout_pct, start_date)
    summary = summarize(results, args.strategy)

    out_fields = ["customer_id", "cohort", "rollout_date", "grandfather_until", "is_holdout"]
    if args.out:
        with open(args.out, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=out_fields)
            w.writeheader()
            for r in results:
                w.writerow({k: r[k] for k in out_fields})
        sys.stderr.write("[migration_planner] wrote %s (%d rows)\n" % (args.out, len(results)))
    else:
        w = csv.DictWriter(sys.stdout, fieldnames=out_fields)
        w.writeheader()
        for r in results:
            w.writerow({k: r[k] for k in out_fields})

    text = json.dumps(summary, indent=2)
    if args.summary:
        with open(args.summary, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        sys.stderr.write("[migration_planner] wrote %s\n" % args.summary)
    sys.stderr.write(text + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
