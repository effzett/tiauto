"""Erzeugt Veranschaulichungsgrafiken zu Toleranzintervallen (Normalverteilung).
k-Faktoren aus src/tolerance_intervals.py (tiauto 1.4.0)."""
import sys, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats

sys.path.insert(0, sys.argv[1])          # Pfad zu korrektur-1.4.0
from src.tolerance_intervals import k_factor
OUT = sys.argv[2]
os.makedirs(OUT, exist_ok=True)

BLUE, BLUE_L = "#257de0", "#cfe2f8"
ORANGE = "#f47230"
INK, INK2, GRID = "#191919", "#666666", "#d9d9d9"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10.5,
    "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
    "ytick.color": INK2, "text.color": INK, "axes.spines.top": False,
    "axes.spines.right": False, "axes.spines.left": False,
    "axes.formatter.use_locale": False, "pdf.fonttype": 42, "svg.fonttype": "none",
})

def de(x, d=2):
    return f"{x:.{d}f}".replace(".", ",")

MU, SIG, N, P, G = 50.0, 2.0, 20, 0.90, 0.95
rng = np.random.default_rng(20261216)
data = rng.normal(MU, SIG, N)
xbar, s = data.mean(), data.std(ddof=1)
x = np.linspace(MU - 4.6*SIG, MU + 4.6*SIG, 800)
pdf = stats.norm.pdf(x, MU, SIG)
ymax = pdf.max()

def save(fig, name):
    for ext in ("png", "svg", "pdf"):
        fig.savefig(f"{OUT}/{name}.{ext}", dpi=200 if ext == "png" else None,
                    bbox_inches="tight", facecolor="white")
    plt.close(fig)

def panel(ax, side, title_on=True, compact=False):
    k = k_factor(N, P, G, side)
    L = xbar - k*s if side in ("two-sided", "lower") else None
    U = xbar + k*s if side in ("two-sided", "upper") else None
    lo = L if L is not None else x[0]
    hi = U if U is not None else x[-1]
    cover = stats.norm.cdf(hi, MU, SIG) - stats.norm.cdf(lo, MU, SIG)
    m = (x >= lo) & (x <= hi)
    ax.fill_between(x, 0, pdf, color="#eeeeee", lw=0)
    ax.fill_between(x[m], 0, pdf[m], color=BLUE_L, lw=0)
    ax.plot(x, pdf, color=INK2, lw=1.6)
    # Messwerte
    ax.plot(data, np.full(N, -0.06*ymax), "o", ms=5.5, color=INK,
            mec="white", mew=0.8, clip_on=False)
    ax.axvline(xbar, ymin=0.0, ymax=0.93, color=INK2, lw=1, ls=(0, (2, 2)))
    ax.text(xbar, ymax*1.13, "x̄", ha="center", va="bottom", color=INK2)
    # Grenzen
    for b, lab in ((L, "L = x̄ − k·s"), (U, "U = x̄ + k·s")):
        if b is None: continue
        ax.axvline(b, ymin=0.0, ymax=0.93, color=BLUE, lw=2)
        ax.text(b, ymax*1.13, f"{lab}\n= {de(b)}", ha="center", va="bottom",
                color=BLUE, fontsize=9.5, fontweight="bold")
    # Pfeil über das Intervall
    a0 = L if L is not None else x[0] + 0.3
    a1 = U if U is not None else x[-1] - 0.3
    yarr = ymax*0.55 if side == "two-sided" else ymax*0.55
    style = "<|-|>" if side == "two-sided" else ("<|-" if side == "upper" else "-|>")
    ax.annotate("", xy=(a1, yarr), xytext=(a0, yarr),
                arrowprops=dict(arrowstyle=style, color=BLUE, lw=1.4,
                                shrinkA=0, shrinkB=0, mutation_scale=12))
    cx = MU if side == "two-sided" else (a0 + a1)/2
    ax.text(cx, yarr + ymax*0.04, f"mindestens {int(P*100)} % der Grundgesamtheit\n"
            f"(in diesem Beispiel tatsächlich {de(cover*100, 1)} %)",
            ha="center", va="bottom", color=INK, fontsize=9.5,
            bbox=dict(fc="white", ec="none", pad=1.5))
    if side != "two-sided" and not compact:
        ax.text(cx, yarr - ymax*0.05, "Intervall nach unten offen" if side == "upper"
                else "Intervall nach oben offen", ha="center", va="top", color=INK2, fontsize=9,
                bbox=dict(fc="white", ec="none", pad=1.5))
    names = {"two-sided": "Beidseitig", "upper": "Einseitig oben",
             "lower": "Einseitig unten"}
    ax.annotate(f"{names[side]}  ·  k = {de(k, 3)}", xy=(0, 1), xycoords="axes fraction",
                xytext=(0, 58), textcoords="offset points", fontsize=12,
                fontweight="bold", va="bottom")
    ax.annotate(texts[side], xy=(0, 1), xycoords="axes fraction",
                xytext=(0, 42), textcoords="offset points", fontsize=9.5,
                color=INK2, va="bottom")
    ax.set_yticks([]); ax.set_ylim(-0.1*ymax, ymax*1.12)
    ax.set_xlim(x[0], x[-1])
    ax.grid(False)
    return k, L, U

foot = (f"Simulierte Beispieldaten: n = {N} Messwerte (Punkte) aus einer Normalverteilung "
        f"(μ = {de(MU,0)}, σ = {de(SIG,0)}; graue Kurve).\n"
        f"Abdeckung p = {de(P,2)}, Konfidenz γ = {de(G,2)}; k nach tiauto 1.4.0 (exakt).  "
        f"Stichprobe: x̄ = {de(xbar)}, s = {de(s)}.")

texts = {
  "two-sided": "Mit 95 % Konfidenz liegen mindestens 90 % der Grundgesamtheit zwischen L und U.",
  "upper": "Mit 95 % Konfidenz liegen mindestens 90 % der Grundgesamtheit unterhalb von U.",
  "lower": "Mit 95 % Konfidenz liegen mindestens 90 % der Grundgesamtheit oberhalb von L.",
}
fn = {"two-sided": "ti_beidseitig", "upper": "ti_einseitig_oben", "lower": "ti_einseitig_unten"}
for side in ("two-sided", "upper", "lower"):
    fig, ax = plt.subplots(figsize=(8, 4.2))
    panel(ax, side)
    ax.set_xlabel("Messwert")
    fig.text(0.125, -0.07, foot, fontsize=8, color=INK2, ha="left", va="top")
    save(fig, fn[side])

# Übersicht: drei Panels
fig, axs = plt.subplots(3, 1, figsize=(8, 10), sharex=True)
for ax, side in zip(axs, ("two-sided", "upper", "lower")):
    panel(ax, side, compact=True)
axs[-1].set_xlabel("Messwert")
fig.subplots_adjust(hspace=0.75)
fig.text(0.125, 0.04, foot, fontsize=8, color=INK2, ha="left", va="top")
save(fig, "ti_uebersicht")

# Konfidenz: wiederholte Stichproben
M = 50
rng2 = np.random.default_rng(7)
k2 = k_factor(N, P, G, "two-sided")
fig, ax = plt.subplots(figsize=(8, 7.5))
z = stats.norm.ppf(0.5 + P/2)
ax.axvspan(MU - z*SIG, MU + z*SIG, color="#f0f0f0", lw=0)
ax.text(MU, M + 1.2, f"zur Orientierung: zentrale {int(P*100)} % der Grundgesamtheit",
        ha="center", va="bottom", color=INK2, fontsize=9)
miss = 0
for i in range(M):
    d = rng2.normal(MU, SIG, N)
    m_, s_ = d.mean(), d.std(ddof=1)
    lo, hi = m_ - k2*s_, m_ + k2*s_
    cov = stats.norm.cdf(hi, MU, SIG) - stats.norm.cdf(lo, MU, SIG)
    ok = cov >= P
    miss += (not ok)
    c = BLUE if ok else ORANGE
    ax.plot([lo, hi], [i+1, i+1], color=c, lw=2.2 if ok else 2.8,
            solid_capstyle="round")
    ax.plot(m_, i+1, "o", ms=3.5, color=c)
    if not ok:
        ax.text(hi + 0.25, i+1, f"nur {de(cov*100,1)} %", va="center",
                fontsize=8.5, color=ORANGE, fontweight="bold")
ax.set_ylim(0, M + 3.5); ax.set_yticks([1, 10, 20, 30, 40, 50])
ax.set_ylabel("Stichprobe Nr.")
ax.set_xlim(MU - 4.2*SIG, MU + 3.9*SIG)
ax.set_xlabel("Messwert")
ax.spines["left"].set_visible(True)
ax.set_title("Was bedeutet „95 % Konfidenz“?", loc="left",
             fontsize=12, fontweight="bold", pad=46)
ax.text(0, 1.045, f"{M} Stichproben aus derselben Grundgesamtheit, je ein beidseitiges "
        f"Toleranzintervall (p = {de(P,2)}, γ = {de(G,2)}).", transform=ax.transAxes,
        fontsize=9.5, color=INK2)
from matplotlib.lines import Line2D
ax.legend(handles=[Line2D([], [], color=BLUE, lw=2.2, label="enthält ≥ 90 % der Grundgesamtheit"),
                   Line2D([], [], color=ORANGE, lw=2.8, label="enthält < 90 % (Fehlschlag)")],
          loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, frameon=False, fontsize=9,
          borderaxespad=0.2, handlelength=1.8)
fig.text(0.125, 0.025,
         f"Simulation: Hier verfehlen {miss} von {M} Intervallen die Abdeckung. Auf lange Sicht "
         f"sind es 5 % (1 − γ);\nin welcher Stichprobe das passiert, sieht man der "
         f"einzelnen Stichprobe nicht an. Grundgesamtheit N(μ = {de(MU,0)}, σ = {de(SIG,0)}), "
         f"n = {N}, k = {de(k2,3)}.",
         fontsize=8, color=INK2, va="top")
save(fig, "ti_konfidenz_simulation")
print("k", {sd: k_factor(N, P, G, sd) for sd in ("two-sided", "upper", "lower")}, "miss", miss)
