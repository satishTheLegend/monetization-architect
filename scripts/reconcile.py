#!/usr/bin/env python3
# reconcile.py — post-change reconciliation of actuals vs. the committed model.
#
# PURPOSE
#   Join user-supplied post-change actuals to the COMMITTED scenario and the FROZEN
#   guardrail / rollback thresholds in the ledger, compute modeled-vs-actual per
#   metric, and emit a DETERMINISTIC verdict (hold | adjust | rollback). The skill
#   never reads billing; it ingests only the actuals CSV the user provides and
#   labels every actual as user-supplied (invariants I5/I6).
#
# USAGE
#   python3 reconcile.py --actuals workspace/actuals.csv --ledger workspace/ledger.json \
#       [--out workspace/reconciliation.json]
#
#   actuals.csv schema (from references/instrumentation.md), one row per customer:
#       customer_id,cohort,plan_before,plan_after,mrr_before,mrr_after,status,event_date
#       status in: active | canceled | downgraded | upgraded | unchanged
#
# OUTPUT
#   reconciliation.json + a stdout table: per metric {modeled, actual, variance,
#   breach}. Overall verdict:
#     rollback : the rollback_trigger metric breaches its FROZEN threshold
#     adjust   : a guardrail breaches but the rollback trigger does not
#     hold     : nothing breaches a frozen threshold
#   Exit 0 always (the verdict is the signal); 2 on input error.
#
# METHOD (pure stdlib): aggregate actuals into churn / downgrade / arpa, compare to
#   the committed scenario's modeled values and the frozen thresholds using each
#   threshold's comparator. Comparisons use FROZEN values only (I4).
#
# SAFETY: reads local CSV + ledger only; writes only --out. No network/credentials.

import argparse
import csv
import json
import sys

REQUIRED_COLS = ["customer_id", "status"]
# Canonical churn statuses (instrumentation.md §4.1). Voluntary cancels are counted
# from any of these; "churned" is accepted as a legacy alias.
CHURN_STATES = {"canceled", "cancelled", "churned"}
COMPARATORS = {
    "gt": lambda a, t: a > t,
    "lt": lambda a, t: a < t,
    "gte": lambda a, t: a >= t,
    "lte": lambda a, t: a <= t,
}


def load_actuals(path):
    rows = []
    try:
        with open(path, newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            if reader.fieldnames is None:
                raise ValueError("empty CSV (no header row)")
            missing = [c for c in REQUIRED_COLS if c not in reader.fieldnames]
            if missing:
                raise ValueError("missing required column(s): %s" % ", ".join(missing))
            for raw in reader:
                cid = (raw.get("customer_id") or "").strip()
                if not cid:
                    continue
                def num(key):
                    try:
                        return float(raw.get(key) or 0)
                    except ValueError:
                        return 0.0
                rows.append({
                    "customer_id": cid,
                    "cohort": (raw.get("cohort") or "").strip(),
                    "status": (raw.get("status") or "").strip().lower(),
                    "mrr_before": num("mrr_before"),
                    "mrr_after": num("mrr_after"),
                })
    except FileNotFoundError:
        raise ValueError("actuals file not found: %s" % path)
    return rows


def load_ledger(path):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except FileNotFoundError:
        raise ValueError("ledger file not found: %s" % path)
    except json.JSONDecodeError as e:
        raise ValueError("ledger is not valid JSON: %s" % e)
    if not isinstance(data, dict):
        raise ValueError("ledger JSON must be an object keyed by block name")
    return data


def aggregate(rows):
    n = len(rows)
    if n == 0:
        return {}
    churned = sum(1 for r in rows if r["status"] in CHURN_STATES)
    downgraded = sum(1 for r in rows if r["status"] == "downgraded")
    active_after = [r for r in rows if r["status"] not in CHURN_STATES]
    arpa_after = (sum(r["mrr_after"] for r in active_after) / len(active_after)
                  if active_after else 0.0)
    arpa_after_annual = round(arpa_after * 12.0, 2)
    return {
        "n": n,
        "gross_voluntary_churn": round(churned / n, 4),
        "downgrade_rate": round(downgraded / n, 4),
        "arpa": arpa_after_annual,
        "arpa_monthly": round(arpa_after, 2),
    }


def committed_scenario(ledger):
    model = ledger.get("model", {})
    name = model.get("committed")
    for s in model.get("scenarios", []):
        if isinstance(s, dict) and s.get("name") == name:
            return s
    return {}


def modeled_value(metric, committed, ledger):
    """Best-effort modeled baseline for a metric from the committed scenario /
    guardrail baselines."""
    m = metric.lower()
    if "churn" in m and "churn" in committed:
        return committed.get("churn")
    if "arpa" in m and "arpa" in committed:
        return committed.get("arpa")
    # fall back to a guardrail baseline if present
    for g in ledger.get("migration", {}).get("guardrails", []):
        if isinstance(g, dict) and g.get("metric") == metric and "baseline" in g:
            return g.get("baseline")
    return None


def reconcile(actual_agg, ledger):
    committed = committed_scenario(ledger)
    migration = ledger.get("migration", {})
    guardrails = [g for g in migration.get("guardrails", []) if isinstance(g, dict)]
    rollback = migration.get("rollback_trigger", {}) or {}

    per_metric = []
    breached_guardrail = False
    rollback_breached = False
    notes = []

    # Evaluate each frozen guardrail against the actuals.
    for g in guardrails:
        metric = g.get("metric")
        thr = g.get("threshold")
        comp = COMPARATORS.get(g.get("comparator", "gt"))
        actual = actual_agg.get(metric)
        modeled = modeled_value(metric, committed, ledger)
        if actual is None:
            notes.append("guardrail metric '%s' not derivable from actuals" % metric)
            breach = None
        elif comp is None or not isinstance(thr, (int, float)):
            notes.append("guardrail '%s' has an invalid comparator/threshold" % metric)
            breach = None
        else:
            breach = bool(comp(actual, thr))
            if breach:
                breached_guardrail = True
        per_metric.append({
            "metric": metric,
            "kind": "guardrail",
            "modeled": modeled,
            "actual": actual,
            "frozen_threshold": thr,
            "comparator": g.get("comparator"),
            "variance": (round(actual - modeled, 4)
                         if isinstance(actual, (int, float)) and isinstance(modeled, (int, float))
                         else None),
            "breach": breach,
            "source": "user_supplied",
        })

    # Evaluate the frozen rollback trigger.
    rb_metric = rollback.get("metric")
    rb_thr = rollback.get("threshold")
    rb_comp = COMPARATORS.get(rollback.get("comparator", "gt"))
    if rb_metric:
        actual = actual_agg.get(rb_metric)
        modeled = modeled_value(rb_metric, committed, ledger)
        if actual is None:
            notes.append("rollback metric '%s' not derivable from actuals" % rb_metric)
            breach = None
        elif rb_comp is None or not isinstance(rb_thr, (int, float)):
            notes.append("rollback trigger has an invalid comparator/threshold")
            breach = None
        else:
            breach = bool(rb_comp(actual, rb_thr))
            if breach:
                rollback_breached = True
        per_metric.append({
            "metric": rb_metric,
            "kind": "rollback_trigger",
            "modeled": modeled,
            "actual": actual,
            "frozen_threshold": rb_thr,
            "comparator": rollback.get("comparator"),
            "variance": (round(actual - modeled, 4)
                         if isinstance(actual, (int, float)) and isinstance(modeled, (int, float))
                         else None),
            "breach": breach,
            "source": "user_supplied",
        })

    # Deterministic verdict.
    if rollback_breached:
        verdict = "rollback"
        rationale = ("Rollback trigger metric '%s' breached its frozen threshold "
                     "%s (%s). Execute the rollback playbook." %
                     (rb_metric, rb_thr, rollback.get("comparator")))
    elif breached_guardrail:
        verdict = "adjust"
        rationale = ("A guardrail breached but the frozen rollback trigger did not. "
                     "Adjust (e.g. slow rollout, extend grandfathering) and re-measure.")
    else:
        verdict = "hold"
        rationale = "No frozen guardrail or rollback threshold breached. Hold the change."

    return {
        "verdict": verdict,
        "verdict_rationale": rationale,
        "per_metric": per_metric,
        "actual_aggregate": actual_agg,
        "committed_scenario": committed.get("name"),
        "notes": notes,
        "source": "user_supplied actuals; skill does not read billing",
    }


def print_table(result):
    cols = ["metric", "kind", "modeled", "actual", "frozen_threshold", "comparator", "breach"]
    rows = result["per_metric"]
    widths = {c: len(c) for c in cols}
    srows = []
    for r in rows:
        sr = {c: ("%s" % r.get(c)) for c in cols}
        for c in cols:
            widths[c] = max(widths[c], len(sr[c]))
        srows.append(sr)
    print("  ".join(c.ljust(widths[c]) for c in cols))
    print("  ".join("-" * widths[c] for c in cols))
    for sr in srows:
        print("  ".join(sr[c].ljust(widths[c]) for c in cols))
    print("\nVERDICT: %s" % result["verdict"].upper())
    print(result["verdict_rationale"])


def main(argv=None):
    ap = argparse.ArgumentParser(description="Reconcile actuals vs committed model (stdlib only)")
    ap.add_argument("--actuals", required=True, help="post-change actuals CSV (user-supplied)")
    ap.add_argument("--ledger", required=True, help="ledger.json with committed + frozen thresholds")
    ap.add_argument("--out", help="write reconciliation JSON to this path")
    args = ap.parse_args(argv)

    try:
        rows = load_actuals(args.actuals)
        ledger = load_ledger(args.ledger)
    except ValueError as e:
        sys.stderr.write("error: %s\n" % e)
        return 2
    if not rows:
        sys.stderr.write("error: no usable rows in %s\n" % args.actuals)
        return 2

    actual_agg = aggregate(rows)
    result = reconcile(actual_agg, ledger)
    print_table(result)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(result, fh, indent=2)
            fh.write("\n")
        sys.stderr.write("[reconcile] wrote %s\n" % args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
