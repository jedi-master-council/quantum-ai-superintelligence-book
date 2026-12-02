"""Chapter 3 and Chapter 12 figures at printed size, colour key from figstyle."""
import sys, json
import numpy as np
from figstyle import *
OUT = sys.argv[1] if len(sys.argv) > 1 else "fig"
D = json.load(open("data/lab3_results.json"))

def fig_3_1():
    H = 4.1; fig, ax = canvas(H)
    bw, bh = 1.86, 0.92
    xl, xr = 0.14, W - 0.14 - bw
    # top panel: reader's computer
    panel(ax, 0.02, 2.30, W - 0.04, 1.78, "On the reader's computer")
    panel(ax, 0.02, 0.02, W - 0.04, 1.78, "In the provider's cloud", k="quantum")
    yt, yb = 2.48, 0.20
    box(ax, xl, yt, bw, bh, "Write the circuit in\nQiskit or a visual\ncomposer", k="today")
    box(ax, xr, yt, bw, bh, "Transpile to the\nprocessor's native\ngates and qubits", k="today")
    box(ax, xr, yb, bw, bh, "Queue, then run the\nrequested number of\nshots on the processor", k="quantum")
    box(ax, xl, yb, bw, bh, "Return the counts and\ndeduct processor time\nfrom the allowance", k="quantum")
    for (x, y, n, k) in [(xl, yt, 1, "today"), (xr, yt, 2, "today"), (xr, yb, 3, "quantum"), (xl, yb, 4, "quantum")]:
        badge(ax, x + 0.02, y + bh - 0.02, str(n), k=k)
    arrow(ax, xl + bw, yt + bh / 2, xr, yt + bh / 2)
    arrow(ax, xr + bw / 2, yt, xr + bw / 2, yb + bh)
    ax.text(xr + bw / 2 - 0.1, 2.05, "circuit sent\nover the internet", ha="right", va="center", style="italic", color=GREY, linespacing=1.05)
    arrow(ax, xr, yb + bh / 2, xl + bw, yb + bh / 2)
    arrow(ax, xl + bw - 0.25, yb + bh, xl + bw - 0.25, yt, color=c("quantum"), ls=(0, (4, 2)))
    ax.text(xl + bw - 0.35, 2.05, "results\nreturned", ha="right", va="center", style="italic", color=GREY, linespacing=1.05)
    save(fig, OUT, "Fig_3_1_cloud_workflow")

def fig_3_6():
    H = 2.35; fig, ax = canvas(H)
    y0, y1 = 1.55, 0.85
    x0, x1 = 0.55, W - 0.15
    for y, lab in [(y0, "$q_0$"), (y1, "$q_1$")]:
        ax.plot([x0, x1], [y, y], color=INK, lw=1.0, zorder=1)
        ax.text(x0 - 0.12, y, lab, ha="right", va="center")
    G = c("quantum")
    # H gate
    gx = 1.05
    ax.add_patch(Rectangle((gx - 0.2, y0 - 0.2), 0.4, 0.4, fc=f("quantum"), ec=G, lw=1.2, zorder=3))
    ax.text(gx, y0, "H", ha="center", va="center", fontweight="bold", zorder=4)
    # CNOT
    cx = 2.05
    ax.plot([cx, cx], [y0, y1 - 0.15], color=G, lw=1.4, zorder=2)
    ax.add_patch(Circle((cx, y0), 0.07, fc=G, ec=G, zorder=3))
    ax.add_patch(Circle((cx, y1), 0.15, fc="white", ec=G, lw=1.4, zorder=3))
    ax.plot([cx - 0.15, cx + 0.15], [y1, y1], color=G, lw=1.4, zorder=4)
    ax.plot([cx, cx], [y1 - 0.15, y1 + 0.15], color=G, lw=1.4, zorder=4)
    # measurements
    for mx, y in [(3.05, y0), (3.55, y1)]:
        ax.add_patch(Rectangle((mx - 0.2, y - 0.2), 0.4, 0.4, fc="white", ec=INK, lw=1.1, zorder=3))
        t = np.linspace(np.pi * 0.15, np.pi * 0.85, 30)
        ax.plot(mx + 0.13 * np.cos(t), y - 0.08 + 0.13 * np.sin(t), color=INK, lw=0.9, zorder=4)
        ax.plot([mx, mx + 0.11], [y - 0.08, y + 0.09], color=INK, lw=0.9, zorder=4)
    # stage labels beneath
    for x, lab in [(1.05, "superposition"), (2.075, "entanglement"), (3.45, "measurement")]:
        ax.text(x, 0.30, lab, ha="center", va="center")
    for xs in (1.55, 2.6):
        ax.plot([xs, xs], [0.12, 1.95], color=GREY, lw=0.7, ls=(0, (3, 2)), zorder=0)
    ax.text(x1, 2.22, "outcomes: 00 or 11, never 01 or 10", ha="right", va="center", style="italic", color=GREY)
    save(fig, OUT, "Fig_3_6_bell_circuit")

def fig_3_7():
    keys = ["00", "01", "10", "11"]; S = D["shots"]
    ide = [D["bell_ideal"].get(k, 0) / S for k in keys]; noi = [D["bell_noisy"].get(k, 0) / S for k in keys]
    fig = plt.figure(figsize=(W, 3.5)); ax = fig.add_axes([0.14, 0.15, 0.84, 0.70])
    xs = np.arange(4)
    ax.bar(xs - 0.2, ide, 0.38, color=f("today"), ec=c("today"), lw=0.9, label="Ideal simulator")
    ax.bar(xs + 0.2, noi, 0.38, color=c("quantum"), ec=c("quantum"), lw=0.9, label="Noise model of IBM Fez (Heron)")
    for x, v, w in zip(xs, noi, ide):
        ax.text(x + 0.2, max(v, w) + 0.012, f"{v:.3f}", ha="center")
    ax.set_xticks(xs); ax.set_xticklabels(keys); ax.set_xlabel("Measured bit string (qubit 1, qubit 0)")
    ax.set_ylabel(f"Probability ({S:,} shots)"); ax.set_ylim(0, 0.6)
    ax.spines["right"].set_visible(False); ax.spines["top"].set_visible(False)
    ax.yaxis.grid(True, color="#C5CBD2", lw=0.5, ls=(0, (1, 2))); ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(-0.16, 1.0), ncol=1)
    ax.text(1.5, 0.30, "errors: 3.3% of shots", ha="center", va="bottom")
    for xb, v in [(1.2, noi[1]), (2.2, noi[2])]:
        ax.annotate("", xy=(xb, v + 0.045), xytext=(1.5, 0.29), arrowprops=dict(arrowstyle="-", color=INK, lw=0.7))
    save(fig, OUT, "Fig_3_7_bell_ideal_vs_noisy")

def fig_3_8():
    n = [r["n"] for r in D["ghz"]]; p = [r["p_correct"] for r in D["ghz"]]; g2 = [r["two_qubit_gates"] for r in D["ghz"]]
    fig = plt.figure(figsize=(W, 3.6)); ax = fig.add_axes([0.15, 0.14, 0.82, 0.66])
    ax.axhline(1.0, color=GREY, ls=(0, (5, 2)), lw=1.2, label="Ideal simulator")
    ax.plot(n, p, marker="o", ms=5, color=c("quantum"), lw=1.8, label="Noise model of IBM Fez (Heron)")
    ax.set_xlabel("Number of entangled qubits (GHZ state)"); ax.set_ylabel("Probability correct")
    ax.set_ylim(0.8, 1.02); ax.set_xticks(n[::2])
    ax.spines["right"].set_visible(False)
    top = ax.secondary_xaxis("top"); top.set_xticks(n[::2]); top.set_xticklabels([str(g) for g in g2[::2]])
    top.set_xlabel("Native two-qubit gates after transpilation")
    ax.grid(True, color="#C5CBD2", lw=0.5, ls=(0, (1, 2))); ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="lower left")
    save(fig, OUT, "Fig_3_8_ghz_scaling")

def fig_12_1():
    cols = [("Quantum hardware", "quantum", ["Logical qubits\nsustained", "Logical error rates", "Error-corrected\nalgorithms shown"]),
            ("AI capability", "agi", ["Autonomous\ntask length", "Expert benchmarks\nnot yet saturated", "AI-led research\nresults"]),
            ("Brains and bodies", "mind", ["Size of whole-brain\nsimulations", "Brain-computer\ninterface outcomes", "General-purpose\nrobots"]),
            ("Resources and rules", "secure", ["Training compute\nand energy", "Investment in quantum\nand AI", "Governance and\nexport controls"])]
    cw, chh = 2.18, 2.55
    H = 2 * chh + 0.12; fig, ax = canvas(H)
    n = 1
    for i, (t, k, items) in enumerate(cols):
        x = 0.02 + (i % 2) * (cw + 0.10); y = H - 0.02 - (i // 2 + 1) * chh - (i // 2) * 0.08
        ax.add_patch(Rectangle((x, y), cw, chh, fc="white", ec=c(k), lw=LW))
        ax.add_patch(Rectangle((x, y + chh - 0.38), cw, 0.38, fc=f(k), ec=c(k), lw=LW))
        ax.add_patch(Rectangle((x, y + chh - 0.38), 0.06, 0.38, fc=c(k), ec="none"))
        ax.text(x + 0.14, y + chh - 0.19, t, va="center", fontweight="bold")
        for j, it in enumerate(items):
            by = y + chh - 0.38 - 0.10 - (j + 1) * 0.66 + 0.06
            box(ax, x + 0.10, by, cw - 0.20, 0.58, "", k=k, fill=False)
            badge(ax, x + 0.27, by + 0.29, str(n), k=k, r=0.12 if n > 9 else 0.1); n += 1
            ax.text(x + 0.48, by + 0.29, it, va="center", linespacing=1.05)
    save(fig, OUT, "Fig_12_1_watchlist")

def fig_12_2():
    steps = [("Record the indicators", "Note each indicator's current value,\nwith its source and date", None),
             ("Compare with the thresholds", "Mark indicators that have crossed\nor moved towards their thresholds", None),
             ("Rerun the models", "", ["AGI forecast", "Singularity model", "Brain timeline"]),
             ("Revise the dated estimates", "Write down each new estimate and\nthe reason it changed", None),
             ("Set next year's thresholds", "Raise any threshold that has\nbeen crossed", None)]
    bw, bh, g = 3.75, 0.80, 0.28
    H = len(steps) * bh + (len(steps) - 1) * g + 0.04; fig, ax = canvas(H)
    y = H - 0.02; pos = []
    for i, (t, b, chips) in enumerate(steps):
        y0 = y - bh
        box(ax, 0.02, y0, bw, bh, b, title=f"{i + 1}  {t}", k="today", align="left")
        if chips:
            ks = ["agi", "sing", "mind"]; cx = 0.10
            widths = [0.98, 1.32, 1.12]
            for ch, k, wdt in zip(chips, ks, widths):
                ax.add_patch(FancyBboxPatch((cx, y0 + 0.10), wdt, 0.30, boxstyle="round,pad=0,rounding_size=0.03", fc=f(k), ec=c(k), lw=LW, zorder=3))
                ax.text(cx + wdt / 2, y0 + 0.25, ch, ha="center", va="center", zorder=4)
                cx += wdt + 0.06
        pos.append(y0); y = y0 - g
    for i in range(4):
        arrow(ax, 0.40, pos[i], 0.40, pos[i + 1] + bh)
    # return loop on the right
    rx = bw + 0.18
    ax.plot([0.02 + bw, rx], [pos[4] + bh / 2] * 2, color=INK, lw=1.1)
    ax.plot([rx, rx], [pos[4] + bh / 2, pos[0] + bh / 2], color=INK, lw=1.1)
    arrow(ax, rx, pos[0] + bh / 2, 0.02 + bw, pos[0] + bh / 2)
    ax.text(rx + 0.08, (pos[0] + pos[4] + bh) / 2, "every\nyear", ha="left", va="center", style="italic", color=GREY, linespacing=1.05)
    save(fig, OUT, "Fig_12_2_annual_review")

E3 = json.load(open("data/lab3_extensions_results.json"))

def fig_3_9():
    C = E3["chsh"]
    fig = plt.figure(figsize=(W, 2.6)); ax = fig.add_axes([0.20, 0.22, 0.76, 0.66])
    rows = [("Ideal", C["ideal"]["S"], "today"), ("Fez noise", C["fez"]["S"], "quantum")]
    for y, (lab, v, k) in zip((1, 0), rows):
        ax.barh(y, v, 0.5, color=f(k), ec=c(k), lw=1.0); ax.text(2.95, y, f"S = {v:.3f}", va="center", fontsize=FS)
    ax.axvline(2.0, color=c("secure"), lw=1.2, ls="--"); ax.text(1.97, 1.55, "classical limit 2", ha="right", va="center", fontsize=FS, color=INK)
    ax.axvline(2 * np.sqrt(2), color=GREY, lw=1.0, ls=":"); ax.text(2.87, 1.55, "quantum limit 2.83", ha="left", va="center", fontsize=FS, color=INK)
    ax.set_yticks([1, 0]); ax.set_yticklabels([r[0] for r in rows]); ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, 4.6); ax.set_xticks([0, 1, 2, 3, 4]); ax.set_ylim(-0.5, 1.8); ax.set_xlabel("CHSH value S")
    ax.xaxis.grid(True, color="#C5CBD2", lw=0.5, ls=(0, (1, 2))); ax.set_axisbelow(True)
    for sp in ("top", "right", "left"): ax.spines[sp].set_visible(False)
    save(fig, OUT, "Fig_3_9_chsh")

def fig_3_10():
    K = E3["calibration"]
    fig = plt.figure(figsize=(W, 4.3))
    a1 = fig.add_axes([0.14, 0.60, 0.83, 0.31]); a2 = fig.add_axes([0.14, 0.14, 0.83, 0.29])
    bins = np.logspace(-3, 0, 31)
    a1.hist(np.clip(K["cz_errors"], 1e-3, 1), bins=bins, color=f("quantum"), ec=c("quantum"), lw=0.8)
    a1.axvline(K["cz_error_quantiles"][1], color=INK, lw=1.0, ls="--")
    a1.text(K["cz_error_quantiles"][1] * 1.15, a1.get_ylim()[1] * 0.85, f"median {K['cz_error_quantiles'][1]:.4f}", fontsize=FS)
    a1.set_xscale("log"); a1.set_ylabel("Qubit pairs")
    a1.text(0, 1.05, f"(a) Error of the two-qubit (CZ) gate, {K['cz_pairs']} couplers", transform=a1.transAxes, ha="left", va="bottom")
    a2.hist(np.clip(K["readout_errors"], 1e-3, 1), bins=bins, color=f("today"), ec=c("today"), lw=0.8)
    a2.axvline(K["readout_error_quantiles"][1], color=INK, lw=1.0, ls="--")
    a2.text(K["readout_error_quantiles"][1] * 1.15, a2.get_ylim()[1] * 0.85, f"median {K['readout_error_quantiles'][1]:.4f}", fontsize=FS)
    a2.set_xscale("log"); a2.set_ylabel("Qubits"); a2.set_xlabel("Error probability (logarithmic scale)")
    a2.text(0, 1.05, f"(b) Readout error, {K['qubits']} qubits", transform=a2.transAxes, ha="left", va="bottom")
    for a in (a1, a2):
        a.set_xlim(1e-3, 1); a.minorticks_off()
        a.yaxis.grid(True, color="#C5CBD2", lw=0.5, ls=(0, (1, 2))); a.set_axisbelow(True)
        a.spines["top"].set_visible(False); a.spines["right"].set_visible(False)
    save(fig, OUT, "Fig_3_10_calibration")

def fig_12_3():
    """Lab 12.1: how far each dated estimate moves under two hypothetical sets of new inputs."""
    X = json.load(open("data/review_example_results.json"))["runs"]
    rows = [("AGI", "AGI", "agi"), ("Transition, no quantum", "Transition,\nno quantum", "sing"),
            ("Transition, quantum hypothesis", "Transition,\nquantum\nhypothesis", "sing"),
            ("Human brain emulation", "Human brain\nemulation", "mind")]
    runs = [("2026 defaults", "o", "-", 0.0), ("faster", "^", (0, (5, 2)), -0.24), ("slower", "v", (0, (1.2, 1.6)), 0.24)]
    fig = plt.figure(figsize=(W, 4.3)); ax = fig.add_axes([0.30, 0.30, 0.66, 0.68])
    for i, (key, lab, k) in enumerate(rows):
        for name, mk, ls, dy in runs:
            lo, med, hi = X[name][key]
            ax.plot([lo, hi], [i + dy, i + dy], color=c(k), ls=ls, lw=1.6, solid_capstyle="butt")
            ax.plot([med], [i + dy], marker=mk, ms=7, color=c(k), mfc="white" if name != "2026 defaults" else c(k), mew=1.4, zorder=4)
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[1] for r in rows], linespacing=1.05)
    ax.set_ylim(len(rows) - 0.5, -0.5); ax.set_xlim(2025, 2120); ax.set_xticks([2030, 2050, 2070, 2090, 2110])
    ax.set_xlabel("Year (line: 10% to 90%; marker: median)")
    ax.tick_params(axis="y", length=0)
    ax.xaxis.grid(True, color="#C5CBD2", lw=0.5, ls=(0, (1, 2))); ax.set_axisbelow(True)
    for sp in ("top", "right", "left"): ax.spines[sp].set_visible(False)
    from matplotlib.lines import Line2D
    h = [Line2D([], [], color=INK, marker=mk, ls=ls, lw=1.4, ms=6, mfc="white" if n != "2026 defaults" else INK, label=n if n == "2026 defaults" else "hypothetical, " + n)
         for n, mk, ls, _ in runs]
    fig.legend(handles=h, loc="lower left", ncol=1, frameon=False, bbox_to_anchor=(0.28, 0.0), handlelength=2.4)
    save(fig, OUT, "Fig_12_3_review_example")


def tidy(ax, grid="both"):
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    if grid:
        ax.grid(True, axis=grid if grid != "both" else "both", color="#C5CBD2", lw=0.5, ls=(0, (1, 2)))
    ax.set_axisbelow(True)

def fig_3_11():
    """Lab 3.5: spending a free allowance. (a) prediction against the stand-in for the day; (b) processor time by policy."""
    P = json.load(open("data/lab3_planner_results.json")); st = P["settings"]
    fig = plt.figure(figsize=(W, 5.6))
    a1 = fig.add_axes([0.15, 0.50, 0.80, 0.42]); a2 = fig.add_axes([0.32, 0.10, 0.63, 0.24])
    thr = st["threshold"]; keep = thr + st["margin"]
    a1.plot([0, 1], [0, 1], color=GREY, lw=0.8, ls=(0, (1, 2)))
    a1.axvline(keep, color=c("quantum"), lw=1.0, ls=(0, (4, 2)))
    a1.axhline(thr, color=c("secure"), lw=1.0, ls=(0, (4, 2)))
    for r in P["circuits"]:
        k = r["p_predicted"] >= keep
        a1.plot([r["p_predicted"]], [r["p_on_the_day"]], marker="o" if k else "x", ms=6 if k else 7, mew=1.6,
                color=c("quantum") if k else c("secure"), mfc=c("quantum") if k else "none", ls="", zorder=3)
    a1.text(keep + 0.015, 0.04, "keep", color=INK, ha="left", va="bottom")
    a1.text(keep - 0.015, 0.04, "drop", color=INK, ha="right", va="bottom")
    a1.text(0.02, thr + 0.015, "useful on the day", ha="left", va="bottom", color=INK)
    a1.set_xlim(0, 1.02); a1.set_ylim(0, 1.02)
    a1.set_xlabel("Success predicted from the noise model"); a1.set_ylabel("Success on the day (stand-in)")
    fig.text(0.02, 0.945, "(a) Each point is one of the 21 circuits", ha="left", va="bottom")
    tidy(a1, grid="both")
    names = {"B0": "submit everything", "B1": "rule of thumb", "B2": "simulate first"}
    for i, k in enumerate(("B0", "B1", "B2")):
        q = P["policies"][k]; ov = st["overhead_s"] * q["jobs"]; sh = q["qpu_seconds"] - ov
        a2.barh(i, ov, 0.55, color="white", ec=c("today"), hatch="////", lw=0.9)
        a2.barh(i, sh, 0.55, left=ov, color=c("quantum"), ec=c("quantum"), lw=0.9)
        a2.text(q["qpu_seconds"] + 1.0, i, f"{q['qpu_seconds']:.1f} s, {q['useful_results']} useful", va="center")
    a2.set_yticks(range(3)); a2.set_yticklabels([names[k] for k in ("B0", "B1", "B2")]); a2.invert_yaxis()
    a2.set_xlim(0, 95); a2.set_xlabel("Processor time (seconds)")
    fig.text(0.02, 0.385, "(b) Time used: hatched, per-job overhead; solid, shots", ha="left", va="bottom")
    tidy(a2, grid="x"); a2.tick_params(axis="y", length=0)
    save(fig, OUT, "Fig_3_11_allowance_planner")


def fig_3_12():
    V = json.load(open("data/lab3_second_vendor_results.json"))
    n = [r["n"] for r in V["ghz"]]; w = [r["p_correct"] for r in V["ghz"]]; i = [r["ibm_fez_p_correct"] for r in V["ghz"]]
    fig = plt.figure(figsize=(W, 3.2)); ax = fig.add_axes([0.15, 0.16, 0.82, 0.80])
    ax.axhline(1.0, color=GREY, ls=(0, (5, 2)), lw=1.2, label="Ideal simulator")
    ax.plot(n, i, marker="o", ms=5, color=c("quantum"), lw=1.8, label="Noise model of IBM Fez")
    ax.plot(n, w, marker="s", ms=5, color=c("agi"), mfc="white", lw=1.6, ls=(0, (4, 2)), label="Noise model of Google Willow")
    ax.set_xlabel("Number of entangled qubits (GHZ state)"); ax.set_ylabel("Probability correct")
    ax.set_ylim(0.8, 1.02); ax.set_xticks(n[::2])
    ax.spines["right"].set_visible(False); ax.spines["top"].set_visible(False)
    ax.grid(True, color="#C5CBD2", lw=0.5, ls=(0, (1, 2))); ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="lower left")
    save(fig, OUT, "Fig_3_12_second_vendor")


if __name__ == "__main__":
    for fn in (fig_3_1, fig_3_6, fig_3_7, fig_3_8, fig_3_9, fig_3_10, fig_3_11, fig_3_12, fig_12_1, fig_12_2, fig_12_3):
        fn()
    print("done")
