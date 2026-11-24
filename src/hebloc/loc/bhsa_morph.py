"""D3b (D-077): the BHSA component check of extract-r2.1 on Mikra (AC2). BHSA measures; it is never an input.

The input is the Mikra lexicon extract built with extract-r2.1, S1 on and S2 in scope ``all`` (the evaluation
build). Its tokens are aligned with BHSA verse by verse exactly as in :mod:`hebloc.loc.bhsa_eval` (Qere orthographic
words, ``pilot.bhsa.align``, verses aligned >= ``MIN_ALIGN``). Population: the extract's instances whose token the
alignment pairs with a BHSA (Hebrew) word.

Truth (pre-registered in D-077):
- object suffix: the BHSA word is a verb, ``prs`` is a suffix (not ``absent`` / ``n/a``), and ``vt`` is finite
  (perf, impf, wayq, impv);
- voice: ``bhsa_ident.STEM_VOICE[vs]`` of a BHSA verb (exact match); a non-verb word has no voice, so a voice there
  is wrong.

Reported: precision / recall of Dicta's own suffix flag (the baseline), of S1 (``do_source = morph``) and of their
union; S2 precision overall, on the tokens whose identification voice was ``active``, and on ``unknown`` / ``mixed``;
recall of passive / middle before and after S2; per verb key.

The decision is mechanical (D-077 AC2; nothing is tuned): S1 on iff its precision >= 0.95. If S2's precision on the
``active`` subset is below 0.90, S2's scope becomes ``unknown_mixed`` (the pre-registered fallback); S2 is on in its
scope iff its precision there >= 0.90, else off. A component with no evaluable token is off.
"""

from __future__ import annotations

import hashlib
from collections import Counter, defaultdict
from pathlib import Path

import pyarrow as pa

from hebloc.loc import bhsa_eval as BE
from hebloc.loc import bhsa_ident as BI
from hebloc.loc import identify as ID
from hebloc.loc.lexicon import Lexicon
from hebloc.loc.manifest import write_csv, write_manifest
from hebloc.paths import DATA_DIR
from hebloc.store.io import atomic_write_json, file_sha256, read_json

BHSA_MORPH_VERSION = "bhsa-morph-d3b"
OUT_DIR = DATA_DIR / "loc" / "ident" / "bhsa-morph"
S1_MIN_PRECISION = 0.95
S2_MIN_PRECISION = 0.90
FINITE_VT = frozenset({"perf", "impf", "wayq", "impv"})
NO_SUFFIX = frozenset({"absent", "n/a", ""})


class BhsaMorphError(Exception):
    pass


def suffix_truth(w: dict) -> bool:
    return (w.get("language") == "Hebrew" and w.get("sp") == "verb" and (w.get("prs") or "") not in NO_SUFFIX
            and w.get("vt") in FINITE_VT)


def voice_truth(w: dict) -> str | None:
    if w.get("language") != "Hebrew" or w.get("sp") != "verb":
        return None
    return BI.STEM_VOICE.get(w.get("vs") or "", "unknown")


def _prf(tp: int, flagged: int, true: int) -> dict:
    p = tp / flagged if flagged else None
    r = tp / true if true else None
    return {"n_flagged": flagged, "n_correct": tp, "n_true": true, "precision": None if p is None else round(p, 4),
            "recall": None if r is None else round(r, 4)}


def tally(rows: list[dict]) -> dict:
    """Pure: the metrics from one row per aligned instance with ``dicta_suffix``, ``s1`` (bools), ``s2_voice``
    (None unless S2 set it), ``ident_voice``, ``final_voice``, ``t_suffix`` (bool), ``t_voice`` (None = no verb)."""
    t_suf = sum(r["t_suffix"] for r in rows)
    out = {"n_aligned_instances": len(rows), "suffix": {}, "voice": {}}
    for name, key in (("dicta", lambda r: r["dicta_suffix"]), ("s1", lambda r: r["s1"]),
                      ("dicta_or_s1", lambda r: r["dicta_suffix"] or r["s1"])):
        fl = [r for r in rows if key(r)]
        out["suffix"][name] = _prf(sum(r["t_suffix"] for r in fl), len(fl), t_suf)
    s2 = [r for r in rows if r["s2_voice"] is not None]
    for name, sel in (("all", s2), ("active_subset", [r for r in s2 if r["ident_voice"] == "active"]),
                      ("unknown_mixed_subset", [r for r in s2 if r["ident_voice"] in ("unknown", "mixed")]),
                      ("other_subset", [r for r in s2 if r["ident_voice"] not in ("active", "unknown", "mixed")])):
        ok = sum(r["s2_voice"] == r["t_voice"] for r in sel)
        out["voice"][f"s2_{name}"] = {"n": len(sel), "correct": ok, "precision": round(ok / len(sel), 4) if sel else None,
                                     "changed_from_ident": sum(r["s2_voice"] != r["ident_voice"] for r in sel)}
    nonact = [r for r in rows if r["t_voice"] in ("passive", "middle")]
    for name, col in (("ident", "ident_voice"), ("with_s2", "final_voice")):
        ok = sum(r[col] == r["t_voice"] for r in nonact)
        out["voice"][f"recall_passive_middle_{name}"] = {"n_true": len(nonact), "correct": ok,
                                                          "recall": round(ok / len(nonact), 4) if nonact else None}
    return out


def decide(m: dict) -> dict:
    """Pure: the pre-registered AC2 decision from :func:`tally`'s metrics."""
    s1p = m["suffix"]["s1"]["precision"]
    s1_on = s1p is not None and s1p >= S1_MIN_PRECISION
    act = m["voice"]["s2_active_subset"]
    fallback = act["precision"] is not None and act["precision"] < S2_MIN_PRECISION
    scope = "unknown_mixed" if fallback else "all"
    sp = m["voice"]["s2_unknown_mixed_subset" if fallback else "s2_all"]["precision"]
    s2_on = sp is not None and sp >= S2_MIN_PRECISION
    return {"rule": {"s1_min_precision": S1_MIN_PRECISION, "s2_min_precision": S2_MIN_PRECISION,
                     "s2_fallback": "active-subset precision < s2_min -> scope unknown_mixed",
                     "no_evidence": "a component with no evaluable token is off"},
            "s1": {"precision": s1p, "on": s1_on},
            "s2": {"active_subset_precision": act["precision"], "fallback_to_unknown_mixed": fallback,
                   "scope_precision": sp, "on": s2_on, "scope": scope if s2_on else "off"},
            "extract_r21_flags": {"s1": s1_on, "s2_scope": scope if s2_on else "off"}}


def _check_input(folder: Path, lex: Lexicon) -> dict:
    m = read_json(folder / "manifest.json")
    comps = m.get("components") or {}
    if (m.get("corpus") != "mikra" or m.get("mode") != "lexicon" or m.get("extract_version") != "extract-r2.1"
            or not comps.get("s1") or comps.get("s2_scope") != "all" or m.get("ident_override")):
        raise BhsaMorphError("the input must be the Mikra lexicon extract-r2.1 evaluation build (S1 on, S2 scope all, "
                             "no BHSA override)")
    if m.get("lexicon_sha256") != lex.sha256:
        raise BhsaMorphError("the extract was built with another lexicon (use --ident frozen)")
    return m


def morph_id(lex: Lexicon, extract_folder: Path) -> str:
    key = "|".join([BHSA_MORPH_VERSION, lex.sha256, file_sha256(BE.MAP_PATH), file_sha256(BE.WORDS_PATH), str(BE.MIN_ALIGN),
                    file_sha256(Path(extract_folder) / "manifest.json")])
    return "mikra-bhsa-morph-" + hashlib.sha256(key.encode()).hexdigest()[:10]


def collect(extract_folder: Path, lex: Lexicon, *, progress: bool = True) -> tuple[list[dict], Counter]:
    """One row per extract instance aligned with a BHSA word (see the module docstring); reads the repo tokens."""
    from hebloc.loc import extract as X
    from hebloc.loc.source import Source, connect
    from hebloc.pilot import bhsa as B
    from hebloc.pilot.experiments import _bhsa_index

    con = connect()
    inst = {r["instance_id"]: r for r in con.sql(
        f"SELECT instance_id, ref, verb_key, voice, voice_source, do_source FROM "
        f"{X.read(extract_folder, 'instances', con)}").to_arrow_table().to_pylist()}
    dsuf = {r[0] for r in con.sql(f"SELECT DISTINCT instance_id FROM {X.read(extract_folder, 'arguments', con)} "
                                  "WHERE slot = 'DO' AND do_kind = 'suffix' AND do_source = 'dicta'").fetchall()}
    src = Source.repo()
    ID.register(con, lex)
    refs = dict(con.sql(f"SELECT sent_id, ref FROM {src.units_sql('mikra', ('sent_id', 'ref'))}").fetchall())
    tokens: dict[str, list[dict]] = defaultdict(list)
    ident_voice: dict[str, str] = {}
    for run in src.runs("mikra"):
        if progress:
            print(f"  bhsa-morph: reading {run.run_id}", flush=True)
        con.execute(f"CREATE OR REPLACE TEMP TABLE tok AS SELECT {', '.join(BI.TOKEN_COLUMNS)} FROM {src.tokens_sql(run, BI.TOKEN_COLUMNS)}")
        for r in con.sql(f"SELECT {', '.join(BI.TOKEN_COLUMNS)} FROM tok").fetchall():
            tokens[r[0]].append(dict(zip(BI.TOKEN_COLUMNS, r)))
        for sid, p, w, v in con.sql(f"SELECT sent_id, piece_idx, word_idx, voice FROM ({ID.identify_sql('tok')})").fetchall():
            ident_voice[f"{sid}|{p}|{w}"] = v
    bidx = _bhsa_index()
    c: Counter = Counter()
    rows = []
    want = defaultdict(set)
    for iid in inst:
        want[iid.split("|")[0]].add(iid)
    for sid in sorted(want):
        words = bidx.get(refs.get(sid, ""), [])
        bg = B.ortho_groups(words, "qere") if words else []
        pairs = B.align(B.dicta_groups(tokens.get(sid, [])), bg) if bg else []
        if not bg or len(pairs) / max(len(bg), 1) < BE.MIN_ALIGN:
            c["verses_not_aligned"] += 1
            c["instances_in_unaligned_verses"] += len(want[sid])
            continue
        c["verses_aligned"] += 1
        hit = set()
        for d, b in pairs:
            t, h = d["host"], b["host"]
            iid = f"{sid}|{int(t['piece_idx'])}|{int(t['word_idx'])}"
            if iid not in want[sid] or iid in hit:
                continue
            hit.add(iid)
            if h.get("language") != "Hebrew":
                c["aligned_not_hebrew"] += 1
                continue
            x = inst[iid]
            rows.append({"instance_id": iid, "ref": x["ref"], "verb_key": x["verb_key"],
                         "dicta_suffix": iid in dsuf, "s1": x["do_source"] == "morph",
                         "s2_voice": x["voice"] if x["voice_source"] == "morph" else None,
                         "ident_voice": ident_voice.get(iid, "unknown"), "final_voice": x["voice"],
                         "t_suffix": suffix_truth(h), "t_voice": voice_truth(h),
                         "bhsa_sp": h.get("sp"), "bhsa_vt": h.get("vt"), "bhsa_vs": h.get("vs"), "bhsa_prs": h.get("prs")})
        c["instances_not_paired"] += len(want[sid] - hit)
    c["instances"] = len(inst)
    c["aligned_rows"] = len(rows)
    return rows, c


def per_key(rows: list[dict]) -> list[dict]:
    by: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by[r["verb_key"]].append(r)
    out = []
    for k in sorted(by):
        rs = by[k]
        s1 = [r for r in rs if r["s1"]]
        s2 = [r for r in rs if r["s2_voice"] is not None]
        out.append({"verb_key": k, "n": len(rs), "t_suffix": sum(r["t_suffix"] for r in rs),
                    "dicta_suffix": sum(r["dicta_suffix"] for r in rs), "dicta_suffix_correct": sum(r["dicta_suffix"] and r["t_suffix"] for r in rs),
                    "s1": len(s1), "s1_correct": sum(r["t_suffix"] for r in s1),
                    "s2": len(s2), "s2_correct": sum(r["s2_voice"] == r["t_voice"] for r in s2)})
    return out


def errors(rows: list[dict]) -> list[dict]:
    """Every S1 / S2 decision BHSA does not confirm: ref, verb key and BHSA features only (no corpus text)."""
    out = []
    for r in rows:
        if r["s1"] and not r["t_suffix"]:
            out.append({"component": "S1", **{k: r[k] for k in ("ref", "verb_key", "bhsa_sp", "bhsa_vt", "bhsa_vs", "bhsa_prs")},
                        "assigned": "suffix", "ident_voice": r["ident_voice"]})
        if r["s2_voice"] is not None and r["s2_voice"] != r["t_voice"]:
            out.append({"component": "S2", **{k: r[k] for k in ("ref", "verb_key", "bhsa_sp", "bhsa_vt", "bhsa_vs", "bhsa_prs")},
                        "assigned": r["s2_voice"], "ident_voice": r["ident_voice"]})
    return sorted(out, key=lambda x: (x["component"], x["verb_key"], x["ref"] or ""))


def run(extract_folder: Path, lex: Lexicon, *, git: dict, out_root: Path = OUT_DIR, progress: bool = True) -> dict:
    extract_folder = Path(extract_folder)
    xm = _check_input(extract_folder, lex)
    mid = morph_id(lex, extract_folder)
    out = Path(out_root) / mid
    if (out / "manifest.json").exists():
        raise BhsaMorphError(f"{out} already exists (written once; its id fixes its inputs)")
    rows, counts = collect(extract_folder, lex, progress=progress)
    metrics = tally(rows)
    dec = decide(metrics)
    out.mkdir(parents=True, exist_ok=True)
    atomic_write_json({"metrics": metrics, "counts": dict(sorted(counts.items()))}, out / "metrics.json")
    atomic_write_json(dec, out / "decision.json")
    pk = per_key(rows)
    write_csv(pa.Table.from_pylist(pk) if pk else pa.table({"verb_key": pa.array([], pa.string())}), out / "per_key.csv")
    er = errors(rows)
    write_csv(pa.Table.from_pylist(er) if er else pa.table({"component": pa.array([], pa.string())}), out / "errors.csv")
    return write_manifest(out, what="D3b BHSA component check of extract-r2.1 (Mikra; AC2; BHSA measures only)", git=git,
                          source={"bhsa_words_sha256": file_sha256(BE.WORDS_PATH), "mapping_sha256": file_sha256(BE.MAP_PATH),
                                  "extract": str(extract_folder), "extract_output_id": xm.get("output_id"),
                                  "extract_manifest_sha256": file_sha256(extract_folder / "manifest.json")},
                          extra={"morph_id": mid, "version": BHSA_MORPH_VERSION, "lexicon_sha256": lex.sha256,
                                 "min_align": BE.MIN_ALIGN, "counts": dict(sorted(counts.items())),
                                 "decision": dec, "design": "docs/decisions.md D-077 (AC2); docs/S56_R2.md §13.1"})
