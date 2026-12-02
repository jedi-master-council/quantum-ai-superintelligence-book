"""Chapter 4 figures."""
import sys, json, math
import numpy as np
from figstyle import *
OUT = sys.argv[1] if len(sys.argv) > 1 else "fig"
D = json.load(open("data/lab4_results.json"))

def fig_4_1():
    """Amplitude amplification for 3 qubits, marked state 101: amplitudes after 0, 1 and 2 iterations."""
    N = 8; m = 5
    def amps(k):
        th = math.asin(1 / math.sqrt(N))
        am = math.sin((2 * k + 1) * th); ao = math.cos((2 * k + 1) * th) / math.sqrt(N - 1)
        return [am if i == m else ao for i in range(N)]
    fig = plt.figure(figsize=(W, 3.3))
    labels = [format(i, "03b") for i in range(N)]
    for j, k in enumerate((0, 1, 2)):
        ax = fig.add_axes([0.15 + j * 0.285, 0.25, 0.25, 0.60])
        a = amps(k)
        ax.bar(range(N), a, 0.7, color=[c("quantum") if i == m else f("today") for i in range(N)],
               ec=[c("quantum") if i == m else c("today") for i in range(N)], lw=0.8)
        ax.axhline(0, color=INK, lw=0.6)
        ax.set_ylim(-0.2, 1.18); ax.set_xticks([m]); ax.set_xticklabels(["101"])
        ax.set_title(f"after {k} iteration" + ("s" if k != 1 else ""), pad=4)
        ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
        if j == 0:
            ax.set_ylabel("Amplitude")
        else:
            ax.set_yticklabels([])
        ax.text(m, a[m] + 0.04, f"{a[m] ** 2:.2f}", ha="center", va="bottom")
    fig.text(0.55, 0.04, "Eight possible answers; the marked answer 101 is the dark bar. Number above the bar: probability of measuring it.",
             ha="center", va="bottom", wrap=True)
    save(fig, OUT, "Fig_4_1_amplitude_amplification")

def fig_4_2():
    s = D["sweep_3q"]
    it = [r["iterations"] for r in s]
    fig = plt.figure(figsize=(W, 3.6)); ax = fig.add_axes([0.14, 0.14, 0.84, 0.64])
    xs = np.linspace(0, 6, 300); th = math.asin(1 / math.sqrt(8))
    ax.plot(xs, np.sin((2 * xs + 1) * th) ** 2, color=GREY, lw=1.0, ls=(0, (4, 2)), label="theory")
    ax.plot(it, [r["ideal"] for r in s], "o", mfc="white", mec=c("today"), mew=1.5, ms=7, label="ideal simulator")
    ax.plot(it, [r["fez"] for r in s], "s-", color=c("quantum"), ms=6, lw=1.6, label="noise model of IBM Fez")
    ax.axhline(1 / 8, color=c("today"), lw=0.8, ls=":")
    ax.text(6.1, 1 / 8 + 0.02, "random\nguess", va="bottom", ha="right", color=GREY, linespacing=1.0)
    ax.set_xlabel("Grover iterations"); ax.set_ylabel("Probability of answer 101")
    ax.set_ylim(0, 1.05); ax.set_xticks(it)
    ax.grid(True, color="#C5CBD2", lw=0.5, ls=(0, (1, 2))); ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    ax.legend(loc="lower left", bbox_to_anchor=(-0.02, 1.0), ncol=2, frameon=False, handlelength=1.6, columnspacing=0.8)
    save(fig, OUT, "Fig_4_2_grover_iterations")

def fig_4_3():
    s = D["scaling"]; n = [r["n"] for r in s]
    fig = plt.figure(figsize=(W, 4.4)); ax = fig.add_axes([0.14, 0.30, 0.84, 0.54])
    ax.plot(n, [r["ideal"] for r in s], "o-", mfc="white", mec=c("today"), color=c("today"), mew=1.5, ms=7, label="ideal simulator")
    ax.plot(n, [r["fez"] for r in s], "s-", color=c("quantum"), ms=6, lw=1.8, label="Fez (Heron) noise")
    ax.plot(n, [r["sherbrooke"] for r in s], "^--", color=c("quantum"), mfc="white", ms=7, lw=1.4, label="Sherbrooke (Eagle) noise")
    ax.plot(n, [r["random_guess"] for r in s], ":", color=INK, lw=1.2, label="random guess")
    for r in s[1:]:
        last = r["n"] == s[-1]["n"]
        if last:
            ax.text(r["n"] + 0.09, r["fez"], f"{r['fez']:.2f}", ha="left", va="center", bbox=dict(fc="white", ec="none", pad=0.4))
        else:
            ax.text(r["n"] + 0.08, r["fez"] + 0.03, f"{r['fez']:.2f}", ha="left", bbox=dict(fc="white", ec="none", pad=0.4))
    ax.set_xticks(n); ax.set_ylim(0, 1.08); ax.set_xlim(n[0] - 0.2, n[-1] + 0.45)
    ax.set_xlabel("Qubits (search space of 2 to the power n answers)"); ax.set_ylabel("Probability of correct answer")
    top = ax.secondary_xaxis("top"); top.set_xticks(n); top.set_xticklabels([str(r["fez_2q"]) for r in s])
    top.set_xlabel("Two-qubit gates after transpilation (IBM Fez)")
    ax.grid(True, color="#C5CBD2", lw=0.5, ls=(0, (1, 2))); ax.set_axisbelow(True)
    ax.spines["right"].set_visible(False)
    fig.legend(loc="lower center", frameon=False, ncol=2, bbox_to_anchor=(0.5, 0.0), columnspacing=1.0)
    save(fig, OUT, "Fig_4_3_grover_scaling")

def fig_4_4():
    rows = [(2019, "Random-circuit sampling,\n53 qubits (Google)", 2022, "Same samples in about\n15 h on 512 GPUs"),
            (2023, "Kicked Ising dynamics,\n127 qubits (IBM)", 2023, "Tensor-network and\nPauli simulations, faster"),
            (2025, "Quantum Echoes,\nverifiable OTOC (Google)", None, "No classical match\npublished at writing"),
            (2026, "Sampling a 70-qubit\ncircuit (IBM), preprint", 2026, "All amplitudes in 37 min\non 256 GPUs, preprint")]
    H = 5.04; fig, ax = canvas(H)
    ax.text(0.02, H - 0.05, "Quantum claim", va="top", fontweight="bold")
    ax.text(2.50, H - 0.05, "Classical response", va="top", fontweight="bold")
    y = H - 0.40
    for qy, qt, cy, ct in rows:
        box(ax, 0.02, y - 0.92, 1.98, 0.92, qt, title=str(qy), k="quantum", align="left")
        if cy:
            box(ax, 2.50, y - 0.92, 1.98, 0.92, ct, title=str(cy), k="today", align="left")
            arrow(ax, 2.00, y - 0.46, 2.50, y - 0.46, color=GREY)
        else:
            box(ax, 2.50, y - 0.92, 1.98, 0.92, ct, title="open", k="missing", align="left", ls="--")
            arrow(ax, 2.00, y - 0.46, 2.50, y - 0.46, color=c("missing"), ls=(0, (4, 2)))
        y -= 1.14
    save(fig, OUT, "Fig_4_4_advantage_claims")

E4 = json.load(open("data/lab4_extensions_results.json"))

def fig_4_5():
    S = E4["shor15"]; k = list(range(16))
    di = [S["ideal_distribution"].get(str(i), 0) for i in k]; dn = [S["fez_distribution"].get(str(i), 0) for i in k]
    fig = plt.figure(figsize=(W, 3.7)); ax = fig.add_axes([0.14, 0.14, 0.84, 0.62])
    x = np.arange(16); w = 0.4
    ax.bar(x - w / 2, di, w, color=f("today"), ec=c("today"), lw=0.9, label="ideal simulator")
    ax.bar(x + w / 2, dn, w, color=c("quantum"), ec=c("quantum"), lw=0.9, label="IBM Fez noise model")
    ax.axhline(1 / 16, color=GREY, lw=0.8, ls=(0, (4, 3)), label="random guessing (1/16)")
    ax.set_xticks(x); ax.set_xticklabels([str(i) for i in x]); ax.set_xlabel("Measured value of the counting register (phase × 16)")
    ax.set_ylabel("Probability"); ax.set_ylim(0, 0.3)
    ax.yaxis.grid(True, color="#C5CBD2", lw=0.5, ls=(0, (1, 2))); ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    ax.legend(loc="lower left", bbox_to_anchor=(-0.16, 1.0), ncol=2, frameon=False, columnspacing=1.0)
    save(fig, OUT, "Fig_4_5_shor15")

def fig_4_6():
    I = E4["ising"]; t = I["times"]
    fig = plt.figure(figsize=(W, 3.9)); ax = fig.add_axes([0.15, 0.13, 0.82, 0.60])
    tt = np.array(t)
    ax.plot(t, I["exact"], "-", color=GREY, lw=1.8, label="exact evolution")
    ax.plot(t, I["trotter_ideal"], "o", color=c("quantum"), ms=5, mfc="white", label="Trotter circuit, ideal")
    ax.plot(t, I["trotter_fez"], "s", color=c("quantum"), ms=4, label="Trotter circuit, IBM Fez noise")
    ax.axhline(0, color=GREY, lw=0.6)
    ax.set_xlabel("Time (units of 1/J)"); ax.set_ylabel(r"Average magnetisation $\langle Z \rangle$"); ax.set_ylim(-0.15, 1.05)
    ax.grid(True, color="#C5CBD2", lw=0.5, ls=(0, (1, 2))); ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    ax.legend(loc="lower left", bbox_to_anchor=(-0.02, 1.0), ncol=1, frameon=False)
    save(fig, OUT, "Fig_4_6_ising_dynamics")

def fig_4_7():
    """Lab 4.5: the claim checker applied to six published results."""
    import os
    R = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "claim_checker_results.json")))["results"]
    short = {"kerenidis-prakash-2017": "Kerenidis and Prakash 2017", "arute-2019": "Arute et al. 2019", "kim-2023": "Kim et al. 2023",
             "bausch-2024": "Bausch et al. 2024", "echoes-2025": "Google Quantum AI 2025", "lab-5-2026": "Labs 5.1 and 5.2"}
    def outcome(v):
        if v.startswith("Counts against"): return "against " + v.split("Claim ")[1].split()[0], "secure"
        if v.startswith("Narrow"): return "narrow", "today"
        if v.startswith("Evidence"): return "for " + v.split("Claim ")[1].split(";")[0].strip(), "quantum"
        return "open", "missing"
    n = len(R); rh = 0.36; top_h = 0.62; key_h = 0.40
    H = top_h + n * rh + 0.10 + key_h; fig, ax = canvas(H)
    lx = 0.02; cx0 = 2.00; cw = 0.205; vx = cx0 + 7 * cw + 0.08
    top = H - 0.02
    ax.text(lx, top - top_h + 0.06, "Result", va="bottom", fontweight="bold")
    ax.text(cx0 + 3.5 * cw, top - 0.02, "Checklist item", ha="center", va="top", fontweight="bold")
    for j in range(7):
        ax.text(cx0 + (j + 0.5) * cw, top - top_h + 0.06, str(j + 1), ha="center", va="bottom", fontweight="bold")
    ax.text(vx + 0.02, top - top_h + 0.06, "Outcome", va="bottom", fontweight="bold")
    y = top - top_h
    ax.plot([lx, W - 0.02], [y, y], color=INK, lw=0.9)
    for i, r in enumerate(R):
        ym = y - rh / 2
        if i % 2 == 0:
            ax.add_patch(Rectangle((lx, y - rh), W - 0.04, rh, fc="#F3F5F7", ec="none", zorder=0))
        ax.text(lx + 0.04, ym, short[r["id"]], va="center")
        for j in range(7):
            v = r["items"][str(j + 1)]; xx = cx0 + (j + 0.5) * cw
            if v == "yes": ax.add_patch(Circle((xx, ym), 0.058, fc=INK, ec=INK, zorder=3))
            elif v == "no": ax.plot([xx], [ym], marker="x", ms=6.5, mew=1.8, color=c("secure"), zorder=3)
            elif v == "?": ax.text(xx, ym, "?", ha="center", va="center", color=GREY, fontweight="bold")
            else: ax.plot([xx - 0.06, xx + 0.06], [ym, ym], color=GREY, lw=1.2)
        lab, k = outcome(r["verdict"])
        ax.add_patch(FancyBboxPatch((vx, ym - 0.12), W - 0.04 - vx, 0.24, boxstyle="round,pad=0,rounding_size=0.03",
                                    fc=f(k), ec=c(k), lw=LW, ls="--" if k == "missing" else "-", zorder=2))
        ax.text(vx + (W - 0.04 - vx) / 2, ym, lab, ha="center", va="center", zorder=3)
        y -= rh
    ax.plot([lx, W - 0.02], [y, y], color=INK, lw=0.9)
    for j in range(8):
        ax.plot([cx0 + j * cw] * 2, [y, top - top_h], color="#C5CBD2", lw=0.5, zorder=1)
    ky = y - 0.22
    ax.add_patch(Circle((lx + 0.10, ky), 0.058, fc=INK, ec=INK)); ax.text(lx + 0.24, ky, "yes", va="center")
    ax.plot([lx + 0.78], [ky], marker="x", ms=6.5, mew=1.8, color=c("secure")); ax.text(lx + 0.92, ky, "no", va="center")
    ax.text(lx + 1.42, ky, "?", ha="center", va="center", color=GREY, fontweight="bold"); ax.text(lx + 1.56, ky, "not yet checked", va="center")
    ax.plot([lx + 3.00, lx + 3.12], [ky, ky], color=GREY, lw=1.2); ax.text(lx + 3.24, ky, "does not apply", va="center")
    save(fig, OUT, "Fig_4_7_claim_checker")


if __name__ == "__main__":
    for fn in (fig_4_1, fig_4_2, fig_4_3, fig_4_4, fig_4_5, fig_4_6):
        fn()
    print("done")
    fig_4_7()
