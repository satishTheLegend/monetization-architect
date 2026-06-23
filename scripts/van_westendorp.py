#!/usr/bin/env python3
# van_westendorp.py — Van Westendorp Price Sensitivity Meter (PSM) analyzer.
#
# PURPOSE
#   Compute the four Van Westendorp price points (PMC, PME, OPP, IDP) and the
#   Range of Acceptable Pricing (RAP) from raw survey responses, after screening
#   out non-monotonic (confused/inattentive) respondents.
#
# USAGE
#   python3 van_westendorp.py --in workspace/wtp_raw.csv [--out workspace/vw_result.json]
#                             [--segment-col segment] [--plot workspace/vw_curves.png]
#
#   Input CSV (one row per respondent, currency-agnostic numbers, no $ or commas):
#       too_cheap,cheap,expensive,too_expensive
#       8,15,40,60
#   Optional extra column (any name) selected with --segment-col to run per segment.
#
# OUTPUT
#   JSON to stdout (and to --out if given): {n, dropped_non_monotonic, PMC, PME,
#   OPP, IDP, RAP:[low,high], currency} — and a per-segment map when --segment-col
#   is supplied. Exit 0 on success, non-zero on input error.
#
# METHOD (pure stdlib)
#   Build cumulative distributions over the candidate price grid:
#     - "too cheap"  : share rating AT OR BELOW a price as too cheap (descending)
#     - "not cheap"  : 1 - share rating at/below as cheap/bargain
#     - "expensive"  : share rating AT OR ABOVE a price as expensive (ascending)
#     - "too exp."   : share rating at/above as too expensive (ascending)
#   Intersections:
#     PMC = too_cheap  x expensive        (lower bound)
#     PME = not_cheap   x too_expensive   (upper bound)  -> uses cheap/bargain curve
#     OPP = too_cheap   x too_expensive   (min resistance)
#     IDP = not_cheap   x expensive       (indifference / "fair" anchor)
#     RAP = [PMC, PME]
#
# SAFETY: reads/writes local files only. No network, no credentials. Non-destructive
#   (only writes the explicit --out / --plot paths the caller provides).

import argparse
import csv
import json
import sys

REQUIRED_COLS = ["too_cheap", "cheap", "expensive", "too_expensive"]


def load_rows(path, segment_col):
    rows = []
    try:
        with open(path, newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            if reader.fieldnames is None:
                raise ValueError("empty CSV (no header row)")
            missing = [c for c in REQUIRED_COLS if c not in reader.fieldnames]
            if missing:
                raise ValueError(
                    "missing required column(s): %s; need %s"
                    % (", ".join(missing), ", ".join(REQUIRED_COLS))
                )
            if segment_col and segment_col not in reader.fieldnames:
                raise ValueError("segment column '%s' not in CSV" % segment_col)
            for i, raw in enumerate(reader, start=2):  # line 2 = first data row
                try:
                    vals = {c: float(raw[c]) for c in REQUIRED_COLS}
                except (TypeError, ValueError):
                    # skip rows with non-numeric / blank price cells
                    continue
                if any(v < 0 for v in vals.values()):
                    continue
                if segment_col:
                    vals["__seg__"] = (raw.get(segment_col) or "").strip() or "(unlabeled)"
                rows.append(vals)
    except FileNotFoundError:
        raise ValueError("input file not found: %s" % path)
    return rows


def is_monotonic(r):
    return r["too_cheap"] <= r["cheap"] <= r["expensive"] <= r["too_expensive"]


def _cum_at_or_below(values, grid):
    n = len(values)
    return [sum(1 for v in values if v <= p) / n for p in grid]


def _cum_at_or_above(values, grid):
    n = len(values)
    return [sum(1 for v in values if v >= p) / n for p in grid]


def _intersect(grid, curve_a, curve_b):
    """Return the price where curve_a crosses curve_b.

    A clean crossing of an ascending and a descending curve is a single sign
    change of (a-b); interpolate it linearly. When the two curves are equal
    across a flat band (common when the four price distributions don't overlap,
    so both curves sit at 0 in the gap), return the MIDPOINT of that band — the
    conventional reading of the VW intersection rather than its left edge.
    """
    diffs = [a - b for a, b in zip(curve_a, curve_b)]
    # First, look for a true sign change and interpolate.
    for i in range(1, len(grid)):
        d0, d1 = diffs[i - 1], diffs[i]
        if d0 != 0 and d1 != 0 and d0 * d1 < 0:
            span = d0 - d1
            frac = d0 / span
            return round(grid[i - 1] + frac * (grid[i] - grid[i - 1]), 4)
    # No strict sign change: find the contiguous zero-diff band and take its center.
    zero_idx = [i for i, d in enumerate(diffs) if abs(d) < 1e-12]
    if zero_idx:
        return round((grid[zero_idx[0]] + grid[zero_idx[-1]]) / 2.0, 4)
    # Otherwise return the price of minimum absolute difference.
    best = min(range(len(grid)), key=lambda i: abs(diffs[i]))
    return round(grid[best], 4)


def analyze(rows):
    monotonic = [r for r in rows if is_monotonic(r)]
    dropped = len(rows) - len(monotonic)
    n = len(monotonic)
    if n == 0:
        return {
            "n": 0,
            "dropped_non_monotonic": dropped,
            "PMC": None, "PME": None, "OPP": None, "IDP": None,
            "RAP": [None, None],
            "note": "no monotonically-valid respondents; check instrument/panel",
        }

    too_cheap = sorted(r["too_cheap"] for r in monotonic)
    cheap = sorted(r["cheap"] for r in monotonic)
    expensive = sorted(r["expensive"] for r in monotonic)
    too_exp = sorted(r["too_expensive"] for r in monotonic)

    lo = min(too_cheap[0], cheap[0], expensive[0], too_exp[0])
    hi = max(too_cheap[-1], cheap[-1], expensive[-1], too_exp[-1])
    steps = 200
    if hi <= lo:
        grid = [lo]
    else:
        grid = [lo + (hi - lo) * k / steps for k in range(steps + 1)]

    # Canonical VW cumulative curves:
    #   "too cheap"   : share rating too-cheap AT OR ABOVE a price  -> DESCENDING
    #   "cheap"       : share rating cheap/bargain AT OR ABOVE price -> DESCENDING
    #   "expensive"   : share rating expensive AT OR BELOW a price   -> ASCENDING
    #   "too expensive": share rating too-expensive AT OR BELOW price-> ASCENDING
    c_too_cheap = _cum_at_or_above(too_cheap, grid)           # descending
    c_cheap = _cum_at_or_above(cheap, grid)                   # descending (a.k.a. "not expensive")
    c_expensive = _cum_at_or_below(expensive, grid)          # ascending
    c_too_exp = _cum_at_or_below(too_exp, grid)              # ascending

    pmc = _intersect(grid, c_too_cheap, c_expensive)          # too cheap x expensive
    pme = _intersect(grid, c_cheap, c_too_exp)                # cheap x too expensive
    opp = _intersect(grid, c_too_cheap, c_too_exp)            # too cheap x too expensive
    idp = _intersect(grid, c_cheap, c_expensive)             # cheap x expensive

    rap = [pmc, pme]
    return {
        "n": n,
        "dropped_non_monotonic": dropped,
        "PMC": pmc, "PME": pme, "OPP": opp, "IDP": idp,
        "RAP": rap,
        "currency": "unspecified",
        "_grid": grid,
        "_curves": {
            "too_cheap": c_too_cheap, "cheap": c_cheap,
            "expensive": c_expensive, "too_expensive": c_too_exp,
        },
    }


def maybe_plot(result, path):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        sys.stderr.write("[van_westendorp] matplotlib not available; skipping --plot\n")
        return
    grid = result.get("_grid")
    curves = result.get("_curves")
    if not grid or not curves:
        sys.stderr.write("[van_westendorp] no curve data to plot\n")
        return
    plt.figure()
    for label, series in curves.items():
        plt.plot(grid, series, label=label)
    for name in ("PMC", "PME", "OPP", "IDP"):
        v = result.get(name)
        if v is not None:
            plt.axvline(v, linestyle="--", linewidth=0.8)
    plt.xlabel("price")
    plt.ylabel("cumulative share")
    plt.title("Van Westendorp PSM")
    plt.legend()
    plt.savefig(path, dpi=120, bbox_inches="tight")
    sys.stderr.write("[van_westendorp] wrote plot to %s\n" % path)


def strip_internal(d):
    return {k: v for k, v in d.items() if not k.startswith("_")}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Van Westendorp PSM analyzer (stdlib only)")
    ap.add_argument("--in", dest="infile", required=True, help="raw VW responses CSV")
    ap.add_argument("--out", dest="outfile", help="write result JSON to this path")
    ap.add_argument("--segment-col", dest="segment_col",
                    help="column name to run the analysis per segment")
    ap.add_argument("--plot", dest="plot", help="optional PNG curve path (needs matplotlib)")
    args = ap.parse_args(argv)

    try:
        rows = load_rows(args.infile, args.segment_col)
    except ValueError as e:
        sys.stderr.write("error: %s\n" % e)
        return 2
    if not rows:
        sys.stderr.write("error: no usable numeric rows in %s\n" % args.infile)
        return 2

    overall = analyze(rows)
    output = strip_internal(overall)

    if args.segment_col:
        segs = {}
        for r in rows:
            segs.setdefault(r["__seg__"], []).append(r)
        output["by_segment"] = {
            name: strip_internal(analyze(srows)) for name, srows in sorted(segs.items())
        }

    if args.plot:
        maybe_plot(overall, args.plot)

    text = json.dumps(output, indent=2)
    print(text)
    if args.outfile:
        with open(args.outfile, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        sys.stderr.write("[van_westendorp] wrote %s\n" % args.outfile)
    return 0


if __name__ == "__main__":
    sys.exit(main())
