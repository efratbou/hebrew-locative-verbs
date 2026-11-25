"""O5a (D-080): the central §5 statistics over the five FROZEN r2.0 outputs (S56-v1 §5.7; D-078 reporting-only views).

Report code only. It reads, per corpus, the frozen extract (instances + arguments) and its ``roles-R0`` /
``classes-R0`` / ``report-R0`` folders, the frozen identification (``--ident frozen``) and the M1 catalog (strata).
It changes no rule, threshold, label, config or frozen byte, and it reads no SILVER, gold, validation or test data:
only the label-free functions of :mod:`hebloc.loc.diagnose` (``_views``, ``identity_views``, ``class_views``) are
called; diagnose's own dev-silver readers are never called.

Output: ``data/loc/section5/section5-o5-<commit7>/`` (CSV with a UTF-8 BOM, ``summary.json``, ``README.md``,
``manifest.json``), copied unchanged to ``results/loc/section5/`` (small, versioned; keys and counts only, no corpus
text). Every table carries a ``status`` column:

- ``primary``: the S56-v1 definitions on r2.0 R0 (k = 1, m = 1; D-078 item 1);
- ``sensitivity``: pre-specified in S56-v1 (k = 2 / 3, the curated view);
- ``descriptive``: a reporting-only addition decided after G6 (D-078 item 4): counts, no test;
- ``exploratory``: the views defined after the G6 aggregates were known (D-078 item 3): m = 2 / 3, the dominant
  family, strong-first classes. Always shown next to the primary figure, never in its place.

The historical corpora (Hazal, Medieval, Haskala) are descriptive only: they have no SILVER, and parser accuracy was
measured on Mikra only. The §5 keys are the lexicon entries (lexicon mode: ``unit_id`` = ``verb_key``).
"""

from __future__ import annotations

import csv
import shutil
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

import pyarrow as pa

from hebloc.loc import diagnose as DG
from hebloc.loc.lexicon import EXPECTED_CORE, TEMPLATE_CODE, TEMPLATES, Lexicon
from hebloc.loc.manifest import verify, write_csv, write_manifest
from hebloc.paths import DATA_DIR, ROOT
from hebloc.stats.accuracy import wilson
from hebloc.store.io import atomic_write_json, atomic_write_text, file_sha256, read_json

SECTION5_VERSION = "section5-o5-v1"
OUT_DIR = DATA_DIR / "loc" / "section5"
RESULTS_DIR = ROOT / "results" / "loc" / "section5"
CATALOG = DATA_DIR / "catalog" / "documents.parquet"
#: the D-076 record whose Mikra / Modern views O5a must reproduce byte for byte (reconciliation)
DIAGNOSE_D076 = DG.OUT_DIR / "diagnose-d076-a0e6678"
#: chronological order (the cross-period table's column order)
CORPORA = ("mikra", "hazal", "medieval", "haskala", "modern")
#: the frozen r2.0 primary extracts (G6: Mikra, Modern; H1: Hazal, Medieval, Haskala; O4 verified all five)
PRIMARY_EXTRACTS = {"mikra": "mikra-lexicon-050bcb214f", "hazal": "hazal-lexicon-5e96e5fef0",
                    "medieval": "medieval-lexicon-b3831ff285", "haskala": "haskala-lexicon-449ebadb17",
                    "modern": "modern-lexicon-809d3c3aef"}
VARIANT = "R0"
CLASSIFY_VERSION = "classify-r2.0"
PRIMARY = DG.PRIMARY
OUTCOMES = ("A", "B", "AMBIGUOUS", "NON_LOCATIVE", "UNDETERMINED")
CLASSES = ("A", "A/B", "B", "AMBIGUOUS", "NON_LOCATIVE", "INSUFFICIENT_EVIDENCE")
FRAME_CLASSES = ("A", "A/B", "B")
VERDICTS = ("IDENTITY_ATTESTED", "COUNTEREXAMPLE", "NOT_TESTABLE")
PUTTING_FAMILY, REMOVAL_FAMILY = "B", "MIN"       # ב (putting), מן / מ- (removal): the paper's identity prepositions
#: §8 (paper): what each lexicon ``mh.prediction`` expects of the MODERN class (k = 1). ``frame_A``: §8.1's manner of
#: motion verbs are used as locative verbs with a directional PP, so Frame A must be attested (n_a >= k).
MH_EXPECTED = {"preserved_alternation": ("A/B",), "mh_alternates": ("A/B",), "mh_new_alternator": ("A/B",),
               "lost_frame_A_survives": ("A",), "mh_manner_locative": "frame_A"}
STATUS_LEGEND = {
    "primary": "S56-v1 definitions on r2.0 R0, k = 1, m = 1 (D-078 item 1)",
    "sensitivity": "pre-specified in S56-v1: k = 2 / 3, the curated view",
    "descriptive": "reporting-only addition after G6 (D-078 item 4): counts, no test",
    "exploratory": "defined after the G6 aggregates were known (D-078 item 3): m = 2 / 3, dominant family, strong-first",
}


class Section5Error(Exception):
    pass


# ============================================================================================ helpers
def members(key: str) -> list[str]:
    """The lexicon entries of a key (``X|~form|~Y`` -> ``[X]``; ``X|Z`` -> ``[X, Z]``): ``~`` parts are partners."""
    return [p for p in key.split("|") if p and not p.startswith("~")]


def is_exact(key: str) -> bool:
    """A key that is exactly one entry, with no partner and no second entry (the clean tokens of that entry)."""
    return "|" not in key and not key.startswith("~")


def _r(x: float | None, nd: int = 4) -> float | None:
    return None if x is None else round(x, nd)


def _share(n: int, d: int) -> tuple[float | None, float | None, float | None]:
    if not d:
        return None, None, None
    p = n / d
    lo, hi = wilson(p, d)
    return round(p, 4), lo, hi


def _tab(rows: list[dict], cols: list[str]) -> pa.Table:
    """Column-wise (types inferred from every value, not the first row only); missing keys are null."""
    if not rows:
        return pa.table({c: pa.array([], pa.string()) for c in cols})
    return pa.table({c: [r.get(c) for r in rows] for c in cols})


def _read_csv(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _templates(key: str, by_id: dict) -> str:
    ts = sorted({TEMPLATE_CODE[by_id[m].template] for m in members(key) if m in by_id})
    return "|".join(ts)


# ============================================================================================ inputs
def check_inputs(folders: list[Path], *, lex: Lexicon, corpora: tuple[str, ...] = CORPORA,
                 expected_ids: dict[str, str] | None = PRIMARY_EXTRACTS, variant: str = VARIANT) -> dict[str, dict]:
    """``--input`` folders -> {corpus: provenance}. Refused unless exactly ``corpora`` are given once each, each is the
    pre-registered primary extract (lexicon mode, the frozen ``lexicon_sha256``), its roles / classes / report verify,
    and its classes are classify-r2.0 of resolver R0."""
    out: dict[str, dict] = {}
    for f in map(Path, folders):
        mp = f / "manifest.json"
        if not mp.exists():
            raise Section5Error(f"{f} is not an extract folder (no manifest.json)")
        man = read_json(mp)
        c = man.get("corpus")
        if c not in corpora:
            raise Section5Error(f"{f}: corpus {c!r} is not one of {corpora}")
        if c in out:
            raise Section5Error(f"corpus {c} given twice")
        if expected_ids is not None and man.get("output_id") != expected_ids.get(c):
            raise Section5Error(f"{c}: {man.get('output_id')} is not the frozen primary extract {expected_ids.get(c)}")
        if man.get("mode") != "lexicon":
            raise Section5Error(f"{c}: mode {man.get('mode')!r}, not lexicon")
        if man.get("lexicon_sha256") != lex.sha256:
            raise Section5Error(f"{c}: lexicon_sha256 {man.get('lexicon_sha256')} != the frozen identification {lex.sha256}")
        sub = {"roles": f / f"roles-{variant}", "classes": f / f"classes-{variant}", "report": f / f"report-{variant}"}
        for name, d in sub.items():
            probs = verify(d)
            if probs:
                raise Section5Error(f"{c}: {d.name} does not verify: {probs[:5]}")
        cm = read_json(sub["classes"] / "manifest.json")
        if cm.get("classify_version") != CLASSIFY_VERSION or not str(cm.get("resolver_id", "")).startswith(f"rules-{variant}@"):
            raise Section5Error(f"{c}: classes are {cm.get('classify_version')} / {cm.get('resolver_id')}, not "
                                f"{CLASSIFY_VERSION} / rules-{variant}")
        out[c] = {"folder": f, "extract": man.get("output_id"), "extract_manifest_sha256": file_sha256(mp),
                  **{f"{n}_manifest_sha256": file_sha256(d / "manifest.json") for n, d in sub.items()},
                  "instances": (man.get("counts") or {}).get("instances"),
                  "classes_unit_full_all_k1": cm.get("classes_unit_full_all_k1")}
    missing = [c for c in corpora if c not in out]
    if missing:
        raise Section5Error(f"missing corpora: {missing} (O5 needs all of {corpora})")
    return {c: out[c] for c in corpora}


def _connect(folder: Path, variant: str):
    """diagnose's views (inst, args, roles, vc = PRIMARY, j = full view, rp = role-PP families) + every class row."""
    con = DG._views(folder, variant)
    con.execute(f"CREATE OR REPLACE TEMP VIEW vcall AS SELECT * FROM read_parquet("
                f"'{(Path(folder) / f'classes-{variant}' / 'verb_classes.parquet').as_posix()}')")
    return con


# ============================================================================================ per corpus
def _rp(con) -> dict[str, dict[str, Counter]]:
    fams: dict[str, dict[str, Counter]] = defaultdict(lambda: {"A": Counter(), "B": Counter()})
    for k, o, f, n in con.sql("SELECT key, outcome, fam, n FROM rp").fetchall():
        fams[k][o][f] += n
    return fams


def _vc(con, where: str = PRIMARY) -> dict[str, dict]:
    rows = con.sql(f"""SELECT verb_key, class, paper_class, paper_comparable, n_tokens, n_a, n_b, identity_verdict,
        identity_family, identity_verdict_al_as_b, putting_removal FROM vcall WHERE {where} ORDER BY verb_key""")
    return {r["verb_key"]: r for r in rows.to_arrow_table().to_pylist()}


def cross_period_rows(c: str, con, prov: dict, vc: dict, idsum: dict, csum: dict, folder: Path, variant: str) -> tuple[list[dict], dict]:
    """The long cross-period rows of one corpus + its reconciliation checks."""
    rows: list[dict] = []

    def add(view, section, measure, *, n=None, d=None, value=None, ci=(None, None), status="primary"):
        rows.append({"corpus": c, "view": view, "section": section, "measure": measure, "n": n, "denominator": d,
                     "value": value, "ci95_low": ci[0], "ci95_high": ci[1], "status": status})

    rec: dict = {}
    for view, col in (("full", "in_full_view"), ("curated", "in_curated_view")):
        st = "primary" if view == "full" else "sensitivity"
        n_inst = con.sql(f"SELECT count(*) FROM inst WHERE {col}").fetchall()[0][0]
        oc = dict(con.sql(f"SELECT r.outcome, count(*) FROM inst i JOIN roles r USING (instance_id) WHERE i.{col} "
                          "GROUP BY 1").fetchall())
        add(view, "coverage", "instances", n=n_inst, status=st)
        for o in OUTCOMES:
            p, lo, hi = _share(oc.get(o, 0), n_inst)
            add(view, "outcome", o, n=oc.get(o, 0), d=n_inst, value=p, ci=(lo, hi), status=st)
        dec = oc.get("A", 0) + oc.get("B", 0)
        p, lo, hi = _share(dec, n_inst)
        add(view, "outcome", "decided_A_or_B", n=dec, d=n_inst, value=p, ci=(lo, hi), status=st)
        cls = _vc(con, f"level = 'unit' AND view = '{view}' AND scope = 'all' AND k = 1")
        cc = Counter(r["class"] for r in cls.values())
        add(view, "class", "keys", n=len(cls), status=st)
        for k in CLASSES:
            p, lo, hi = _share(cc.get(k, 0), len(cls))
            add(view, "class", k, n=cc.get(k, 0), d=len(cls), value=p, ci=(lo, hi), status=st)
        comp = [r for r in cls.values() if r["paper_comparable"]]
        agree = sum(1 for r in comp if r["class"] == r["paper_class"])
        p, lo, hi = _share(agree, len(comp))
        add(view, "class_vs_paper", "class_equals_paper", n=agree, d=len(comp), value=p, ci=(lo, hi), status=st)
        for k in FRAME_CLASSES:
            tp = sum(1 for r in comp if r["paper_class"] == k and r["class"] == k)
            fp = sum(1 for r in comp if r["paper_class"] != k and r["class"] == k)
            fn = sum(1 for r in comp if r["paper_class"] == k and r["class"] != k)
            prec = tp / (tp + fp) if tp + fp else None
            recl = tp / (tp + fn) if tp + fn else None
            f1 = 2 * prec * recl / (prec + recl) if prec and recl else None
            add(view, "class_vs_paper", f"f1_{k}", n=tp, d=tp + fn, value=_r(f1), status=st)
        if view == "full":
            rec["outcomes_sum_to_instances"] = sum(oc.values()) == n_inst == prov.get("instances")
            rec["classes_equal_classify_manifest"] = dict(cc) == (prov.get("classes_unit_full_all_k1") or {})
            met = {r["class"]: r for r in _read_csv(folder / f"report-{variant}" / "class_vs_paper_metrics.csv")}
            acc = met.get("accuracy", {}).get("precision")
            rec["class_vs_paper_equals_report"] = bool((acc in (None, "") and not comp) or (
                acc not in (None, "") and comp and abs(float(acc) - agree / len(comp)) < 1e-9))
    # k = 2 / 3 (pre-specified sensitivity): keys whose class differs from the primary
    for k in (2, 3):
        other = _vc(con, f"level = 'unit' AND view = 'full' AND scope = 'all' AND k = {k}")
        diff = sum(1 for key, r in vc.items() if key in other and other[key]["class"] != r["class"])
        add("full", "class", f"keys_class_changes_at_k{k}", n=diff, d=len(vc), value=_share(diff, len(vc))[0],
            status="sensitivity")
    # identity (full view, primary keys classed A/B)
    ab = [r for r in vc.values() if r["class"] == "A/B"]
    add("full", "identity", "keys_A/B", n=len(ab))
    for col, tag in (("identity_verdict", ""), ("identity_verdict_al_as_b", "al_as_b_")):
        vv = Counter(r[col] for r in ab)
        for v in VERDICTS:
            p, lo, hi = _share(vv.get(v, 0), len(ab))
            add("full", "identity", f"{tag}{v}", n=vv.get(v, 0), d=len(ab), value=p, ci=(lo, hi))
    att = [r for r in ab if r["identity_verdict"] == "IDENTITY_ATTESTED"]
    fam = lambda r: set((r["identity_family"] or "").split("|")) - {""}  # noqa: E731
    for m, cond in (("attested_shares_B", lambda r: PUTTING_FAMILY in fam(r)),
                    ("attested_shares_MIN", lambda r: REMOVAL_FAMILY in fam(r)),
                    ("attested_shares_B_or_MIN", lambda r: bool(fam(r) & {PUTTING_FAMILY, REMOVAL_FAMILY})),
                    ("attested_other_family_only", lambda r: not fam(r) & {PUTTING_FAMILY, REMOVAL_FAMILY})):
        n = sum(1 for r in att if cond(r))
        add("full", "identity", m, n=n, d=len(att), value=_share(n, len(att))[0])
    rep_ident = Counter(r["identity_verdict"] for r in _read_csv(folder / f"report-{variant}" / "identity.csv"))
    rec["identity_equals_report"] = dict(rep_ident) == dict(Counter(r["identity_verdict"] for r in ab))
    rec["m1_reproduces_primary"] = bool(idsum.get("m1_reproduces_primary"))
    # exploratory: identity at m = 2 / 3, dominant family; strong-first classes
    for col in ("m2", "m3", "dominant"):
        for v, n in sorted((idsum.get(col) or {}).items()):
            add("full", "identity_m", f"{col}_{v}", n=n, d=idsum.get("keys_AB"),
                value=_share(n, idsum.get("keys_AB") or 0)[0], status="exploratory")
    for m in ("counterexamples", "counterexamples_not_ce_at_m2", "counterexamples_single_instance_frame",
              "counterexamples_dominant_same"):
        add("full", "identity_m", m, n=idsum.get(m), status="exploratory")
    for m in ("strong_decided_keys", "contrary_to_paper_keys", "contrary_weak_only", "contrary_single_instance",
              "class_changes_strong_vs_all"):
        add("full", "strong_first", m, n=csum.get(m), status="exploratory")
    for m in ("agree_strong_on_strong_decided", "agree_all_rules_on_strong_decided", "agree_all_rules"):
        add("full", "strong_first", m, value=csum.get(m), d=csum.get("paper_comparable") if m == "agree_all_rules"
            else csum.get("strong_decided_keys"), status="exploratory")
    # flags (report-R0 coverage, full view)
    cov = {(r["view"], r["what"]): r for r in _read_csv(folder / f"report-{variant}" / "coverage.csv")}
    for w in ("tree_invalid", "multi_piece", "function_lemma", "function_use"):
        r = cov.get(("full", w))
        if r:
            add("full", "flags", w, n=int(r["n"]), value=float(r["share_of_view"]) if r["share_of_view"] else None)
    return rows, rec


def verb_rows(c: str, vc: dict) -> dict[str, dict]:
    return {k: {f"{c}_class": r["class"], f"{c}_n_tokens": r["n_tokens"], f"{c}_n_a": r["n_a"], f"{c}_n_b": r["n_b"],
                f"{c}_identity": r["identity_verdict"] if r["class"] == "A/B" else None,
                "paper_class": r["paper_class"]} for k, r in vc.items()}


def paper_ab_rows(c: str, vc: dict, fams: dict, lex: Lexicon) -> tuple[list[dict], list[dict], dict]:
    """Identity on the PAPER's own A/B verbs (key level: every key whose paper class is exactly A/B; entry level: each
    core A/B entry by its exact key). m1 = the primary definition applied to the paper's denominator."""
    rows, rec_ok = [], True
    for k, r in vc.items():
        if r["paper_class"] != "A/B":
            continue
        fa, fb = fams[k]["A"], fams[k]["B"]
        m1 = DG._verdict(set(fa), set(fb))
        m2 = DG._verdict({f for f, n in fa.items() if n >= 2}, {f for f, n in fb.items() if n >= 2})
        if r["class"] == "A/B" and m1 != r["identity_verdict"]:
            rec_ok = False
        rows.append({"corpus": c, "verb_key": k, "entries": "|".join(members(k)), "exact_key": is_exact(k),
                     "class": r["class"], "n_a": r["n_a"], "n_b": r["n_b"], "n_pp_a": sum(fa.values()),
                     "n_pp_b": sum(fb.values()), "m1": m1, "expl_m2": m2, "status": "primary"})
    ents = []
    ab_entries = sorted(e.id for e in lex.entries if e.status == "core" and e.klass == "A/B")
    for eid in ab_entries:
        r = vc.get(eid)
        keys = [x for x in vc if eid in members(x)]
        m1 = None
        if r is not None:
            m1 = DG._verdict(set(fams[eid]["A"]), set(fams[eid]["B"]))
        ents.append({"corpus": c, "entry": eid, "exact_key_present": r is not None,
                     "class": r["class"] if r else "ABSENT", "m1": m1 or "NOT_TESTABLE",
                     "keys_with_entry": len(keys),
                     "any_key_attested": any(DG._verdict(set(fams[x]["A"]), set(fams[x]["B"])) == "IDENTITY_ATTESTED"
                                             for x in keys),
                     "status": "primary"})
    summ = {"keys": len(rows), "keys_m1": dict(sorted(Counter(r["m1"] for r in rows).items())),
            "keys_expl_m2": dict(sorted(Counter(r["expl_m2"] for r in rows).items())),
            "entries": len(ents), "entries_m1_exact_key": dict(sorted(Counter(r["m1"] for r in ents).items())),
            "entries_absent": sum(1 for r in ents if not r["exact_key_present"]),
            "entries_any_key_attested": sum(1 for r in ents if r["any_key_attested"]),
            "m1_equals_primary_on_A/B_keys": rec_ok}
    return rows, ents, summ


def base_rate_rows(c: str, vc: dict, fams: dict) -> tuple[list[dict], list[dict]]:
    """fn 15: role-PP preposition families by group (A/B keys in both frames; A keys' Location PP; B keys' Locatum PP),
    grouped by our class and by the paper's class."""
    groups: dict[tuple[str, str], Counter] = defaultdict(Counter)
    nkeys: dict[tuple[str, str], set] = defaultdict(set)
    for k, r in vc.items():
        for grouping, cls in (("our_class", r["class"]), ("paper_class", r["paper_class"])):
            for frame, role in (("A", "Location PP (Frame A)"), ("B", "Locatum PP (Frame B)")):
                if cls == "A/B" or cls == frame:
                    g = (grouping, f"{cls}: {role}")
                    if fams[k][frame]:
                        groups[g].update(fams[k][frame])
                        nkeys[g].add(k)
    rows, summ = [], []
    for (grouping, g), cnt in sorted(groups.items()):
        tot = sum(cnt.values())
        for f, n in sorted(cnt.items(), key=lambda x: (-x[1], x[0])):
            rows.append({"corpus": c, "grouping": grouping, "group": g, "family": f, "n": n, "share": _r(n / tot),
                         "status": "descriptive"})
        idn = cnt.get(PUTTING_FAMILY, 0) + cnt.get(REMOVAL_FAMILY, 0)
        p, lo, hi = _share(idn, tot)
        top = sorted(cnt.items(), key=lambda x: (-x[1], x[0]))[0][0]
        summ.append({"corpus": c, "grouping": grouping, "group": g, "n_pp": tot, "n_keys": len(nkeys[(grouping, g)]),
                     "n_families": len(cnt), "share_B": _r(cnt.get(PUTTING_FAMILY, 0) / tot),
                     "share_MIN": _r(cnt.get(REMOVAL_FAMILY, 0) / tot), "share_B_or_MIN": p, "ci95_low": lo,
                     "ci95_high": hi, "top_family": top, "status": "descriptive"})
    return rows, summ


def template_rows(c: str, vc: dict, by_id: dict) -> list[dict]:
    rows = []
    for scope, keep in (("all_keys", lambda k: True),
                        ("exact_core_keys", lambda k: is_exact(k) and k in by_id and by_id[k].status == "core")):
        for cls in FRAME_CLASSES:
            ts = Counter()
            for k, r in vc.items():
                if r["class"] == cls and keep(k):
                    t = _templates(k, by_id)
                    ts[t if t in TEMPLATE_CODE.values() else "mixed"] += 1
            single = sum(n for t, n in ts.items() if t != "mixed")
            for t in ("S", "I", "C", "mixed"):
                rows.append({"corpus": c, "scope": scope, "class": cls, "template": t, "n": ts.get(t, 0),
                             "share_of_single_template_keys": _r(ts.get(t, 0) / single) if single and t != "mixed" else None,
                             "status": "descriptive"})
    return rows


def paper_template_rows(lex: Lexicon) -> tuple[list[dict], dict]:
    stated = lex.meta.get("stated_by_template") or {}
    core = Counter((e.template, e.klass) for e in lex.entries if e.status == "core")
    rows = []
    for scope, src in (("paper_listed", lambda t, k: EXPECTED_CORE[(t, k)]),
                       ("paper_stated", lambda t, k: (stated.get(t) or {}).get(k)),
                       ("lexicon_core", lambda t, k: core.get((t, k), 0))):
        for cls in FRAME_CLASSES:
            vals = {t: src(t, cls) for t in TEMPLATES}
            tot = sum(v for v in vals.values() if v is not None)
            for t in TEMPLATES:
                v = vals[t]
                rows.append({"corpus": "paper", "scope": scope, "class": cls, "template": TEMPLATE_CODE[t], "n": v,
                             "share_of_single_template_keys": _r(v / tot) if v is not None and tot else None,
                             "status": "descriptive"})
    rec = {"lexicon_core_equals_paper_listed": all(core.get(k, 0) == v for k, v in EXPECTED_CORE.items())}
    return rows, rec


def table1_rows(c: str, con, lex: Lexicon, folder: Path, variant: str) -> tuple[list[dict], bool]:
    t1 = sorted({e.id for e in lex.entries for r in e.paper_refs if str(r.get("where", "")).startswith("Table 1")})
    vc = _vc(con)
    rows = []
    for eid in t1:
        keys = sorted(k for k in vc if eid in k.split("|"))
        for k in keys or [None]:
            cls = vc[k]["class"] if k else None
            rows.append({"corpus": c, "entry_id": eid, "verb_key": k, "class": cls, "violates_table1": cls == "B" if k else None,
                         "status": "primary"})
    rep = sorted((r["entry_id"], r["verb_key"] or None, r["class"] or None,
                  {"true": True, "false": False}.get(r["violates_table1"].lower()) if r["violates_table1"] else None)
                 for r in _read_csv(folder / f"report-{variant}" / "table1_check.csv"))
    mine = sorted((r["entry_id"], r["verb_key"], r["class"], r["violates_table1"]) for r in rows)
    return rows, rep == mine


def mh_rows(vcs: dict[str, dict[str, dict]], lex: Lexicon, strong: dict[str, str] | None = None) -> tuple[list[dict], list[dict], dict]:
    """§8 (Modern Hebrew) predictions on the Modern classes; and "BH A / (B) verbs never become B in MH".
    ``strong``: Modern key -> the strong-first class (exploratory column only)."""
    strong = strong or {}
    mod = vcs.get("modern") or {}
    mik = vcs.get("mikra") or {}
    rows = []

    def verdict(exp, r, k):
        if r is None:
            return "insufficient_evidence"
        if exp == "frame_A":
            if (r["n_a"] or 0) >= k:
                return "consistent"
            return "inconsistent" if (r["n_b"] or 0) >= k else "insufficient_evidence"
        if r["class"] not in FRAME_CLASSES:
            return "insufficient_evidence"
        return "consistent" if r["class"] in exp else "inconsistent"

    for e in sorted((e for e in lex.entries if e.raw.get("mh")), key=lambda e: e.id):
        mh = e.raw["mh"]
        exp = MH_EXPECTED[mh["prediction"]]
        row = {"entry": e.id, "citation": e.citation, "gloss": e.gloss, "prediction": mh["prediction"], "ref": mh.get("ref"),
               "paper_class": e.klass, "lexicon_status": e.status, "bh_counterpart": e.raw.get("bh_counterpart"),
               "expected": "Frame A attested" if exp == "frame_A" else "|".join(exp)}
        for k in (1, 2, 3):
            r = (vcs.get(f"modern_k{k}") if k > 1 else mod).get(e.id)
            row[f"modern_class_k{k}"] = r["class"] if r else "ABSENT"
            if k == 1:
                row["modern_n_a"], row["modern_n_b"] = (r["n_a"], r["n_b"]) if r else (0, 0)
            row[f"verdict_k{k}"] = verdict(exp, r, k)
        row["expl_modern_class_strong"] = strong.get(e.id, "ABSENT" if e.id not in mod else None)
        row["mikra_class_k1"] = mik[e.id]["class"] if e.id in mik else "ABSENT"
        cp = e.raw.get("bh_counterpart")
        row["mikra_class_of_counterpart"] = (mik[cp]["class"] if cp in mik else "ABSENT") if cp else None
        row["other_modern_keys"] = "; ".join(f"{k}={mod[k]['class']}" for k in sorted(mod) if e.id in members(k) and k != e.id)
        row["status"] = "primary"
        rows.append(row)
    never = []
    for e in sorted((e for e in lex.entries if e.klass in ("A", "A/B")), key=lambda e: e.id):
        mc = mod[e.id]["class"] if e.id in mod else "ABSENT"
        bc = mik[e.id]["class"] if e.id in mik else "ABSENT"
        never.append({"entry": e.id, "paper_class": e.klass, "lexicon_status": e.status, "mikra_class_k1": bc,
                      "modern_class_k1": mc, "violates_paper_class": mc == "B",
                      "violates_mikra_class": bc in ("A", "A/B") and mc == "B", "status": "primary"})
    summ = {"predictions": {p: dict(sorted(Counter(r["verdict_k1"] for r in rows if r["prediction"] == p).items()))
                            for p in MH_EXPECTED},
            "never_B": {"entries": len(never), "modern_B_vs_paper": sum(r["violates_paper_class"] for r in never),
                        "modern_B_vs_mikra": sum(r["violates_mikra_class"] for r in never),
                        "violating_entries_paper": [r["entry"] for r in never if r["violates_paper_class"]]}}
    return rows, never, summ


def strata_rows(c: str, con, catalog: Path) -> tuple[list[dict], dict]:
    cols = {r[0] for r in con.sql(f"DESCRIBE SELECT * FROM read_parquet('{Path(catalog).as_posix()}')").fetchall()}
    sub = "d.subperiod" if "subperiod" in cols else "NULL"
    q = con.sql(f"""SELECT coalesce(d.stratum, '<unmatched>') AS stratum, {sub} AS subperiod, r.outcome, count(*) AS n,
        count(*) FILTER (WHERE d.doc_id IS NULL) AS unmatched
        FROM inst i JOIN roles r USING (instance_id)
        LEFT JOIN (SELECT doc_id, stratum{', subperiod' if sub != 'NULL' else ''} FROM read_parquet('{Path(catalog).as_posix()}')) d
             ON d.doc_id = i.doc_id
        WHERE i.in_full_view GROUP BY ALL""").fetchall()
    agg: dict[tuple, Counter] = defaultdict(Counter)
    unmatched = 0
    for st, sp, o, n, um in q:
        agg[(st, sp)][o] += n
        unmatched += um
    rows = []
    for (st, sp), cnt in sorted(agg.items(), key=lambda x: (str(x[0][0]), str(x[0][1]))):
        tot = sum(cnt.values())
        row = {"corpus": c, "stratum": st, "subperiod": sp, "instances": tot}
        for o in ("A", "B", "UNDETERMINED"):
            p, lo, hi = _share(cnt.get(o, 0), tot)
            row.update({f"n_{o}": cnt.get(o, 0), f"share_{o}": p, f"{o}_ci95_low": lo, f"{o}_ci95_high": hi})
        dec = cnt.get("A", 0) + cnt.get("B", 0)
        row["share_decided"] = _share(dec, tot)[0]
        row["status"] = "descriptive"
        rows.append(row)
    return rows, {"strata_total": sum(r["instances"] for r in rows), "unmatched_instances": unmatched}


def _same_bytes_as(rows: list[dict], ref: Path) -> bool | None:
    """Do ``rows`` written by write_csv equal ``ref`` byte for byte (None: no reference file)."""
    if not ref.exists():
        return None
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "x.csv"
        write_csv(pa.Table.from_pylist(rows), p)
        return file_sha256(p) == file_sha256(ref)


# ============================================================================================ run
def run_id(git: dict) -> str:
    return f"section5-o5-{(git.get('git_commit') or 'nogit')[:7]}"


COLS = {
    "cross_period": ["corpus", "view", "section", "measure", "n", "denominator", "value", "ci95_low", "ci95_high", "status"],
    "identity_m123": ["corpus", "verb_key", "primary", "n_pp_a", "n_pp_b", "families_a", "families_b", "m1", "m2", "m3",
                      "dominant", "dominant_a", "dominant_b", "status"],
    "identity_paper_ab": ["corpus", "verb_key", "entries", "exact_key", "class", "n_a", "n_b", "n_pp_a", "n_pp_b", "m1",
                          "expl_m2", "status"],
    "identity_paper_ab_entries": ["corpus", "entry", "exact_key_present", "class", "m1", "keys_with_entry",
                                  "any_key_attested", "status"],
    "base_rate": ["corpus", "grouping", "group", "family", "n", "share", "status"],
    "base_rate_summary": ["corpus", "grouping", "group", "n_pp", "n_keys", "n_families", "share_B", "share_MIN",
                          "share_B_or_MIN", "ci95_low", "ci95_high", "top_family", "status"],
    "templates": ["corpus", "scope", "class", "template", "n", "share_of_single_template_keys", "status"],
    "table1": ["corpus", "entry_id", "verb_key", "class", "violates_table1", "status"],
    "mh_predictions": ["entry", "citation", "gloss", "prediction", "ref", "paper_class", "lexicon_status", "bh_counterpart",
                       "expected", "modern_class_k1", "modern_n_a", "modern_n_b", "verdict_k1", "modern_class_k2",
                       "verdict_k2", "modern_class_k3", "verdict_k3", "expl_modern_class_strong", "mikra_class_k1", "mikra_class_of_counterpart",
                       "other_modern_keys", "status"],
    "mh_never_b": ["entry", "paper_class", "lexicon_status", "mikra_class_k1", "modern_class_k1", "violates_paper_class",
                   "violates_mikra_class", "status"],
    "strong_classes": ["corpus", "verb_key", "paper_class", "paper_comparable", "class", "n_a", "n_b", "n_a_weak",
                       "n_b_weak", "n_a_strong", "n_b_strong", "class_strong", "contrary_frame", "contrary_n",
                       "contrary_weak_only", "status"],
}


def run(inputs: dict[str, dict], lex: Lexicon, *, git: dict, variant: str = VARIANT, out_root: Path = OUT_DIR,
        catalog: Path = CATALOG, diagnose_ref: Path | None = DIAGNOSE_D076, check_paper_counts: bool = True) -> dict:
    """``inputs`` = :func:`check_inputs`. Writes the O5a tables; returns ``summary`` (with ``reconciliation``).
    ``check_paper_counts``: the lexicon's core lists must equal the paper's listed counts (off for synthetic lexicons)."""
    out = Path(out_root) / run_id(git)
    if out.exists():
        raise Section5Error(f"{out} already exists")
    corpora = list(inputs)
    by_id = lex.by_id()
    T: dict[str, list[dict]] = defaultdict(list)
    summary: dict = {"version": SECTION5_VERSION, "variant": variant, "status_legend": STATUS_LEGEND,
                     "inputs": {c: {k: v for k, v in p.items() if k != "folder"} for c, p in inputs.items()},
                     "lexicon_sha256": lex.sha256, "corpora": {}, "reconciliation": {}}
    verbs: dict[str, dict] = defaultdict(dict)
    vcs: dict[str, dict] = {}
    strong_modern: dict[str, str] = {}
    for c in corpora:
        folder = Path(inputs[c]["folder"])
        con = _connect(folder, variant)
        vc = _vc(con)
        vcs[c] = vc
        if c == "modern":
            for k in (2, 3):
                vcs[f"modern_k{k}"] = _vc(con, f"level = 'unit' AND view = 'full' AND scope = 'all' AND k = {k}")
        fams = _rp(con)
        ir, isum = DG.identity_views(con)
        cr, csum = DG.class_views(con)
        if c == "modern":
            strong_modern = {r["verb_key"]: r["class_strong"] for r in cr}
        cp, rec = cross_period_rows(c, con, inputs[c], vc, isum, csum, folder, variant)
        T["cross_period"] += cp
        T["identity_m123"] += [{"corpus": c, **r, "status": "m1 primary; m2 / m3 / dominant exploratory"} for r in ir]
        T["strong_classes"] += [{"corpus": c, **r, "status": "exploratory"} for r in cr]
        pk, pe, psum = paper_ab_rows(c, vc, fams, lex)
        T["identity_paper_ab"] += pk
        T["identity_paper_ab_entries"] += pe
        rec["paper_ab_m1_equals_primary"] = psum.pop("m1_equals_primary_on_A/B_keys")
        br, bs = base_rate_rows(c, vc, fams)
        T["base_rate"] += br
        T["base_rate_summary"] += bs
        T["templates"] += template_rows(c, vc, by_id)
        t1, t1ok = table1_rows(c, con, lex, folder, variant)
        T["table1"] += t1
        rec["table1_equals_report"] = t1ok
        sr, ssum = strata_rows(c, con, catalog)
        T["strata"] += sr
        rec["strata_cover_all_instances"] = ssum["strata_total"] == inputs[c].get("instances") and ssum["unmatched_instances"] == 0
        if diagnose_ref is not None and c in ("mikra", "modern"):
            rec["identity_views_equal_d076"] = _same_bytes_as(ir, Path(diagnose_ref) / f"identity_views_{c}.csv")
            rec["class_views_equal_d076"] = _same_bytes_as(cr, Path(diagnose_ref) / f"class_views_{c}.csv")
        for k, v in verb_rows(c, vc).items():
            verbs[k].update(v)
        summary["corpora"][c] = {"identity_views": isum, "class_views": csum, "paper_ab": psum, "strata": ssum,
                                 "table1_violations": sum(1 for r in t1 if r["violates_table1"])}
        summary["reconciliation"][c] = rec
    # verb x period (the diachronic path per key)
    vcols = ["verb_key", "entries", "paper_class", "templates", "putting_removal"]
    for c in corpora:
        vcols += [f"{c}_class", f"{c}_n_tokens", f"{c}_n_a", f"{c}_n_b", f"{c}_identity"]
    vcols.append("status")
    for k in sorted(verbs):
        ms = members(k)
        verbs[k].update({"verb_key": k, "entries": "|".join(ms), "templates": _templates(k, by_id),
                         "putting_removal": "|".join(sorted({by_id[m].putting_removal for m in ms if m in by_id})),
                         "status": "primary"})
    T["verb_by_period"] = [verbs[k] for k in sorted(verbs)]
    COLS["verb_by_period"] = vcols
    ptr, prec = paper_template_rows(lex)
    if not check_paper_counts:
        prec["lexicon_core_equals_paper_listed"] = None
    T["templates"] = ptr + T["templates"]
    mr, nb, msum = mh_rows(vcs, lex, strong_modern) if "modern" in vcs else ([], [], {})
    T["mh_predictions"], T["mh_never_b"] = mr, nb
    summary["mh"] = msum
    COLS["strata"] = ["corpus", "stratum", "subperiod", "instances"] + [
        f"{p}{o}{s}" for o in ("A", "B", "UNDETERMINED") for p, s in (("n_", ""), ("share_", ""), ("", "_ci95_low"),
                                                                      ("", "_ci95_high"))] + ["share_decided", "status"]
    # the wide cross-period view (full view only; one column per corpus)
    wide: dict[tuple, dict] = {}
    for r in T["cross_period"]:
        if r["view"] != "full":
            continue
        key = (r["section"], r["measure"])
        w = wide.setdefault(key, {"section": r["section"], "measure": r["measure"], "status": r["status"]})
        w[f"{r['corpus']}_n"] = r["n"]
        w[f"{r['corpus']}_value"] = r["value"]
    T["cross_period_wide"] = list(wide.values())
    COLS["cross_period_wide"] = ["section", "measure"] + [f"{c}_{x}" for c in corpora for x in ("n", "value")] + ["status"]
    n_ab = sum(1 for e in lex.entries if e.status == "core" and e.klass == "A/B")
    summary["reconciliation"]["global"] = {**prec, "paper_ab_core_entries": n_ab,
                                           "paper_ab_entries_per_corpus_equal": all(
                                               summary["corpora"][c]["paper_ab"]["entries"] == n_ab for c in corpora)}
    flat = [v for c, rec in summary["reconciliation"].items() for v in rec.values() if isinstance(v, bool) or v is None]
    summary["reconciliation_ok"] = all(v is not False for v in flat)
    out.mkdir(parents=True)
    for name in sorted(T):
        write_csv(_tab(T[name], COLS[name]), out / f"{name}.csv")
    atomic_write_json(summary, out / "summary.json")
    atomic_write_text(_readme(summary, corpora), out / "README.md")
    write_manifest(out, what="O5a: the central §5 statistics (report code over the frozen r2.0 outputs; D-078, D-080)",
                   git=git, source={c: {k: v for k, v in p.items() if k not in ("folder", "classes_unit_full_all_k1")}
                                    for c, p in inputs.items()},
                   extra={"section5_version": SECTION5_VERSION, "variant": variant, "lexicon_sha256": lex.sha256,
                          "tables": {n: len(v) for n, v in sorted(T.items())},
                          "reconciliation_ok": summary["reconciliation_ok"]})
    return summary


def publish(out: Path, results_dir: Path = RESULTS_DIR) -> Path:
    """Copy the run folder unchanged to ``results/loc/section5/`` (refused if it already exists)."""
    results_dir = Path(results_dir)
    if results_dir.exists() and any(results_dir.iterdir()):
        raise Section5Error(f"{results_dir} is not empty")
    results_dir.mkdir(parents=True, exist_ok=True)
    for p in sorted(Path(out).iterdir()):
        shutil.copy2(p, results_dir / p.name)
    probs = verify(results_dir)
    if probs:
        raise Section5Error(f"the copy in {results_dir} does not verify: {probs[:5]}")
    return results_dir


def _readme(s: dict, corpora: list[str]) -> str:
    lines = [f"# §5 central statistics ({SECTION5_VERSION}; O5a, D-080)", "",
             "Report code over the frozen r2.0 outputs (resolver-r2.0, variant R0, `config/noun_types.yaml` v1, "
             "`--ident frozen`). Nothing frozen was changed; no SILVER, gold, validation or test data was read.", "",
             "- The §5 keys are the lexicon entries (lexicon mode: `unit_id` = `verb_key`; the unit links matter only "
             "for §6). A key `X|~form|~Y` is entry X with ambiguous partners; `X|Z` holds two entries.",
             "- Hazal, Medieval and Haskala are descriptive only: they have no SILVER, and parser accuracy was measured "
             "on Mikra only. Comparisons with SILVER (G5 / G6) are agreement, never accuracy.",
             "- No class / identity audit was run at O5 (D-080); the exploratory views are robustness evidence, not proof.",
             "", "## Status column", ""]
    lines += [f"- `{k}`: {v}" for k, v in STATUS_LEGEND.items()]
    lines += ["- A column whose name starts with `expl_` is exploratory, whatever the row's status."]
    lines += ["", "## Inputs", ""]
    lines += [f"- {c}: `{s['inputs'][c]['extract']}` (extract manifest sha256 `{s['inputs'][c]['extract_manifest_sha256']}`)"
              for c in corpora]
    lines += ["", "## Tables", "",
              "- `cross_period.csv` (long; full = primary, curated = sensitivity) and `cross_period_wide.csv` (full view, "
              "one column pair per corpus): instances, outcomes (Wilson 95%), classes, class = paper, identity (strict and "
              "על-as-ב; attested split by shared family), k = 2 / 3 changes, flags; `identity_m` / `strong_first` rows "
              "are exploratory.",
              "- `verb_by_period.csv`: per key, the class, tokens, frame counts and identity verdict in every corpus.",
              "- `identity_m123.csv`: per A/B key, identity at m = 1 (= primary) / 2 / 3 and the dominant-family view.",
              "- `identity_paper_ab.csv` / `identity_paper_ab_entries.csv`: identity on the paper's own A/B verbs "
              "(keys whose paper class is A/B; the 45 core entries by their exact key).",
              "- `base_rate.csv` / `base_rate_summary.csv`: role-PP families of A/B keys (both frames) vs A keys' Location "
              "PP and B keys' Locatum PP (fn 15), by our class and by the paper's class.",
              "- `templates.csv`: template (S / I / C) proportions per class vs the paper (listed and stated counts).",
              "- `table1.csv`: Table 1 verbs should never be B (§3.2.1).",
              "- `mh_predictions.csv` / `mh_never_b.csv`: the §8 Modern Hebrew predictions; BH A / (B) verbs never B in MH.",
              "- `strong_classes.csv`: strong-first vs all-rule classes (exploratory).",
              "- `strata.csv`: outcome shares per catalog stratum (and Haskala subperiod).", "",
              f"Reconciliation: {'OK' if s['reconciliation_ok'] else 'FAILED'} (`summary.json` → `reconciliation`)."]
    return "\n".join(lines) + "\n"
