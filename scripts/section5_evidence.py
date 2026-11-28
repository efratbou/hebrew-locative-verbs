"""Evidence map for the §5 chapter (docs/SECTION_5.md), O5b, D-081.

Report-only. Every number the chapter may cite is computed here BY CODE from a verified source
and written with its provenance (file, selector, field) to
results/loc/section5_figures/evidence_map.csv (+ .md for reading). The chapter's Appendix A is
built from this map, and the QC checker compares the chapter's numbers against it.

Sources:
  results/loc/section5/*.csv              the O5a tables (verified; in git)
  annotation/gold/VALIDATION_CHOICE.json  the G5 ledger (in git)
  four aggregate-only JSONs from data/ (local, not in git) are COPIED byte for byte to
  results/loc/section5_figures/evidence_sources/ so that every cited number lives in the repo:
    data/loc/g6/{mikra,modern}-test.score.json                    (G6 aggregates)
    data/loc/diagnose/diagnose-d076-a0e6678/summary.json          (D-076 diagnosis)
    data/loc/mikra/mikra-lexicon-bhsa-42ab7537e7/compare-R0/summary.json  (BHSA sensitivity)
  They hold counts and rates only (no corpus text, no item labels).

Run:  uv run python scripts/section5_evidence.py
"""
from __future__ import annotations

import csv
import hashlib
import json
import shutil
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
S5 = ROOT / "results" / "loc" / "section5"
OUT = ROOT / "results" / "loc" / "section5_figures"
EV = OUT / "evidence_sources"
CORPORA = ["mikra", "hazal", "medieval", "haskala", "modern"]

COPIES = {
    "mikra-test.score.json": ROOT / "data/loc/g6/mikra-test.score.json",
    "modern-test.score.json": ROOT / "data/loc/g6/modern-test.score.json",
    "diagnose-d076-summary.json": ROOT / "data/loc/diagnose/diagnose-d076-a0e6678/summary.json",
    "mikra-bhsa-compare-summary.json":
        ROOT / "data/loc/mikra/mikra-lexicon-bhsa-42ab7537e7/compare-R0/summary.json",
}

ROWS: list[dict] = []


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


def csv_rows(name: str) -> list[dict]:
    with open(S5 / name, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def add(cid: str, what: str, value, source: str, selector: str, field: str, status: str) -> None:
    ROWS.append({"id": cid, "what": what, "value": value, "source": source, "selector": selector,
                 "field": field, "status": status})


def jget(d, path: str):
    for k in path.split("."):
        d = d[k]
    return d


def main() -> int:
    EV.mkdir(parents=True, exist_ok=True)
    copied = {}
    for name, src in COPIES.items():
        dst = EV / name
        shutil.copyfile(src, dst)
        assert sha256(dst) == sha256(src)
        copied[name] = {"from": rel(src), "sha256": sha256(dst)}

    # ---------------------------------------------------------------- cross_period_wide
    wide = csv_rows("cross_period_wide.csv")
    W = {(r["section"], r["measure"]): r for r in wide}
    src_w = "results/loc/section5/cross_period_wide.csv"

    def w(section, measure, cid_base, what, status, use_value=True, use_n=True):
        r = W[(section, measure)]
        for c in CORPORA:
            if use_n and r[f"{c}_n"] != "":
                add(f"{cid_base}.{c}.n", f"{what} ({c}): count", r[f"{c}_n"], src_w,
                    f"section={section}, measure={measure}", f"{c}_n", status)
            if use_value and r[f"{c}_value"] != "":
                add(f"{cid_base}.{c}.share", f"{what} ({c}): share", r[f"{c}_value"], src_w,
                    f"section={section}, measure={measure}", f"{c}_value", status)

    w("coverage", "instances", "cov.instances", "lexicon-verb instances", "primary", use_value=False)
    for m in ["A", "B", "AMBIGUOUS", "NON_LOCATIVE", "UNDETERMINED", "decided_A_or_B"]:
        w("outcome", m, f"out.{m}", f"instance outcome {m}", "primary")
    for m in ["keys", "A", "A/B", "B", "AMBIGUOUS", "NON_LOCATIVE", "INSUFFICIENT_EVIDENCE"]:
        w("class", m, f"cls.{m}", f"key class {m}", "primary")
    for m in ["class_equals_paper", "f1_A", "f1_A/B", "f1_B"]:
        w("class_vs_paper", m, f"cvp.{m}", f"class vs paper {m}", "primary")
    for m in ["keys_class_changes_at_k2", "keys_class_changes_at_k3"]:
        w("class", m, f"sens.{m}", f"sensitivity {m}", "sensitivity")
    for m in ["keys_A/B", "IDENTITY_ATTESTED", "COUNTEREXAMPLE", "NOT_TESTABLE",
              "al_as_b_IDENTITY_ATTESTED", "al_as_b_COUNTEREXAMPLE", "al_as_b_NOT_TESTABLE",
              "attested_shares_B", "attested_shares_MIN", "attested_shares_B_or_MIN",
              "attested_other_family_only"]:
        w("identity", m, f"id.{m}", f"identity {m}", "primary")
    for m in ["m2_IDENTITY_ATTESTED", "m2_COUNTEREXAMPLE", "m2_NOT_TESTABLE", "m3_IDENTITY_ATTESTED",
              "m3_COUNTEREXAMPLE", "m3_NOT_TESTABLE", "dominant_SAME", "dominant_DIFFERENT",
              "counterexamples_not_ce_at_m2", "counterexamples_single_instance_frame"]:
        w("identity_m", m, f"expl.{m}", f"exploratory identity {m}", "exploratory")
    for m in ["strong_decided_keys", "contrary_to_paper_keys", "contrary_weak_only",
              "contrary_single_instance", "agree_strong_on_strong_decided",
              "agree_all_rules_on_strong_decided"]:
        w("strong_first", m, f"expl.{m}", f"exploratory strong-first {m}", "exploratory")

    # Wilson CIs of the outcome shares (long table)
    for r in csv_rows("cross_period.csv"):
        if r["view"] == "full" and r["section"] == "outcome" and r["measure"] in (
                "UNDETERMINED", "decided_A_or_B"):
            add(f"out.{r['measure']}.{r['corpus']}.ci95",
                f"instance outcome {r['measure']} ({r['corpus']}): Wilson 95% CI",
                f"[{r['ci95_low']}, {r['ci95_high']}]", "results/loc/section5/cross_period.csv",
                f"corpus={r['corpus']}, view=full, section=outcome, measure={r['measure']}",
                "ci95_low, ci95_high", "primary")

    # ---------------------------------------------------------------- paper class vs our class (k = 1)
    # strong_classes.csv carries, per key, the primary all-rule class (`class`) next to the
    # exploratory strong-first class; only `class` and `paper_class` are used here.
    sc = csv_rows("strong_classes.csv")
    for c in CORPORA:
        rows = [r for r in sc if r["corpus"] == c and r["paper_comparable"] == "true"]
        sel = f"corpus={c}, paper_comparable=true"
        add(f"conf.{c}.comparable", f"paper-comparable keys ({c})", len(rows),
            "results/loc/section5/strong_classes.csv", sel, "count", "primary")
        for (pc, oc), n in sorted(Counter((r["paper_class"], r["class"]) for r in rows).items()):
            add(f"conf.{c}.{pc}->{oc}", f"keys with paper class {pc} and our class {oc} ({c})", n,
                "results/loc/section5/strong_classes.csv", sel + f", paper_class={pc}, class={oc}",
                "count (class = the primary all-rule class)", "primary")

    # ---------------------------------------------------------------- the paper's own 45 A/B entries
    ent = csv_rows("identity_paper_ab_entries.csv")
    for c in CORPORA:
        rows = [r for r in ent if r["corpus"] == c]
        cnt = Counter(r["m1"] for r in rows)
        absent = sum(r["exact_key_present"] == "false" for r in rows)
        sel = f"corpus={c} (rows = the 45 core A/B entries)"
        add(f"pab.{c}.entries", f"paper A/B entries ({c})", len(rows),
            "results/loc/section5/identity_paper_ab_entries.csv", sel, "count of rows", "descriptive")
        for v in ["IDENTITY_ATTESTED", "COUNTEREXAMPLE", "NOT_TESTABLE"]:
            add(f"pab.{c}.{v}", f"paper A/B entries, exact key, m1={v} ({c})", cnt.get(v, 0),
                "results/loc/section5/identity_paper_ab_entries.csv", sel, f"count of m1={v}",
                "descriptive")
        add(f"pab.{c}.testable", f"paper A/B entries testable at m1 ({c})",
            cnt.get("IDENTITY_ATTESTED", 0) + cnt.get("COUNTEREXAMPLE", 0),
            "results/loc/section5/identity_paper_ab_entries.csv", sel,
            "count of m1 in (IDENTITY_ATTESTED, COUNTEREXAMPLE)", "descriptive")
        add(f"pab.{c}.absent", f"paper A/B entries with no exact key in the data ({c})", absent,
            "results/loc/section5/identity_paper_ab_entries.csv", sel,
            "count of exact_key_present=false", "descriptive")

    # ---------------------------------------------------------------- base rate (fn 15)
    for r in csv_rows("base_rate_summary.csv"):
        if r["grouping"] != "paper_class":
            continue
        g = r["group"]
        sel = f"corpus={r['corpus']}, grouping=paper_class, group={g}"
        add(f"base.{r['corpus']}.{g}", f"share of ב or מן ({r['corpus']}; {g})",
            r["share_B_or_MIN"], "results/loc/section5/base_rate_summary.csv", sel,
            "share_B_or_MIN", "descriptive")
        add(f"base.{r['corpus']}.{g}.ci95", f"Wilson 95% CI ({r['corpus']}; {g})",
            f"[{r['ci95_low']}, {r['ci95_high']}]", "results/loc/section5/base_rate_summary.csv",
            sel, "ci95_low, ci95_high", "descriptive")
        add(f"base.{r['corpus']}.{g}.n_pp", f"role PPs ({r['corpus']}; {g})", r["n_pp"],
            "results/loc/section5/base_rate_summary.csv", sel, "n_pp", "descriptive")

    # ---------------------------------------------------------------- Table 1 (never B)
    t1rows = csv_rows("table1.csv")
    add("t1.entries", "Table 1 lexicon entries checked", len({r["entry_id"] for r in t1rows}),
        "results/loc/section5/table1.csv", "all rows", "count of distinct entry_id", "primary")

    # ---------------------------------------------------------------- the lexicon (config, read-only)
    import yaml  # noqa: PLC0415  (pyyaml is a project dependency)
    lex = yaml.safe_load((ROOT / "config/locative_verbs.yaml").read_text(encoding="utf-8"))
    ents = lex["entries"]
    add("lex.entries", "lexicon entries", len(ents), "config/locative_verbs.yaml", "entries",
        "count", "primary")
    for st in ["core", "paper_other"]:
        add(f"lex.{st}.total", f"lexicon entries, status {st}, all classes",
            sum(e.get("status") == st for e in ents), "config/locative_verbs.yaml", f"status={st}",
            "count", "primary")
    for (st, cl), n in sorted(Counter((e.get("status"), e.get("class") or "-") for e in ents).items()):
        add(f"lex.{st}.{cl}", f"lexicon entries, status {st}, class {cl}", n,
            "config/locative_verbs.yaml", f"status={st}, class={cl}", "count", "primary")

    own, comb = [], []
    for r in csv_rows("table1.csv"):
        if r["violates_table1"] != "true":
            continue
        members = [m for m in r["verb_key"].split("|") if not m.startswith("~")]
        (own if members == [r["entry_id"]] else comb).append(r)
    add("t1.rows", "Table 1 violation rows (entry x key), all", len(own) + len(comb),
        "results/loc/section5/table1.csv", "violates_table1=true", "count", "primary")
    add("t1.own", "Table 1 violation rows on the verb's own key", len(own),
        "results/loc/section5/table1.csv",
        "violates_table1=true AND the key's non-~ members = [entry_id]", "count", "primary")
    add("t1.combined", "Table 1 violation rows on a combined key", len(comb),
        "results/loc/section5/table1.csv",
        "violates_table1=true AND the key joins entry_id with another lexicon entry", "count",
        "primary")
    add("t1.combined.distinct_keys", "distinct combined keys among those rows",
        len({(r["corpus"], r["verb_key"]) for r in comb}), "results/loc/section5/table1.csv",
        "as t1.combined", "count of distinct (corpus, verb_key)", "primary")
    for r in own:
        add(f"t1.own.{r['corpus']}.{r['entry_id']}", "own-key Table 1 violation", r["verb_key"],
            "results/loc/section5/table1.csv", f"corpus={r['corpus']}, entry_id={r['entry_id']}",
            "verb_key (class B)", "primary")
    for c in CORPORA:
        add(f"t1.combined.{c}", f"combined-key Table 1 rows ({c})",
            sum(r["corpus"] == c for r in comb), "results/loc/section5/table1.csv",
            f"as t1.combined, corpus={c}", "count", "primary")

    # ---------------------------------------------------------------- §8 predictions (Modern)
    mh = csv_rows("mh_predictions.csv")
    add("mh.rows", "§8 prediction rows (lexicon entries)", len(mh),
        "results/loc/section5/mh_predictions.csv", "all rows", "count", "primary")
    for (pred, verdict), n in sorted(Counter((r["prediction"], r["verdict_k1"]) for r in mh).items()):
        add(f"mh.{pred}.{verdict}", f"§8 {pred}: verdict_k1={verdict}", n,
            "results/loc/section5/mh_predictions.csv", f"prediction={pred}, verdict_k1={verdict}",
            "count", "primary")
    for r in mh:
        sel = f"entry={r['entry']}"
        for f in ["prediction", "modern_n_a", "modern_n_b", "modern_class_k1", "verdict_k1"]:
            add(f"mh.{r['entry']}.{f}", f"§8 entry {r['entry']}: {f}", r[f],
                "results/loc/section5/mh_predictions.csv", sel, f, "primary")
    for r in mh:
        if r["prediction"] != "lost_frame_A_survives":
            continue
        sel = f"entry={r['entry']}"
        for f in ["modern_n_a", "modern_n_b", "modern_class_k1", "verdict_k1", "modern_class_k2",
                  "modern_class_k3", "expl_modern_class_strong", "mikra_class_k1",
                  "mikra_class_of_counterpart", "lexicon_status", "ref"]:
            st = "exploratory" if f.startswith("expl_") else (
                "sensitivity" if f in ("modern_class_k2", "modern_class_k3") else "primary")
            add(f"lost.{r['entry']}.{f}", f"§8.2 lost alternation, {r['entry']}: {f}", r[f],
                "results/loc/section5/mh_predictions.csv", sel, f, st)
    # The paper's §8.2 "lost alternation" list names 8 verbs (p. 30): שם, הסיר, היזה, ירה, אסף,
    # חסך, גזל, מחה. The lexicon has 9 entries for them: 'spare' = חסך.S (MH spelling,
    # mh_supplement, bh_counterpart חשך.S) + חשך.S (BH spelling, core). Map entry -> paper verb.
    lost = [r for r in mh if r["prediction"] == "lost_frame_A_survives"]
    verb_of = {r["entry"]: (r["bh_counterpart"] or r["entry"]) for r in lost}
    assert verb_of.get("חסך.S") == "חשך.S"
    sel = "prediction=lost_frame_A_survives; paper verb = bh_counterpart if set, else entry"
    src = "results/loc/section5/mh_predictions.csv"
    add("lost.entries", "§8.2 lost alternation: lexicon entries", len(lost), src, sel, "count",
        "primary")
    add("lost.paper_verbs", "§8.2 lost alternation: distinct paper verbs", len(set(verb_of.values())),
        src, sel, "count of distinct paper verbs", "primary")
    inc = [r for r in lost if r["verdict_k1"] == "inconsistent"]
    add("lost.inconsistent.entries", "§8.2: inconsistent lexicon entries (k = 1)", len(inc), src,
        sel + ", verdict_k1=inconsistent", "count", "primary")
    add("lost.inconsistent.paper_verbs", "§8.2: inconsistent paper verbs (k = 1)",
        len({verb_of[r["entry"]] for r in inc}), src, sel + ", verdict_k1=inconsistent",
        "count of distinct paper verbs", "primary")
    add("lost.inconsistent.list", "§8.2: inconsistent entries",
        "; ".join(r["entry"] for r in inc), src, sel + ", verdict_k1=inconsistent", "entry",
        "primary")
    nb = csv_rows("mh_never_b.csv")
    add("neverb.entries", "BH A / (B) entries checked for 'never B in MH'", len(nb),
        "results/loc/section5/mh_never_b.csv", "all rows", "count", "primary")
    viol = [r for r in nb if r["violates_paper_class"] == "true"]
    add("neverb.violations", "entries B in Modern although paper A / (B)", len(viol),
        "results/loc/section5/mh_never_b.csv", "violates_paper_class=true", "count", "primary")
    add("neverb.violations.entries", "those entries", "; ".join(
        f"{r['entry']} (Mikra {r['mikra_class_k1']})" for r in viol),
        "results/loc/section5/mh_never_b.csv", "violates_paper_class=true", "entry, mikra_class_k1",
        "primary")

    # ---------------------------------------------------------------- templates
    for r in csv_rows("templates.csv"):
        if r["corpus"] == "paper" and r["scope"] in ("paper_stated", "paper_listed"):
            add(f"tmpl.{r['scope']}.{r['class']}.{r['template']}",
                f"paper template count ({r['scope']}, class {r['class']}, {r['template']})", r["n"],
                "results/loc/section5/templates.csv",
                f"corpus=paper, scope={r['scope']}, class={r['class']}, template={r['template']}",
                "n", "descriptive")
        if r["corpus"] in ("mikra", "modern") and r["scope"] == "exact_core_keys" and \
                r["template"] != "mixed":
            add(f"tmpl.{r['corpus']}.{r['class']}.{r['template']}",
                f"our exact core keys ({r['corpus']}, our class {r['class']}, {r['template']})",
                f"{r['n']} ({r['share_of_single_template_keys']})",
                "results/loc/section5/templates.csv",
                f"corpus={r['corpus']}, scope=exact_core_keys, class={r['class']}, "
                f"template={r['template']}", "n (share_of_single_template_keys)", "descriptive")

    # ---------------------------------------------------------------- validation (agreement with SILVER)
    vc = json.loads((ROOT / "annotation/gold/VALIDATION_CHOICE.json").read_text(encoding="utf-8"))
    for v in ["R0", "R1", "R2"]:
        add(f"g5.pooled.{v}", f"G5 pooled clean macro-F1, {v} (agreement with SILVER, validation)",
            round(vc["choice"]["pooled_macro_f1"][v], 4), "annotation/gold/VALIDATION_CHOICE.json",
            "choice.pooled_macro_f1", v, "primary")
    add("g5.chosen", "G5 chosen variant", vc["choice"]["chosen"],
        "annotation/gold/VALIDATION_CHOICE.json", "choice", "chosen", "primary")
    add("g5.mcnemar_p", "G5 McNemar p, R1 vs R0", vc["choice"]["mcnemar"]["R1_vs_R0"]["p"],
        "annotation/gold/VALIDATION_CHOICE.json", "choice.mcnemar.R1_vs_R0", "p", "primary")
    for c in ["mikra", "modern"]:
        name = f"{c}-test.score.json"
        d = json.loads((EV / name).read_text(encoding="utf-8"))
        r0 = d["sets"]["clean"]["variants"]["R0"]
        src = f"results/loc/section5_figures/evidence_sources/{name}"
        add(f"g6.{c}.n", f"G6 clean test items scored ({c})", r0["n"], src,
            "sets.clean.variants.R0", "n", "primary")
        add(f"g6.{c}.macro_f1", f"G6 clean macro-F1 R0 ({c}; agreement with SILVER)",
            round(r0["macro_f1"], 3), src, "sets.clean.variants.R0", "macro_f1", "primary")
        for cls in ["A", "B"]:
            t = r0[cls]
            add(f"g6.{c}.{cls}.precision", f"G6 {cls} precision ({c})",
                f"{t['tp']}/{t['tp'] + t['fp']}", src, f"sets.clean.variants.R0.{cls}", "tp/(tp+fp)",
                "primary")
            add(f"g6.{c}.{cls}.recall", f"G6 {cls} recall ({c})",
                f"{t['tp']}/{t['tp'] + t['fn']}", src, f"sets.clean.variants.R0.{cls}", "tp/(tp+fn)",
                "primary")
        add(f"g6.{c}.undetermined", f"G6 share UNDETERMINED ({c})",
            round(r0["share_undetermined"], 3), src, "sets.clean.variants.R0", "share_undetermined",
            "primary")
    dg = json.loads((EV / "diagnose-d076-summary.json").read_text(encoding="utf-8"))
    src = "results/loc/section5_figures/evidence_sources/diagnose-d076-summary.json"
    a = dg["anchor"]
    add("anchor.agree", "anchor: SILVER = the paper's frame", f"{a['agree']}/{a['n']}", src,
        "anchor", "agree/n", "primary")
    add("anchor.wilson", "anchor Wilson 95% CI", f"[{a['wilson95'][0]}, {a['wilson95'][1]}]", src,
        "anchor", "wilson95", "primary")
    for rule, t in dg["paper"]["by_rule"].items():
        add(f"paperex.{rule}", f"dev paper examples, rule {rule}: agree / decided",
            f"{t['agree']}/{t['n']}", src, f"paper.by_rule.{rule}", "agree/n", "primary")
    for c in ["mikra", "modern"]:
        e = dg["extract"][c]
        add(f"weak.{c}", f"share of decided A/B frames decided by weak rules ({c})",
            e["weak_share_of_decided"], src, f"extract.{c}", "weak_share_of_decided", "primary")
        for o in e["outcome_reason"]:
            if o["outcome"] == "UNDETERMINED":
                add(f"undet.{c}.{o['reason']}", f"UNDETERMINED by reason ({c}): {o['reason']}",
                    o["n"], src, f"extract.{c}.outcome_reason", f"outcome=UNDETERMINED, "
                    f"reason={o['reason']}", "primary")
        dv = dg["dev"][c]["decided"]
        add(f"dev.{c}.strong", f"dev: strong-rule decisions agreeing with SILVER ({c})",
            f"{dv['strong_rules']['agree']}/{dv['strong_rules']['n']}", src,
            f"dev.{c}.decided.strong_rules", "agree/n", "primary")
        add(f"dev.{c}.weak", f"dev: weak-rule decisions agreeing with SILVER ({c})",
            f"{dv['weak_rules']['agree']}/{dv['weak_rules']['n']}", src,
            f"dev.{c}.decided.weak_rules", "agree/n", "primary")
    bh = json.loads((EV / "mikra-bhsa-compare-summary.json").read_text(encoding="utf-8"))
    src = "results/loc/section5_figures/evidence_sources/mikra-bhsa-compare-summary.json"
    for side in ["frozen", "bhsa"]:
        add(f"bhsa.{side}.class_vs_paper", f"Mikra class = paper, {side} identification",
            bh[side]["class_vs_paper_accuracy"], src, side, "class_vs_paper_accuracy",
            "sensitivity")
        s = bh[side]["identity_strict"]
        add(f"bhsa.{side}.ce_of_testable", f"Mikra counterexamples / testable, {side} identification",
            f"{s['COUNTEREXAMPLE']}/{s['COUNTEREXAMPLE'] + s['IDENTITY_ATTESTED']}", src,
            f"{side}.identity_strict", "COUNTEREXAMPLE/(COUNTEREXAMPLE+IDENTITY_ATTESTED)",
            "sensitivity")

    # ---------------------------------------------------------------- write
    fields = ["id", "what", "value", "source", "selector", "field", "status"]
    with open(OUT / "evidence_map.csv", "w", encoding="utf-8-sig", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        wr.writeheader()
        wr.writerows(ROWS)
    lines = ["# Evidence map for the §5 chapter (generated; do not edit)", "",
             f"{len(ROWS)} values, each computed by `scripts/section5_evidence.py` from the source "
             "named in its row.", "", "| id | value | status | source | selector | field |",
             "|---|---|---|---|---|---|"]
    for r in ROWS:
        lines.append(f"| `{r['id']}` | {r['value']} | {r['status']} | `{r['source']}` | "
                     f"{r['selector']} | {r['field']} |")
    (OUT / "evidence_map.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (EV / "COPIES.json").write_text(json.dumps(copied, ensure_ascii=False, indent=2) + "\n",
                                    encoding="utf-8")
    print(f"OK: {len(ROWS)} evidence values; {len(copied)} source copies verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
