#!/usr/bin/env python3
# revenue_model.py — price x adoption x churn scenario modeler with margin-floor checks.
#
# PURPOSE
#   Run >=3 revenue scenarios and emit per-scenario ARR, ARPA, gross margin %, and
#   NRR, plus a margin_floor_pass boolean per scenario. Encodes golden rule 5
#   (">=3 scenarios incl. a downside, never a single point estimate") by REFUSING
#   (non-zero exit) when fewer than 3 scenarios are supplied.
#
# USAGE
#   Scenario-file mode (preferred):
#       python3 revenue_model.py --scenarios workspace/scenarios.json \
#           --base-customers 400 --margin-floor 0.75 [--committed base] \
#           [--out workspace/model_result.csv] [--json workspace/model_result.json]
#
#     scenarios.json = array of objects:
#       [{"name":"base","price":59,"adoption":0.92,"churn":0.018,
#         "expansion":0.012,"unit_cost":11}, ...]
#       price = monthly price per account (or per value-metric unit).
#
#   Grid mode (auto-expand a sweep; still must yield >=3 scenarios):
#       python3 revenue_model.py --prices 49,59,69 --adoptions 0.9 --churns 0.02 \
#           --expansion 0.01 --unit-cost 11 --base-customers 400 --margin-floor 0.75
#
# OUTPUT
#   A table to stdout; optional CSV via --out and JSON via --json. Each row:
#   name, price, adoption, churn, expansion, unit_cost, arr, arpa, gross_margin,
#   nrr, margin_floor_pass, committed. Exit codes:
#     0 = ran and >=3 scenarios; 1 = floor breach in the committed scenario;
#     2 = input error; 3 = fewer than 3 scenarios (rule violation).
#
# METHOD (pure stdlib, deterministic arithmetic):
#   active        = base_customers * adoption
#   arpa_month    = price * (1 - churn) + price * expansion   (net of churn, plus expansion)
#   arr           = active * arpa_month * 12
#   gross_margin  = (price - unit_cost) / price
#   nrr           = 1 - churn + expansion
#   margin_floor_pass = gross_margin >= margin_floor
#
# SAFETY: local files only; no network/credentials; writes only --out / --json.

import argparse
import csv
import json
import sys

FIELDS = ["name", "price", "adoption", "churn", "expansion", "unit_cost",
          "arr", "arpa", "gross_margin", "nrr", "margin_floor_pass", "committed"]


def _num(v, name):
    try:
        return float(v)
    except (TypeError, ValueError):
        raise ValueError("non-numeric value for '%s': %r" % (name, v))


def load_scenarios(path):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except FileNotFoundError:
        raise ValueError("scenarios file not found: %s" % path)
    except json.JSONDecodeError as e:
        raise ValueError("scenarios file is not valid JSON: %s" % e)
    if isinstance(data, dict) and "scenarios" in data:
        data = data["scenarios"]
    if not isinstance(data, list):
        raise ValueError("scenarios JSON must be an array of objects")
    scenarios = []
    for i, s in enumerate(data):
        if not isinstance(s, dict):
            raise ValueError("scenario #%d is not an object" % i)
        scenarios.append({
            "name": str(s.get("name") or ("scenario_%d" % i)),
            "price": _num(s.get("price"), "price"),
            "adoption": _num(s.get("adoption", 1.0), "adoption"),
            "churn": _num(s.get("churn", 0.0), "churn"),
            "expansion": _num(s.get("expansion", 0.0), "expansion"),
            "unit_cost": _num(s.get("unit_cost", 0.0), "unit_cost"),
        })
    return scenarios


def build_grid(args):
    def parse_list(raw, name):
        out = []
        for tok in raw.split(","):
            tok = tok.strip()
            if tok:
                out.append(_num(tok, name))
        if not out:
            raise ValueError("empty list for --%s" % name)
        return out

    prices = parse_list(args.prices, "prices")
    adoptions = parse_list(args.adoptions, "adoptions")
    churns = parse_list(args.churns, "churns")
    expansion = args.expansion
    unit_cost = args.unit_cost
    scenarios = []
    for p in prices:
        for a in adoptions:
            for c in churns:
                scenarios.append({
                    "name": "p%g_a%g_c%g" % (p, a, c),
                    "price": p, "adoption": a, "churn": c,
                    "expansion": expansion, "unit_cost": unit_cost,
                })
    return scenarios


def compute(scenario, base_customers, margin_floor, committed):
    price = scenario["price"]
    adoption = scenario["adoption"]
    churn = scenario["churn"]
    expansion = scenario["expansion"]
    unit_cost = scenario["unit_cost"]

    active = base_customers * adoption
    arpa_month = price * (1.0 - churn) + price * expansion
    arr = active * arpa_month * 12.0
    gross_margin = (price - unit_cost) / price if price else 0.0
    nrr = 1.0 - churn + expansion
    floor_pass = gross_margin >= margin_floor

    return {
        "name": scenario["name"],
        "price": round(price, 4),
        "adoption": round(adoption, 4),
        "churn": round(churn, 4),
        "expansion": round(expansion, 4),
        "unit_cost": round(unit_cost, 4),
        "arr": round(arr, 2),
        "arpa": round(arpa_month * 12.0, 2),
        "gross_margin": round(gross_margin, 4),
        "nrr": round(nrr, 4),
        "margin_floor_pass": floor_pass,
        "committed": scenario["name"] == committed,
    }


def print_table(rows):
    widths = {f: len(f) for f in FIELDS}
    str_rows = []
    for r in rows:
        sr = {f: ("%s" % r[f]) for f in FIELDS}
        for f in FIELDS:
            widths[f] = max(widths[f], len(sr[f]))
        str_rows.append(sr)
    header = "  ".join(f.ljust(widths[f]) for f in FIELDS)
    print(header)
    print("  ".join("-" * widths[f] for f in FIELDS))
    for sr in str_rows:
        print("  ".join(sr[f].ljust(widths[f]) for f in FIELDS))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Revenue/elasticity scenario modeler (stdlib only)")
    ap.add_argument("--scenarios", help="scenarios.json (array of scenario objects)")
    ap.add_argument("--prices", help="grid mode: comma-separated prices")
    ap.add_argument("--adoptions", help="grid mode: comma-separated adoption rates")
    ap.add_argument("--churns", help="grid mode: comma-separated churn rates")
    ap.add_argument("--expansion", type=float, default=0.0, help="grid mode: expansion rate")
    ap.add_argument("--unit-cost", dest="unit_cost", type=float, default=0.0,
                    help="grid mode: cost per unit")
    ap.add_argument("--base-customers", dest="base_customers", type=float, required=True,
                    help="addressable/base customer count")
    ap.add_argument("--margin-floor", dest="margin_floor", type=float, required=True,
                    help="gross-margin floor as a fraction, e.g. 0.75")
    ap.add_argument("--committed", help="name of the committed scenario")
    ap.add_argument("--out", help="write results table to this CSV path")
    ap.add_argument("--json", dest="jsonout", help="write results to this JSON path")
    args = ap.parse_args(argv)

    try:
        if args.scenarios:
            scenarios = load_scenarios(args.scenarios)
        elif args.prices and args.adoptions and args.churns:
            scenarios = build_grid(args)
        else:
            sys.stderr.write(
                "error: provide --scenarios FILE, or all of --prices/--adoptions/--churns\n"
            )
            return 2
    except ValueError as e:
        sys.stderr.write("error: %s\n" % e)
        return 2

    if len(scenarios) < 3:
        sys.stderr.write(
            "error: only %d scenario(s) supplied. Golden rule 5 requires >=3 scenarios "
            "including a downside; never present a single point estimate.\n" % len(scenarios)
        )
        return 3

    rows = [compute(s, args.base_customers, args.margin_floor, args.committed)
            for s in scenarios]

    print_table(rows)

    breaches = [r["name"] for r in rows if not r["margin_floor_pass"]]
    if breaches:
        sys.stderr.write(
            "[revenue_model] margin-floor (%.2f) BREACHED by: %s\n"
            % (args.margin_floor, ", ".join(breaches))
        )

    if args.out:
        with open(args.out, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(rows)
        sys.stderr.write("[revenue_model] wrote %s\n" % args.out)
    if args.jsonout:
        with open(args.jsonout, "w", encoding="utf-8") as fh:
            json.dump({"scenarios": rows, "margin_floor": args.margin_floor,
                       "committed": args.committed}, fh, indent=2)
            fh.write("\n")
        sys.stderr.write("[revenue_model] wrote %s\n" % args.jsonout)

    # Exit 1 if the committed scenario breaches the floor (gate-relevant signal).
    if args.committed:
        committed_rows = [r for r in rows if r["name"] == args.committed]
        if not committed_rows:
            sys.stderr.write(
                "[revenue_model] WARNING: --committed '%s' matches no scenario\n"
                % args.committed
            )
        elif not committed_rows[0]["margin_floor_pass"]:
            sys.stderr.write(
                "[revenue_model] committed scenario '%s' BREACHES the margin floor.\n"
                % args.committed
            )
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
