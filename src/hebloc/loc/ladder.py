"""D3e (D-077): the ablation ladder L0–L3 and the mechanical part of the acceptance criteria AC1–AC6. READ-ONLY with
respect to every frozen artefact; writes only ``data/loc/diagnose/<run id>/``.

The ladder is pre-registered (D-077) and fixed here; nothing else can be evaluated and nothing is chosen from it:

| Step | Extract | Resolver | Noun types | roles tag |
|---|---|---|---|---|
| L0 (the G6 baseline) | r2.0 | r2.0 | v1 | ``R0`` in the frozen r2.0 extract |
| L1 | r2.1 | r2.0 | v1 | ``R0`` in the r2.1 extract |
| L2 | r2.1 | r2.0 | v2 | ``R0.ntv2`` |
| L3 = the D3 candidate | r2.1 | r2.1 | v2 | ``R0.r21.ntv2`` |

Inputs are those of D1 / D2 (``hebloc.loc.diagnose``, reused unchanged): the DEV silver only (``read_dev`` refuses any
other split), the dev paper examples, unlabelled extracts / roles / classes, the BHSA sensitivity extracts and the
local audit-draw key. Validation and test labels are never read. Every figure is agreement with SILVER (or with the
paper), never accuracy.

Readings fixed in the D3e plan (Ori, 2026-11-24) before anything was computed:
1. AC3's DO-recall bullet is STRICT: it is met only if the Mikra corrected conditional DO recall rises (it cannot, as
   S1 / S2 were switched off at AC2; it is then reported as NOT MET with that cause).
2. "Decided A / B precision falls by at most one item": precision_L3 >= (agree_L0 - 1) / decided_L0, per corpus.
3. Right -> wrong: label == outcome at the earlier step, != at the later one; its cause is generated from what changed
   in the instance (extraction / noun types / resolver reason); nothing changed = ``unexplained``.
4. Weak share of class-deciding evidence (PRIMARY view, lexicon keys with a frame class): the weak A / B instances the
   class counts / all A / B instances it counts (r2.0: all evidence; strong-first: the strong counts when the key has
   any, else the weak counts).
5. AC4: the strong tier (complementary of both kinds + bare_np) on the dev paper examples >= 14 / 16; every paper
   example that goes right -> wrong L0 -> L3 has a cause.
6. AC5: UNDETERMINED / lexicon instances in the full view (Mikra), L3 < L0.
7. The audit-draw profile under L3 is descriptive only.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import pyarrow as pa

from hebloc.loc import diagnose as DG
from hebloc.loc import score as S
from hebloc.loc.manifest import write_csv, write_manifest
from hebloc.loc.resolve import _lst, _parts
from hebloc.loc.source import connect
from hebloc.paths import DATA_DIR, ROOT
from hebloc.store.io import atomic_write_json, file_sha256, read_json

LADDER_VERSION = "ladder-d077"
OUT_DIR = DG.OUT_DIR
#: the pre-registered extracts (D-077, D3c): corpus -> extract version -> output id
EXTRACTS = {"mikra": {"r2.0": "mikra-lexicon-050bcb214f", "r2.1": "mikra-lexicon-r21-e512b9346b"},
            "modern": {"r2.0": "modern-lexicon-809d3c3aef", "r2.1": "modern-lexicon-r21-9deeda7aaa"}}
#: the ladder: (step, extract version, roles tag)
STEPS = (("L0", "r2.0", "R0"), ("L1", "r2.1", "R0"), ("L2", "r2.1", "R0.ntv2"), ("L3", "r2.1", "R0.r21.ntv2"))
TRANSITIONS = (("L0", "L1"), ("L1", "L2"), ("L2", "L3"), ("L0", "L3"))
#: the G6 BHSA sensitivity extract (r2.0); its r2.1 counterpart is built in D3e with the same override
BHSA_R20 = "mikra-lexicon-bhsa-42ab7537e7"
BHSA_R21_PREFIX = "mikra-lexicon-bhsa-r21-"
#: the pre-registered extract-r2.1 flags after AC2 (D3b) and their evidence
R21_FLAGS = {"s1": False, "s2_scope": "off"}
AC2_DECISION = DATA_DIR / "loc" / "ident" / "bhsa-morph" / "mikra-bhsa-morph-9fd6a6aae6" / "decision.json"
#: AC4 threshold: the r2.0 complementary rate on the dev paper examples (D-076 §12.1)
AC4_STRONG = (14, 16)
FRAME_CLASSES = ("A", "B", "A/B")
#: D-077 "byte-identical throughout D3": path -> (sha256 prefix, suffix) as written in D-077 (full where given there)
FROZEN_HASHES = {
    "config/noun_types.yaml": ("88fb829e997efa8eceeed0c2316e15f87a0fa365fe52218f2f3d632322ee6b99", ""),
    "config/locative_resolver.yaml": ("25584a1c608b90e1f87116df34aa5c164ec46b54086c332f42e9afd61be7cdb9", ""),
    "config/verb_units.yaml": ("37837aab80d1aa4b9c2ce69856a4a5e72ed73ab31ecc465a6431ae6d58511c0b", ""),
    "config/function_predicates.yaml": ("8bd81ac16ddd3bbb69b1a84ed3b00058f8cd5f5d94c9224eda49b37dcb9b96e3", ""),
    "config/noun_types_v2.yaml": ("c9ddbac692a5774825c6d970909261714cb3cdab9688f790708ac0c9d15c7d69", ""),
    "config/ident/I-3p-ee9b370a92/manifest.json": ("98fde84f", "26e3"),
    "config/ident/I-3p-ee9b370a92/locative_verbs.yaml": ("2c703641", "f89a"),
    "config/ident/I-3p-ee9b370a92/locative_verb_forms.yaml": ("cde20d2e", "2716"),
    "config/ident/I-3p-ee9b370a92/changes.csv": ("7d35217f", "1ab9"),
    "annotation/gold/VALIDATION_CHOICE.json": ("5aba011b", "ed5f5"),
    "annotation/gold/FINAL_TEST.json": ("2d7897b3", "1bb0"),
    "annotation/gold/EXPOSURE.csv": ("89bce2a6", "6a61"),
    "annotation/silver/FROZEN_SILVER.json": ("268033c5", "cbd8"),
    "data/loc/mikra/mikra-lexicon-050bcb214f/manifest.json": ("c2ed4d24", "7d9e"),
    "data/loc/modern/modern-lexicon-809d3c3aef/manifest.json": ("775474ac", "8bfdb"),
    "data/outbox/ori-g6/G6.json": ("3fd6f1e6", "15e3"),
}


class LadderError(Exception):
    pass


# ============================================================================================ inputs
def check_inputs(folders: list[Path], *, extracts: dict = EXTRACTS) -> tuple[dict[str, dict[str, Path]], Path | None, Path | None]:
    """``--input`` folders -> ({corpus: {"r2.0": folder, "r2.1": folder}}, the BHSA r2.1 extract, the G6 BHSA r2.0
    extract; both optional). Every pre-registered extract is required; any other extract, or an r2.1 extract with other
    flags, is refused."""
    want = {oid: (c, v) for c, vs in extracts.items() for v, oid in vs.items()}
    out: dict[str, dict[str, Path]] = {}
    bhsa = bhsa20 = None
    for f in map(Path, folders):
        man = read_json(f / "manifest.json")
        oid = man.get("output_id", "")
        if oid == BHSA_R20:
            bhsa20 = f
            continue
        if oid.startswith(BHSA_R21_PREFIX):
            _check_r21(man)
            if bhsa is not None:
                raise LadderError("two BHSA r2.1 extracts given")
            bhsa = f
            continue
        if oid not in want:
            raise LadderError(f"refused: {oid!r} is not a pre-registered ladder extract (D-077: {sorted(want)})")
        c, v = want[oid]
        if v == "r2.1":
            _check_r21(man)
        if v in out.get(c, {}):
            raise LadderError(f"{oid} given twice")
        out.setdefault(c, {})[v] = f
    missing = sorted(oid for oid, (c, v) in want.items() if v not in out.get(c, {}))
    if missing:
        raise LadderError(f"refused: the ladder needs every pre-registered extract; missing {missing}")
    if bhsa is not None and bhsa20 is None:
        raise LadderError(f"refused: the BHSA r2.1 extract is compared with the G6 one; give --input <{BHSA_R20}> too")
    return out, bhsa, bhsa20


def _check_r21(man: dict) -> None:
    comp = man.get("components") or {}
    if man.get("extract_version") != "extract-r2.1" or {k: comp.get(k) for k in R21_FLAGS} != R21_FLAGS:
        raise LadderError(f"refused: {man.get('output_id')} is not extract-r2.1 with the pre-registered flags {R21_FLAGS}")


# ============================================================================================ per step
def _instance_state(folder: Path, tag: str, keys: list[str]) -> dict[str, dict]:
    """Per instance: outcome / reason / types (the roles) and an extraction signature (no corpus text)."""
    info = DG._instance_info(Path(folder), tag, keys)
    out = {}
    for k, i in info.items():
        out[k] = {"outcome": i["outcome"], "reason": i["reason"], "do_type": i["do_type"], "pp_type": i["pp_type"],
                  "extraction": (bool(i["has_do"]), i["do_kind"], tuple(sorted(i["do_idx"])), tuple(sorted(i["subj_idx"])),
                                 bool(i["suffix"]), tuple(sorted(i["pp_idx"])))}
    return out


def tier_rollup(by_rule: dict) -> dict:
    """``{rule: {agree, n}}`` -> strong / weak / other totals (D-077 tiers; read from the reason only)."""
    out = {t: {"agree": 0, "n": 0} for t in ("strong", "weak", "other")}
    for r, v in by_rule.items():
        t = "strong" if r in DG.STRONG_REASONS else "weak" if r in DG.WEAK_REASONS else "other"
        out[t]["agree"] += v["agree"]
        out[t]["n"] += v["n"]
    for v in out.values():
        v["precision"] = DG._ratio(v["agree"], v["n"])
    return out


def paper_items(folder: Path, tag: str) -> list[dict]:
    """The dev paper examples, one row each (file order; ``paper_id`` = P + the row number of the dev rows)."""
    rows = [r for r in S._paper_rows(None) if r["status"] == "dev"]
    st = _instance_state(Path(folder), tag, [r["instance_key"] for r in rows])
    out = []
    for n, r in enumerate(rows, 1):
        s = st.get(r["instance_key"])
        out.append({"paper_id": f"P{n:03d}", "instance_key": r["instance_key"], "entry_id": r["entry_id"],
                    "where": r["where"], "label": r["frame"], "outcome": (s or {}).get("outcome", "MISSING"),
                    "reason": (s or {}).get("reason")})
    return out


def paper_tiers(items: list[dict]) -> dict:
    rules: dict[str, dict] = {}
    for x in items:
        if x["outcome"] in ("A", "B"):
            c = rules.setdefault(x["reason"] or "-", {"agree": 0, "n": 0})
            c["agree"] += x["outcome"] == x["label"]
            c["n"] += 1
    return {"n": len(items), "outcomes": dict(sorted(Counter(x["outcome"] for x in items).items())),
            "by_rule": dict(sorted(rules.items())), "by_tier": tier_rollup(rules)}


def undetermined_share(con) -> dict:
    n, u = con.sql("SELECT count(*), count(*) FILTER (WHERE outcome = 'UNDETERMINED') FROM j WHERE in_lexicon").fetchall()[0]
    return {"lexicon_tokens_full_view": n, "undetermined": u, "share": DG._ratio(u, n)}


def class_profile(con, class_rows: list[dict]) -> dict:
    """PRIMARY lexicon keys: class counts, ``class_basis`` counts (``weak_only``), the strong-first changes and the weak
    share of class-deciding evidence (reading 4). ``class_rows`` = ``diagnose.class_views`` rows of the same step."""
    cols = {r[0] for r in con.sql("DESCRIBE vc").fetchall()}
    r21 = "class_all_evidence" in cols
    extra = ", class_all_evidence" if r21 else ""
    vc = {k: (cls, basis, cae) for k, cls, basis, *cae in
          con.sql(f"SELECT verb_key, class, class_basis{extra} FROM vc WHERE in_lexicon").fetchall()}
    weak = counted = 0
    for r in class_rows:
        if r["class"] not in FRAME_CLASSES:
            continue
        strong_n = r["n_a_strong"] + r["n_b_strong"]
        weak_n = r["n_a_weak"] + r["n_b_weak"]
        if r21:
            uses, w = (strong_n, 0) if strong_n > 0 else (weak_n, weak_n)
        else:
            uses, w = r["n_a"] + r["n_b"], weak_n
        counted += uses
        weak += w
    out = {"classify": "strong_first (r2.1)" if r21 else "all evidence (r2.0)", "keys": len(vc),
           "classes": dict(sorted(Counter(v[0] for v in vc.values()).items())),
           "class_basis": dict(sorted(Counter(v[1] for v in vc.values()).items())),
           "weak_only_keys": sum(1 for v in vc.values() if v[1] == "weak_only"),
           "weak_share_of_class_evidence": {"weak": weak, "counted": counted, "share": DG._ratio(weak, counted)}}
    if r21:
        out["class_differs_from_all_evidence"] = sum(1 for v in vc.values() if v[0] != v[2][0])
        ab = con.sql("SELECT count(*), count(identity_verdict), count(identity_verdict_m2) FROM vc WHERE in_lexicon AND class = 'A/B'").fetchall()[0]
        out["ab_keys_with_m1_m2"] = {"ab_keys": ab[0], "m1": ab[1], "m2": ab[2]}
        out["keys_without_class"] = sum(1 for v in vc.values() if v[0] is None)
    return out


def step_record(corpus: str, folder: Path, tag: str) -> tuple[dict, dict]:
    """One ladder step of one corpus: the summary and the per-item / per-key rows (local CSVs)."""
    items = DG.dev_items(corpus, folder, tag)
    dsum = DG.dev_summary(items)
    dsum["decided"]["by_tier"] = tier_rollup(dsum["decided"]["by_rule"])
    con = DG._views(Path(folder), tag)
    ir, isum = DG.identity_views(con)
    cr, csum = DG.class_views(con)
    rec = {"extract": read_json(Path(folder) / "manifest.json").get("output_id"), "roles": tag, "dev": dsum,
           "extract_profile": DG.extract_profile(con), "undetermined": undetermined_share(con),
           "identity_views": isum, "class_views": csum, "classes": class_profile(con, cr)}
    rows = {"dev_items": items, "identity_views": ir, "class_views": cr,
            "state": _instance_state(Path(folder), tag, [r["instance_key"] for r in DG.read_dev(corpus)])}
    if corpus == "mikra":
        p = paper_items(folder, tag)
        rec["paper"] = paper_tiers(p)
        rows["paper"] = p
    return rec, rows


# ============================================================================================ transitions
def cause(a: dict | None, b: dict | None) -> str:
    """Reading 3: what changed in an instance between two steps (mechanical; checked by hand in the report)."""
    if a is None or b is None:
        return "identification" if (a is None) != (b is None) else "unexplained"
    parts = []
    if a["extraction"] != b["extraction"]:
        parts.append("extraction")
    if (a["do_type"], a["pp_type"]) != (b["do_type"], b["pp_type"]):
        parts.append(f"noun_types: do {a['do_type']}->{b['do_type']}, pp {a['pp_type']}->{b['pp_type']}")
    if a["reason"] != b["reason"]:
        parts.append(f"resolver_reason: {a['reason']}->{b['reason']}")
    return "; ".join(parts) or "unexplained"


def direction(label: str, a: str, b: str) -> str:
    ra, rb = a == label, b == label
    return "right->wrong" if ra and not rb else "wrong->right" if rb and not ra else "wrong->wrong" if a != b else "same"


def transitions(rows: dict[str, dict], *, kind: str) -> list[dict]:
    """Every dev item (``kind = dev``: gold A / B / other, abstentions excluded) or paper example whose outcome changes
    between the steps of :data:`TRANSITIONS`, with its direction and cause."""
    out = []
    dev = {r["item_id"]: r["instance_key"] for r in DG.read_dev(rows["_corpus"])} if kind == "dev" else {}
    for s0, s1 in TRANSITIONS:
        if kind == "dev":
            a_items = {x["item_id"]: x for x in rows[s0]["dev_items"] if not x["abstained"]}
            b_items = {x["item_id"]: x for x in rows[s1]["dev_items"] if not x["abstained"]}
            for i in sorted(set(a_items) & set(b_items)):
                a, b = a_items[i], b_items[i]
                if a["outcome"] == b["outcome"]:
                    continue
                k = dev.get(i)
                out.append({"transition": f"{s0}->{s1}", "id": i, "stratum": a["stratum"], "supplement": a["supplement"],
                            "label": a["gold_frame"], "outcome_from": a["outcome"], "outcome_to": b["outcome"],
                            "direction": direction(a["gold_frame"], a["outcome"], b["outcome"]),
                            "cause": cause(rows[s0]["state"].get(k), rows[s1]["state"].get(k))})
        else:
            pa_, pb_ = {x["paper_id"]: x for x in rows[s0]["paper"]}, {x["paper_id"]: x for x in rows[s1]["paper"]}
            for i in sorted(set(pa_) & set(pb_)):
                a, b = pa_[i], pb_[i]
                if a["outcome"] == b["outcome"]:
                    continue
                k = a["instance_key"]
                out.append({"transition": f"{s0}->{s1}", "id": i, "stratum": a["where"], "supplement": False,
                            "label": a["label"], "outcome_from": a["outcome"], "outcome_to": b["outcome"],
                            "direction": direction(a["label"], a["outcome"], b["outcome"]),
                            "cause": cause(rows[s0]["paper_state"].get(k), rows[s1]["paper_state"].get(k))})
    return out


def _summ_transitions(tr: list[dict]) -> dict:
    out: dict[str, dict] = {}
    for t in tr:
        e = out.setdefault(t["transition"], {"changed": 0, "right->wrong": 0, "wrong->right": 0, "wrong->wrong": 0,
                                             "right->wrong_unexplained": 0})
        e["changed"] += 1
        e[t["direction"]] = e.get(t["direction"], 0) + 1
        if t["direction"] == "right->wrong" and t["cause"] == "unexplained":
            e["right->wrong_unexplained"] += 1
    return out


# ============================================================================================ integrity (AC1 part)
def frozen_hashes(root: Path = ROOT, table: dict = FROZEN_HASHES) -> dict:
    out = {}
    for rel, (pre, suf) in table.items():
        p = Path(root) / rel
        h = file_sha256(p) if p.exists() else None
        out[rel] = {"sha256": h, "ok": bool(h and h.startswith(pre) and h.endswith(suf))}
    return out


def roles_identical(a: Path, b: Path) -> dict:
    """The roles parquet files of two roles folders: byte-identical (sha256 per file) and row-identical."""
    fa, fb = sorted((Path(a) / "roles").glob("*.parquet")), sorted((Path(b) / "roles").glob("*.parquet"))
    same_bytes = [x.name for x in fa] == [x.name for x in fb] and all(file_sha256(x) == file_sha256(y) for x, y in zip(fa, fb))
    con = connect()
    la, lb = _lst(_parts(Path(a), "roles")), _lst(_parts(Path(b), "roles"))
    diff = sum(con.sql(f"SELECT count(*) FROM (SELECT * FROM read_parquet({x}) EXCEPT ALL SELECT * FROM read_parquet({y}))").fetchall()[0][0]
               for x, y in ((la, lb), (lb, la)))
    return {"files": len(fa), "bytes_identical": same_bytes, "rows_identical": diff == 0, "rows_differing": diff}


def rows_equal(a: Path, b: Path, table: str) -> dict:
    """Instances / arguments of two extracts on their common columns (r2.1 adds the source columns only)."""
    con = connect()
    ta, tb = _lst(_parts(Path(a), table)), _lst(_parts(Path(b), table))
    ca = [r[0] for r in con.sql(f"DESCRIBE SELECT * FROM read_parquet({ta})").fetchall()]
    cb = {r[0] for r in con.sql(f"DESCRIBE SELECT * FROM read_parquet({tb})").fetchall()}
    cols = ", ".join(f'"{c}"' for c in ca if c in cb)
    n = con.sql(f"SELECT count(*) FROM read_parquet({ta})").fetchall()[0][0]
    d = sum(con.sql(f"SELECT count(*) FROM (SELECT {cols} FROM read_parquet({x}) EXCEPT ALL SELECT {cols} FROM read_parquet({y}))").fetchall()[0][0]
            for x, y in ((ta, tb), (tb, ta)))
    return {"rows": n, "common_columns": len([c for c in ca if c in cb]), "extra_columns_b": sorted(cb - set(ca)),
            "rows_differing": d, "equal": d == 0}


# ============================================================================================ criteria
def criteria(res: dict) -> dict:
    """The mechanical AC table. AC1 / AC6 parts that need commands (re-extraction, determinism, repo = package, tests,
    ``hebloc check``) are recorded in the report, not here."""
    st = res["steps"]
    ac: dict[str, dict] = {}
    # AC1 (part)
    roles = res["integrity"]["l1_roles_equal_l0"]
    ac["AC1"] = {"frozen_hashes_ok": all(v["ok"] for v in res["integrity"]["frozen_hashes"].values()),
                 "l1_roles_equal_l0": {c: v["rows_identical"] for c, v in roles.items()},
                 "r21_rows_equal_r20": {c: all(v["equal"] for v in t.values()) for c, t in res["integrity"]["r21_rows_equal_r20"].items()},
                 "rest": "re-extraction id, loc verify: checked by commands (S56_R2 §13.4)"}
    ac["AC1"]["met_part"] = bool(ac["AC1"]["frozen_hashes_ok"] and all(ac["AC1"]["l1_roles_equal_l0"].values())
                                 and all(ac["AC1"]["r21_rows_equal_r20"].values()))
    # AC2
    d = res["ac2"]
    ac["AC2"] = {"s1_on": d["s1_on"], "s2_scope": d["s2_scope"], "morph_rows_in_r21": d["morph_rows_in_r21"],
                 "met": False, "note": "both components failed AC2 at D3b and are off as pre-registered (never tuned)"}
    # AC3 (strict reading 1 + reading 2 + reading 3)
    dr = {c: (st[c]["L0"]["dev"]["extraction"]["do_recall_identified_corrected"],
              st[c]["L3"]["dev"]["extraction"]["do_recall_identified_corrected"]) for c in st}
    prec = {}
    for c in st:
        d0, d3 = st[c]["L0"]["dev"]["decided"], st[c]["L3"]["dev"]["decided"]
        floor = (d0["agree"] - 1) / d0["n"] if d0["n"] else None
        p3 = d3["agree"] / d3["n"] if d3["n"] else None
        prec[c] = {"L0": f"{d0['agree']}/{d0['n']}", "L3": f"{d3['agree']}/{d3['n']}",
                   "floor": None if floor is None else round(floor, 4), "L3_precision": None if p3 is None else round(p3, 4),
                   "met": p3 is None or floor is None or p3 >= floor - 1e-12}
    unexplained = {c: sum(1 for t in res["transitions"][c]["dev"] if t["direction"] == "right->wrong" and t["cause"] == "unexplained")
                   for c in st}
    do_up = "mikra" in dr and None not in dr["mikra"] and dr["mikra"][1] > dr["mikra"][0]
    ac["AC3"] = {"mikra_do_recall_corrected": {"L0": dr.get("mikra", (None,))[0], "L3": dr.get("mikra", (None, None))[1],
                                              "rises": do_up, "reading": "strict (Ori, D3e plan)"},
                 "decided_precision": prec, "right_to_wrong_unexplained": unexplained}
    ac["AC3"]["met"] = bool(do_up and all(v["met"] for v in prec.values()) and not any(unexplained.values()))
    # AC4
    if "mikra" in st:
        t3 = st["mikra"]["L3"]["paper"]["by_tier"]["strong"]
        ok_t = t3["n"] > 0 and t3["agree"] * AC4_STRONG[1] >= AC4_STRONG[0] * t3["n"]
        un = sum(1 for t in res["transitions"]["mikra"]["paper"]
                 if t["transition"] == "L0->L3" and t["direction"] == "right->wrong" and t["cause"] == "unexplained")
        ac["AC4"] = {"strong_tier_L3": f"{t3['agree']}/{t3['n']}", "threshold": f"{AC4_STRONG[0]}/{AC4_STRONG[1]}",
                     "strong_tier_met": ok_t, "paper_right_to_wrong_unexplained": un, "met": bool(ok_t and un == 0)}
    # AC5
    if "mikra" in st:
        u0, u3 = st["mikra"]["L0"]["undetermined"]["share"], st["mikra"]["L3"]["undetermined"]["share"]
        cls3 = {c: st[c]["L3"]["classes"] for c in st}
        every_key = all(v.get("keys_without_class", 0) == 0 and v["ab_keys_with_m1_m2"]["m1"] == v["ab_keys_with_m1_m2"]["ab_keys"]
                        == v["ab_keys_with_m1_m2"]["m2"] for v in cls3.values())
        bh = res.get("bhsa") or {}
        ac["AC5"] = {"mikra_undetermined": {"L0": u0, "L3": u3, "falls": u3 < u0}, "every_key_strong_first_m1_m2": every_key,
                     "bhsa_rerun": bool(bh.get("L3")), "met": bool(u3 < u0 and every_key and bh.get("L3"))}
    ac["AC6"] = {"note": "determinism, repo = package, loc verify, full tests, hebloc check: checked by commands (S56_R2 §13.4)"}
    ac["overall_by_the_letter"] = "accepted as the D4 candidate" if all(
        ac[k].get("met", True) for k in ("AC2", "AC3", "AC4", "AC5")) and ac["AC1"]["met_part"] else \
        "NOT accepted by the letter (see the failing criteria); Ori decides at the D3e checkpoint"
    return ac


# ============================================================================================ run
def run_id(git: dict) -> str:
    return f"{LADDER_VERSION}-{(git.get('git_commit') or 'nogit')[:7]}"


def run(folders: list[Path], *, git: dict, audit_draw: Path | None = None, out_root: Path = OUT_DIR,
        extracts: dict = EXTRACTS, frozen: dict = FROZEN_HASHES, ac2_decision: Path = AC2_DECISION) -> dict:
    """The D3e ladder in one pass (dev silver, dev paper examples, unlabelled extracts, BHSA, the audit key)."""
    inputs, bhsa, bhsa_r20 = check_inputs(folders, extracts=extracts)
    rid = run_id(git)
    out = Path(out_root) / rid
    if (out / "manifest.json").exists():
        raise LadderError(f"{out} already exists")
    out.mkdir(parents=True, exist_ok=True)
    res: dict = {"version": LADDER_VERSION, "measure": S.SILVER_MEASURE, "decision": "D-077 (D3e)",
                 "steps_definition": [{"step": s, "extract": v, "roles": t} for s, v, t in STEPS],
                 "extracts": {c: {v: read_json(f / "manifest.json")["output_id"] for v, f in vs.items()} for c, vs in inputs.items()},
                 "steps": {}, "transitions": {}}
    all_tr = []
    for c in sorted(inputs):
        rows: dict = {"_corpus": c}
        for s, v, tag in STEPS:
            rec, r = step_record(c, inputs[c][v], tag)
            res["steps"].setdefault(c, {})[s] = rec
            if c == "mikra":
                r["paper_state"] = _instance_state(inputs[c][v], tag, [x["instance_key"] for x in r["paper"]])
            rows[s] = r
            write_csv(pa.Table.from_pylist(r["dev_items"]), out / f"dev_items_{c}_{s}.csv")
            write_csv(pa.Table.from_pylist(r["identity_views"]), out / f"identity_views_{c}_{s}.csv")
            write_csv(pa.Table.from_pylist(r["class_views"]), out / f"class_views_{c}_{s}.csv")
            if c == "mikra":
                write_csv(pa.Table.from_pylist(r["paper"]), out / f"paper_{c}_{s}.csv")
        tr = {"dev": transitions(rows, kind="dev")}
        if c == "mikra":
            tr["paper"] = transitions(rows, kind="paper")
        res["transitions"][c] = tr
        res.setdefault("transitions_summary", {})[c] = {k: _summ_transitions(v) for k, v in tr.items()}
        all_tr += [{"corpus": c, "set": k, **t} for k, v in tr.items() for t in v]
        if c == "mikra" and audit_draw is not None:
            ap = DG.audit_profile(audit_draw, inputs[c]["r2.1"], rows["L3"]["identity_views"], rows["L3"]["class_views"],
                                  "R0.r21.ntv2")
            write_csv(pa.Table.from_pylist(ap.pop("_rows")), out / "audit_profile_mikra_L3.csv")
            res["audit_profile_L3"] = {"draw": read_json(Path(audit_draw) / "manifest.json").get("draw_id"),
                                       "descriptive_only": True, **ap}
    write_csv(pa.Table.from_pylist(all_tr) if all_tr else pa.table({"corpus": pa.array([], pa.string())}),
              out / "transitions.csv")
    # integrity (AC1 part)
    res["integrity"] = {
        "frozen_hashes": frozen_hashes(table=frozen),
        "l1_roles_equal_l0": {c: roles_identical(inputs[c]["r2.0"] / "roles-R0", inputs[c]["r2.1"] / "roles-R0") for c in inputs},
        "r21_rows_equal_r20": {c: {t: rows_equal(inputs[c]["r2.0"], inputs[c]["r2.1"], t) for t in ("instances", "arguments")}
                               for c in inputs}}
    # AC2 evidence
    dec = read_json(ac2_decision)
    res["ac2"] = {"decision_file": str(Path(ac2_decision).name), "s1_on": dec["s1"]["on"], "s2_scope": dec["s2"]["scope"],
                  "s1_precision": dec["s1"]["precision"], "s2_scope_precision": dec["s2"]["scope_precision"],
                  "morph_rows_in_r21": {c: read_json(inputs[c]["r2.1"] / "manifest.json")["counts"]["morph"] for c in inputs}}
    # BHSA identification sensitivity: L0 (G6 compare-R0) vs L3 (r2.1 extract, compare-R0.r21.ntv2)
    if bhsa is not None:
        b = {"extract_r21": read_json(bhsa / "manifest.json")["output_id"]}
        if bhsa_r20 is not None:
            b["extract_r20"] = read_json(Path(bhsa_r20) / "manifest.json")["output_id"]
            b["rows_equal_r20"] = {t: rows_equal(Path(bhsa_r20), bhsa, t) for t in ("instances", "arguments")}
            f0 = Path(bhsa_r20) / "compare-R0" / "summary.json"
            b["L0"] = read_json(f0) if f0.exists() else None
            if (Path(bhsa_r20) / "classes-R0").exists():
                b["L0_identity_views"] = DG.identity_views(DG._views(Path(bhsa_r20), "R0"))[1]
        f3 = bhsa / "compare-R0.r21.ntv2" / "summary.json"
        b["L3"] = read_json(f3) if f3.exists() else None
        if (bhsa / "classes-R0.r21.ntv2").exists():
            con = DG._views(bhsa, "R0.r21.ntv2")
            b["L3_identity_views"] = DG.identity_views(con)[1]
            b["L3_undetermined"] = undetermined_share(con)
        res["bhsa"] = b
    res["criteria"] = criteria(res)
    for c in res["transitions"]:                          # the per-item lists live in transitions.csv
        res["transitions"][c] = {k: len(v) for k, v in res["transitions"][c].items()}
    atomic_write_json(res, out / "summary.json")
    write_manifest(out, what="D3e ablation ladder L0-L3 + the mechanical AC table (D-077; dev silver, paper, unlabelled "
                             "extracts, BHSA)", git=git,
                   source={"extracts": res["extracts"], "bhsa": (res.get("bhsa") or {}).get("extract_r21"),
                           "audit_draw": (res.get("audit_profile_L3") or {}).get("draw")},
                   extra={"ladder_version": LADDER_VERSION, "local_only": ["dev_items_*.csv, transitions.csv (dev silver labels)"]})
    return res
