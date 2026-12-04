#!/usr/bin/env python3
"""
Quantification of inter-droplet carryover from continuous PMT time-series data.

Implements the four-step pipeline described in the Methods:
  (i)   signal denoise         - threshold + temporal peak-width filter
  (ii)  phase-locked co-localisation of blank carrier droplets
  (iii) interquartile plateau averaging
  (iv)  visualisation and carryover validation

Usage:  python3 carryover_analysis.py <raw.csv> <output_dir>
"""
import sys, csv, json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ---------------------------------------------------------------- parameters
FITC_THRESHOLD   = 150_000.0   # counts; defines a FITC-high plug
MIN_PLUG_WIDTH_S = 0.30        # s; features narrower than this are optical noise
BLANK_PHASE_SHIFT_S = 2.00     # s; blank sits half a 4 s cycle after its FITC plug
PLATEAU_WINDOW_S = 0.60        # s; window centred on each droplet coordinate
IQR_KEEP         = 0.50        # keep the central 50 % of the window
N_EDGE_DROPLETS  = 30          # first N vs last N blanks for the carryover test

GREEN  = "#1B7F4B"   # FITC-high plugs
PURPLE = "#6B5CA5"   # blank carrier droplets
INK    = "#2B2B2B"
MUTED  = "#8A8A8A"

# ---------------------------------------------------------------- i/o
def load_pmt(path):
    """Read the PMT export, skipping the instrument header block."""
    t, c, state = [], [], []
    with open(path) as fh:
        for row in csv.reader(fh):
            if len(row) < 2:
                continue
            try:
                tt, cc = float(row[0]), float(row[1])
            except ValueError:
                continue                      # header line
            t.append(tt); c.append(cc)
            state.append(float(row[2]) if len(row) > 2 and row[2] else np.nan)
    return np.asarray(t), np.asarray(c), np.asarray(state)

# ------------------------------------------- (i) denoise + peak-width filter
def find_fitc_plugs(t, c):
    """Return the time coordinate of each true FITC-high plug."""
    above = c > FITC_THRESHOLD
    edges = np.diff(np.concatenate(([0], above.astype(np.int8), [0])))
    starts = np.where(edges == 1)[0]
    ends   = np.where(edges == -1)[0] - 1          # inclusive last index
    centres, widths, kept = [], [], []
    for s, e in zip(starts, ends):
        w = t[e] - t[s]
        widths.append(w)
        if w >= MIN_PLUG_WIDTH_S:                  # temporal peak-width filter
            centres.append(0.5 * (t[s] + t[e]))
            kept.append(True)
        else:
            kept.append(False)
    return np.asarray(centres), np.asarray(widths), np.asarray(kept)

# --------------------------------- (ii) phase-locked blank co-localisation
def colocalise_blanks(fitc_centres):
    """Blank carrier droplets sit +2.0 s after each preceding FITC plug."""
    return fitc_centres + BLANK_PHASE_SHIFT_S

# ------------------------------- (iii) interquartile plateau averaging
def plateau_intensity(t, c, coord):
    """Mean of the central 50 % of a 0.6 s window centred on coord."""
    half = PLATEAU_WINDOW_S / 2.0
    sel = (t >= coord - half) & (t <= coord + half)
    vals = c[sel]
    if vals.size == 0:
        return np.nan, 0
    lo = int(np.floor(vals.size * (1 - IQR_KEEP) / 2))
    hi = vals.size - lo
    core = np.sort(vals)[lo:hi] if hi > lo else vals
    return float(np.mean(core)), int(core.size)

# ---------------------------------------------------------------- pipeline
def main(raw_path, out_dir):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    t, c, state = load_pmt(raw_path)
    fs = 1.0 / float(np.mean(np.diff(t)))

    fitc_coords, widths, kept = find_fitc_plugs(t, c)
    blank_coords = colocalise_blanks(fitc_coords)
    # a blank must fall inside the acquisition window
    valid = blank_coords <= t[-1] - PLATEAU_WINDOW_S / 2
    blank_coords = blank_coords[valid]

    fitc_core = np.array([plateau_intensity(t, c, x)[0] for x in fitc_coords])
    blank_core = np.array([plateau_intensity(t, c, x)[0] for x in blank_coords])
    # oil phase sampled midway between each FITC plug and its blank, as a local baseline
    oil_core = np.array([plateau_intensity(t, c, x + BLANK_PHASE_SHIFT_S / 2)[0]
                         for x in fitc_coords[:blank_core.size]])
    carryover = blank_core - oil_core                     # blank signal above oil

    summary = {
        "sampling_rate_Hz": round(fs, 2),
        "acquisition_s": round(float(t[-1] - t[0]), 1),
        "features_above_threshold": int(len(widths)),
        "rejected_by_width_filter": int((~kept).sum()),
        "fitc_plugs": int(fitc_coords.size),
        "blank_droplets": int(blank_coords.size),
        "median_cycle_s": round(float(np.median(np.diff(fitc_coords))), 3),
        "fitc_core_median": round(float(np.median(fitc_core)), 1),
        "blank_core_median": round(float(np.median(blank_core)), 1),
        "separation_fold": round(float(np.median(fitc_core) / np.median(blank_core)), 1),
        "lowest_fitc": round(float(np.min(fitc_core)), 1),
        "highest_blank": round(float(np.max(blank_core)), 1),
        "populations_overlap": bool(np.min(fitc_core) <= np.max(blank_core)),
    }
    idx = np.arange(1, blank_core.size + 1)
    half = blank_core.size // 2
    summary.update({
        "blank_minus_oil_first10": round(float(np.median(carryover[:10])), 1),
        "blank_pct_of_fitc_first10": round(100 * float(np.median(blank_core[:10])) / float(np.median(fitc_core)), 2),
        "blank_pct_of_fitc_last10": round(100 * float(np.median(blank_core[-10:])) / float(np.median(fitc_core)), 2),
        "max_blank_pct_of_fitc": round(100 * float(blank_core.max()) / float(np.median(fitc_core)), 2),
        "slope_first_half_counts_per_droplet": round(float(np.polyfit(idx[:half], blank_core[:half], 1)[0]), 1),
        "slope_second_half_counts_per_droplet": round(float(np.polyfit(idx[half:], blank_core[half:], 1)[0]), 1),
        "separation_lowest_fitc_over_highest_blank": round(float(fitc_core.min() / blank_core.max()), 1),
    })
    first_n, last_n = blank_core[:N_EDGE_DROPLETS], blank_core[-N_EDGE_DROPLETS:]
    if blank_core.size >= 2 * N_EDGE_DROPLETS:
        diff = float(np.median(last_n) - np.median(first_n))
        summary.update({
            f"first{N_EDGE_DROPLETS}_blank_median": round(float(np.median(first_n)), 1),
            f"last{N_EDGE_DROPLETS}_blank_median": round(float(np.median(last_n)), 1),
            "blank_drift_counts": round(diff, 1),
            "blank_drift_pct_of_fitc": round(100 * diff / np.median(fitc_core), 4),
        })

    with open(out / "processed_droplets.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["droplet_index", "class", "coordinate_s", "core_intensity_counts", "local_oil_baseline_counts"])
        for i, (x, v) in enumerate(zip(fitc_coords, fitc_core), 1):
            w.writerow([i, "FITC", round(float(x), 4), round(float(v), 1), ""])
        for i, (x, v, o) in enumerate(zip(blank_coords, blank_core, oil_core), 1):
            w.writerow([i, "blank", round(float(x), 4), round(float(v), 1), round(float(o), 1)])
    (out / "summary.json").write_text(json.dumps(summary, indent=2))

    make_figure(t, c, fitc_coords, fitc_core, blank_coords, blank_core, oil_core, first_n, last_n, out)
    for k, v in summary.items():
        print(f"{k:34s} {v}")
    return summary

# ---------------------------------------------------------------- (iv) plots
def make_figure(t, c, fc, fv, bc, bv, ov, first_n, last_n, out):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8,
                         "axes.edgecolor": INK, "axes.labelcolor": INK,
                         "xtick.color": INK, "ytick.color": INK,
                         "axes.spines.top": False, "axes.spines.right": False})
    fig = plt.figure(figsize=(7.2, 7.4))
    gs = fig.add_gridspec(3, 2, height_ratios=[1, 1, 1], hspace=0.52, wspace=0.32)

    # a - continuous trace
    ax = fig.add_subplot(gs[0, :])
    ax.plot(t, c / 1e3, lw=0.7, color=INK)
    ax.scatter(fc, fv / 1e3, s=10, color=GREEN, zorder=3, label="FITC-dextran plug")
    ax.scatter(bc, bv / 1e3, s=10, color=PURPLE, zorder=3, label="blank carrier droplet")
    ax.set_xlabel("Time (s)"); ax.set_ylabel("Fluorescence (×10³ counts)")
    ax.set_title("a   Continuous PMT trace", loc="left", fontsize=9, fontweight="bold")
    ax.legend(frameon=False, fontsize=7, loc="lower center",
              bbox_to_anchor=(0.5, 1.02), ncol=2)
    ax.set_ylim(top=float(np.max(c) / 1e3) * 1.08)

    # b - intensity vs droplet index
    ax = fig.add_subplot(gs[1, :])
    ax.scatter(np.arange(1, fv.size + 1), fv / 1e3, s=12, color=GREEN, label="FITC")
    ax.scatter(np.arange(1, bv.size + 1), bv / 1e3, s=12, color=PURPLE, label="blank")
    ax.set_yscale("log")
    ax.set_xlabel("Droplet index"); ax.set_ylabel("Core fluorescence (×10³ counts)")
    ax.set_title("b   Population separation", loc="left", fontsize=9, fontweight="bold")
    ax.legend(frameon=False, fontsize=7)

    # c - blank droplets alone, with the oil baseline
    ax = fig.add_subplot(gs[2, 0])
    n = np.arange(1, bv.size + 1)
    ax.plot(n, ov / 1e3, lw=1, color=MUTED, label="oil phase")
    ax.scatter(n, bv / 1e3, s=14, color=PURPLE, label="blank droplet")
    h = bv.size // 2
    for lo, hi in ((0, h), (h, bv.size)):
        ax.hlines(np.median(bv[lo:hi]) / 1e3, lo + 1, hi, color=INK, lw=1.4, zorder=4)
    ax.set_xlabel("Droplet index"); ax.set_ylabel("Core fluorescence (×10³ counts)")
    ax.set_title("c   Blank droplets and oil baseline", loc="left", fontsize=9, fontweight="bold")
    ax.legend(frameon=False, fontsize=7)

    # d - violin, first vs last blanks
    ax = fig.add_subplot(gs[2, 1])
    parts = ax.violinplot([first_n / 1e3, last_n / 1e3], showextrema=False, widths=0.8)
    for b in parts["bodies"]:
        b.set_facecolor(PURPLE); b.set_alpha(0.35); b.set_edgecolor(PURPLE); b.set_linewidth(1)
    for i, d in enumerate([first_n, last_n], 1):
        ax.scatter(np.full(d.size, i) + np.random.default_rng(0).uniform(-.07, .07, d.size),
                   d / 1e3, s=7, color=PURPLE, alpha=.75, zorder=3)
        ax.hlines(np.median(d) / 1e3, i - .3, i + .3, color=INK, lw=1.4, zorder=4)
    ax.set_xticks([1, 2]); ax.set_xticklabels([f"first {N_EDGE_DROPLETS}", f"last {N_EDGE_DROPLETS}"])
    ax.set_ylabel("Core fluorescence (×10³ counts)")
    ax.set_title("d   First vs last blanks", loc="left", fontsize=9, fontweight="bold")

    for ext in ("png", "svg"):
        fig.savefig(out / f"fig2_carryover.{ext}", dpi=300, bbox_inches="tight")
    plt.close(fig)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
