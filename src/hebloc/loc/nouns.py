"""Frequent-argument-noun lists (to be typed by a human) and the merge of reviewed types (S56-v1 §5.4; I1).

``list_nouns`` ranks the NOUN/PROPN lemmas that head a direct object, a passive subject or a PP of the corpus's
lexicon-verb occurrences (full view). For Modern it also counts the arguments of ALL verbs that have a full frame
(DO + PP of family B or MIN), because §6 classifies all verbs. The list is cut by coverage (D-057):
- Mikra (small, the validation corpus): every lemma with >= 2 argument tokens (93% of argument tokens);
- Hazal, Medieval, Haskala, Modern: the most frequent lemmas until 85% of argument-head tokens are covered, at most
  2,000; with ``--exclude-typed`` only lemmas not yet in ``config/noun_types.yaml`` (incremental typing).
(With min_n = 2 everywhere Ori would type ~5,400 historical nouns; this cut gives ~1,900. Resolver variant R1
induces location-likeness for untyped nouns.)
Both the cut and the coverage reached are written to the manifest and shown at review.
Since ``nouns-r2`` (D-062) the list has ONE row per lemma (NOUN and PROPN evidence summed), because the noun types
are keyed by lemma; ``nouns-r1`` lists (one row per lemma+upos) are kept on disk but superseded for typing.

The typing itself is human: Claude Code may PROPOSE a type (``proposed_type``, ``proposed_by: claude_code``);
the human accepts or corrects EVERY row (``type``, ``reviewed_by``). ``merge`` refuses rows without a human
reviewer and writes ``config/noun_types.yaml`` (only Ori runs it).
"""

from __future__ import annotations

from pathlib import Path

import pyarrow as pa
import yaml

from hebloc.loc import identify as ID
from hebloc.loc import tree as TR
from hebloc.loc.gold import TREE_COLUMNS
from hebloc.loc.lexicon import Lexicon
from hebloc.loc.manifest import write_csv, write_manifest
from hebloc.loc.source import Source, connect
from hebloc.paths import CONFIG_DIR, DATA_DIR
from hebloc.store.io import atomic_write_parquet, atomic_write_text, file_sha256, read_json

NOUN_TYPES_PATH = CONFIG_DIR / "noun_types.yaml"
NOUNS_DIR = DATA_DIR / "loc" / "nouns"
NOUN_TYPES = ("LOCATION", "LOCATUM", "ANIMATE", "UNCLEAR")
LIST_VERSION = "nouns-r2"    # D-062: one row per lemma (nouns-r1 had one row per lemma+upos: duplicate item ids)
CUT = {"mikra": {"min_n": 2},
       "hazal": {"coverage": 0.85, "max_rows": 2000}, "medieval": {"coverage": 0.85, "max_rows": 2000},
       "haskala": {"coverage": 0.85, "max_rows": 2000}, "modern": {"coverage": 0.85, "max_rows": 2000}}
LABEL_COLUMNS = ("proposed_type", "proposed_by", "type", "reviewed_by", "note")


class NounsError(Exception):
    pass


def load_types(path: Path = NOUN_TYPES_PATH) -> dict[str, dict]:
    if not Path(path).exists():
        return {}
    d = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    return {r["lemma"]: r for r in d.get("nouns") or []}


def list_nouns(corpus: str, source: Source, lex: Lexicon, *, out_root: Path = NOUNS_DIR, git: dict,
               exclude_typed: bool = False, progress: bool = True) -> dict:
    con = connect()
    ID.register(con, lex)
    con.execute(f"CREATE OR REPLACE TEMP TABLE units AS SELECT sent_id, in_full_view FROM {source.units_sql(corpus, ('sent_id', 'in_full_view'))}")
    all_verbs = corpus == "modern"
    parts = []
    for run in source.runs(corpus):
        if progress:
            print(f"  nouns {corpus}: {run.run_id}", flush=True)
        con.execute(f"CREATE OR REPLACE TEMP TABLE tok AS SELECT t.* FROM {source.tokens_sql(run, TREE_COLUMNS)} t JOIN units u USING (sent_id) WHERE u.in_full_view")
        con.execute(f"CREATE OR REPLACE TEMP TABLE idn AS {ID.identify_sql('tok')}")
        if all_verbs:
            # lexicon verbs, plus every other verb that can have a full frame (an obj child or an object suffix)
            con.execute("""CREATE OR REPLACE TEMP TABLE v AS SELECT t.sent_id, t.piece_idx, t.word_idx, t.suffix,
                             coalesce(i.voice, 'unknown') AS voice, i.verb_key FROM tok t LEFT JOIN idn i USING (sent_id, piece_idx, word_idx)
                           WHERE t.upos = 'VERB' AND (i.verb_key IS NOT NULL OR t.suffix = 'PRON' OR EXISTS (
                             SELECT 1 FROM tok o WHERE o.sent_id = t.sent_id AND o.piece_idx = t.piece_idx AND o.head = t.word_idx AND o.deprel = 'obj'))""")
        else:
            con.execute("""CREATE OR REPLACE TEMP TABLE v AS SELECT i.sent_id, i.piece_idx, i.word_idx, t.suffix, i.voice, i.verb_key
                           FROM idn i JOIN tok t USING (sent_id, piece_idx, word_idx)""")
        con.execute(f"CREATE OR REPLACE TEMP TABLE args AS {TR.arguments_sql('v', 'tok')}")
        parts.append(con.sql("""
            WITH a AS (SELECT a.*, v.verb_key FROM args a JOIN v ON v.sent_id = a.sent_id AND v.piece_idx = a.piece_idx AND v.word_idx = a.verb_word_idx),
                 ff AS (SELECT sent_id, piece_idx, verb_word_idx FROM a GROUP BY ALL
                          HAVING bool_or(slot IN ('DO', 'PASSIVE_SUBJ')) AND bool_or(p_family IN ('B', 'MIN'))),
                 a2 AS (SELECT a.*, (f.sent_id IS NOT NULL) AS in_full_frame FROM a LEFT JOIN ff f USING (sent_id, piece_idx, verb_word_idx))
            SELECT head_lemma AS lemma, head_upos AS upos,
                   count(*) FILTER (WHERE verb_key IS NOT NULL)::BIGINT AS n_lexicon,
                   count(*) FILTER (WHERE verb_key IS NULL AND in_full_frame)::BIGINT AS n_allverbs_full_frame,
                   count(*) FILTER (WHERE slot IN ('DO', 'PASSIVE_SUBJ'))::BIGINT AS n_as_do,
                   count(*) FILTER (WHERE p_family = 'B')::BIGINT AS n_pp_B,
                   count(*) FILTER (WHERE p_family = 'MIN')::BIGINT AS n_pp_MIN,
                   count(*) FILTER (WHERE slot = 'PP' AND p_family NOT IN ('B', 'MIN'))::BIGINT AS n_other_pp,
                   list(DISTINCT verb_key) FILTER (WHERE verb_key IS NOT NULL) AS verbs
            FROM a2
            WHERE head_upos IN ('NOUN', 'PROPN') AND head_lemma IS NOT NULL AND head_lemma <> '[BLANK]'
              AND slot IN ('DO', 'PASSIVE_SUBJ', 'PP') AND (verb_key IS NOT NULL OR in_full_frame)
            GROUP BY ALL""").to_arrow_table())
    con.register("p", pa.concat_tables(parts))
    # D-062: ONE row per lemma (the noun-type file and the resolver are keyed by lemma alone). A lemma that Dicta tags
    # both NOUN and PROPN gets the evidence of both: summed counts, the exact union of its verbs; ``upos`` lists the
    # tags (e.g. NOUN|PROPN) and ``upos_breakdown`` their counts.
    t = con.sql("""WITH lu AS (SELECT lemma, upos, sum(n_lexicon)::BIGINT + sum(n_allverbs_full_frame)::BIGINT AS n_upos
                               FROM p GROUP BY ALL),
                        b AS (SELECT lemma, string_agg(upos, '|' ORDER BY upos) AS upos,
                                     string_agg(upos || '=' || n_upos, '; ' ORDER BY upos) AS upos_breakdown
                              FROM lu GROUP BY lemma)
                   SELECT p.lemma, any_value(b.upos) AS upos, any_value(b.upos_breakdown) AS upos_breakdown,
                          sum(n_lexicon)::BIGINT AS n_lexicon, sum(n_allverbs_full_frame)::BIGINT AS n_allverbs_full_frame,
                          sum(n_as_do)::BIGINT AS n_as_do, sum(n_pp_B)::BIGINT AS n_pp_B, sum(n_pp_MIN)::BIGINT AS n_pp_MIN,
                          sum(n_other_pp)::BIGINT AS n_other_pp, list_sort(list_distinct(flatten(list(verbs)))) AS verbs
                   FROM p JOIN b USING (lemma) GROUP BY p.lemma""").to_arrow_table().to_pylist()
    for r in t:
        r["n"] = r["n_lexicon"] + r["n_allverbs_full_frame"]
        r["n_verbs"] = len(r["verbs"])
        r["verbs"] = r["verbs"][:10]
    t.sort(key=lambda r: (-r["n"], r["lemma"]))
    if len({r["lemma"] for r in t}) != len(t):                       # D-062 invariant
        raise NounsError("noun list: a lemma occurs in more than one row")
    total = sum(r["n"] for r in t)
    cut = CUT[corpus]
    cum = 0
    for i, r in enumerate(t, 1):
        cum += r["n"]
        r["rank"] = i
        r["cum_coverage"] = cum / total if total else 0.0
        if "min_n" in cut:
            r["included"] = r["n"] >= cut["min_n"]
        else:
            r["included"] = i <= cut["max_rows"] and (cum - r["n"]) / total < cut["coverage"]
    typed = load_types()
    for r in t:
        r["already_typed"] = r["lemma"] in typed
    lid = f"{corpus}-{LIST_VERSION}-{lex.sha256[:10]}"
    out = Path(out_root) / corpus / lid
    out.mkdir(parents=True, exist_ok=True)
    table = pa.Table.from_pylist(t)
    atomic_write_parquet(table, out / "nouns.parquet")
    label = [{"lemma": r["lemma"], "upos": r["upos"], "n": r["n"], "n_as_do": r["n_as_do"], "n_pp_B": r["n_pp_B"],
              "n_pp_MIN": r["n_pp_MIN"], "n_other_pp": r["n_other_pp"], "n_verbs": r["n_verbs"],
              "example_verbs": "; ".join(r["verbs"][:5]), "corpus_source": corpus, **{c: "" for c in LABEL_COLUMNS}}
             for r in t if r["included"] and not (exclude_typed and r["already_typed"])]
    write_csv(pa.Table.from_pylist(label) if label else pa.table({"lemma": pa.array([], pa.string())}), out / "nouns_to_label.csv")
    inc = [r for r in t if r["included"]]
    covered = sum(r["n"] for r in inc) / total if total else 0.0
    return write_manifest(out, what="frequent-argument-noun list", git=git, source=source.describe(corpus),
                          extra={"corpus": corpus, "list_id": lid, "list_version": LIST_VERSION, "lexicon_sha256": lex.sha256,
                                 "cut": cut, "all_verbs_full_frames": all_verbs, "n_lemmas": len(t), "n_included": len(inc),
                                 "n_to_label": len(label), "argument_tokens": total, "coverage_of_included": round(covered, 4),
                                 "exclude_typed": exclude_typed})


def merge(reviewed: Path, path: Path = NOUN_TYPES_PATH, *, replace: bool = False, automated: Path | None = None) -> dict:
    """Merge a reviewed list (CSV with lemma, type, proposed_by, reviewed_by, note, corpus_source) into
    ``config/noun_types.yaml``. Ori only.

    Human mode: every row must have a type and a HUMAN reviewer (``claude_code`` is refused as a reviewer).
    Automated mode (D-061, ``automated`` = the frozen SILVER noun job folder): the CSV must be that job's frozen final
    file and every row carries ``reviewed_by = auto-qc:<qc_id>``, ``review_mode = automated``; Ori approves the
    FILE, not the rows."""
    import csv

    with open(reviewed, encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f) if (r.get("type") or "").strip()]
    probs = []
    seen: dict[str, int] = {}
    for r in rows:
        seen[r.get("lemma")] = seen.get(r.get("lemma"), 0) + 1
    probs += [f"lemma {k!r} occurs in {v} rows: one row per lemma (D-062)" for k, v in sorted(seen.items(), key=str) if v > 1]
    if automated is not None:
        from hebloc.loc.silver import check_automated

        _, probs = check_automated(Path(reviewed), Path(automated))
    for i, r in enumerate(rows, 2):
        if r["type"].strip() not in NOUN_TYPES:
            probs.append(f"line {i} {r.get('lemma')}: type {r['type']!r} not in {NOUN_TYPES}")
        rb = (r.get("reviewed_by") or "").strip()
        if automated is None and (not rb or rb.lower() in ("claude_code", "claude") or rb.startswith("auto-qc:")):
            probs.append(f"line {i} {r.get('lemma')}: reviewed_by must name the human reviewer "
                         "(automated SILVER types need --automated <frozen job folder>)")
        if (r.get("proposed_by") or "human").strip() not in ("human", "claude_code"):
            probs.append(f"line {i} {r.get('lemma')}: proposed_by must be human or claude_code")
    current = load_types(path)
    conflicts = [f"{r['lemma']}: {current[r['lemma']]['type']} -> {r['type']}" for r in rows
                 if r["lemma"] in current and current[r["lemma"]]["type"] != r["type"].strip()]
    if conflicts and not replace and automated is None:
        probs += [f"conflict (use --replace deliberately): {c}" for c in conflicts]
    if probs:
        return {"ok": False, "problems": probs}
    _apply(current, rows, automated=automated is not None)
    _dump(current, path, V1_META)
    return {"ok": True, "merged": len(rows), "total": len(current),
            ("cross_corpus_conflicts_unclear" if automated is not None else "replaced"): len(conflicts),
            **({"conflicts": conflicts} if automated is not None else {})}


V1_META = {"methodology": "S56-v1", "types": list(NOUN_TYPES),
           "rule": "human rows: reviewed by a human (D-054); automated rows: SILVER noun types by two "
                   "independent AI passes, approved by Ori per file (D-061). Pass disagreement or low "
                   "confidence -> UNCLEAR (silver_status abstained); a cross-corpus type conflict -> UNCLEAR "
                   "(silver_status cross_corpus_conflict)"}


def _row(r: dict, automated: bool) -> dict:
    return {"lemma": r["lemma"], "type": r["type"].strip(), "corpus_source": (r.get("corpus_source") or "").strip(),
            "proposed_by": (r.get("proposed_by") or "human").strip(), "reviewed_by": r["reviewed_by"].strip(),
            **({"review_mode": "automated", "label_source": "ai",
                "silver_status": (r.get("silver_status") or "").strip()} if automated else {}),
            "note": (r.get("note") or "").strip()}


def _apply(current: dict[str, dict], rows: list[dict], *, automated: bool) -> None:
    """The v1 merge of ``rows`` into ``current`` (in place; the conflict rule of D-061 G1)."""
    for r in rows:
        lem, typ = r["lemma"], r["type"].strip()
        row = _row(r, automated)
        old = current.get(lem)
        if automated and old is not None and old.get("silver_status") == "cross_corpus_conflict":
            row.update({"type": "UNCLEAR", "silver_status": "cross_corpus_conflict",
                        "corpus_source": f"{old.get('corpus_source')}; {row['corpus_source']}",
                        "note": f"{old.get('note')}; {row['corpus_source'] or '?'}={typ}"})
        elif automated and old is not None and old["type"] != typ:
            # D-061 (Ori, G1): a lemma typed differently in two corpora is UNCLEAR, both types recorded (never resolved
            # by merge order; uncertainty is preserved)
            row.update({"type": "UNCLEAR", "silver_status": "cross_corpus_conflict",
                        "corpus_source": "; ".join(filter(None, [old.get("corpus_source"), row["corpus_source"]])),
                        "note": f"cross-corpus conflict: {old.get('corpus_source') or '?'}={old['type']}; "
                                f"{row['corpus_source'] or '?'}={typ}"})
        current[lem] = row


def _dump(current: dict[str, dict], path: Path, meta: dict) -> None:
    doc = {"meta": meta, "nouns": [current[k] for k in sorted(current)]}
    atomic_write_text("# Noun types of S56-v1 (I1). Written by `hebloc loc nouns merge` (Ori only).\n"
                      + yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=200), path)


# ============================================================================================ D-077: noun types v2
NOUN_TYPES_V2_PATH = CONFIG_DIR / "noun_types_v2.yaml"
#: the noun-type files a resolver run may use (D-077); a file is used only if its sha256 matches. v2's sha256 is
#: written here only after Ori approves the file (D3c checkpoint B); until then v2 is refused.
NOUN_TYPE_VERSIONS = {
    "v1": {"path": NOUN_TYPES_PATH, "decision": "O3 (D-061)",
           "sha256": "88fb829e997efa8eceeed0c2316e15f87a0fa365fe52218f2f3d632322ee6b99"},
    # D3c (2026-11-24, approved by Ori): the 5 r2 jobs (O3 order) + noun-mikra-r3 under conflict rule v2
    "v2": {"path": NOUN_TYPES_V2_PATH, "decision": "D-077 (D3c)",
           "sha256": "c9ddbac692a5774825c6d970909261714cb3cdab9688f790708ac0c9d15c7d69"},
}
LIST_VERSION_R3 = "nouns-r3"
#: D-077 cuts of the nouns-r3 lists (lemmas absent from v1 only): Mikra every untyped lemma; the others 95% of the
#: UNTYPED argument tokens; at most 2,000 rows everywhere
CUT_R3 = {"mikra": {"min_n": 1, "max_rows": 2000},
          **{c: {"coverage": 0.95, "max_rows": 2000} for c in ("hazal", "medieval", "haskala", "modern")}}
CONFLICT_RULES = ("v1", "v2")
V2_STATUS = "cross_corpus_type_over_unclear"


def types_file(version: str, reg: dict = NOUN_TYPE_VERSIONS) -> Path:
    """The registered noun-type file of ``version``, after checking its sha256 (refused on any mismatch)."""
    if version not in reg:
        raise NounsError(f"noun types must be one of {sorted(reg)}")
    e = reg[version]
    if not e["sha256"]:
        raise NounsError(f"noun types {version} is not registered yet ({e['decision']}: Ori approves the file first)")
    p = Path(e["path"])
    if not p.exists() or file_sha256(p) != e["sha256"]:
        raise NounsError(f"{p} differs from the registered noun types {version} ({e['decision']}): refused")
    return p


def list_nouns_r3(extract_folder: Path, *, out_root: Path = NOUNS_DIR, git: dict, v1_path: Path = NOUN_TYPES_PATH) -> dict:
    """D-077 ``nouns-r3``: the NOUN / PROPN heads of the DO, passive subject and PP arguments of the lexicon instances
    (full view) of a pre-registered extract-r2.1 output, keeping only lemmas ABSENT from v1 (v1's UNCLEAR rows are
    never relabelled). Same label columns as ``nouns-r2``, so ``loc silver create --task noun`` makes ``noun-<c>-r3``."""
    import duckdb

    folder = Path(extract_folder)
    man = read_json(folder / "manifest.json")
    corpus = man["corpus"]
    comps = man.get("components") or {}
    if man.get("mode") != "lexicon" or man.get("extract_version") != "extract-r2.1":
        raise NounsError(f"{folder}: nouns-r3 lists come from an extract-r2.1 lexicon output (D-077)")
    if comps.get("s1") or comps.get("s2_scope") != "off":
        raise NounsError(f"{folder}: not the pre-registered r2.1 configuration (S1 and S2 are off after AC2, D-077)")
    if corpus not in CUT_R3:
        raise NounsError(f"no nouns-r3 cut for corpus {corpus!r}")
    v1 = load_types(v1_path)
    con = duckdb.connect()
    ip, ap = (folder / "instances").as_posix(), (folder / "arguments").as_posix()
    rows = con.sql(f"""
        WITH a AS (SELECT a.head_lemma AS lemma, a.head_upos AS upos, a.slot, a.p_family, i.verb_key
                   FROM read_parquet('{ap}/*.parquet') a JOIN read_parquet('{ip}/*.parquet') i USING (instance_id)
                   WHERE i.in_full_view AND i.in_lexicon AND a.head_upos IN ('NOUN', 'PROPN') AND a.head_lemma IS NOT NULL
                     AND a.head_lemma <> '[BLANK]' AND a.slot IN ('DO', 'PASSIVE_SUBJ', 'PP')),
             lu AS (SELECT lemma, upos, count(*) AS n FROM a GROUP BY ALL),
             b AS (SELECT lemma, string_agg(upos, '|' ORDER BY upos) AS upos,
                          string_agg(upos || '=' || n, '; ' ORDER BY upos) AS upos_breakdown FROM lu GROUP BY lemma)
        SELECT a.lemma, any_value(b.upos) AS upos, any_value(b.upos_breakdown) AS upos_breakdown, count(*)::BIGINT AS n,
               count(*) FILTER (WHERE slot IN ('DO', 'PASSIVE_SUBJ'))::BIGINT AS n_as_do,
               count(*) FILTER (WHERE slot = 'PP' AND p_family = 'B')::BIGINT AS n_pp_B,
               count(*) FILTER (WHERE slot = 'PP' AND p_family = 'MIN')::BIGINT AS n_pp_MIN,
               count(*) FILTER (WHERE slot = 'PP' AND (p_family IS NULL OR p_family NOT IN ('B', 'MIN')))::BIGINT AS n_other_pp,
               list_sort(list_distinct(list(verb_key) FILTER (WHERE verb_key IS NOT NULL))) AS verbs
        FROM a JOIN b USING (lemma) GROUP BY a.lemma""").to_arrow_table().to_pylist()
    for r in rows:
        r["n_verbs"] = len(r["verbs"])
        r["verbs"] = r["verbs"][:10]
        r["already_typed"] = r["lemma"] in v1
    rows.sort(key=lambda r: (r["already_typed"], -r["n"], r["lemma"]))
    if len({r["lemma"] for r in rows}) != len(rows):                    # D-062 invariant
        raise NounsError("noun list: a lemma occurs in more than one row")
    cut = CUT_R3[corpus]
    untyped_total = sum(r["n"] for r in rows if not r["already_typed"])
    cum, rank = 0, 0
    for r in rows:
        r["included"] = False
        r["rank"] = r["cum_coverage"] = None
        if r["already_typed"]:
            continue
        rank += 1
        r["rank"] = rank
        before = cum
        cum += r["n"]
        r["cum_coverage"] = cum / untyped_total if untyped_total else 0.0
        if "min_n" in cut:
            r["included"] = r["n"] >= cut["min_n"] and rank <= cut["max_rows"]
        else:
            r["included"] = rank <= cut["max_rows"] and before / untyped_total < cut["coverage"]
    lex_sha = man["lexicon_sha256"]
    lid = f"{corpus}-{LIST_VERSION_R3}-{lex_sha[:10]}"
    out = Path(out_root) / corpus / lid
    out.mkdir(parents=True, exist_ok=True)
    atomic_write_parquet(pa.Table.from_pylist(rows), out / "nouns.parquet")
    inc = [r for r in rows if r["included"]]
    label = [{"lemma": r["lemma"], "upos": r["upos"], "n": r["n"], "n_as_do": r["n_as_do"], "n_pp_B": r["n_pp_B"],
              "n_pp_MIN": r["n_pp_MIN"], "n_other_pp": r["n_other_pp"], "n_verbs": r["n_verbs"],
              "example_verbs": "; ".join(r["verbs"][:5]), "corpus_source": corpus, **{c: "" for c in LABEL_COLUMNS}}
             for r in inc]
    write_csv(pa.Table.from_pylist(label) if label else pa.table({"lemma": pa.array([], pa.string())}), out / "nouns_to_label.csv")
    covered = sum(r["n"] for r in inc)
    total = sum(r["n"] for r in rows)
    return write_manifest(out, what="frequent-argument-noun list (nouns-r3, D-077: lemmas absent from v1)", git=git,
                          source={"extract": man["output_id"], "extract_manifest_sha256": file_sha256(folder / "manifest.json")},
                          extra={"corpus": corpus, "list_id": lid, "list_version": LIST_VERSION_R3, "lexicon_sha256": lex_sha,
                                 "noun_types_v1_sha256": file_sha256(Path(v1_path)), "cut": cut, "n_lemmas": len(rows),
                                 "n_typed_in_v1": sum(r["already_typed"] for r in rows), "n_untyped": rank,
                                 "n_included": len(inc), "n_to_label": len(label), "argument_tokens": total,
                                 "untyped_argument_tokens": untyped_total,
                                 "coverage_of_untyped": round(covered / untyped_total, 4) if untyped_total else 0.0,
                                 "coverage_of_all_with_v1": round((total - untyped_total + covered) / total, 4) if total else 0.0})


def _job_final(job_folder: Path) -> Path:
    fz = read_json(Path(job_folder) / "FROZEN.json")
    finals = [k for k in fz.get("files", {}) if k.startswith("final/noun_types_") and k.endswith(".csv")]
    if len(finals) != 1:
        raise NounsError(f"{job_folder}: expected one frozen final noun_types_<corpus>.csv, found {finals}")
    return Path(job_folder) / finals[0]


def build_types(job_folders: list[Path], out: Path, *, rule: str, protect: tuple[Path, ...] = (NOUN_TYPES_PATH,)) -> dict:
    """Rebuild a noun-type file from frozen SILVER noun jobs, merged in the given order (D-077).

    Rule ``v1`` = the merge of O3 (D-061 G1: any two different types, UNCLEAR included, -> UNCLEAR); used to show that
    the inputs reproduce v1 byte for byte. Rule ``v2`` (D-077, B6) = v1, then every cross-corpus conflict whose
    observations hold exactly ONE type other than UNCLEAR takes that type (an UNCLEAR / abstained label is not
    counter-evidence); a conflict of two different types stays UNCLEAR. The frozen v1 file is never written."""
    import csv

    from hebloc.loc.silver import check_automated

    if rule not in CONFLICT_RULES:
        raise NounsError(f"rule must be one of {CONFLICT_RULES}")
    if any(Path(out).resolve() == Path(p).resolve() for p in protect):
        raise NounsError(f"{out} is a frozen noun-type file: never rewritten (D-077)")
    current: dict[str, dict] = {}
    obs: dict[str, list[dict]] = {}
    inputs = []
    for jf in job_folders:
        csv_path = _job_final(jf)
        qc_id, probs = check_automated(csv_path, Path(jf))
        if probs:
            raise NounsError(f"{jf}: " + "; ".join(probs[:5]))
        with open(csv_path, encoding="utf-8-sig", newline="") as f:
            rows = [r for r in csv.DictReader(f) if (r.get("type") or "").strip()]
        bad = [r["lemma"] for r in rows if r["type"].strip() not in NOUN_TYPES]
        if bad:
            raise NounsError(f"{csv_path}: types not in {NOUN_TYPES} (e.g. {bad[:3]})")
        for r in rows:
            obs.setdefault(r["lemma"], []).append(r)
        _apply(current, rows, automated=True)
        inputs.append({"job_id": read_json(Path(jf) / "FROZEN.json")["job_id"], "file": csv_path.name,
                       "sha256": file_sha256(csv_path), "qc_id": qc_id, "rows": len(rows)})
    changed = []
    if rule == "v2":
        for lem, row in current.items():
            if row.get("silver_status") != "cross_corpus_conflict":
                continue
            typed = {r["type"].strip() for r in obs[lem]} - {"UNCLEAR"}
            if len(typed) != 1:
                continue
            t = next(iter(typed))
            src = [r for r in obs[lem] if r["type"].strip() == t][-1]
            new = _row(src, True)
            new.update({"corpus_source": row["corpus_source"], "silver_status": V2_STATUS,
                        "note": f"conflict rule v2 (D-077): {row['note']}"})
            current[lem] = new
            changed.append(lem)
    conflicts = sorted(k for k, r in current.items() if r.get("silver_status") == "cross_corpus_conflict")
    meta = V1_META if rule == "v1" else {
        **V1_META, "version": "v2", "decision": "D-077",
        "rule": V1_META["rule"].replace("a cross-corpus type conflict -> UNCLEAR (silver_status cross_corpus_conflict)",
                                        "conflict rule v2 (D-077): a type in one corpus vs UNCLEAR / abstained in another "
                                        f"-> the type (silver_status {V2_STATUS}); two different types -> UNCLEAR "
                                        "(silver_status cross_corpus_conflict)"),
        "inputs": inputs}
    _dump(current, Path(out), meta)
    by_type: dict[str, int] = {}
    for r in current.values():
        by_type[r["type"]] = by_type.get(r["type"], 0) + 1
    return {"ok": True, "rule": rule, "out": str(out), "sha256": file_sha256(Path(out)), "total": len(current),
            "by_type": dict(sorted(by_type.items())), "inputs": inputs, "type_over_unclear": len(changed),
            "type_over_unclear_lemmas": sorted(changed), "cross_corpus_conflicts": len(conflicts)}
