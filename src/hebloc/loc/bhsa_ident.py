"""G6 (D-075): the BHSA identification sensitivity run on Mikra (S56-v1 §5.2: "a sensitivity run with gold BHSA
identification checks whether any conclusion changes"). BHSA is used only for Mikra, only here and in
:mod:`hebloc.loc.bhsa_eval`; it never changes the frozen identification, a class rule or a lexicon file.

The design was fixed in the approved G6 plan (2026-11-24), before any class of this run was computed:

- Truth = :mod:`bhsa_eval`'s rule: a BHSA Hebrew verb whose lexeme is in the entry's mapping
  (``config/reference/locative_bhsa.yaml``) and whose stem belongs to the entry's template (``STEMS``).
- Verses are aligned as in ``bhsa_eval`` (Qere orthographic words, ``pilot.bhsa.align``). In a verse aligned
  >= ``MIN_ALIGN``, every aligned Dicta host token with BHSA truth is an instance of the true entry (several true
  entries -> one combined key; ``match_method = bhsa``), also when Dicta did not tag it VERB. A token the frozen
  identification gives a mapped member there is dropped when BHSA (aligned) says it is no true entry.
- Kept from the frozen identification, counted by reason: every token of a verse with no BHSA words or aligned
  below ``MIN_ALIGN``; a token whose members are all unmapped entries; a token of an aligned verse that the
  alignment did not pair (BHSA says nothing about it).
- Voice: the voice of the entry's ``dicta_lemmas`` row when the token's Dicta lemma is one of them; else by the
  BHSA stem (``STEM_VOICE``); several true entries with different voices -> ``mixed`` (as ``identify``).

The override table (one row per identified token) replaces the identification in ``extract`` (``ident_override``);
:func:`compare` then sets the frozen run and the BHSA run side by side, per paper verb.
"""

from __future__ import annotations

import hashlib
from collections import Counter, defaultdict
from pathlib import Path

import pyarrow as pa

from hebloc.loc import bhsa_eval as BE
from hebloc.loc import identify as ID
from hebloc.loc.lexicon import Lexicon
from hebloc.loc.manifest import write_csv, write_manifest
from hebloc.paths import DATA_DIR
from hebloc.store.io import atomic_write_json, atomic_write_parquet, file_sha256, read_json

OVERRIDE_VERSION = "bhsa-ident-g6"
OUT_DIR = DATA_DIR / "loc" / "ident" / "bhsa"
OVERRIDE_FILE = "override.parquet"
PRIMARY = "level = 'unit' AND view = 'full' AND scope = 'all' AND k = 1"
#: BHSA stem -> voice, used only when the token's Dicta lemma is not one of the true entry's dicta_lemmas
STEM_VOICE = {**{s: "active" for s in ("qal", "piel", "poel", "hif", "tif")},
              **{s: "passive" for s in ("nif", "pasq", "pual", "poal", "hof", "hotp")},
              **{s: "middle" for s in ("hit", "htpo", "nit", "etpa", "hsht")}}
OVERRIDE_SCHEMA = pa.schema([("sent_id", pa.string()), ("piece_idx", pa.int32()), ("word_idx", pa.int32()),
                             ("verb_key", pa.string()), ("members", pa.list_(pa.string())), ("tilde", pa.list_(pa.string())),
                             ("match_method", pa.string()), ("voice", pa.string()), ("origin", pa.string())])
TOKEN_COLUMNS = ("sent_id", "piece_idx", "word_idx", "sent_word_idx", "ws_idx", "surface", "upos", "lemma", "lemma_blank",
                 "host", "prefix")


class BhsaIdentError(Exception):
    pass


def truth_index(lex: Lexicon, mapping: dict[str, set[str]]) -> tuple[dict[tuple[str, str], set[str]], set[str]]:
    """(BHSA lexeme, stem) -> true entry ids, and the set of mapped entries (as in ``bhsa_eval.evaluate``)."""
    by_id = lex.by_id()
    ix: dict[tuple[str, str], set[str]] = defaultdict(set)
    for eid, lexes in mapping.items():
        e = by_id.get(eid)
        if not e:
            continue
        for lx in lexes:
            for vs in BE.STEMS[e.template]:
                ix[(lx, vs)].add(eid)
    return dict(ix), {eid for eid, lx in mapping.items() if lx and eid in by_id}


def lemma_voices(lex: Lexicon) -> dict[tuple[str, str], str]:
    return {(d["lemma"], e.id): d["voice"] for e in lex.entries for d in e.dicta_lemmas}


def _voice(entries: list[str], lemma: str | None, stem: str | None, lv: dict[tuple[str, str], str]) -> str:
    vs = {lv.get((lemma or "", e)) or STEM_VOICE.get(stem or "", "unknown") for e in entries}
    return vs.pop() if len(vs) == 1 else "mixed"


def override_rows(tokens: dict[str, list[dict]], frozen: dict[tuple, dict], words: dict[str, list[dict]],
                  truth_ix: dict[tuple[str, str], set[str]], mapped: set[str], lv: dict[tuple[str, str], str],
                  *, norm=BE._norm) -> tuple[list[dict], Counter]:
    """The pure rule (see the module docstring). ``tokens``: sent_id -> Dicta token dicts (``TOKEN_COLUMNS``);
    ``frozen``: (sent_id, piece_idx, word_idx) -> the frozen identification row; ``words``: sent_id -> the BHSA
    words of its verse. Returns the override rows (sorted) and the counts."""
    from hebloc.pilot import bhsa as B

    c: Counter = Counter()
    fz_by_sent: dict[str, list[tuple]] = defaultdict(list)
    for k in frozen:
        fz_by_sent[k[0]].append(k)
    out: dict[tuple, dict] = {}

    def keep(k: tuple, why: str) -> None:
        out[k] = {**frozen[k], "origin": f"frozen:{why}"}
        c[f"kept_{why}"] += 1

    for sid in sorted(set(tokens) | set(fz_by_sent)):
        ts = tokens.get(sid, [])
        w = words.get(sid) or []
        bg = B.ortho_groups(w, "qere") if w else []
        pairs = B.align(B.dicta_groups(ts), bg) if (w and ts) else []
        if not bg or len(pairs) / max(len(bg), 1) < BE.MIN_ALIGN:
            c["verses_not_aligned"] += 1
            for k in fz_by_sent.get(sid, []):
                keep(k, "verse_not_aligned")
            continue
        c["verses_aligned"] += 1
        aligned, bh = set(), {}
        for d, b in pairs:
            t, h = d["host"], b["host"]
            k = (sid, int(t["piece_idx"]), int(t["word_idx"]))
            aligned.add(k)
            if h.get("language") != "Hebrew" or h.get("sp") != "verb":
                continue
            tr = sorted(truth_ix.get((norm(h.get("lex_utf8")), h.get("vs")), ()))
            if not tr:
                continue
            bh[k] = {"verb_key": "|".join(tr), "members": tr, "tilde": [], "match_method": "bhsa",
                     "voice": _voice(tr, t.get("lemma"), h.get("vs"), lv), "origin": "bhsa",
                     "_upos": t.get("upos")}
        for k in fz_by_sent.get(sid, []):
            fr = frozen[k]
            if k in bh:
                c["bhsa_same_members" if sorted(fr["members"]) == bh[k]["members"] and not fr.get("tilde")
                  else "bhsa_rekeyed"] += 1
            elif not set(fr["members"]) & mapped:
                keep(k, "unmapped_entries")
            elif k not in aligned:
                keep(k, "token_not_aligned")
            else:
                c["dropped_not_true"] += 1
        for k, r in bh.items():
            if k not in frozen:
                c["added_by_bhsa"] += 1
                if r["_upos"] != "VERB":
                    c["added_non_verb"] += 1
            out[k] = {x: v for x, v in r.items() if x != "_upos"}
    rows = [{"sent_id": k[0], "piece_idx": k[1], "word_idx": k[2], **{x: r[x] for x in
             ("verb_key", "members", "tilde", "match_method", "voice", "origin")}} for k, r in sorted(out.items())]
    c["rows"] = len(rows)
    c["rows_bhsa"] = sum(1 for r in rows if r["origin"] == "bhsa")
    return rows, c


def override_id(lex: Lexicon) -> str:
    key = "|".join([OVERRIDE_VERSION, lex.sha256, file_sha256(BE.MAP_PATH), file_sha256(BE.WORDS_PATH), str(BE.MIN_ALIGN)])
    return "mikra-bhsa-" + hashlib.sha256(key.encode()).hexdigest()[:10]


def build(lex: Lexicon, *, git: dict, out_root: Path = OUT_DIR, progress: bool = True) -> dict:
    """Write ``<out_root>/<id>/override.parquet`` (+ CSV, manifest with the counts) for all of Mikra (repo source)."""
    from hebloc.loc.source import Source, connect
    from hebloc.pilot.experiments import _bhsa_index

    oid = override_id(lex)
    out = Path(out_root) / oid
    if (out / "manifest.json").exists():
        raise BhsaIdentError(f"{out} already exists (written once; its id fixes its inputs)")
    mapping = BE.load_mapping()
    truth_ix, mapped = truth_index(lex, mapping)
    src = Source.repo()
    con = connect()
    ID.register(con, lex)
    refs = dict(con.sql(f"SELECT sent_id, ref FROM {src.units_sql('mikra', ('sent_id', 'ref'))}").fetchall())
    tokens: dict[str, list[dict]] = defaultdict(list)
    frozen: dict[tuple, dict] = {}
    for run in src.runs("mikra"):
        if progress:
            print(f"  bhsa ident: reading {run.run_id}", flush=True)
        con.execute(f"CREATE OR REPLACE TEMP TABLE tok AS SELECT {', '.join(TOKEN_COLUMNS)} FROM {src.tokens_sql(run, TOKEN_COLUMNS)}")
        for r in con.sql(f"SELECT {', '.join(TOKEN_COLUMNS)} FROM tok").fetchall():
            tokens[r[0]].append(dict(zip(TOKEN_COLUMNS, r)))
        for r in con.sql(f"SELECT sent_id, piece_idx, word_idx, verb_key, members, tilde, match_method, voice "
                         f"FROM ({ID.identify_sql('tok')})").fetchall():
            frozen[(r[0], int(r[1]), int(r[2]))] = {"verb_key": r[3], "members": list(r[4]), "tilde": list(r[5] or []),
                                                    "match_method": r[6], "voice": r[7]}
    bidx = _bhsa_index()
    words = {sid: bidx.get(refs.get(sid, ""), []) for sid in tokens}
    rows, counts = override_rows(tokens, frozen, words, truth_ix, mapped, lemma_voices(lex))
    counts["frozen_rows"] = len(frozen)
    t = pa.Table.from_pylist(rows, schema=OVERRIDE_SCHEMA)
    out.mkdir(parents=True, exist_ok=True)
    atomic_write_parquet(t, out / OVERRIDE_FILE)
    write_csv(t, out / "override.csv")
    return write_manifest(out, what="G6 BHSA identification override (Mikra; sensitivity run only, never the config)", git=git,
                          source={"bhsa_words_sha256": file_sha256(BE.WORDS_PATH), "mapping_sha256": file_sha256(BE.MAP_PATH),
                                  "corpus": "mikra", "source": "repo"},
                          extra={"override_id": oid, "override_version": OVERRIDE_VERSION, "lexicon_sha256": lex.sha256,
                                 "min_align": BE.MIN_ALIGN, "stem_voice": STEM_VOICE, "entries_mapped": len(mapped),
                                 "counts": dict(sorted(counts.items())), "design": "docs/S56_R2.md §11 (D-075)"})


def load_override(folder: Path) -> tuple[pa.Table, str]:
    """The override table and its file sha256 (checked against the folder's manifest)."""
    import pyarrow.parquet as pq

    folder = Path(folder)
    m = read_json(folder / "manifest.json")
    f = folder / OVERRIDE_FILE
    sha = file_sha256(f)
    if m.get("files", {}).get(OVERRIDE_FILE, {}).get("sha256") != sha:
        raise BhsaIdentError(f"{f} does not match its manifest")
    return pq.read_table(f), sha


# ============================================================================================ comparison
CLASS_COLUMNS = ("verb_key", "class", "paper_class", "paper_comparable", "in_lexicon", "n_a", "n_b", "identity_verdict",
                 "identity_verdict_al_as_b")


def _classes(folder: Path, variant: str) -> dict[str, dict]:
    from hebloc.loc.source import connect

    f = (Path(folder) / f"classes-{variant}" / "verb_classes.parquet").as_posix()
    rows = connect().sql(f"SELECT {', '.join(CLASS_COLUMNS)} FROM read_parquet('{f}') WHERE {PRIMARY}").to_arrow_table().to_pylist()
    return {r["verb_key"]: r for r in rows}


def _verdict(r: dict | None, col: str = "identity_verdict") -> str | None:
    return r[col] if r and r["in_lexicon"] and r["class"] == "A/B" else None


def _summary(rows: dict[str, dict]) -> dict:
    comp = [r for r in rows.values() if r["paper_comparable"]]
    ab = [r for r in rows.values() if r["in_lexicon"] and r["class"] == "A/B"]
    return {"keys": len(rows), "paper_comparable": len(comp),
            "class_vs_paper_accuracy": round(sum(r["class"] == r["paper_class"] for r in comp) / len(comp), 4) if comp else None,
            "classes_comparable": dict(sorted(Counter(r["class"] for r in comp).items())),
            "identity_strict": dict(sorted(Counter(r["identity_verdict"] for r in ab).items())),
            "identity_al_as_b": dict(sorted(Counter(r["identity_verdict_al_as_b"] for r in ab).items()))}


def compare(frozen_folder: Path, bhsa_folder: Path, variant: str, *, git: dict) -> dict:
    """Per lexicon key (PRIMARY view): class and identity verdict, frozen vs BHSA, written to
    ``<bhsa_folder>/compare-<variant>/`` (comparison.csv, summary.json, manifest). Every change is listed; nothing
    is acted on."""
    fz, bh = _classes(frozen_folder, variant), _classes(bhsa_folder, variant)
    keys = sorted(k for k in set(fz) | set(bh) if (fz.get(k) or bh.get(k))["in_lexicon"])
    rows = []
    for k in keys:
        a, b = fz.get(k), bh.get(k)
        r = {"verb_key": k, "paper_class": (a or b)["paper_class"], "paper_comparable": bool((a or b)["paper_comparable"]),
             "in_frozen": a is not None, "in_bhsa": b is not None,
             "class_frozen": a and a["class"], "class_bhsa": b and b["class"],
             "n_a_frozen": a and a["n_a"], "n_b_frozen": a and a["n_b"], "n_a_bhsa": b and b["n_a"], "n_b_bhsa": b and b["n_b"],
             "verdict_frozen": _verdict(a), "verdict_bhsa": _verdict(b),
             "verdict_al_as_b_frozen": _verdict(a, "identity_verdict_al_as_b"),
             "verdict_al_as_b_bhsa": _verdict(b, "identity_verdict_al_as_b")}
        r["class_changed"] = bool(a and b and a["class"] != b["class"])
        r["verdict_changed"] = bool(a and b and r["verdict_frozen"] != r["verdict_bhsa"])
        r["agrees_with_paper_frozen"] = bool(a and r["paper_comparable"] and a["class"] == r["paper_class"])
        r["agrees_with_paper_bhsa"] = bool(b and r["paper_comparable"] and b["class"] == r["paper_class"])
        rows.append(r)
    both = [r for r in rows if r["in_frozen"] and r["in_bhsa"]]
    s = {"variant": variant, "primary": PRIMARY,
         "frozen": _summary({k: v for k, v in fz.items() if v["in_lexicon"]}),
         "bhsa": _summary({k: v for k, v in bh.items() if v["in_lexicon"]}),
         "keys_both": len(both), "keys_frozen_only": sum(1 for r in rows if not r["in_bhsa"]),
         "keys_bhsa_only": sum(1 for r in rows if not r["in_frozen"]),
         "class_changed": sum(r["class_changed"] for r in both),
         "class_changed_paper_comparable": sum(r["class_changed"] for r in both if r["paper_comparable"]),
         "verdict_changed": sum(r["verdict_changed"] for r in both),
         "paper_agreement_gained": sum(r["agrees_with_paper_bhsa"] and not r["agrees_with_paper_frozen"] for r in both),
         "paper_agreement_lost": sum(r["agrees_with_paper_frozen"] and not r["agrees_with_paper_bhsa"] for r in both)}
    s["conclusion_changes"] = bool(s["class_changed"] or s["verdict_changed"]
                                   or s["frozen"]["identity_strict"] != s["bhsa"]["identity_strict"])
    out = Path(bhsa_folder) / f"compare-{variant}"
    out.mkdir(parents=True, exist_ok=True)
    write_csv(pa.Table.from_pylist(rows), out / "comparison.csv")
    atomic_write_json(s, out / "summary.json")
    fm, bm = read_json(Path(frozen_folder) / "manifest.json"), read_json(Path(bhsa_folder) / "manifest.json")
    write_manifest(out, what=f"G6 BHSA sensitivity: frozen vs BHSA identification ({variant}, PRIMARY view)", git=git,
                   source={"frozen_extract": fm.get("output_id"), "bhsa_extract": bm.get("output_id")},
                   extra={"summary": s})
    return s
