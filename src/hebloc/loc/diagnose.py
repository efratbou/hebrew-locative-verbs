"""D1 + D2 (D-076): the §5 diagnostic record and the pre-registered robustness views. READ-ONLY with respect to every
frozen artefact; writes only ``data/loc/diagnose/<run id>/``.

Permitted inputs only (D-076):
- the DEV silver (``score.load_gold(corpus, "dev")``; :func:`read_dev` refuses any other split);
- the dev paper examples (``annotation/gold/mikra_paper_examples.csv``, ``status = dev``) and the anchor silver
  (``silver.anchor_agreement``, the protocol's reliability measure);
- unlabelled extracts, roles and classes (Mikra, Modern, the G6 BHSA sensitivity extract);
- the sample design (ids, strata, ``cap_key``; no labels);
- the reported validation / test AGGREGATES (``VALIDATION_CHOICE.json``, ``data/loc/g6/<corpus>-test.score.json``).
Validation and test labels are never read here.

Every figure is agreement with SILVER (or with the paper), never accuracy. The robustness views (D2) are secondary;
the G6 primary results are unchanged. Definitions are those of D-076, fixed before the views were computed.
"""

from __future__ import annotations

import csv
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from hebloc.loc import gold as G
from hebloc.loc import score as S
from hebloc.loc import silver as SV
from hebloc.loc.manifest import write_csv, write_manifest
from hebloc.loc.resolve import _lst, _parts
from hebloc.loc.source import connect
from hebloc.paths import DATA_DIR
from hebloc.stats.accuracy import wilson
from hebloc.store.io import atomic_write_json, read_json

DIAG_VERSION = "diagnose-d076"
OUT_DIR = DATA_DIR / "loc" / "diagnose"
G6_DIR = DATA_DIR / "loc" / "g6"
PRIMARY = "level = 'unit' AND view = 'full' AND scope = 'all' AND k = 1"
WEAK_REASONS = ("do_only_location", "do_only_locatum", "do_only_location_multi_pp", "do_only_locatum_multi_pp", "partitive")
# D-077: resolver-r2.1 splits "complementary" (both new reasons are strong; they never occur in r2.0 roles)
STRONG_REASONS = ("complementary", "bare_np", "complementary_two_sided", "complementary_one_sided")
BOOT_N = 2000
BOOT_SEED = 76
NOUN_TYPE_UND = ("animate_or_unclear_pair", "do_only_untyped", "same_inherent_type")


class DiagnoseError(Exception):
    pass


def _is_weak(reason: str | None) -> bool:
    return (reason or "") in WEAK_REASONS


# ============================================================================================ dev silver
def read_dev(corpus: str, split: str = "dev") -> list[dict]:
    """The DEV silver of one corpus (frozen sample + registered supplement), one row per item. Any other split is
    refused: D1 / D2 never read validation or test labels (D-076)."""
    if split != "dev":
        raise DiagnoseError(f"refused: the diagnosis reads the dev split only, not {split!r} (D-076)")
    first: dict[str, dict] = {}
    for r in S.load_gold(corpus, "dev"):
        first.setdefault(r["item_id"], r)
    return list(first.values())


def sample_meta(corpus: str, gold_dir: Path = G.GOLD_DIR) -> dict[str, dict]:
    """item_id -> sample_id, stratum, cap_key (the sampling design; no labels)."""
    out = {}
    sids = [G.FROZEN_SAMPLES.get(corpus, {}).get("sample_id")] + list(G.FROZEN_SUPPLEMENTS.get(corpus, {}))
    for sid in filter(None, sids):
        f = Path(gold_dir) / corpus / sid / "sample.parquet"
        if f.exists():
            for r in pq.read_table(f, columns=["item_id", "sample_id", "stratum", "cap_key"]).to_pylist():
                out[r["item_id"]] = r
    return out


def _instance_info(folder: Path, variant: str, keys: list[str]) -> dict[str, dict]:
    """Per instance: outcome, reason, do / pp types, and the argument heads by slot (no corpus text)."""
    con = connect()
    con.register("want", pa.table({"instance_id": sorted(set(keys))}, schema=pa.schema([("instance_id", pa.string())])))
    rows = con.sql(f"""SELECT i.instance_id, i.verb_key, i.unit_id, i.has_do, i.do_kind, r.outcome, r.reason, r.do_type, r.pp_type
        FROM read_parquet({_lst(_parts(folder, 'instances'))}) i
        JOIN read_parquet({_lst(_parts(folder / f'roles-{variant}', 'roles'))}) r USING (instance_id)
        SEMI JOIN want USING (instance_id)""").to_arrow_table().to_pylist()
    out = {r["instance_id"]: {**r, "do_idx": set(), "subj_idx": set(), "suffix": False, "pp_idx": set()} for r in rows}
    for a in con.sql(f"""SELECT instance_id, slot, do_kind, head_word_idx FROM read_parquet({_lst(_parts(folder, 'arguments'))})
            SEMI JOIN want USING (instance_id)""").to_arrow_table().to_pylist():
        x = out.get(a["instance_id"])
        if x is None:
            continue
        if a["slot"] == "DO" and a["do_kind"] == "suffix":
            x["suffix"] = True
        elif a["slot"] == "DO":
            x["do_idx"].add(str(a["head_word_idx"]))
        elif a["slot"] == "PASSIVE_SUBJ":
            x["subj_idx"].add(str(a["head_word_idx"]))
        elif a["slot"] == "PP":
            x["pp_idx"].add(str(a["head_word_idx"]))
    return out


def do_hit(silver_do: str, info: dict | None) -> tuple[bool, bool]:
    """(the scorer's rule, the corrected rule) for one silver DO value. The scorer encodes a passive subject as
    ``subject``; the guideline lets the silver give the subject's index instead, so the corrected rule (D-076 view c)
    also accepts that index."""
    if info is None:
        return False, False
    heads = set(info["do_idx"]) | ({"suffix"} if info["suffix"] else set()) | ({"subject"} if info["subj_idx"] else set())
    raw = silver_do in heads
    corrected = raw or (silver_do.isdigit() and silver_do in info["subj_idx"])
    return raw, corrected


def _category(r: dict, info: dict | None) -> str:
    g, o = S._gold_frame(r), (info or {}).get("outcome", "MISSING")
    if o == g:
        return "agree"
    if info is None:
        return "not_identified"
    if o in ("A", "B"):
        return "wrong_frame"
    if o == "NON_LOCATIVE":
        return "non_locative"
    if o == "AMBIGUOUS":
        return "ambiguous"
    d = r.get("do") or ""
    if d == "elided":
        return "object_elided"
    if d not in ("", "none") and not info["has_do"]:
        return "do_not_extracted"
    if info["reason"] in NOUN_TYPE_UND:
        return "undetermined_noun_type"
    return "undetermined_other:" + str(info["reason"])


def dev_items(corpus: str, folder: Path, variant: str = "R0") -> list[dict]:
    """One row per dev item: design, silver frame, pipeline outcome / reason, the decomposition category (gold A/B,
    not abstained), and the raw / corrected DO hit and PP hits. Labels (dev) and lemmas only; no corpus text."""
    rows = read_dev(corpus)
    meta = sample_meta(corpus)
    info = _instance_info(Path(folder), variant, [r["instance_key"] for r in rows])
    out = []
    for r in rows:
        i = info.get(r["instance_key"])
        m = meta.get(r["item_id"], {})
        g = S._gold_frame(r)
        x = {"item_id": r["item_id"], "sample_id": r["sample_id"], "supplement": r["sample_id"] in G.FROZEN_SUPPLEMENTS.get(corpus, {}),
             "stratum": m.get("stratum") or r.get("stratum"), "cap_key": m.get("cap_key") or "", "gold_frame": g,
             "abstained": SV.is_abstention(r), "identified": i is not None,
             "outcome": (i or {}).get("outcome", "MISSING"), "reason": (i or {}).get("reason"),
             "do_type": (i or {}).get("do_type"), "pp_type": (i or {}).get("pp_type"),
             "category": _category(r, i) if g in ("A", "B") and not SV.is_abstention(r) else ""}
        if g != "NOT_TARGET":
            d = r.get("do") or ""
            if d and d not in ("none", "elided"):
                x["do_silver"] = d
                x["do_hit_raw"], x["do_hit_corrected"] = do_hit(d, i)
            pps = [p.strip().partition(":")[0] for p in (r.get("pps") or "").split(";") if p.strip()]
            x["pp_n"] = len(pps)
            x["pp_hit"] = sum(1 for p in pps if i is not None and p in i["pp_idx"])
        out.append(x)
    return out


def clustered_f1(items: list[dict], *, n: int = BOOT_N, seed: int = BOOT_SEED) -> dict:
    """Macro-F1 (A, B; UNDETERMINED etc. a miss) over non-abstained items, with a verb-clustered bootstrap 95% CI
    (clusters = the sample's cap_key)."""
    items = [x for x in items if not x["abstained"]]
    pairs = [(x["gold_frame"], x["outcome"]) for x in items]
    point = S.frame_metrics(pairs)["macro_f1"] if pairs else None
    by: dict[str, list] = defaultdict(list)
    for x, p in zip(items, pairs):
        by[x["cap_key"] or x["item_id"]].append(p)
    keys = sorted(by)
    if len(keys) < 2:
        return {"n": len(pairs), "clusters": len(keys), "macro_f1": point, "ci95": None}
    rnd = random.Random(seed)
    vals = sorted(S.frame_metrics([p for _ in keys for p in by[rnd.choice(keys)]])["macro_f1"] for _ in range(n))
    return {"n": len(pairs), "clusters": len(keys), "macro_f1": point,
            "ci95": [round(vals[int(0.025 * n)], 4), round(vals[int(0.975 * n) - 1], 4)]}


def dev_summary(items: list[dict]) -> dict:
    ab = [x for x in items if x["category"]]
    dec = [x for x in items if x["outcome"] in ("A", "B") and not x["abstained"]]
    rules: dict[str, list[int]] = {}
    for x in dec:
        c = rules.setdefault(x["reason"] or "-", [0, 0])
        c[0] += x["outcome"] == x["gold_frame"]
        c[1] += 1
    dos = [x for x in items if "do_silver" in x]
    dos_id = [x for x in dos if x["identified"]]
    pps_id = [x for x in items if x.get("pp_n") and x["identified"]]
    strata = {}
    for name, sel in (("all", items), ("frozen_sample", [x for x in items if not x["supplement"]]),
                      ("supplement", [x for x in items if x["supplement"]]),
                      ("frozen_lexicon_strata", [x for x in items if not x["supplement"] and x["stratum"] != "NONPAPER"]),
                      ("identified_only", [x for x in items if x["identified"]])):
        strata[name] = clustered_f1(sel)
    return {"n_items": len(items), "gold_frames": dict(Counter(x["gold_frame"] for x in items)),
            "abstained": sum(x["abstained"] for x in items),
            "decomposition_gold_AB": dict(sorted(Counter(x["category"] for x in ab).items())), "n_gold_AB": len(ab),
            "not_identified_by_stratum": dict(Counter(x["stratum"] for x in ab if x["category"] == "not_identified")),
            "decided": {"n": len(dec), "agree": sum(x["outcome"] == x["gold_frame"] for x in dec),
                        "by_rule": {k: {"agree": v[0], "n": v[1]} for k, v in sorted(rules.items())},
                        "weak_rules": {"agree": sum(v[0] for k, v in rules.items() if k in WEAK_REASONS),
                                       "n": sum(v[1] for k, v in rules.items() if k in WEAK_REASONS)},
                        "strong_rules": {"agree": sum(v[0] for k, v in rules.items() if k in STRONG_REASONS),
                                         "n": sum(v[1] for k, v in rules.items() if k in STRONG_REASONS)}},
            "extraction": {"do_n": len(dos), "do_recall_raw": _ratio(sum(x["do_hit_raw"] for x in dos), len(dos)),
                           "do_n_identified": len(dos_id),
                           "do_recall_identified_raw": _ratio(sum(x["do_hit_raw"] for x in dos_id), len(dos_id)),
                           "do_recall_identified_corrected": _ratio(sum(x["do_hit_corrected"] for x in dos_id), len(dos_id)),
                           "do_miss_identified_no_do_extracted": sum(1 for x in dos_id if not x["do_hit_corrected"]
                                                                     and x["category"] == "do_not_extracted"),
                           "pp_n_identified": sum(x["pp_n"] for x in pps_id),
                           "pp_recall_identified": _ratio(sum(x["pp_hit"] for x in pps_id), sum(x["pp_n"] for x in pps_id))},
            "macro_f1_by_set": strata}


def _ratio(a: int, n: int) -> float | None:
    return round(a / n, 4) if n else None


# ============================================================================================ paper + anchor
def paper_rules(folder: Path, variant: str = "R0") -> dict:
    rows = [r for r in S._paper_rows(None) if r["status"] == "dev"]
    info = _instance_info(Path(folder), variant, [r["instance_key"] for r in rows])
    rules: dict[str, list[int]] = {}
    outc = Counter()
    for r in rows:
        i = info.get(r["instance_key"])
        o = (i or {}).get("outcome", "MISSING")
        outc[o] += 1
        if o in ("A", "B"):
            c = rules.setdefault(i["reason"], [0, 0])
            c[0] += o == r["frame"]
            c[1] += 1
    return {"n": len(rows), "outcomes": dict(outc), "by_rule": {k: {"agree": v[0], "n": v[1]} for k, v in sorted(rules.items())},
            "measure": "agreement with the paper's stated frame (dev examples)"}


def anchor(folder: Path, variant: str = "R0") -> dict:
    """The protocol's anchor agreement (silver vs the paper, an upper bound) and the triangulation with the resolver."""
    anc = SV.FINAL_DIR / "other" / "anchor-mikra" / "anchor-mikra_silver.csv"
    ok, why = SV.frozen_file_ok(anc)
    if not ok:
        raise DiagnoseError(f"anchor silver refused: {why}")
    res = SV.anchor_agreement(anc, S.PAPER_EXAMPLES)
    ids = {r["anchor_id"]: r["instance_key"] for r in csv.DictReader(open(SV.ANCHOR_IDS_PATH, encoding="utf-8-sig"))}
    paper: dict[str, set] = {}
    for r in S._paper_rows(None):
        if r["status"] == "dev" and r["instance_key"]:
            paper.setdefault(r["instance_key"], set()).add(r["frame"])
    info = _instance_info(Path(folder), variant, list(ids.values()))
    tri = Counter()
    for r in csv.DictReader(open(anc, encoding="utf-8-sig")):
        ik = ids.get(r["item_id"])
        if ik not in paper or len(paper[ik]) != 1:
            continue
        p = next(iter(paper[ik]))
        s = "ABSTAINED" if SV.is_abstention(r) else SV.frame_cat(r)
        o = (info.get(ik) or {}).get("outcome", "MISSING")
        tri[f"paper {p} | silver {s} | {variant} {o}"] += 1
    dec = {k: v for k, v in tri.items() if k.split("| ")[-1].split(" ")[1] in ("A", "B")}
    res["triangulation"] = dict(sorted(tri.items()))
    res["resolver_decided"] = sum(dec.values())
    res["resolver_agrees_with_paper"] = sum(v for k, v in dec.items() if k.split(" ")[1] == k.split("| ")[-1].split(" ")[1])
    return res


# ============================================================================================ aggregates
def _fisher(a: int, b: int, c: int, d: int) -> float:
    n, r1, c1 = a + b + c + d, a + b, a + c

    def p(x):
        return math.comb(r1, x) * math.comb(n - r1, c1 - x) / math.comb(n, c1)

    p0 = p(a)
    return min(1.0, sum(p(x) for x in range(max(0, c1 - (n - r1)), min(r1, c1) + 1) if p(x) <= p0 * (1 + 1e-9)))


def aggregates(variant: str = "R0", choice_ledger: Path = S.CHOICE_LEDGER, g6_dir: Path = G6_DIR) -> dict:
    """Wilson CIs and decided precision from the REPORTED clean aggregates (no item read)."""
    val = read_json(choice_ledger)["scores"]
    out = {}
    for c in ("mikra", "modern"):
        f = Path(g6_dir) / f"{c}-test.score.json"
        test = json.loads(f.read_text(encoding="utf-8"))
        sets = {"validation": val[c]["sets"]["clean"]["variants"][variant], "test": test["sets"]["clean"]["variants"][variant]}
        e = {}
        for s, v in sets.items():
            x = {"macro_f1": round(v["macro_f1"], 4), "share_undetermined": round(v["share_undetermined"], 4)}
            for k in ("A", "B"):
                tp, fp, fn = v[k]["tp"], v[k]["fp"], v[k]["fn"]
                x[k] = {"recall": f"{tp}/{tp + fn}", "recall_ci95": [round(z, 4) for z in wilson(tp / (tp + fn), tp + fn)] if tp + fn else None,
                        "precision": f"{tp}/{tp + fp}", "precision_ci95": [round(z, 4) for z in wilson(tp / (tp + fp), tp + fp)] if tp + fp else None}
            dec = v["A"]["tp"] + v["A"]["fp"] + v["B"]["tp"] + v["B"]["fp"]
            x["decided_agree"] = f"{v['A']['tp'] + v['B']['tp']}/{dec}"
            e[s] = x
        e["validation_vs_test_recall_fisher_item_level"] = {
            k: round(_fisher(sets["validation"][k]["tp"], sets["validation"][k]["fn"], sets["test"][k]["tp"], sets["test"][k]["fn"]), 4)
            for k in ("A", "B")}
        e["note"] = "item-level tests ignore clustering by verb (cap 8 per key): they overstate significance"
        out[c] = e
    return out


# ============================================================================================ extracts (unlabelled)
def _views(folder: Path, variant: str):
    con = connect()
    folder = Path(folder)
    con.execute(f"CREATE OR REPLACE TEMP VIEW inst AS SELECT * FROM read_parquet({_lst(_parts(folder, 'instances'))})")
    con.execute(f"CREATE OR REPLACE TEMP VIEW args AS SELECT * FROM read_parquet({_lst(_parts(folder, 'arguments'))})")
    con.execute(f"CREATE OR REPLACE TEMP VIEW roles AS SELECT * FROM read_parquet({_lst(_parts(folder / f'roles-{variant}', 'roles'))})")
    con.execute(f"CREATE OR REPLACE TEMP VIEW vc AS SELECT * FROM read_parquet('{(folder / f'classes-{variant}' / 'verb_classes.parquet').as_posix()}') WHERE {PRIMARY}")
    con.execute("""CREATE OR REPLACE TEMP TABLE j AS SELECT i.instance_id, i.unit_id AS key, i.in_lexicon, r.outcome, r.reason,
                   r.locatum_arg_idx, r.location_arg_idx FROM inst i JOIN roles r USING (instance_id) WHERE i.in_full_view""")
    # the same role PPs as classify (Location PP in A, Locatum PP in B; OTHER by exact preposition)
    con.execute("""CREATE OR REPLACE TEMP TABLE rp AS
        SELECT j.key, j.outcome, CASE WHEN a.p_family = 'OTHER' THEN 'OTHER:' || a.p_exact ELSE a.p_family END AS fam, count(*) AS n
        FROM j JOIN args a ON a.instance_id = j.instance_id
             AND a.arg_idx = CASE WHEN j.outcome = 'A' THEN j.location_arg_idx WHEN j.outcome = 'B' THEN j.locatum_arg_idx END
        WHERE j.outcome IN ('A', 'B') AND a.slot = 'PP' GROUP BY ALL""")
    return con


def _verdict(fa: set, fb: set) -> str:
    return "IDENTITY_ATTESTED" if fa & fb else ("COUNTEREXAMPLE" if fa and fb else "NOT_TESTABLE")


def identity_views(con) -> tuple[list[dict], dict]:
    """D2 (a): per primary A/B lexicon key, the verdict at m = 1, 2, 3 and the dominant-family view."""
    fams: dict[str, dict[str, Counter]] = defaultdict(lambda: {"A": Counter(), "B": Counter()})
    for k, o, f, n in con.sql("SELECT key, outcome, fam, n FROM rp").fetchall():
        fams[k][o][f] += n
    rows = []
    for k, ver in con.sql("SELECT verb_key, identity_verdict FROM vc WHERE in_lexicon AND class = 'A/B' ORDER BY verb_key").fetchall():
        fa, fb = fams[k]["A"], fams[k]["B"]
        r = {"verb_key": k, "primary": ver, "n_pp_a": sum(fa.values()), "n_pp_b": sum(fb.values()),
             "families_a": "|".join(f"{f}:{n}" for f, n in sorted(fa.items())),
             "families_b": "|".join(f"{f}:{n}" for f, n in sorted(fb.items()))}
        for m in (1, 2, 3):
            r[f"m{m}"] = _verdict({f for f, n in fa.items() if n >= m}, {f for f, n in fb.items() if n >= m})
        da = {f for f, n in fa.items() if n == max(fa.values())} if fa else set()
        db = {f for f, n in fb.items() if n == max(fb.values())} if fb else set()
        r["dominant"] = "NOT_TESTABLE" if not (da and db) else ("SAME" if da & db else "DIFFERENT")
        r["dominant_a"], r["dominant_b"] = "|".join(sorted(da)), "|".join(sorted(db))
        rows.append(r)
    summ = {"keys_AB": len(rows), "m1_reproduces_primary": all(r["m1"] == r["primary"] for r in rows),
            "m1_mismatches": [r["verb_key"] for r in rows if r["m1"] != r["primary"]]}
    for col in ("primary", "m1", "m2", "m3", "dominant"):
        summ[col] = dict(sorted(Counter(r[col] for r in rows).items()))
    ce = [r for r in rows if r["primary"] == "COUNTEREXAMPLE"]
    summ["counterexamples"] = len(ce)
    summ["counterexamples_not_ce_at_m2"] = sum(1 for r in ce if r["m2"] != "COUNTEREXAMPLE")
    summ["counterexamples_single_instance_frame"] = sum(1 for r in ce if min(r["n_pp_a"], r["n_pp_b"]) == 1)
    summ["counterexamples_dominant_same"] = sum(1 for r in ce if r["dominant"] == "SAME")
    return rows, summ


def _tier_class(a: int, b: int) -> str:
    return "A/B" if a and b else "A" if a else "B" if b else "NO_STRONG_EVIDENCE"


def _frame_class(cls: str | None) -> str:
    """View (b) compares FRAME classes only: a primary class without any A / B frame (NON_LOCATIVE, AMBIGUOUS,
    INSUFFICIENT_EVIDENCE; k = 1) has no frame class, like NO_STRONG_EVIDENCE."""
    return cls if cls in ("A", "B", "A/B") else "NO_STRONG_EVIDENCE"


def class_views(con) -> tuple[list[dict], dict]:
    """D2 (b) + B3: per primary lexicon key, the all-rule class vs the class from strong evidence only, and whether the
    contrary-to-paper frame rests only on weak rules or on a single instance."""
    weak = ", ".join(f"'{r}'" for r in WEAK_REASONS)
    strong = ", ".join(f"'{r}'" for r in STRONG_REASONS)
    ev = {k: (a, b, aw, bw, as_, bs) for k, a, b, aw, bw, as_, bs in con.sql(f"""SELECT key,
            count(*) FILTER (WHERE outcome = 'A'), count(*) FILTER (WHERE outcome = 'B'),
            count(*) FILTER (WHERE outcome = 'A' AND reason IN ({weak})), count(*) FILTER (WHERE outcome = 'B' AND reason IN ({weak})),
            count(*) FILTER (WHERE outcome = 'A' AND reason IN ({strong})), count(*) FILTER (WHERE outcome = 'B' AND reason IN ({strong}))
            FROM j GROUP BY key""").fetchall()}
    rows = []
    for k, cls, pc, comp in con.sql("SELECT verb_key, class, paper_class, paper_comparable FROM vc WHERE in_lexicon ORDER BY verb_key").fetchall():
        a, b, aw, bw, as_, bs = ev.get(k, (0, 0, 0, 0, 0, 0))
        r = {"verb_key": k, "paper_class": pc, "paper_comparable": bool(comp), "class": cls, "n_a": a, "n_b": b,
             "n_a_weak": aw, "n_b_weak": bw, "n_a_strong": as_, "n_b_strong": bs, "class_strong": _tier_class(as_, bs)}
        contrary = "B" if pc == "A" else "A" if pc == "B" else None
        if contrary and cls == "A/B" or (contrary and cls == contrary):
            nc, ncw = (b, bw) if contrary == "B" else (a, aw)
            r["contrary_frame"], r["contrary_n"] = contrary, nc
            r["contrary_weak_only"] = nc > 0 and nc == ncw
        rows.append(r)
    comp = [r for r in rows if r["paper_comparable"]]
    flips = [r for r in comp if r.get("contrary_frame")]
    strong_dec = [r for r in comp if r["class_strong"] != "NO_STRONG_EVIDENCE"]
    summ = {"keys": len(rows), "paper_comparable": len(comp),
            "agree_all_rules": _ratio(sum(r["class"] == r["paper_class"] for r in comp), len(comp)),
            "strong_decided_keys": len(strong_dec),
            "agree_strong_on_strong_decided": _ratio(sum(r["class_strong"] == r["paper_class"] for r in strong_dec), len(strong_dec)),
            "agree_all_rules_on_strong_decided": _ratio(sum(r["class"] == r["paper_class"] for r in strong_dec), len(strong_dec)),
            "contrary_to_paper_keys": len(flips),
            "contrary_weak_only": sum(1 for r in flips if r["contrary_weak_only"]),
            "contrary_single_instance": sum(1 for r in flips if r["contrary_n"] == 1),
            "class_changes_strong_vs_all": sum(1 for r in comp if r["class_strong"] != _frame_class(r["class"]))}
    return rows, summ


def extract_profile(con) -> dict:
    tot = con.sql("SELECT count(*) FROM j").fetchall()[0][0]
    by = con.sql("SELECT outcome, reason, count(*) FROM j GROUP BY ALL ORDER BY 3 DESC").fetchall()
    dec = sum(n for o, _, n in by if o in ("A", "B"))
    weak = sum(n for o, r, n in by if o in ("A", "B") and r in WEAK_REASONS)
    return {"tokens_full_view": tot, "decided_AB": dec, "decided_share": _ratio(dec, tot), "decided_by_weak_rules": weak,
            "weak_share_of_decided": _ratio(weak, dec), "outcome_reason": [{"outcome": o, "reason": r, "n": n} for o, r, n in by]}


# ============================================================================================ audit draw profile
def audit_profile(draw_folder: Path, folder: Path, ident_rows: list[dict], class_rows: list[dict], variant: str = "R0") -> dict:
    """D2 (e): the 807-item audit draw seen through D2 (pipeline outcomes only; audit_key.csv stays local)."""
    key_rows = list(csv.DictReader(open(Path(draw_folder) / "audit_key.csv", encoding="utf-8-sig")))
    info = _instance_info(Path(folder), variant, [r["instance_key"] for r in key_rows])
    idv = {r["verb_key"]: r for r in ident_rows}
    clv = {r["verb_key"]: r for r in class_rows}
    items: dict[str, dict] = {}
    for r in key_rows:
        x = items.setdefault(r["item_id"], {"item_id": r["item_id"], "verb_key": r["verb_key"], "audits": set(),
                                            "reason": (info.get(r["instance_key"]) or {}).get("reason"),
                                            "pipeline_outcome": r["pipeline_outcome"]})
        x["audits"].add(r["audit"])
    for x in items.values():
        iv, cv = idv.get(x["verb_key"]), clv.get(x["verb_key"])
        x["weak_rule"] = _is_weak(x["reason"])
        x["identity_changes_m2"] = bool("identity" in x["audits"] and iv and iv["m2"] != iv["primary"])
        x["class_changes_strong"] = bool("class" in x["audits"] and cv and cv["class_strong"] != _frame_class(cv["class"]))
        x["single_contrary_instance"] = bool(cv and cv.get("contrary_frame") == x["pipeline_outcome"] and cv.get("contrary_n") == 1)
        x["c1"] = x["weak_rule"] or x["identity_changes_m2"] or x["class_changes_strong"]
    n = len(items)
    vals = list(items.values())
    return {"items": n, "by_audit": dict(Counter("+".join(sorted(x["audits"])) for x in vals)),
            "by_outcome": dict(Counter(x["pipeline_outcome"] for x in vals)),
            "by_reason": dict(Counter(x["reason"] or "-" for x in vals).most_common()),
            "weak_rule": sum(x["weak_rule"] for x in vals),
            "identity_changes_m2": sum(x["identity_changes_m2"] for x in vals),
            "class_changes_strong": sum(x["class_changes_strong"] for x in vals),
            "single_contrary_instance": sum(x["single_contrary_instance"] for x in vals),
            "c1_items": sum(x["c1"] for x in vals), "c1_share": _ratio(sum(x["c1"] for x in vals), n),
            "_rows": [{**x, "audits": "+".join(sorted(x["audits"]))} for x in vals]}


# ============================================================================================ run
CRITERIA = {"C1": "share of the audit items decided by a weak rule or whose key's audited class / verdict changes "
                  "under view (a, m = 2) or view (b) >= 0.5",
            "C2": "share of the Mikra COUNTEREXAMPLEs that are not COUNTEREXAMPLE at m = 2 >= 0.5",
            "rule": "C1 or C2 -> 'improve first (D3), then a smaller re-drawn audit'; else 'run EA now' (D-076)"}


def run_id(git: dict, variant: str = "R0") -> str:
    """``diagnose-d076-<commit>`` (the D-076 id, unchanged for R0); D-077: ``-<roles tag>`` added for any other tag."""
    return f"{DIAG_VERSION}-{(git.get('git_commit') or 'nogit')[:7]}" + ("" if variant == "R0" else f"-{variant}")


def run(extracts: dict[str, Path], *, bhsa_extract: Path | None, audit_draw: Path | None, git: dict, variant: str = "R0",
        out_root: Path = OUT_DIR) -> dict:
    """D1 + D2 in one pass. ``extracts``: corpus -> the G6 extract folder (classes-<variant> required). ``variant`` may
    be a roles tag (D-077, e.g. ``R0.r21.ntv2``); the reported validation / test aggregates are those of its variant."""
    rid = run_id(git, variant)
    out = Path(out_root) / rid
    if (out / "manifest.json").exists():
        raise DiagnoseError(f"{out} already exists")
    out.mkdir(parents=True, exist_ok=True)
    res: dict = {"version": DIAG_VERSION, "variant": variant, "measure": S.SILVER_MEASURE, "criteria": CRITERIA,
                 "extracts": {c: read_json(Path(f) / "manifest.json").get("output_id") for c, f in extracts.items()}}
    ident_rows_by, class_rows_by = {}, {}
    for c, f in extracts.items():
        items = dev_items(c, f, variant)
        write_csv(pa.Table.from_pylist(items), out / f"dev_items_{c}.csv")
        res.setdefault("dev", {})[c] = dev_summary(items)
        con = _views(Path(f), variant)
        res.setdefault("extract", {})[c] = extract_profile(con)
        ir, isum = identity_views(con)
        cr, csum = class_views(con)
        ident_rows_by[c], class_rows_by[c] = ir, cr
        res.setdefault("identity_views", {})[c] = isum
        res.setdefault("class_views", {})[c] = csum
        write_csv(pa.Table.from_pylist(ir), out / f"identity_views_{c}.csv")
        write_csv(pa.Table.from_pylist(cr), out / f"class_views_{c}.csv")
    if "mikra" in extracts:
        res["paper"] = paper_rules(extracts["mikra"], variant)
        res["anchor"] = anchor(extracts["mikra"], variant)
    if bhsa_extract is not None:
        con = _views(Path(bhsa_extract), variant)
        ir, isum = identity_views(con)
        _, csum = class_views(con)
        res["bhsa"] = {"extract": read_json(Path(bhsa_extract) / "manifest.json").get("output_id"), "identity_views": isum,
                       "class_views": csum, "extract_profile": extract_profile(con)}
        write_csv(pa.Table.from_pylist(ir), out / "identity_views_mikra_bhsa.csv")
    res["aggregates"] = aggregates(variant.split(".")[0])
    if audit_draw is not None and "mikra" in extracts:
        ap = audit_profile(audit_draw, extracts["mikra"], ident_rows_by["mikra"], class_rows_by["mikra"], variant)
        write_csv(pa.Table.from_pylist(ap.pop("_rows")), out / "audit_profile_mikra.csv")
        res["audit_profile"] = {"draw": read_json(Path(audit_draw) / "manifest.json").get("draw_id"), **ap}
        iv = res["identity_views"]["mikra"]
        c1 = ap["c1_share"] is not None and ap["c1_share"] >= 0.5
        c2 = iv["counterexamples"] > 0 and iv["counterexamples_not_ce_at_m2"] / iv["counterexamples"] >= 0.5
        res["recommendation"] = {"C1_share": ap["c1_share"], "C1": c1,
                                 "C2_share": _ratio(iv["counterexamples_not_ce_at_m2"], iv["counterexamples"]), "C2": c2,
                                 "advice": "improve first (D3), then a smaller re-drawn audit" if (c1 or c2) else "run EA now"}
    atomic_write_json(res, out / "summary.json")
    write_manifest(out, what="D1 + D2 diagnostic record (D-076; dev silver, paper, anchor, unlabelled extracts, aggregates)",
                   git=git, source={"extracts": res["extracts"], "bhsa_extract": (res.get("bhsa") or {}).get("extract"),
                                    "audit_draw": (res.get("audit_profile") or {}).get("draw")},
                   extra={"diagnose_version": DIAG_VERSION, "local_only": ["dev_items_*.csv (dev silver labels)"]})
    return res
