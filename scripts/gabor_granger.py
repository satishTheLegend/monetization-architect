#!/usr/bin/env python3
# gabor_granger.py — Gabor-Granger demand-curve & revenue-maximizing-price analyzer.
#
# PURPOSE
#   From "would you buy at price P? yes/no" survey data, build the demand curve
#   (acceptance rate per price), an expected-revenue index (price x acceptance),
#   and the revenue-maximizing price (argmax). Flags non-monotonic acceptance.
#
# USAGE
#   Per-respondent input:
#       python3 gabor_granger.py --in workspace/gg_raw.csv [--out workspace/gg_result.json]
#       gg_raw.csv columns:  price,yes        (yes = 1/0 at the price shown)
#
#   Aggregated input (tallies):
#       gg_raw.csv columns:  price,n_yes,n_total
#
#   Optional curve:  --plot workspace/gg_curves.png   (no-ops if matplotlib absent)
#
# OUTPUT
#   JSON to stdout (and --out if given):
#       {n, points:[{price, n_total, acceptance, rev_index}], revenue_max_price,
#        monotonic} ; exit 0 on success, non-zero on input error.
#
# METHOD (pure stdlib): aggregate by price, acceptance = yes/total,
#   rev_index = price * acceptance (relative, not absolute revenue), argmax over
#   rev_index. Acceptance should be non-increasing as price rises; if not, set
#   monotonic=false so the caller widens n / smooths before trusting the optimum.
#
# SAFETY: local files only; no network, no credentials; writes only the explicit
#   --out / --plot paths.

import argparse
import csv
import json
import sys


def load_points(path):
    """Return dict price -> [n_yes, n_total]. Auto-detects per-respondent vs aggregated."""
    agg = {}
    try:
        with open(path, newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            if reader.fieldnames is None:
                raise ValueError("empty CSV (no header row)")
            cols = set(reader.fieldnames)
            if {"price", "n_yes", "n_total"} <= cols:
                mode = "agg"
            elif {"price", "yes"} <= cols:
                mode = "raw"
            else:
                raise ValueError(
                    "need columns 'price,yes' (per-respondent) or "
                    "'price,n_yes,n_total' (aggregated)"
                )
            for raw in reader:
                try:
                    price = float(raw["price"])
                except (TypeError, ValueError):
                    continue
                if price < 0:
                    continue
                slot = agg.setdefault(price, [0, 0])
                if mode == "agg":
                    try:
                        ny = int(float(raw["n_yes"]))
                        nt = int(float(raw["n_total"]))
                    except (TypeError, ValueError):
                        continue
                    if nt <= 0 or ny < 0 or ny > nt:
                        continue
                    slot[0] += ny
                    slot[1] += nt
                else:
                    yv = (raw.get("yes") or "").strip().lower()
                    if yv in ("1", "y", "yes", "true"):
                        slot[0] += 1
                        slot[1] += 1
                    elif yv in ("0", "n", "no", "false"):
                        slot[1] += 1
                    # blanks / other -> ignored
    except FileNotFoundError:
        raise ValueError("input file not found: %s" % path)
    return agg


def analyze(agg):
    points = []
    for price in sorted(agg):
        n_yes, n_total = agg[price]
        if n_total <= 0:
            continue
        acc = n_yes / n_total
        points.append({
            "price": price,
            "n_total": n_total,
            "acceptance": round(acc, 4),
            "rev_index": round(price * acc, 4),
        })
    if not points:
        return {"n": 0, "points": [], "revenue_max_price": None, "monotonic": None,
                "note": "no usable price points"}

    n = sum(p["n_total"] for p in points)
    best = max(points, key=lambda p: p["rev_index"])
    monotonic = all(
        points[i]["acceptance"] <= points[i - 1]["acceptance"] + 1e-9
        for i in range(1, len(points))
    )
    return {
        "n": n,
        "points": points,
        "revenue_max_price": best["price"],
        "monotonic": monotonic,
    }


def maybe_plot(result, path):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        sys.stderr.write("[gabor_granger] matplotlib not available; skipping --plot\n")
        return
    pts = result.get("points") or []
    if not pts:
        sys.stderr.write("[gabor_granger] no points to plot\n")
        return
    prices = [p["price"] for p in pts]
    acc = [p["acceptance"] for p in pts]
    rev = [p["rev_index"] for p in pts]
    fig, ax1 = plt.subplots()
    ax1.plot(prices, acc, marker="o", label="acceptance")
    ax1.set_xlabel("price")
    ax1.set_ylabel("acceptance rate")
    ax2 = ax1.twinx()
    ax2.plot(prices, rev, marker="s", linestyle="--", color="tab:red", label="rev index")
    ax2.set_ylabel("expected revenue index")
    rmp = result.get("revenue_max_price")
    if rmp is not None:
        ax1.axvline(rmp, linestyle=":", linewidth=0.9)
    plt.title("Gabor-Granger demand & revenue")
    fig.savefig(path, dpi=120, bbox_inches="tight")
    sys.stderr.write("[gabor_granger] wrote plot to %s\n" % path)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Gabor-Granger analyzer (stdlib only)")
    ap.add_argument("--in", dest="infile", required=True, help="raw or aggregated GG CSV")
    ap.add_argument("--out", dest="outfile", help="write result JSON to this path")
    ap.add_argument("--plot", dest="plot", help="optional PNG curve path (needs matplotlib)")
    args = ap.parse_args(argv)

    try:
        agg = load_points(args.infile)
    except ValueError as e:
        sys.stderr.write("error: %s\n" % e)
        return 2
    if not agg:
        sys.stderr.write("error: no usable rows in %s\n" % args.infile)
        return 2

    result = analyze(agg)
    if args.plot:
        maybe_plot(result, args.plot)

    text = json.dumps(result, indent=2)
    print(text)
    if args.outfile:
        with open(args.outfile, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        sys.stderr.write("[gabor_granger] wrote %s\n" % args.outfile)
    if result.get("monotonic") is False:
        sys.stderr.write(
            "[gabor_granger] WARNING: acceptance is not monotonically non-increasing; "
            "per-price n may be too small. Treat the optimum with caution.\n"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
