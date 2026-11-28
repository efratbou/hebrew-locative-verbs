"""Figures for the §5 chapter (docs/SECTION_5.md), O5b, D-081.

Report-only. Reads ONLY the verified O5a tables in results/loc/section5/ and writes
results/loc/section5_figures/: f1..f5 as PNG (200 dpi) + SVG, the exact plotted values in
figure_data/*.csv, and manifest.json (sha256 of every input and output, and of this script).
It changes no pipeline output; results/loc/section5/ is never written.

Run:  uv run python scripts/section5_figures.py
Deterministic: fixed SVG hash salt, no date / software metadata, fixed ordering.

Hebrew: matplotlib >= 3.11 lays text out with the Unicode bidi algorithm (verified by a
pixel test at O5b: raw logical Hebrew renders right to left, brackets mirrored), so labels
are passed in logical order, unchanged. main() refuses an older matplotlib. Every figure
is checked visually and by the pixel test after rendering.
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "results" / "loc" / "section5"
OUT = ROOT / "results" / "loc" / "section5_figures"
DATA = OUT / "figure_data"
SCRIPT_VERSION = "section5-figures-v1"  # rtl pass-through

CORPORA = ["mikra", "hazal", "medieval", "haskala", "modern"]
CORPUS_HE = {
    "mikra": "מקרא",
    "hazal": 'חז"ל',
    "medieval": "ימי הביניים",
    "haskala": "השכלה",
    "modern": "עברית מודרנית",
}

# Palette: reference categorical slots (dataviz skill), validated for these adjacency orders.
INK = "#191919"
INK2 = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
C_A = "#257de0"        # Frame A / class A
C_AB = "#00b894"       # class A/B
C_B = "#f47230"        # Frame B / class B
C_AMB = "#6a4ce2"      # AMBIGUOUS
C_NL = "#f2a600"       # NON_LOCATIVE
C_NONE = "#d4d4d4"     # no decision (UNDETERMINED / INSUFFICIENT_EVIDENCE / NOT_TESTABLE)
C_ATT = "#008a17"      # IDENTITY_ATTESTED
C_CE = "#ee7fac"       # COUNTEREXAMPLE
WHITE_TEXT_ON = {C_A, C_AMB, C_ATT, C_B, C_AB}

# ---------------------------------------------------------------- Hebrew labels
def rtl(s: str) -> str:
    """Labels stay in logical order: matplotlib >= 3.11 applies the bidi algorithm itself."""
    return s


# ---------------------------------------------------------------- io helpers
def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read_csv(name: str) -> list[dict]:
    with open(SRC / name, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def write_data(name: str, header: list[str], rows: list[list]) -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    with open(DATA / name, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def wide(section: str, measure: str) -> dict[str, tuple[float | None, float | None]]:
    """(n, value) per corpus from cross_period_wide.csv."""
    for r in WIDE:
        if r["section"] == section and r["measure"] == measure:
            out = {}
            for c in CORPORA:
                n = r[f"{c}_n"]
                v = r[f"{c}_value"]
                out[c] = (float(n) if n != "" else None, float(v) if v != "" else None)
            return out
    raise KeyError((section, measure))


def setup() -> None:
    plt.rcParams.update({
        "font.family": "Arial",
        "font.size": 10,
        "axes.edgecolor": AXIS,
        "axes.labelcolor": INK2,
        "xtick.color": INK2,
        "ytick.color": INK,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "svg.hashsalt": "section5-figures",
        "svg.fonttype": "path",
    })


def save(fig, stem: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{stem}.png", dpi=200, bbox_inches="tight", metadata={"Software": None})
    fig.savefig(OUT / f"{stem}.svg", bbox_inches="tight", metadata={"Date": None, "Creator": None})
    plt.close(fig)


def pct(v: float) -> str:
    return f"{100 * v:.1f}%"


def share_axis(ax, label: str) -> None:
    ax.set_xlim(0, 1)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_xlabel(rtl(label))
    ax.tick_params(axis="y", length=0)


def stacked(ax, cats, series, total_label=None, min_label=0.05, hatch=None, ylabels=None):
    """Horizontal 100% stacked bars. series = [(name, color, {corpus: share})].

    With hatch, the bars are drawn hatched (exploratory) and each value label sits on a small
    box of the segment's own colour, so the hatching never crosses the digits."""
    ys = list(range(len(cats)))[::-1]
    for y, c in zip(ys, cats):
        left = 0.0
        for name, color, vals in series:
            v = vals[c]
            if v <= 0:
                continue
            ax.barh(y, v, left=left, height=0.62, color=color, edgecolor="white", linewidth=1.2,
                    hatch=hatch)
            if v >= min_label:
                tc = "white" if color in WHITE_TEXT_ON else INK
                box = (dict(boxstyle="square,pad=0.15", facecolor=color, edgecolor="none")
                       if hatch else None)
                ax.text(left + v / 2, y, pct(v), ha="center", va="center", fontsize=8.5, color=tc,
                        bbox=box)
            left += v
        if total_label:
            ax.text(1.01, y, total_label[c], ha="left", va="center", fontsize=8.5, color=INK2,
                    transform=ax.get_yaxis_transform())
    ax.set_yticks(ys)
    ax.set_yticklabels(ylabels or [rtl(CORPUS_HE[c]) for c in cats])


def legend(ax, items, ncol, y=1.02):
    handles = [Patch(facecolor=col, edgecolor="white", label=rtl(lbl), hatch=h)
               for lbl, col, h in items]
    ax.legend(handles=handles, ncol=ncol, loc="lower right", bbox_to_anchor=(1.0, y),
              frameon=False, fontsize=8.5, handlelength=1.2, columnspacing=1.0)


# ---------------------------------------------------------------- F1
def fig1() -> None:
    order = [("A", "מבנה A", C_A), ("B", "מבנה B", C_B), ("AMBIGUOUS", "דו-משמעי", C_AMB),
             ("NON_LOCATIVE", "לא לוקטיבי", C_NL), ("UNDETERMINED", "מבנה לא נקבע", C_NONE)]
    inst = wide("coverage", "instances")
    rows, series = [], []
    for m, he, col in order:
        d = wide("outcome", m)
        series.append((he, col, {c: d[c][1] for c in CORPORA}))
        for c in CORPORA:
            rows.append([c, m, int(d[c][0]), int(inst[c][0]), d[c][1]])
    write_data("f1_outcomes.csv", ["corpus", "outcome", "n", "instances", "share"], rows)
    fig, ax = plt.subplots(figsize=(8.2, 3.4))
    stacked(ax, CORPORA, series,
            total_label={c: rtl(f"n = {int(inst[c][0]):,}") for c in CORPORA})
    share_axis(ax, "שיעור המופעים בכל מאגר")
    legend(ax, [(he, col, None) for _, he, col in order], ncol=5)
    ax.set_title(rtl("קביעת המבנה במופעים, לפי מאגר"), loc="right", color=INK,
                 fontsize=11, pad=26)
    save(fig, "f1_outcomes")


# ---------------------------------------------------------------- F2
def fig2() -> None:
    order = [("A", "A", C_A), ("A/B", "A/B", C_AB), ("B", "B", C_B),
             ("AMBIGUOUS", "דו-משמעי", C_AMB), ("NON_LOCATIVE", "לא לוקטיבי", C_NL),
             ("INSUFFICIENT_EVIDENCE", "עדות לא מספקת", C_NONE)]
    keys = wide("class", "keys")
    agree = wide("class_vs_paper", "class_equals_paper")
    rows, series = [], []
    for m, he, col in order:
        d = wide("class", m)
        series.append((he, col, {c: d[c][1] for c in CORPORA}))
        for c in CORPORA:
            rows.append([c, m, int(d[c][0]), int(keys[c][0]), d[c][1]])
    for c in CORPORA:
        n, v = agree[c]
        rows.append([c, "class_equals_paper", int(n), round(n / v) if v else "", v])
    write_data("f2_classes.csv", ["corpus", "measure", "n", "denominator", "share"], rows)

    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(9.8, 3.5), sharey=True,
                                  gridspec_kw={"width_ratios": [3.2, 1], "wspace": 0.12})
    stacked(ax, CORPORA, series, total_label=None,
            ylabels=[rtl(f"{CORPUS_HE[c]} (n = {int(keys[c][0]):,})") for c in CORPORA])
    share_axis(ax, "שיעור המפתחות בכל מאגר")
    legend(ax, [(he, col, None) for _, he, col in order], ncol=6)
    ys = list(range(len(CORPORA)))[::-1]
    for y, c in zip(ys, CORPORA):
        n, v = agree[c]
        ax2.plot([0, v], [y, y], color=AXIS, linewidth=1.2)
        ax2.plot(v, y, "o", color=INK, markersize=7)
        ax2.text(v + 0.07, y, pct(v), va="center", fontsize=8.5, color=INK)
    share_axis(ax2, "התאמה לסיווג המאמר")
    ax2.set_xticks([0, 0.5, 1.0])
    ax2.set_xticklabels(["0%", "50%", "100%"])
    ax2.tick_params(axis="y", length=0, labelleft=False)
    ax.set_title(rtl("סיווג המפתחות (k = 1) והתאמתו לסיווג המאמר"), loc="right",
                 color=INK, fontsize=11, pad=26)
    save(fig, "f2_classes")


# ---------------------------------------------------------------- F3
def fig3() -> None:
    keys = wide("identity", "keys_A/B")
    prim = [("IDENTITY_ATTESTED", "זהות מתועדת", C_ATT), ("COUNTEREXAMPLE", "דוגמה נגדית", C_CE),
            ("NOT_TESTABLE", "לא ניתן לבדיקה", C_NONE)]
    rows, s1, s2 = [], [], []
    for m, he, col in prim:
        d1 = wide("identity", m)
        d2 = wide("identity_m", f"m2_{m}")
        s1.append((he, col, {c: d1[c][1] for c in CORPORA}))
        s2.append((he, col, {c: d2[c][1] for c in CORPORA}))
        for c in CORPORA:
            rows.append([c, "m1 (primary)", m, int(d1[c][0]), int(keys[c][0]), d1[c][1]])
            rows.append([c, "m2 (exploratory)", m, int(d2[c][0]), int(keys[c][0]), d2[c][1]])
    write_data("f3_identity.csv", ["corpus", "view", "verdict", "n", "keys_A/B", "share"], rows)

    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(10.2, 3.6), sharey=True,
                                  gridspec_kw={"wspace": 0.12})
    stacked(ax, CORPORA, s1)
    stacked(ax2, CORPORA, s2, hatch="//", min_label=0.07)
    share_axis(ax, "שיעור מתוך הפעלים שסווגו A/B")
    share_axis(ax2, "שיעור מתוך הפעלים שסווגו A/B")
    ax2.tick_params(axis="y", labelleft=False)
    ys = list(range(len(CORPORA)))[::-1]
    for c, y in zip(CORPORA, ys):
        ax2.text(1.01, y, rtl(f"n = {int(keys[c][0])}"), ha="left", va="center", fontsize=8.5,
                 color=INK2, transform=ax2.get_yaxis_transform())
    ax.set_title(rtl("ניתוח ראשי: m = 1"), loc="right", color=INK, fontsize=10)
    ax2.set_title(rtl("ניתוח גישושי: m = 2 (הוגדר בדיעבד)"), loc="right", color=INK2,
                  fontsize=10)
    legend(ax2, [(he, col, None) for _, he, col in prim], ncol=3, y=1.10)
    fig.suptitle(rtl("זהות מילת היחס בפעלים שסווגו A/B"), x=0.9, ha="right", y=1.08,
                 color=INK, fontsize=11)
    save(fig, "f3_identity")


# ---------------------------------------------------------------- F4
def fig4() -> None:
    groups = [
        ("A/B: Location PP (Frame A)", "פועלי A/B: מקום ההעתקה (מבנה A)", C_AB, "o", True),
        ("A/B: Locatum PP (Frame B)", "פועלי A/B: אובייקט ההעתקה (מבנה B)", C_AB, "o", False),
        ("A: Location PP (Frame A)", "פועלי A: מקום ההעתקה (מבנה A)", C_A, "s", True),
        ("B: Locatum PP (Frame B)", "פועלי B: אובייקט ההעתקה (מבנה B)", C_B, "^", True),
    ]
    summ = [r for r in read_csv("base_rate_summary.csv") if r["grouping"] == "paper_class"]
    idx = {(r["corpus"], r["group"]): r for r in summ}
    rows = []
    fig, ax = plt.subplots(figsize=(8.2, 4.6))
    ybase = list(range(len(CORPORA)))[::-1]
    offs = [0.27, 0.09, -0.09, -0.27]
    for (g, he, col, mk, filled), off in zip(groups, offs):
        for c, yb in zip(CORPORA, ybase):
            r = idx[(c, g)]
            v, lo, hi = float(r["share_B_or_MIN"]), float(r["ci95_low"]), float(r["ci95_high"])
            y = yb + off
            ax.plot([lo, hi], [y, y], color=col, linewidth=1.6, solid_capstyle="round")
            ax.plot(v, y, mk, markersize=7, color=col, markerfacecolor=col if filled else "white",
                    markeredgewidth=1.6)
            rows.append([c, g, int(r["n_pp"]), int(r["n_keys"]), v, lo, hi])
    write_data("f4_base_rate.csv",
               ["corpus", "group (paper class)", "n_pp", "n_keys", "share_B_or_MIN", "ci95_low",
                "ci95_high"], rows)
    ax.set_yticks(ybase)
    ax.set_yticklabels([rtl(CORPUS_HE[c]) for c in CORPORA])
    for yb in ybase[:-1]:
        ax.axhline(yb - 0.5, color=GRID, linewidth=0.8)
    ax.set_ylim(-0.5, len(CORPORA) - 0.5)
    share_axis(ax, "שיעור צירופי היחס הפותחים במילת היחס ב- או מן (רווח סמך 95%)")
    handles = [Line2D([0], [0], marker=mk, color=col, markerfacecolor=col if filled else "white",
                      markeredgewidth=1.6, linewidth=1.6, label=rtl(he))
               for _, he, col, mk, filled in groups]
    ax.legend(handles=handles, ncol=2, loc="lower right", bbox_to_anchor=(1.0, 1.02),
              frameon=False, fontsize=8.5)
    ax.set_title(rtl("שכיחות מילות היחס ב- ומן בצירופי היחס, לפי סיווג הפועל במאמר"), loc="right",
                 color=INK, fontsize=11, pad=44)
    save(fig, "f4_base_rate")


# ---------------------------------------------------------------- F5
def fig5() -> None:
    rows_in = [r for r in read_csv("mh_predictions.csv")
               if r["prediction"] == "lost_frame_A_survives"]
    # The paper's §8.2 list names 8 verbs: שם, הסיר, היזה, ירה, אסף, חסך, גזל, מחה (p. 30).
    # The lexicon represents them by 9 entries: 'spare' has its Modern spelling חסך.S and its
    # Biblical spelling חשך.S. Rows follow the paper's order; the two spellings are adjacent
    # and grouped, so the figure shows 8 verbs, not 9.
    paper_order = ["שים.S", "סור.C", "נזה.C", "ירה.S", "אסף.S", "חסך.S", "חשך.S", "גזל.S",
                   "מחה.S"]
    paper_verb = {e: i + 1 for i, e in enumerate(paper_order)}
    paper_verb["חשך.S"] = paper_verb["חסך.S"]
    for e in ["גזל.S", "מחה.S"]:
        paper_verb[e] -= 1
    recs = []
    for r in rows_in:
        na, nb = int(r["modern_n_a"]), int(r["modern_n_b"])
        share = nb / (na + nb) if na + nb else 0.0
        recs.append((r["entry"], r["citation"], na, nb, share, r["verdict_k1"],
                     r["modern_class_k1"], r["modern_class_k3"], r["expl_modern_class_strong"],
                     paper_verb[r["entry"]]))
    assert sorted(t[0] for t in recs) == sorted(paper_order), "unexpected §8.2 entries"
    assert len({t[9] for t in recs}) == 8
    recs.sort(key=lambda t: paper_order.index(t[0]))
    write_data("f5_lost_alternation.csv",
               ["entry", "citation", "modern_n_a", "modern_n_b", "share_B", "verdict_k1",
                "modern_class_k1", "modern_class_k3", "expl_modern_class_strong",
                "paper_verb_no (1-8, the paper's §8.2 order)"],
               [list(t) for t in recs])
    fig, ax = plt.subplots(figsize=(8.4, 4.6))
    binyan = {"S": "קל", "I": "פיעל", "C": "הפעיל"}
    special = {"חסך.S": "חסך (קל), הכתיב בעברית המודרנית",
               "חשך.S": "חשך (קל), הכתיב המקראי של אותו פועל"}
    ys = list(range(len(recs)))[::-1]
    for y, (entry, cit, na, nb, share, verdict, *_rest) in zip(ys, recs):
        if entry in special:
            ax.axhspan(y - 0.5, y + 0.5, color="#f3f3f3", zorder=0, linewidth=0)
        col = C_B if verdict == "inconsistent" else C_NONE
        ax.barh(y, share, height=0.6, color=col, edgecolor="white", zorder=2)
        ax.text(share + 0.01, y, f"A = {na:,}   B = {nb:,}", va="center", ha="left", fontsize=8.5,
                color=INK2, zorder=3)

    def vlabel(entry: str, cit: str) -> str:
        if entry in special:
            return special[entry]
        root, tmpl = entry.split(".")
        return f"{cit} ({binyan[tmpl]})" if cit == root else f"{cit} (שורש {root}, {binyan[tmpl]})"

    ax.set_yticks(ys)
    ax.set_yticklabels([rtl(vlabel(t[0], t[1])) for t in recs])
    ax.set_ylim(-0.5, len(recs) - 0.5)
    ax.set_xlim(0, 0.6)
    ax.set_xticks([0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6])
    ax.set_xticklabels([f"{x}%" for x in (0, 10, 20, 30, 40, 50, 60)])
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel(rtl("שיעור מבנה B מתוך המופעים שמבנם נקבע (עברית מודרנית)"))
    handles = [Patch(facecolor=C_B, label=rtl("אינו תואם את התחזית (k = 1)")),
               Patch(facecolor=C_NONE, label=rtl("תואם את התחזית (k = 1)"))]
    ax.legend(handles=handles, ncol=2, loc="lower right", bbox_to_anchor=(1.0, 1.02),
              frameon=False, fontsize=8.5)
    ax.text(1.0, -0.20, rtl("ליד כל עמודה: מספר המופעים שנקבעו כמבנה A וכמבנה B. "
                            "אלה קביעות אוטומטיות של המערכת, שלא נבדקו."),
            transform=ax.transAxes, ha="right", fontsize=8, color=INK2)
    ax.text(1.0, -0.26, rtl("תשע שורות לשמונה פעלים: הפועל חסך מיוצג בשני כתיביו (הרקע האפור)."),
            transform=ax.transAxes, ha="right", fontsize=8, color=INK2)
    ax.set_title(rtl("שמונת הפעלים שלפי המאמר איבדו את החילוף בעברית המודרנית (סעיף 8.2 במאמר)"),
                 loc="right", color=INK, fontsize=11, pad=26)
    save(fig, "f5_lost_alternation")


# ---------------------------------------------------------------- main
def main() -> int:
    global WIDE
    major, minor = (int(x) for x in matplotlib.__version__.split(".")[:2])
    if (major, minor) < (3, 11):
        raise SystemExit("matplotlib >= 3.11 is required (bidi text layout); found "
                         + matplotlib.__version__)
    setup()
    WIDE = read_csv("cross_period_wide.csv")
    fig1()
    fig2()
    fig3()
    fig4()
    fig5()
    inputs = sorted(p for p in SRC.glob("*.csv"))
    outputs = sorted([*OUT.glob("f[1-5]_*.png"), *OUT.glob("f[1-5]_*.svg"), *DATA.glob("*.csv")])
    manifest = {
        "script": "scripts/section5_figures.py",
        "script_version": SCRIPT_VERSION,
        "script_sha256": sha256(Path(__file__)),
        "matplotlib": matplotlib.__version__,
        "python": sys.version.split()[0],
        "source_manifest_sha256": sha256(SRC / "manifest.json"),
        "inputs": {p.relative_to(ROOT).as_posix(): sha256(p) for p in inputs},
        "outputs": {p.relative_to(ROOT).as_posix(): sha256(p) for p in outputs},
        "status": "report-only figures (D-081); values are the O5a tables, unchanged",
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                                       encoding="utf-8")
    print(f"OK: {len(outputs)} files -> results/loc/section5_figures/")
    return 0


WIDE: list[dict] = []

if __name__ == "__main__":
    raise SystemExit(main())
