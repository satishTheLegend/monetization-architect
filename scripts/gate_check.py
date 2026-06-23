#!/usr/bin/env python3
# gate_check.py — deterministic phase-gate checker (the angle-to-win enforcer).
#
# PURPOSE
#   Read the monetization ledger and verify that the EXIT-GATE fields for a given
#   phase are present, non-empty, correctly typed, and not placeholder. Fail closed
#   (exit 1) otherwise. The Phase 5 hard gate encodes golden rule 7: NO live price
#   change may exit Phase 5 without a fully-populated, FROZEN rollback trigger plus
#   numeric churn AND downgrade guardrails. There is NO --force / bypass for it.
#
#   The gate-field contract here is the implementation of the table in
#   references/state-and-ledger.md (Section 4). If they ever disagree, that file
#   wins and this script is the bug.
#
# USAGE
#   python3 gate_check.py --ledger workspace/ledger.json --phase 5
#   python3 gate_check.py --md workspace/monetization-ledger.md --phase 0
#       (--md parses the fenced ```json blocks, each preceded by a "// <block>"
#        comment or a "## <block>" heading; --ledger reads a single JSON object
#        whose top-level keys are the block names.)
#
# OUTPUT
#   Prints "PASS phase N" or "FAIL phase N" with the list of missing/invalid
#   required fields. Exit code 0 (pass) / 1 (fail) / 2 (input/usage error).
#
# SAFETY: read-only on the ledger; no writes, no network, no credentials.

import argparse
import json
import re
import sys

PLACEHOLDERS = {"", "todo", "tbd", "?", "n/a", "na", "none", "null"}
VALID_GOALS = {"new_price", "repackage", "increase", "new_product", "expansion"}
VALID_RISK = {"low", "medium", "high"}
VALID_COMPARATORS = {"gt", "lt", "gte", "lte"}
ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}([T ]\d{2}:\d{2}(:\d{2})?(Z|[+-]\d{2}:?\d{2})?)?$")


# ---------- loading ----------

def load_ledger_json(path):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ValueError("ledger JSON must be an object keyed by block name")
    return data


def load_ledger_md(path):
    """Parse fenced ```json blocks; key each by the nearest preceding
    '// <name>' comment or '## <name>' heading."""
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    blocks = {}
    current_name = None
    fence = None
    buf = []
    for line in text.splitlines():
        heading = re.match(r"^#{1,6}\s+`?([A-Za-z0-9_]+)`?", line)
        if heading and fence is None:
            current_name = heading.group(1)
        if fence is None:
            m = re.match(r"^```+\s*json\s*$", line.strip(), re.IGNORECASE)
            if m:
                fence = "json"
                buf = []
            continue
        else:
            if line.strip().startswith("```"):
                content = "\n".join(buf)
                name = current_name
                cm = re.match(r"^\s*//\s*([A-Za-z0-9_]+)", content)
                if cm:
                    name = cm.group(1)
                    content = re.sub(r"^\s*//.*\n", "", content, count=1)
                if name:
                    try:
                        blocks[name] = json.loads(content)
                    except json.JSONDecodeError:
                        pass
                fence = None
                buf = []
            else:
                buf.append(line)
    if not blocks:
        raise ValueError("no parseable ```json blocks found in %s" % path)
    return blocks


# ---------- helpers ----------

def is_placeholder(v):
    if v is None:
        return True
    if isinstance(v, str) and v.strip().lower() in PLACEHOLDERS:
        return True
    if isinstance(v, (list, dict)) and len(v) == 0:
        return True
    return False


def get(d, path):
    cur = d
    for key in path.split("."):
        if isinstance(cur, dict) and key in cur:
            cur = cur[key]
        else:
            return None
    return cur


def need_str(ledger, path, errors):
    v = get(ledger, path)
    if is_placeholder(v) or not isinstance(v, str):
        errors.append("%s: missing/empty string" % path)


def need_num(ledger, path, errors, positive=False):
    v = get(ledger, path)
    if not isinstance(v, (int, float)) or isinstance(v, bool):
        errors.append("%s: must be a number" % path)
    elif positive and v <= 0:
        errors.append("%s: must be > 0" % path)


def need_true(ledger, path, errors):
    v = get(ledger, path)
    if v is not True:
        errors.append("%s: must be true" % path)


def need_iso(ledger, path, errors):
    v = get(ledger, path)
    if not isinstance(v, str) or not ISO_RE.match(v.strip()):
        errors.append("%s: must be an ISO8601 date/timestamp" % path)


def need_enum(ledger, path, allowed, errors):
    v = get(ledger, path)
    if not isinstance(v, str) or v not in allowed:
        errors.append("%s: must be one of %s" % (path, sorted(allowed)))


# ---------- per-phase checks ----------

def check_phase_0(L, e):
    need_enum(L, "meta.goal", VALID_GOALS, e)
    goal = get(L, "meta.goal")
    if goal in ("increase", "repackage"):
        need_enum(L, "meta.change_risk_class", VALID_RISK, e)
    need_str(L, "intake.business_model", e)
    segs = get(L, "intake.segments")
    if not isinstance(segs, list) or len(segs) < 1:
        e.append("intake.segments: need >=1 segment")
    if not isinstance(get(L, "intake.current_pricing.has_existing_customers"), bool):
        e.append("intake.current_pricing.has_existing_customers: must be bool")
    need_num(L, "intake.margin_floor", e)
    need_str(L, "intake.margin_floor_confidence", e)


def check_phase_1(L, e):
    cands = get(L, "value_metric.candidates")
    if not isinstance(cands, list) or len(cands) < 3:
        e.append("value_metric.candidates: need >=3 scored candidates")
    else:
        for i, c in enumerate(cands):
            scores = (c or {}).get("scores") if isinstance(c, dict) else None
            if not isinstance(scores, dict) or not all(
                k in scores for k in ("alignment", "predictability",
                                      "scalability", "understandability")):
                e.append("value_metric.candidates[%d]: missing one of the 4 sub-scores" % i)
    chosen = get(L, "value_metric.chosen")
    names = [c.get("name") for c in cands if isinstance(c, dict)] if isinstance(cands, list) else []
    if is_placeholder(chosen) or chosen not in names:
        e.append("value_metric.chosen: must match a candidate name")
    need_str(L, "value_metric.rationale", e)
    need_str(L, "value_metric.confidence", e)


def check_phase_2(L, e):
    method = get(L, "wtp.method")
    if is_placeholder(method) or not isinstance(method, str):
        e.append("wtp.method: missing")
        return
    need_str(L, "wtp.confidence", e)
    if "proxy" in method:
        if is_placeholder(get(L, "wtp.proxy.basis")):
            e.append("wtp.proxy.basis: required for proxy method")
        if is_placeholder(get(L, "wtp.proxy.evidence_quality")):
            e.append("wtp.proxy.evidence_quality: required for proxy method")
        if is_placeholder(get(L, "wtp.proxy.derived_range")):
            e.append("wtp.proxy.derived_range: required for proxy method")
    else:
        need_str(L, "wtp.instrument_ref", e)
        need_num(L, "wtp.sample.target_n", e, positive=True)
        need_str(L, "wtp.sample.justification", e)
        if is_placeholder(get(L, "wtp.results")):
            e.append("wtp.results: required for a non-proxy method")


def check_phase_3(L, e):
    need_str(L, "packaging.pattern", e)
    tiers = get(L, "packaging.tiers")
    if not isinstance(tiers, list) or not (1 <= len(tiers) <= 4):
        e.append("packaging.tiers: need 1-4 tiers (>4 is an anti-pattern)")
    else:
        for i, t in enumerate(tiers):
            if not isinstance(t, dict) or is_placeholder(t.get("target_segment")):
                e.append("packaging.tiers[%d].target_segment: missing" % i)
            if not isinstance(t, dict) or is_placeholder(t.get("value_metric_allowance")):
                e.append("packaging.tiers[%d].value_metric_allowance: missing" % i)
    fences = get(L, "packaging.fences")
    if not isinstance(fences, list) or len(fences) < 1:
        e.append("packaging.fences: need >=1 fence")
    need_str(L, "packaging.anchor", e)
    need_true(L, "packaging.anti_pattern_check.passed", e)


def check_phase_4(L, e):
    scenarios = get(L, "model.scenarios")
    if not isinstance(scenarios, list) or len(scenarios) < 3:
        e.append("model.scenarios: need >=3 scenarios incl. a downside")
    else:
        for i, s in enumerate(scenarios):
            for f in ("arr", "arpa", "gross_margin", "margin_floor_pass"):
                if not isinstance(s, dict) or f not in s:
                    e.append("model.scenarios[%d].%s: missing" % (i, f))
    need_str(L, "model.elasticity.assumption", e)
    committed = get(L, "model.committed")
    names = [s.get("name") for s in scenarios if isinstance(s, dict)] if isinstance(scenarios, list) else []
    if is_placeholder(committed) or committed not in names:
        e.append("model.committed: must match a scenario name")
    need_iso(L, "model.committed_frozen_at", e)
    if get(L, "model.margin_floor_pass") is not True:
        e.append("model.margin_floor_pass: must be true (every tier clears the floor)")
    breaches = get(L, "model.floor_breaches")
    if isinstance(breaches, list) and len(breaches) > 0:
        e.append("model.floor_breaches: must be empty when margin_floor_pass is true")


def check_phase_5(L, e):
    # Hard gate. Golden rule 7 — no bypass.
    gf_applies = get(L, "migration.grandfathering.applies")
    if gf_applies is not True:
        if is_placeholder(get(L, "migration.grandfathering.override.reason")) or \
           is_placeholder(get(L, "migration.grandfathering.override.owner")):
            e.append("migration.grandfathering: applies!=true requires override "
                     "with both reason and owner")
    need_enum(L, "migration.strategy", {"at_renewal", "immediate", "new_only"}, e)
    need_str(L, "migration.cohorts_ref", e)
    if is_placeholder(get(L, "migration.cohort_summary")):
        e.append("migration.cohort_summary: missing")

    comms = get(L, "migration.comms")
    if not isinstance(comms, list) or len(comms) < 1:
        e.append("migration.comms: need >=1 comms template per affected cohort")
    else:
        for i, c in enumerate(comms):
            if not isinstance(c, dict) or c.get("required_elements_checked") is not True:
                e.append("migration.comms[%d].required_elements_checked: must be true" % i)

    guardrails = get(L, "migration.guardrails")
    has_churn = has_downgrade = False
    if not isinstance(guardrails, list) or len(guardrails) < 2:
        e.append("migration.guardrails: need both a churn AND a downgrade guardrail")
    else:
        for i, g in enumerate(guardrails):
            if not isinstance(g, dict):
                continue
            metric = (g.get("metric") or "").lower()
            thr = g.get("threshold")
            if not isinstance(thr, (int, float)) or isinstance(thr, bool):
                e.append("migration.guardrails[%d].threshold: must be numeric" % i)
            wd = g.get("window_days")
            if not isinstance(wd, (int, float)) or isinstance(wd, bool) or wd <= 0:
                e.append("migration.guardrails[%d].window_days: must be > 0" % i)
            if "churn" in metric:
                has_churn = True
            if "downgrade" in metric:
                has_downgrade = True
        if not has_churn:
            e.append("migration.guardrails: missing a churn metric")
        if not has_downgrade:
            e.append("migration.guardrails: missing a downgrade metric")

    # The load-bearing frozen rollback trigger.
    rt = "migration.rollback_trigger"
    need_str(L, rt + ".condition", e)
    need_str(L, rt + ".metric", e)
    need_num(L, rt + ".threshold", e)
    need_enum(L, rt + ".comparator", VALID_COMPARATORS, e)
    need_num(L, rt + ".window_days", e, positive=True)
    need_str(L, rt + ".owner", e)
    need_iso(L, rt + ".frozen_at", e)


def check_phase_6(L, e):
    metrics = get(L, "instrumentation.metrics")
    if not isinstance(metrics, list) or len(metrics) < 1:
        e.append("instrumentation.metrics: need >=1 metric")
        metric_names = set()
    else:
        metric_names = {m.get("name") for m in metrics if isinstance(m, dict)}
        tied = {m.get("name") for m in metrics
                if isinstance(m, dict) and m.get("tied_to_rollback") is True}
    # Every guardrail metric and the rollback metric must be instrumented & tied.
    required = set()
    guardrails = get(L, "migration.guardrails") or []
    for g in guardrails:
        if isinstance(g, dict) and g.get("metric"):
            required.add(g["metric"])
    rb_metric = get(L, "migration.rollback_trigger.metric")
    if rb_metric:
        required.add(rb_metric)
    for m in required:
        if m not in metric_names:
            e.append("instrumentation.metrics: must cover guardrail/rollback metric '%s'" % m)
        elif isinstance(metrics, list) and m not in tied:
            e.append("instrumentation.metrics['%s'].tied_to_rollback: must be true" % m)
    cols = get(L, "instrumentation.actuals_schema.columns")
    if not isinstance(cols, list) or len(cols) < 1:
        e.append("instrumentation.actuals_schema.columns: must be non-empty")
    need_true(L, "instrumentation.actuals_schema.handed_to_user", e)
    need_str(L, "instrumentation.note", e)


def check_phase_7(L, e):
    pm = get(L, "reconciliation.per_metric")
    if not isinstance(pm, list) or len(pm) < 1:
        e.append("reconciliation.per_metric: need >=1 computed metric")
    need_enum(L, "reconciliation.verdict", {"hold", "adjust", "rollback"}, e)
    need_str(L, "reconciliation.verdict_rationale", e)
    need_str(L, "reconciliation.decided_by", e)
    items = get(L, "learnings.items")
    if not isinstance(items, list) or len(items) < 1:
        e.append("learnings.items: need >=1 learning carried to next cycle")


CHECKS = {
    0: check_phase_0, 1: check_phase_1, 2: check_phase_2, 3: check_phase_3,
    4: check_phase_4, 5: check_phase_5, 6: check_phase_6, 7: check_phase_7,
}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Deterministic phase-gate checker (stdlib only)")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--ledger", help="ledger.json (object keyed by block name)")
    src.add_argument("--md", help="monetization-ledger.md (parse fenced json blocks)")
    ap.add_argument("--phase", type=int, required=True, choices=range(0, 8),
                    help="phase 0-7 to check the EXIT gate for")
    args = ap.parse_args(argv)

    try:
        ledger = load_ledger_json(args.ledger) if args.ledger else load_ledger_md(args.md)
    except FileNotFoundError as ex:
        sys.stderr.write("error: file not found: %s\n" % ex)
        return 2
    except (ValueError, json.JSONDecodeError) as ex:
        sys.stderr.write("error: could not load ledger: %s\n" % ex)
        return 2

    errors = []
    CHECKS[args.phase](ledger, errors)

    if errors:
        print("FAIL phase %d" % args.phase)
        for msg in errors:
            print("  - %s" % msg)
        if args.phase == 5:
            print("  (Phase 5 is a HARD gate: no live price change ships without a "
                  "frozen rollback trigger + churn/downgrade guardrails. No bypass.)")
        return 1

    print("PASS phase %d" % args.phase)
    return 0


if __name__ == "__main__":
    sys.exit(main())
