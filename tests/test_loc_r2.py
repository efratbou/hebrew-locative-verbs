"""Tests of the R2 code built in Phase B (S56-v1; D-059): verb units and function predicates, the extractor (lexicon
mode = a filter of all-verbs rows; repo = package; determinism), the resolver (every rule; rule zero by permutation),
classes and identity, the exposure-protected scoring, the final-test lock, and the supplemental sampler."""

from __future__ import annotations

import csv
import json
import random
import shutil
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from hebloc.loc import classify as C
from hebloc.loc import extract as X
from hebloc.loc import gold as G
from hebloc.loc import lexicon as L
from hebloc.loc import resolve as R
from hebloc.loc import score as S
from hebloc.loc import units as U
from hebloc.loc.manifest import table_of, verify
from hebloc.loc.source import TOKEN_COLUMNS, Source
from hebloc.parse.tokens import TOKENS_SCHEMA
from hebloc.store.io import file_sha256

TSCHEMA = pa.schema([TOKENS_SCHEMA.field(c) for c in TOKEN_COLUMNS])
GIT = {"git_commit": "test", "git_tag": None, "git_describe": "test", "dirty": False, "dev_override": False}


@pytest.fixture(autouse=True)
def _empty_supplement_registry(monkeypatch):
    """The synthetic worlds start with no registered supplement (the real registry, G3 / D-068 / D-069, would refuse a
    synthetic s1 and make the screen look for its sample); tests that need entries set them."""
    monkeypatch.setattr(G, "FROZEN_SUPPLEMENTS", {})

LEX_YAML = """
meta: {methodology: S56-v1, stated_counts: {A: 1, A/B: 1, B: 1}, discrepancies: []}
entries:
- {id: שלח.S, root: שלח, template: Simple, citation: שלח, gloss: send, class: A, status: core, putting_removal: UNKNOWN,
   dicta_lemmas: [{lemma: שלח, voice: active}, {lemma: נשלח, voice: passive}], flags: [template_ambiguous],
   nonlocative_idioms: [{noun: יד, note: "שלח יד"}]}
- {id: שלח.I, root: שלח, template: Intensive, citation: שילח, gloss: send, class: A/B, status: core, putting_removal: BOTH,
   dicta_lemmas: [{lemma: שלח, voice: active}], flags: [template_ambiguous]}
- {id: מלא.I, root: מלא, template: Intensive, citation: מילא, gloss: fill, class: A/B, status: core, putting_removal: PUTTING,
   dicta_lemmas: [{lemma: מילא, voice: active}, {lemma: מולא, voice: passive}]}
"""
FORMS_YAML = "meta: {lexicon_file_sha256: null}\nforms:\n  מלא.I: [ימלא]\n"
FUNC_YAML = """meta: {status: proposed}
classes:
  EXISTENTIAL: [יש]
  MODAL_IMPERSONAL: [צריך]
pending: []
"""
TYPES_YAML = """nouns:
- {lemma: מיכל, type: LOCATION, reviewed_by: test}
- {lemma: מים, type: LOCATUM, reviewed_by: test}
- {lemma: ספר, type: LOCATUM, reviewed_by: test}
- {lemma: עיר, type: LOCATION, reviewed_by: test}
- {lemma: בית, type: LOCATION, reviewed_by: test}
- {lemma: איש, type: ANIMATE, reviewed_by: test}
- {lemma: דם, type: LOCATUM, reviewed_by: test}
"""


def _tok(sid, w, form, lemma, upos, head, deprel, prefix=None, prefix_upos=(), suffix=None, suffix_feats=None,
         gender=None, number=None, person=None, tense=None):
    return {"sent_id": sid, "piece_idx": 0, "n_pieces": 1, "word_idx": w, "sent_word_idx": w, "char_start": 0,
            "char_end": 0, "ws_idx": w, "form": form, "surface": form, "prefix": prefix,
            "host": form[len(prefix or ""):], "lemma": lemma, "lemma_blank": lemma == "[BLANK]", "upos": upos,
            "feats": None, "gender": gender, "number": number, "person": person, "tense": tense,
            "prefix_upos": list(prefix_upos), "suffix": suffix, "suffix_feats": suffix_feats, "head": head,
            "head_sent": head, "deprel": deprel, "piece_tree_valid": True}


def _sentences() -> list[list[dict]]:
    """One case per unit (doc d0 has units 1..12 in order; unit 9 follows unit 8 for the antecedent)."""
    S_ = []
    # 1 מילא את המיכל במים: DO LOCATION + PP LOCATUM -> B
    S_.append([("מילא", "מילא", "VERB", -1, "root", {}), ("את", "את", "ADP", 2, "case:acc", {}),
               ("המיכל", "מיכל", "NOUN", 0, "obj", {"prefix": "ה", "prefix_upos": ["DET"]}),
               ("במים", "מים", "NOUN", 0, "obl", {"prefix": "ב", "prefix_upos": ["ADP"]})])
    # 2 שלח את הספר אל העיר: DO LOCATUM + PP LOCATION -> A
    S_.append([("שלח", "שלח", "VERB", -1, "root", {}), ("את", "את", "ADP", 2, "case:acc", {}),
               ("הספר", "ספר", "NOUN", 0, "obj", {"prefix": "ה", "prefix_upos": ["DET"]}),
               ("אל", "אל", "ADP", 4, "case", {}), ("העיר", "עיר", "NOUN", 0, "obl", {"prefix": "ה", "prefix_upos": ["DET"]})])
    # 3 נשלח מכתב: passive lexicon lemma -> PASSIVE_SUBJ
    S_.append([("נשלח", "נשלח", "VERB", -1, "root", {}), ("מכתב", "מכתב", "NOUN", 0, "nsubj", {})])
    # 4 רואה את הבית (participle lemma) ; 5 ראה את הבית (finite)
    S_.append([("רואה", "רואה", "VERB", -1, "root", {"tense": "Pres", "gender": "Masc", "number": "Sing"}),
               ("את", "את", "ADP", 2, "case:acc", {}), ("הבית", "בית", "NOUN", 0, "obj", {"prefix": "ה", "prefix_upos": ["DET"]})])
    S_.append([("ראה", "ראה", "VERB", -1, "root", {"tense": "Past"}), ("את", "את", "ADP", 2, "case:acc", {}),
               ("הבית", "בית", "NOUN", 0, "obj", {"prefix": "ה", "prefix_upos": ["DET"]})])
    # 6 יש ללכת: existential with a clausal complement -> function_use
    S_.append([("יש", "יש", "VERB", -1, "root", {}), ("ללכת", "הלך", "VERB", 0, "xcomp", {})])
    # 7 צריך כסף: a lexical use (an object) -> NOT function_use
    S_.append([("צריך", "צריך", "VERB", -1, "root", {}), ("כסף", "כסף", "NOUN", 0, "obj", {})])
    # 8 האיש בא  ; 9 ושלחו אל העיר (object suffix, antecedent איש)
    S_.append([("האיש", "איש", "NOUN", 1, "nsubj", {"prefix": "ה", "prefix_upos": ["DET"], "gender": "Masc", "number": "Sing"}),
               ("בא", "בא", "VERB", -1, "root", {})])
    S_.append([("ושלחו", "שלח", "VERB", -1, "root", {"prefix": "ו", "prefix_upos": ["CCONJ"], "suffix": "PRON",
                                                      "suffix_feats": "Gender=Masc|Number=Sing|Person=3"}),
               ("אל", "אל", "ADP", 2, "case", {}), ("העיר", "עיר", "NOUN", 0, "obl", {"prefix": "ה", "prefix_upos": ["DET"]})])
    # 10 מילא מן הדם: partitive (no DO, one MIN phrase) -> A ; 11 מילא מן הבית: LOCATION -> elided object
    S_.append([("מילא", "מילא", "VERB", -1, "root", {}), ("מן", "מן", "ADP", 2, "case", {}),
               ("הדם", "דם", "NOUN", 0, "obl", {"prefix": "ה", "prefix_upos": ["DET"]})])
    S_.append([("מילא", "מילא", "VERB", -1, "root", {}), ("מן", "מן", "ADP", 2, "case", {}),
               ("הבית", "בית", "NOUN", 0, "obl", {"prefix": "ה", "prefix_upos": ["DET"]})])
    # 12 שלח את הספר אל העיר אל הבית: two typed PPs -> AMBIGUOUS
    S_.append([("שלח", "שלח", "VERB", -1, "root", {}), ("את", "את", "ADP", 2, "case:acc", {}),
               ("הספר", "ספר", "NOUN", 0, "obj", {"prefix": "ה", "prefix_upos": ["DET"]}),
               ("אל", "אל", "ADP", 4, "case", {}), ("העיר", "עיר", "NOUN", 0, "obl", {"prefix": "ה", "prefix_upos": ["DET"]}),
               ("אל", "אל", "ADP", 6, "case", {}), ("הבית", "בית", "NOUN", 0, "obl", {"prefix": "ה", "prefix_upos": ["DET"]})])
    # 13 שלח יד: a listed idiom -> NON_LOCATIVE ; 14 מילא את המיכל מים: DO + indefinite bare NP -> B
    S_.append([("שלח", "שלח", "VERB", -1, "root", {}), ("יד", "יד", "NOUN", 0, "obj", {})])
    S_.append([("מילא", "מילא", "VERB", -1, "root", {}), ("את", "את", "ADP", 2, "case:acc", {}),
               ("המיכל", "מיכל", "NOUN", 0, "obj", {"prefix": "ה", "prefix_upos": ["DET"]}), ("מים", "מים", "NOUN", 0, "xcomp", {})])
    return S_


def _rows(sentences: list | None = None) -> list[dict]:
    rows = []
    for u, sent in enumerate(_sentences() if sentences is None else sentences, 1):
        sid = f"mikra:d0:{u}:0"
        pos = 0
        for w, (form, lemma, upos, head, deprel, kw) in enumerate(sent):
            t = _tok(sid, w, form, lemma, upos, head, deprel, **{k: v for k, v in kw.items()})
            t["char_start"], t["char_end"] = pos, pos + len(form)
            pos += len(form) + 1
            rows.append(t)
    return rows


@pytest.fixture()
def r2world(tmp_path, monkeypatch):
    monkeypatch.setattr(G, "FROZEN_SAMPLES", {})
    return _build_world(tmp_path)


def _build_world(tmp_path, sentences: list | None = None, lex_yaml: str = LEX_YAML, forms_yaml: str = FORMS_YAML) -> dict:
    """A synthetic Mikra world (repo + package sources, unit map, function list); D3b reuses it with its own
    lexicon and sentences."""
    (tmp_path / "lex.yaml").write_text(lex_yaml, encoding="utf-8")
    (tmp_path / "forms.yaml").write_text(forms_yaml, encoding="utf-8")
    (tmp_path / "func.yaml").write_text(FUNC_YAML, encoding="utf-8")
    (tmp_path / "types.yaml").write_text(TYPES_YAML, encoding="utf-8")
    lex = L.load(tmp_path / "lex.yaml", tmp_path / "forms.yaml")
    rows = _rows(sentences)
    sids = sorted({r["sent_id"] for r in rows}, key=lambda s: int(s.split(":")[2]))
    text = {sid: " ".join(r["surface"] for r in rows if r["sent_id"] == sid) for sid in sids}
    units = pa.table({"sent_id": sids, "corpus_id": ["mikra"] * len(sids), "doc_id": ["d0"] * len(sids),
                      "ref": [f"Genesis 1:{i + 1}" for i in range(len(sids))], "text_norm": [text[s] for s in sids],
                      "stratum": ["mikra.torah"] * len(sids), "in_full_view": [True] * len(sids),
                      "in_curated_view": [i % 2 == 0 for i in range(len(sids))], "is_empty_norm": [False] * len(sids)})
    docs = pa.table({"doc_id": ["d0"], "corpus_id": ["mikra"], "subcorpus": ["torah"], "source": [None], "stratum": ["mikra.torah"],
                     "in_full_view": [True], "in_curated_view": [True]})
    ann = tmp_path / "ann"
    run = ann / "mikra" / "runs" / "r1"
    half = len(rows) // 2
    for k, part in enumerate((rows[:half], rows[half:])):
        (run / "_shards").mkdir(parents=True, exist_ok=True)
        (run / "_shards" / f"shard-0000{k}.json").write_text(json.dumps({"key": k}), encoding="utf-8")
        (run / "tokens").mkdir(parents=True, exist_ok=True)
        pq.write_table(pa.Table.from_pylist([{c: r[c] for c in TOKEN_COLUMNS} for r in part], schema=TSCHEMA),
                       run / "tokens" / f"shard-0000{k}.parquet")
    reg = tmp_path / "annotations.yaml"
    reg.write_text("canonical:\n  mikra: [mikra/r1]\n", encoding="utf-8")
    (tmp_path / "units" / "mikra").mkdir(parents=True)
    pq.write_table(units, tmp_path / "units" / "mikra" / "part-00000.parquet")
    pq.write_table(docs, tmp_path / "documents.parquet")
    repo = Source.repo(annotations_root=ann, registry=reg, units_root=tmp_path / "units", documents=tmp_path / "documents.parquet")
    pkg = tmp_path / "pkg"
    (pkg / "data" / "tokens" / "mikra").mkdir(parents=True)
    ptab = [{**{c: r[c] for c in TOKEN_COLUMNS}, "corpus_id": "mikra", "doc_id": "d0", "shard": f"shard-0000{0 if i < half else 1}"}
            for i, r in enumerate(rows)]
    pkg_schema = pa.schema(list(TSCHEMA) + [pa.field("corpus_id", pa.string()), pa.field("doc_id", pa.string()),
                                            pa.field("shard", pa.string())])
    pq.write_table(pa.Table.from_pylist(list(reversed(ptab)), schema=pkg_schema), pkg / "data" / "tokens" / "mikra" / "r1.parquet")
    (pkg / "data" / "sentences" / "mikra").mkdir(parents=True)
    pq.write_table(units, pkg / "data" / "sentences" / "mikra" / "part-00000.parquet")
    pq.write_table(docs, pkg / "data" / "documents.parquet")
    (pkg / "VERIFICATION.json").write_text('{"ok": true}', encoding="utf-8")
    # unit map: one automatic link (audit pending) רואה -> ראה
    umap_path = tmp_path / "units.yaml"
    inv = pa.table({"lemma": ["ראה", "רואה", "רצה", "רוצה", "ריצה", "שבע", "נשבע", "ממלא", "מילא"],
                    "host": ["ראה", "רואה", "רצה", "רוצה", "ריצה", "שבע", "נשבע", "ממלא", "מילא"],
                    "tcat": ["FIN", "PRES", "FIN", "PRES", "FIN", "FIN", "FIN", "PRES", "FIN"],
                    "n": [100, 80, 50, 60, 30, 50, 60, 40, 70], "corpus": ["modern"] * 9})
    built = U.build_links(lex, inv)
    U.write_map(built, lex, {"test": True}, umap_path)
    return {"lex": lex, "repo": repo, "package": Source.from_package(pkg), "tmp": tmp_path, "umap_path": umap_path,
            "flist": U.FunctionList.load(tmp_path / "func.yaml"), "types": tmp_path / "types.yaml", "built": built}


def _cfg(tmp_path) -> dict:
    cfg = R.load_config()
    return cfg


def _extract(w, source, mode, sub, *, provisional=True):
    umap = U.UnitMap.load(w["umap_path"], allow_unaudited=provisional)
    return X.extract("mikra", source, w["lex"], umap, w["flist"], mode=mode, git=GIT, out_root=w["tmp"] / sub, progress=False)


def _folder(w, sub, m) -> Path:
    return w["tmp"] / sub / "mikra" / m["output_id"]


def _table(folder: Path, name: str) -> list[dict]:
    return pa.concat_tables([pq.read_table(p) for p in sorted((folder / name).glob("*.parquet"))]).to_pylist()


# ============================================================================================ units
@pytest.mark.parametrize("v,kind,base", [("רואה", "participle", "ראה"), ("מגיע", "participle", "הגיע"),
                                         ("מקים", "participle", "הקים"), ("מוציא", "participle", "הוציא"),
                                         ("נשבע", "passive", "שבע"), ("הושלך", "passive", "השליך"),
                                         ("התפזר", "middle", "פיזר"), ("מקיים", "participle", "קיים")])
def test_paradigm_readings(v, kind, base):
    assert (kind, base) in {(a.kind, a.base) for a in U.analyses(v)}


def test_passive_and_middle_readings_are_never_participles():
    assert not [a for a in U.analyses("נשבע") if a.kind == "participle"]
    assert not [a for a in U.analyses("התלבש") if a.kind == "participle"]
    assert not [a for a in U.analyses("מקים") if a.base == "קיים"]          # MH spells a hollow pi'el with יי


def test_build_links_auto_only_for_unambiguous_participles(r2world):
    links = r2world["built"]["links"]
    assert links["רואה"]["status"] == "auto" and links["רואה"]["base"] == "ראה"
    assert links["רוצה"]["status"] == "proposed"                            # qal participle of רצה or pu'al of ריצה
    assert {c["base"] for c in links["רוצה"]["candidates"]} == {"רצה", "ריצה"}
    assert links["נשבע"]["status"] == "proposed"                            # passive shape: reviewed, never automatic
    assert links["ממלא"]["status"] == "paper_variant"                       # participle of the paper verb מילא: Ori (P5)
    assert "מילא" not in links                                              # lexicon lemmas are never in the map


def test_unit_map_audit_gate_review_and_voice(r2world, tmp_path):
    p = r2world["umap_path"]
    m = U.UnitMap.load(p)
    assert m.audit["status"] == "pending"
    assert m.unit_of("רואה") == "רואה" and m.status("רואה") == "auto_inactive"     # not in force before the audit
    m2 = U.UnitMap.load(p, allow_unaudited=True)
    assert m2.unit_of("רואה") == "ראה" and m2.status("רואה") == "auto"
    rev = tmp_path / "rev.csv"
    rev.write_text("lemma,decision,base,proposed_by,reviewed_by,note\nנשבע,accept,שבע,claude_code,claude_code,\n", encoding="utf-8")
    assert not U.merge_review(rev, p)["ok"]                                    # a machine is not a reviewer
    rev.write_text("lemma,decision,base,proposed_by,reviewed_by,note\nרוצה,accept,כנס,human,efrat,\n", encoding="utf-8")
    assert not U.merge_review(rev, p)["ok"]                                    # the base must be a candidate
    rev.write_text("lemma,decision,base,proposed_by,reviewed_by,note\nרוצה,accept,רצה,claude_code,efrat,\nנשבע,reject,,claude_code,efrat,\n",
                   encoding="utf-8")
    r = U.merge_review(rev, p)
    assert r["ok"] and r["accepted"] == 1
    m3 = U.UnitMap.load(p)
    assert m3.unit_of("רוצה") == "רצה" and m3.status("רוצה") == "reviewed"
    assert m3.unit_of("נשבע") == "נשבע"                                         # rejected: stays its own unit
    assert U.voice_by_shape("הושלך") == "passive" and U.voice_by_shape("נכנס") == "unknown"


def test_audit_requires_the_preregistered_links(r2world, tmp_path):
    p = r2world["umap_path"]
    links = U.load_raw(p)["links"]
    sample = U.audit_sample(links)
    sheet = tmp_path / "audit.csv"
    sheet.write_text("lemma,correct,reviewed_by\n" + "".join(f"{v},Y,ori\n" for v in sample), encoding="utf-8")
    r = U.record_audit(sheet, p)
    assert r["ok"] and r["status"] == ("passed" if len(sample) >= U.AUDIT_MIN_CORRECT else "failed")
    sheet.write_text("lemma,correct,reviewed_by\nזר,Y,ori\n", encoding="utf-8")
    assert not U.record_audit(sheet, p)["ok"]


def test_function_list_tags_only_decided_lemmas(r2world):
    f = U.FunctionList.load()
    assert f.classes["יש"] == "EXISTENTIAL" and f.classes["היי"] == "COPULA"
    # STOP-B (Ori, 2026-11-21, D-060): חייב and ניתן listed; נראה not listed but kept for the unit-link safeguard
    assert f.classes["חייב"] == f.classes["ניתן"] == "MODAL_IMPERSONAL" and "נראה" not in f.classes
    assert "נראה" in f.all_lemmas() and f.describe()["not_listed"] == ["נראה"] and not f.describe()["pending"]
    assert f.status == "approved"


# ============================================================================================ extractor
def test_extract_rows_identical_across_modes_sources_and_runs(r2world):
    w = r2world
    a = _extract(w, w["repo"], "all-verbs", "a")
    b = _extract(w, w["package"], "all-verbs", "b")
    lx = _extract(w, w["repo"], "lexicon", "l")
    fa, fb, fl = _folder(w, "a", a), _folder(w, "b", b), _folder(w, "l", lx)
    for t in ("instances", "arguments"):
        for f in sorted((fa / t).glob("*.parquet")):
            assert file_sha256(f) == file_sha256(fb / t / f.name), f"repo != package: {t}/{f.name}"
    ia, il = _table(fa, "instances"), _table(fl, "instances")
    assert il == [r for r in ia if r["in_lexicon"]]                            # lexicon mode = a filter of all-verbs rows
    keep = {r["instance_id"] for r in il}
    assert _table(fl, "arguments") == [r for r in _table(fa, "arguments") if r["instance_id"] in keep]
    c = _extract(w, w["repo"], "all-verbs", "c")
    for t in ("instances", "arguments"):
        for f in sorted((fa / t).glob("*.parquet")):
            assert file_sha256(f) == file_sha256(_folder(w, "c", c) / t / f.name)    # deterministic
    assert verify(fa) == [] and table_of("instances/r1.parquet") == "instances"


def test_extract_columns_units_voice_function_and_flags(r2world):
    w = r2world
    m = _extract(w, w["repo"], "all-verbs", "a")
    inst = {r["sent_id"].split(":")[2]: r for r in _table(_folder(w, "a", m), "instances")
            if r["upos"] == "VERB" and r["word_idx"] == (1 if r["sent_id"].split(":")[2] == "8" else 0)}
    assert inst["1"]["verb_key"] == "מלא.I" and inst["1"]["signature"] == "V+DO+PP[B]"
    assert inst["2"]["verb_key"] == "שלח.I|שלח.S" and inst["2"]["paper_class"] == "A|A/B"
    assert inst["3"]["voice"] == "passive" and inst["3"]["do_kind"] == "passive_subject"
    assert inst["4"]["verb_key"] == "lemma:רואה" and inst["4"]["unit_id"] == "unit:ראה" and inst["4"]["link_status"] == "auto"
    assert inst["5"]["unit_id"] == "unit:ראה"
    assert inst["6"]["function_class"] == "EXISTENTIAL" and inst["6"]["function_use"] is True
    assert inst["7"]["function_class"] == "MODAL_IMPERSONAL" and inst["7"]["function_use"] is False   # צריך כסף stays lexical
    assert "partitive_candidate" in inst["10"]["flags"] and inst["10"]["lone_min_complement"] is True
    args = [a for a in _table(_folder(w, "a", m), "arguments") if a["instance_id"] == inst["9"]["instance_id"]]
    suf = [a for a in args if a["do_kind"] == "suffix"][0]
    assert suf["ante_lemma"] == "איש"                                           # previous unit, gender/number match


# ============================================================================================ resolver
def _resolve_all(w, folder, variants=("R0", "R2")):
    cfg = R.load_config()
    R.induce(folder, w["lex"], cfg, git=GIT)
    out = {}
    for v in variants:
        R.resolve(folder, v, w["lex"], cfg, git=GIT, noun_types_path=w["types"],
                  induced_folder=None if v == "R0" else folder / "induced", progress=False)
        out[v] = {r["instance_id"]: r for r in _table(folder / f"roles-{v}", "roles")}
    return out


def test_resolver_rules(r2world):
    w = r2world
    m = _extract(w, w["repo"], "all-verbs", "a")
    folder = _folder(w, "a", m)
    roles = _resolve_all(w, folder)
    r0, r2 = roles["R0"], roles["R2"]
    by = lambda u, wi=0: f"mikra:d0:{u}:0|0|{wi}"  # noqa: E731
    assert (r0[by(1)]["outcome"], r0[by(1)]["reason"]) == ("B", "complementary")
    assert (r0[by(2)]["outcome"], r0[by(2)]["reason"]) == ("A", "complementary")
    assert (r0[by(10)]["outcome"], r0[by(10)]["reason"]) == ("A", "partitive")
    assert r0[by(10)]["location_arg_idx"] is None                               # a partitive has no Location PP
    assert (r0[by(11)]["outcome"], r0[by(11)]["reason"]) == ("UNDETERMINED", "elided_object")   # D-059 guard
    assert (r0[by(12)]["outcome"], r0[by(12)]["reason"]) == ("AMBIGUOUS", "several_typed_pps")
    assert (r0[by(13)]["outcome"], r0[by(13)]["reason"]) == ("NON_LOCATIVE", "idiom")
    assert (r0[by(14)]["outcome"], r0[by(14)]["reason"]) == ("B", "bare_np")
    assert (r0[by(6)]["outcome"], r0[by(6)]["reason"]) == ("NON_LOCATIVE", "clausal_complement")
    # the pronoun object of unit 9: R0 cannot type it; R2 types it by its antecedent (איש, ANIMATE) -> A via עיר
    assert r0[by(9)]["outcome"] == "A" and "antecedent" not in r0[by(9)]["decided_by"]
    assert r2[by(9)]["outcome"] == "A" and "antecedent" in r2[by(9)]["decided_by"]


def test_resolver_reads_no_preposition():
    banned = {"p_exact", "p_family", "signature", "flags"}
    assert not banned & set(R.INSTANCE_COLUMNS) and not banned & set(R.ARGUMENT_COLUMNS)
    sql = R._types_sql(True, True) + R._decide_sql("R2", 0.2)
    for b in banned:
        assert b not in sql, b


def _permuted_copy(w, folder: Path, sub: str = "perm") -> Path:
    """A copy of an extract with every PP's preposition changed (and lone_min_complement re-derived from them)."""
    perm = w["tmp"] / sub / folder.name
    shutil.copytree(folder, perm)
    rng = random.Random(7)
    for f in sorted((perm / "arguments").glob("*.parquet")):
        t = pq.read_table(f).to_pylist()
        pps = [r for r in t if r["slot"] == "PP"]
        fam = [(r["p_exact"], r["p_family"]) for r in pps]
        rng.shuffle(fam)
        fam = [(("מן", "MIN") if (pe, pf) != ("מן", "MIN") else ("ב", "B")) for pe, pf in fam]   # every PP changes
        for r, (pe, pf) in zip(pps, fam):
            r["p_exact"], r["p_family"] = pe, pf
        pq.write_table(pa.Table.from_pylist(t, schema=X.ARGUMENTS_SCHEMA), f)
    for f in sorted((perm / "instances").glob("*.parquet")):
        args = pq.read_table(perm / "arguments" / f.name).to_pylist()
        rows = pq.read_table(f).to_pylist()
        for r in rows:
            a = [x for x in args if x["instance_id"] == r["instance_id"]]
            pp = [x for x in a if x["slot"] == "PP"]
            r["lone_min_complement"] = (r["do_kind"] == "none" and len(pp) == 1 and pp[0]["p_family"] == "MIN"
                                        and not r["has_bare_np"] and r["voice"] not in ("passive", "middle"))
        pq.write_table(pa.Table.from_pylist(rows, schema=X.INSTANCES_SCHEMA), f)
    return perm


def test_rule_zero_by_permuting_every_preposition(r2world):
    """Shuffle the prepositions of every PP (and the extractor's lone_min_complement that derives from them): no
    outcome changes except partitive-decided ones, and those never enter the identity test."""
    w = r2world
    m = _extract(w, w["repo"], "all-verbs", "a")
    folder = _folder(w, "a", m)
    perm = _permuted_copy(w, folder)
    base = _resolve_all(w, folder, ("R0",))["R0"]
    shuf = _resolve_all(w, perm, ("R0",))["R0"]
    for k, r in base.items():
        s = shuf[k]
        if "partitive" in r["decided_by"] or "partitive" in s["decided_by"] or "partitive_guard" in r["decided_by"] + s["decided_by"]:
            assert r["location_arg_idx"] is None and s["location_arg_idx"] is None
            continue
        assert (r["outcome"], r["reason"], r["locatum_arg_idx"], r["location_arg_idx"]) == \
               (s["outcome"], s["reason"], s["locatum_arg_idx"], s["location_arg_idx"]), k


# ============================================================================================ classes and identity
@pytest.mark.parametrize("a,b,nl,amb,nobj,k,expected", [
    (2, 1, 0, 0, 3, 1, "A/B"), (2, 0, 0, 0, 3, 1, "A"), (0, 3, 0, 0, 3, 1, "B"), (0, 0, 1, 0, 3, 1, "NON_LOCATIVE"),
    (0, 0, 0, 0, 25, 1, "NON_LOCATIVE"), (0, 0, 0, 2, 25, 1, "AMBIGUOUS"), (0, 0, 0, 0, 3, 1, "INSUFFICIENT_EVIDENCE"),
    (5, 1, 0, 0, 9, 2, "INSUFFICIENT_EVIDENCE")])
def test_class_precedence(a, b, nl, amb, nobj, k, expected):
    import duckdb

    cls, _ = C._class_sql(str(a), str(b), str(nl), str(amb), str(nobj), k, 20)
    assert duckdb.sql(f"SELECT {cls}").fetchall()[0][0] == expected


@pytest.mark.parametrize("fa,fb,expected", [(["B"], ["B", "MIN"], "IDENTITY_ATTESTED"), (["MIN"], ["AL"], "COUNTEREXAMPLE"),
                                            (["B"], [], "NOT_TESTABLE"), (["OTHER:עם"], ["OTHER:תחת"], "COUNTEREXAMPLE")])
def test_identity_verdicts(fa, fb, expected):
    import duckdb

    lit = lambda x: "[" + ", ".join(f"'{v}'" for v in x) + "]::VARCHAR[]"  # noqa: E731
    assert duckdb.sql(f"SELECT {C._identity_sql(lit(fa), lit(fb))}").fetchall()[0][0] == expected


def test_classify_end_to_end_and_partitive_never_decides_identity(r2world):
    w = r2world
    m = _extract(w, w["repo"], "all-verbs", "a")
    folder = _folder(w, "a", m)
    _resolve_all(w, folder, ("R0",))
    cm = C.classify(folder, "R0", w["lex"], R.load_config(), git=GIT, progress=False)
    vc = pq.read_table(folder / "classes-R0" / "verb_classes.parquet").to_pylist()
    prim = {r["verb_key"]: r for r in vc if (r["level"], r["view"], r["scope"], r["k"]) == ("unit", "full", "all", 1)}
    assert prim["מלא.I"]["class"] == "A/B" and prim["מלא.I"]["n_a_partitive"] == 1
    assert prim["מלא.I"]["class_without_partitive"] == "B"                      # D-059 P7 sensitivity
    assert prim["מלא.I"]["families_frame_a"] == []                              # the partitive A has no Location PP
    assert prim["מלא.I"]["identity_verdict"] == "NOT_TESTABLE"
    assert "unit:ראה" in prim and prim["unit:ראה"]["n_tokens"] == 2           # רואה + ראה: one unit (provisional link)
    lem = {r["verb_key"] for r in vc if r["level"] == "lemma"}
    assert {"lemma:רואה", "lemma:ראה"} <= lem                                   # the raw-lemma level is always kept
    nf = {r["verb_key"]: r for r in vc if (r["level"], r["view"], r["scope"], r["k"]) == ("unit", "full", "no_function_use", 1)}
    assert "unit:צריך" in nf and "unit:יש" not in nf                           # only function_use tokens are dropped
    assert verify(folder / "classes-R0") == [] and cm["rows"]["verb_classes"] > 0


# ============================================================================================ scoring
def _gold_file(d: Path, corpus: str, split: str, rows: list[dict]) -> None:
    cols = ["sample_id", "item_id", "instance_key", "split", "stratum", "agreement", "annotator", "guideline_version",
            "is_target_verb", "member", "locative", "frame", "do", "pps", "bare_np", "locatum", "location", "has_notes"]
    d.mkdir(parents=True, exist_ok=True)
    with open(d / f"{corpus}_{split}_ori.csv", "w", encoding="utf-8-sig", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        wr.writeheader()
        for r in rows:
            wr.writerow({**{c: "" for c in cols}, **r})


def test_scoring_clean_sets_ledgers_and_test_lock(r2world, monkeypatch):
    w = r2world
    m = _extract(w, w["repo"], "all-verbs", "a")
    folder = _folder(w, "a", m)
    _resolve_all(w, folder, ("R0", "R2"))
    gd = w["tmp"] / "goldfiles"
    rows = [{"item_id": "MI0001", "instance_key": "mikra:d0:1:0|0|0", "is_target_verb": "Y", "locative": "Y", "frame": "B", "do": "2", "pps": "3:ב"},
            {"item_id": "MI0002", "instance_key": "mikra:d0:2:0|0|0", "is_target_verb": "Y", "locative": "Y", "frame": "A", "do": "2", "pps": "4:אל"},
            {"item_id": "MI0003", "instance_key": "mikra:d0:12:0|0|0", "is_target_verb": "Y", "locative": "Y", "frame": "A", "do": "2"}]
    for sp in ("dev", "validation", "test"):
        _gold_file(gd, "mikra", sp, [{**r, "split": sp} for r in rows])
    ex = gd / "EXPOSURE.csv"
    ex.write_text("item_id,sample_id,corpus,split,agreement,level,source,note\nMI0003,x,mikra,test,False,TOKEN,paper,\n", encoding="utf-8")
    dev = S.score("mikra", "dev", folder, gold_dir=gd, exposure_path=ex, label_source="human")
    assert dev["primary"] == "full" and dev["sets"]["full"]["extraction"]["do_recall"] == 1.0
    assert dev["sets"]["full"]["variants"]["R0"]["A"]["fn"] == 1                 # MI0003 is AMBIGUOUS: a miss
    with pytest.raises(S.ScoreError):
        S.score("mikra", "test", folder, gold_dir=gd, exposure_path=ex, label_source="human")   # test needs --final-test
    with pytest.raises(S.ScoreError):
        S.load_gold("mikra", "validation", gold_dir=gd, label_source="human")   # validation only via the choice
    monkeypatch.setattr(S, "FINAL_LEDGER", gd / "FINAL_TEST.json")
    t = S.score("mikra", "test", folder, final_test=True, gold_dir=gd, exposure_path=ex, label_source="human")
    assert t["primary"] == "clean" and t["exposed_excluded"] == 1
    assert t["sets"]["clean"]["variants"]["R0"]["n"] == 2
    with pytest.raises(S.ScoreError):
        S.score("mikra", "test", folder, final_test=True, gold_dir=gd, exposure_path=ex, label_source="human")   # read once
    ch = S.choose({"mikra": folder}, ledger=gd / "CHOICE.json", gold_dir=gd, exposure_path=ex, label_source="human")
    assert ch["chosen"] == "R0"                                                 # equal F1: the simpler variant wins
    with pytest.raises(S.ScoreError):
        S.choose({"mikra": folder}, ledger=gd / "CHOICE.json", gold_dir=gd, exposure_path=ex, label_source="human")


def test_mcnemar_and_kappa():
    assert S.mcnemar_exact(0, 0) == 1.0 and S.mcnemar_exact(10, 0) < 0.01
    assert S.cohen_kappa(["A", "B", "A"], ["A", "B", "A"]) == 1.0


# ============================================================================================ supplement
def test_supplement_needs_approval_and_is_disjoint_from_r1(r2world, tmp_path):
    w = r2world
    with pytest.raises(S.ScoreError):
        S.supplement("mikra", w["repo"], w["lex"], w["lex"], approval=None, size=4, git=GIT, out_root=tmp_path / "s")
    new_yaml = LEX_YAML.replace("{lemma: מולא, voice: passive}", "{lemma: מולא, voice: passive}, {lemma: צריך, voice: active}")
    (tmp_path / "new.yaml").write_text(new_yaml, encoding="utf-8")
    new = L.load(tmp_path / "new.yaml", tmp_path / "forms.yaml")
    m = S.supplement("mikra", w["repo"], w["lex"], new, approval="D-TEST", size=4, git=GIT, out_root=tmp_path / "s", progress=False)
    s = pq.read_table(tmp_path / "s" / "mikra" / m["sample_id"] / "sample.parquet").to_pylist()
    assert m["sample_id"].startswith("mikra-s1-") and {x["lemma"] for x in s} == {"צריך"}   # only the NEW tokens


def test_r1_lexicon_unchanged_since_the_frozen_draw():
    from hebloc.paths import DATA_DIR

    man = DATA_DIR / "loc" / "gold" / "mikra" / "mikra-r1b-1cd4ee9802" / "manifest.json"
    if not man.exists():
        pytest.skip("the frozen Mikra sample is not on this computer")
    assert json.loads(man.read_text(encoding="utf-8"))["lexicon_sha256"] == L.load().sha256


def test_link_safeguards_function_bases_and_junk(r2world):
    inv = pa.table({"lemma": ["אפשר", "מאפשר", "##זגו", "מוזג", "סובב"], "host": ["אפשר", "מאפשר", "זגו", "מוזג", "סובב"],
                    "tcat": ["FIN", "PRES", "FIN", "FIN", "PRES"], "n": [100, 60, 50, 80, 40], "corpus": ["modern"] * 5})
    plain = U.build_links(r2world["lex"], inv)["links"]
    assert plain["מאפשר"]["status"] == "auto"                                   # morphologically a clean participle
    guarded = U.build_links(r2world["lex"], inv, {"אפשר"})["links"]
    assert guarded["מאפשר"]["status"] == "proposed"                             # base is a function predicate: reviewed
    assert "##זגו" not in guarded                                              # Dicta sub-word junk is never linked
    assert "סובב" not in guarded                                               # a polel with no attested base: own unit


def test_scoring_silver_reports_agreement_and_leaves_abstentions_out(r2world, tmp_path):
    """D-061: SILVER is read only from a frozen, recorded file; every figure is agreement with silver; abstained
    items are left out of the frame metrics (D-g) and an agreed_only set is reported."""
    from hebloc.store.io import file_sha256

    w = r2world
    m = _extract(w, w["repo"], "all-verbs", "a")
    folder = _folder(w, "a", m)
    _resolve_all(w, folder, ("R0",))
    final = tmp_path / "silverfinal"
    (final / "dev").mkdir(parents=True)
    cols = ["item_id", "instance_key", "split", "label_source", "silver_status", "is_target_verb", "locative", "frame", "do", "pps"]
    f = final / "dev" / "mikra_dev_silver.csv"
    with open(f, "w", encoding="utf-8-sig", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=cols)
        wr.writeheader()
        wr.writerow({"item_id": "MI0001", "instance_key": "mikra:d0:1:0|0|0", "split": "dev", "label_source": "ai",
                     "silver_status": "agreed", "is_target_verb": "Y", "locative": "Y", "frame": "B", "do": "2", "pps": "3:ב"})
        wr.writerow({"item_id": "MI0002", "instance_key": "mikra:d0:2:0|0|0", "split": "dev", "label_source": "ai",
                     "silver_status": "abstained", "is_target_verb": "Y", "locative": "?", "frame": "AMBIGUOUS"})
        wr.writerow({"item_id": "MI0003", "instance_key": "mikra:d0:12:0|0|0", "split": "dev", "label_source": "ai",
                     "silver_status": "adjudicated", "is_target_verb": "Y", "locative": "Y", "frame": "A", "do": "2"})
    frozen = tmp_path / "FROZEN_SILVER.json"
    with pytest.raises(S.ScoreError):                                   # not recorded yet: refused (SG2)
        S.score("mikra", "dev", folder, gold_dir=final, frozen_path=frozen)
    frozen.write_text(json.dumps({"jobs": {"sentence-mikra-dev": {"placed": {f.name: file_sha256(f)}}}}), encoding="utf-8")
    r = S.score("mikra", "dev", folder, gold_dir=final, frozen_path=frozen)
    assert r["label_source"] == "silver" and "not validated accuracy" in r["measure"]
    full = r["sets"]["full"]
    assert full["abstained_excluded"] == 1 and full["variants"]["R0"]["n"] == 2
    assert r["sets"]["agreed_only"]["variants"]["R0"]["n"] == 1
    assert "accuracy" not in json.dumps({k: v for k, v in r.items() if k != "measure"})


def test_c2_strata_missing_paper_and_error_table(r2world, tmp_path, monkeypatch):
    """C2 (D-073): dev metrics per sample stratum; an item the extract does not identify is counted (a miss in 'all',
    left out of 'identified'); the dev paper examples are scored against the paper's frame; the error table has no
    corpus text; validation / test are never read by these tools."""
    from hebloc.store.io import file_sha256

    w = r2world
    m = _extract(w, w["repo"], "all-verbs", "a")
    folder = _folder(w, "a", m)
    _resolve_all(w, folder, ("R0",))
    final = tmp_path / "silverfinal"
    (final / "dev").mkdir(parents=True)
    cols = ["sample_id", "item_id", "instance_key", "split", "label_source", "silver_status", "is_target_verb", "locative",
            "frame", "do", "pps"]
    f = final / "dev" / "mikra_dev_silver.csv"
    with open(f, "w", encoding="utf-8-sig", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=cols)
        wr.writeheader()
        wr.writerow({"sample_id": "mikra-r1b-x", "item_id": "MI0001", "instance_key": "mikra:d0:1:0|0|0", "split": "dev",
                     "label_source": "ai", "silver_status": "agreed", "is_target_verb": "Y", "locative": "Y", "frame": "B"})
        wr.writerow({"sample_id": "mikra-s1-y", "item_id": "MS0001", "instance_key": "mikra:d9:99:0|0|0", "split": "dev",
                     "label_source": "ai", "silver_status": "agreed", "is_target_verb": "Y", "locative": "Y", "frame": "A"})
        wr.writerow({"sample_id": "mikra-r1b-x", "item_id": "MI0003", "instance_key": "mikra:d0:12:0|0|0", "split": "dev",
                     "label_source": "ai", "silver_status": "agreed", "is_target_verb": "Y", "locative": "Y", "frame": "A"})
    frozen = tmp_path / "FROZEN_SILVER.json"
    frozen.write_text(json.dumps({"jobs": {"sentence-mikra-dev": {"placed": {f.name: file_sha256(f)}}}}), encoding="utf-8")
    r = S.score("mikra", "dev", folder, gold_dir=final, frozen_path=frozen)
    full = r["sets"]["full"]
    assert full["missing"] == {"n": 3, "n_missing": 1, "n_missing_by_gold": {"A": 1}}
    st = full["strata"]
    assert st["mikra-s1-y"]["n_missing"] == 1 and st["mikra-s1-y"]["variants"]["R0"]["A"]["fn"] == 1
    assert st["mikra-s1-y"]["variants_identified"]["R0"]["n"] == 0
    assert st["mikra-r1b-x"]["n_missing"] == 0 and st["mikra-r1b-x"]["variants"]["R0"]["n"] == 2
    # the error table: one row per dev item, per-variant outcome, no forms
    e = S.write_errors("mikra", folder, tmp_path / "err", git=GIT, gold_dir=final, frozen_path=frozen)
    assert e["n_items"] == 3 and e["n_identified"] == 2
    with open(tmp_path / "err" / "errors.csv", encoding="utf-8-sig") as fh:
        er = {x["item_id"]: x for x in csv.DictReader(fh)}
    assert er["MS0001"]["identified"] == "False" and er["MS0001"]["R0_outcome"] == "MISSING"
    assert er["MI0001"]["R0_outcome"] and "form" not in er["MI0001"] and verify(tmp_path / "err") == []
    # the dev paper examples (only status = dev rows are scored)
    pp = tmp_path / "paper.csv"
    with open(pp, "w", encoding="utf-8-sig", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=["instance_key", "entry_id", "frame", "where", "ref", "status", "frozen_split"])
        wr.writeheader()
        wr.writerow({"instance_key": "mikra:d0:1:0|0|0", "entry_id": "x", "frame": "B", "status": "dev"})
        wr.writerow({"instance_key": "", "entry_id": "x", "frame": "A", "status": "not_identified"})
        wr.writerow({"instance_key": "mikra:d0:12:0|0|0", "entry_id": "x", "frame": "A", "status": "excluded_frozen_test"})
    p = S.score_paper(folder, paper_path=pp)
    assert p["n"] == 1 and p["n_missing"] == 0 and p["variants"]["R0"]["n"] == 1
    ep = S.write_errors("mikra", folder, tmp_path / "errp", git=GIT, paper=True, paper_path=pp)
    assert ep["n_items"] == 1
    # validation and test are never read by these tools (the CLI refuses; load_gold refuses validation)
    from hebloc import cli

    assert cli.main(["loc", "score", "--input", str(folder), "--split", "validation", "--errors", str(tmp_path / "x")]) == 2
    assert cli.main(["loc", "score", "--input", str(folder), "--split", "test", "--paper"]) == 2
    assert not (tmp_path / "x").exists()


# ============================================================================================ Phase C build (C0, D-065)
def test_i2_lemma_partner_python_equals_sql(r2world, tmp_path):
    """I-2: a LEMMA-ONLY match on a host that is a form of another template of the same root gets ~<root>.<T>; a form
    match does not; a partner already covered by a member is never added. Python == SQL."""
    import duckdb

    from hebloc.loc import identify as ID

    fy = tmp_path / "forms_i2.yaml"
    fy.write_text("meta: {lexicon_file_sha256: null}\nforms:\n  מלא.I: [ימלא]\nlemma_partners:\n  מלא.I: {מלא: ['~מלא.S']}\n"
                  "  שלח.I: {שלח: ['~שלח.S']}\n", encoding="utf-8")
    lex = L.load(tmp_path / "lex.yaml", fy)
    idx = ID.build_index(lex)
    cases = [("מילא", "מלא"), ("מילא", "ימלא"), ("שלח", "שלח"), ("מילא", "מילא")]
    py = [ID.identify(idx, lem, host, "VERB")["verb_key"] for lem, host in cases]
    assert py == ["מלא.I|~מלא.S", "מלא.I", "שלח.I|שלח.S", "מלא.I"]
    con = duckdb.connect()
    con.register("tk", pa.table({"sent_id": [f"s{i}" for i in range(len(cases))], "piece_idx": [0] * len(cases),
                                 "word_idx": [0] * len(cases), "lemma": [c[0] for c in cases], "host": [c[1] for c in cases],
                                 "upos": ["VERB"] * len(cases)}))
    ID.register(con, lex)
    sql = {r[0]: r[1] for r in con.sql(f"SELECT sent_id, verb_key FROM ({ID.identify_sql('tk')})").fetchall()}
    assert [sql[f"s{i}"] for i in range(len(cases))] == py
    r1 = ID.build_index(r2world["lex"])                                          # R1 (no lemma_partners): unchanged
    assert ID.identify(r1, "מילא", "מלא", "VERB")["verb_key"] == "מלא.I"


I3_LEX = LEX_YAML + """- {id: צרר.S, root: צרר, template: Simple, citation: צרר, gloss: bind, class: null, status: paper_other,
   putting_removal: UNKNOWN, flags: [no_own_lemma]}
"""


def _inv(rows):
    return pa.table({"lemma": [r[0] for r in rows], "host": [r[1] for r in rows], "n": [r[2] for r in rows],
                     "corpus": ["modern"] * len(rows)})


def test_forms_candidates_i2_i3_i4(tmp_path):
    from hebloc.loc import morph

    (tmp_path / "lex.yaml").write_text(I3_LEX, encoding="utf-8")
    lex = L.load(tmp_path / "lex.yaml", tmp_path / "none.yaml")
    simple_m, int_m = morph.forms("מלא", "Simple"), morph.forms("מלא", "Intensive")
    g_clean, g_amb = sorted(int_m - simple_m)[:2]                                 # Intensive-only generated shapes
    inv = _inv([("צריך", "צריך", 60), ("צריך", "צריכ1", 1), ("צריך", "צריכ2", 1),          # an established self-lemma
                ("מילא", "מלא", 10), ("מילא", "מילא", 10),                                # own lemma of מלא.I
                ("[BLANK]", g_clean, 5),                                                   # a clean generated host
                ("אחר", g_amb, 3), ("[BLANK]", g_amb, 7), ("אחר", "x1", 30), ("אחר", "x2", 30), ("אחר", "x3", 30)])
    r1 = L.build_forms(lex, inv)
    assert "צריך" in r1["forms"]["צרר.S"] and "~form" in r1["ambiguous"]["צרר.S"]["צריך"]     # R1: self-copy is neutral
    i3 = L.build_forms(lex, inv, established_self_foreign=True)
    assert "צריך" not in i3["forms"]["צרר.S"]                                     # I-3: foreign -> dropped
    assert g_clean not in r1["forms"]["מלא.I"]                                    # R1: no generated forms (own lemma)
    i4 = L.build_forms(lex, inv, generated="clean_keys")
    assert g_clean in i4["forms"]["מלא.I"] and g_clean not in i4["ambiguous"].get("מלא.I", {})
    assert g_amb not in i4["forms"]["מלא.I"]                                       # I-4: only clean generated hosts
    assert i4["forms"]["צרר.S"] == r1["forms"]["צרר.S"]                           # no own lemma: R1 treatment kept
    i2 = L.build_forms(lex, inv, lemma_partners=True)
    want = sorted(f"~מלא.{L.TEMPLATE_CODE[t]}" for t in ("Simple", "Causative") if "מלא" in morph.forms("מלא", t, exclude_kinds=("inf_n",) if t == "Simple" else ()))
    assert i2["lemma_partners"]["מלא.I"]["מלא"] == want and "~מלא.S" in want
    assert i2["forms"] == r1["forms"] and i2["ambiguous"] == r1["ambiguous"]     # I-2 changes no form


def test_ident_build_candidate_folder_and_i1_draft(r2world, tmp_path):
    from hebloc.loc import ident as IDN

    w = r2world
    inv = _inv([("מילא", "מלא", 10), ("מילא", "מילא", 10), ("שלח", "שלח", 20)])
    m = IDN.build(["I-2"], w["lex"], inv, git=GIT, out_root=tmp_path / "ident", lexicon_path=tmp_path / "lex.yaml")
    folder = tmp_path / "ident" / m["candidate_id"]
    cand = IDN.load(folder)
    assert m["candidates"] == ["I-2"] and cand.lemma_partners and not L.forms_stale(cand, folder / IDN.LEXICON_NAME)
    assert verify(folder) == [] and (folder / "changes.csv").exists()
    with pytest.raises(IDN.IdentError):                                          # built once
        IDN.build(["I-2"], w["lex"], inv, git=GIT, out_root=tmp_path / "ident", lexicon_path=tmp_path / "lex.yaml")
    with pytest.raises(IDN.IdentError):
        IDN.parse_candidates("I-5")                                              # report only: no folder
    ev = [{"lemma": "ממלא", "agree": "True", "suggestion": "dicta_lemma:מלא.I", "voice_a": "active", "voice_b": "active"},
          {"lemma": "נשלח2", "agree": "False", "suggestion": "undecided"},
          {"lemma": "שולח", "agree": "True", "suggestion": "shared_lemma:שלח.S"}]
    text, summ = IDN.lexicon_v2_draft(LEX_YAML, ev)
    assert summ["applied"] == {"dicta_lemma": 1, "shared_lemma": 1} and summ["skipped"] == {"undecided": 1}
    import yaml as Y

    ent = {e["id"]: e for e in Y.safe_load(text)["entries"]}
    assert {"lemma": "ממלא", "voice": "active"} in ent["מלא.I"]["dicta_lemmas"]
    # D-067: the variant job writes the chosen BASE; it is mapped through the unit map's paper_entries, exactly
    links = {"ממלא": {"candidates": [{"base": "מילא", "paper_entries": ["מלא.I"]}, {"base": "מלא", "kind": "participle"}]},
             "ששלח": {"candidates": [{"base": "שלח", "paper_entries": ["שלח.S", "שלח.I"]}]}}
    ev2 = [{"lemma": "ממלא", "agree": "True", "suggestion": "dicta_lemma:מילא", "voice_a": "active", "voice_b": "active"},
           {"lemma": "ממלא", "agree": "True", "suggestion": "shared_lemma:מלא"},                   # base with no paper entry
           {"lemma": "ששלח", "agree": "True", "suggestion": "dicta_lemma:שלח"}]                    # two entries
    text2, summ2 = IDN.lexicon_v2_draft(LEX_YAML, ev2, links=links)
    assert summ2["applied"] == {"dicta_lemma": 1}
    assert summ2["skipped"] == {"no_paper_entry": 1, "several_entries": 1}
    assert {"lemma": "ממלא", "voice": "active"} in {e["id"]: e for e in Y.safe_load(text2)["entries"]}["מלא.I"]["dicta_lemmas"]
    assert IDN.lexicon_v2_draft(LEX_YAML, ev2)[1]["skipped"] == {"unknown_entry": 3}          # without the map: nothing
    bad = [{"lemma": "מילא", "agree": "True", "suggestion": "dicta_lemma:שלח.S"}]   # one lemma, two entries, no flag
    evp = tmp_path / "ev.csv"
    with open(evp, "w", encoding="utf-8", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["lemma", "agree", "suggestion"])
        wr.writeheader()
        wr.writerows(bad)
    with pytest.raises(IDN.IdentError):                                          # never fixed silently (Ori's G4)
        IDN.build(["I-1"], w["lex"], inv, git=GIT, out_root=tmp_path / "ident2", lexicon_path=tmp_path / "lex.yaml",
                  variant_evidence=evp)


def test_ident_dev_effects_dev_only_and_rekey_labels(r2world, tmp_path, monkeypatch):
    """C1 (D-067): only dev items and dev paper examples are read; R1 vs the candidate per token; a re-keyed item
    carries its dev SILVER label (is_target_verb N = R1 wrong) and a paper example counts as R1 right."""
    from hebloc.loc import ident as IDN

    w = r2world
    t1, t2, t3 = "mikra:d0:1:0|0|0", "mikra:d0:2:0|0|0", "mikra:d0:3:0|0|0"
    sd = tmp_path / "gold" / "mikra" / "S1"
    sd.mkdir(parents=True)
    with open(sd / "sample.csv", "w", encoding="utf-8", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["item_id", "instance_key", "stratum", "verb_key", "split"])
        wr.writeheader()
        wr.writerows([{"item_id": "MI1", "instance_key": t1, "stratum": "lemma_only", "verb_key": "מלא.I", "split": "dev"},
                      {"item_id": "MI2", "instance_key": t2, "stratum": "both", "verb_key": "שלח.I|שלח.S", "split": "dev"},
                      {"item_id": "MI3", "instance_key": t3, "stratum": "both", "verb_key": "שלח.S", "split": "validation"},
                      {"item_id": "MI4", "instance_key": "mikra:d0:4:0|0|0", "stratum": "NONPAPER", "verb_key": "lemma:רואה",
                       "split": "dev"}])
    paper = tmp_path / "paper.csv"
    with open(paper, "w", encoding="utf-8", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["instance_key", "entry_id", "frame", "where", "ref", "status", "frozen_split"])
        wr.writeheader()
        wr.writerows([{"instance_key": t1, "entry_id": "מלא.I", "frame": "B", "where": "ex. 1", "ref": "Genesis 1:1", "status": "dev"},
                      {"instance_key": t3, "entry_id": "שלח.S", "frame": "A", "where": "ex. 2", "ref": "Genesis 1:3",
                       "status": "excluded_frozen_test", "frozen_split": "test"}])
    monkeypatch.setattr(G, "FROZEN_SAMPLES", {"mikra": {"sample_id": "S1"}})
    items = IDN.dev_items(gold_dir=tmp_path / "gold", paper_path=paper)
    assert sorted(x["item_id"] for x in items) == ["MI1", "MI2", "MI4", "paper:ex. 1:Genesis 1:1"]   # never validation/test
    cf = tmp_path / "cand"
    cf.mkdir()
    (cf / IDN.LEXICON_NAME).write_text(LEX_YAML, encoding="utf-8")
    (cf / IDN.FORMS_NAME).write_text("meta: {lexicon_file_sha256: null}\nforms:\n  מלא.I: [ימלא]\n"
                                     "lemma_partners:\n  מלא.I: {מילא: ['~מלא.S']}\n", encoding="utf-8")
    (cf / "manifest.json").write_text("{}", encoding="utf-8")
    labels = {"mikra": [{"instance_key": t1, "is_target_verb": "N", "silver_status": "agreed"},
                        {"instance_key": t2, "is_target_verb": "Y", "silver_status": "agreed"}]}
    m = IDN.dev_effects(cf, w["repo"], w["lex"], git=GIT, labels=labels, gold_dir=tmp_path / "gold", paper_path=paper)
    rows = {r["item_id"]: r for r in csv.DictReader(open(cf / "dev" / "dev_effects.csv", encoding="utf-8-sig"))}
    assert rows["MI1"]["effect"] == "rekeyed" and rows["MI1"]["cand_key"] == "מלא.I|~מלא.S" and rows["MI1"]["r1_wrong"] == "yes"
    assert rows["MI2"]["effect"] == "same" and rows["MI2"]["r1_wrong"] == "no"
    assert rows["MI4"]["r1_key"] == "" and rows["MI4"]["effect"] == "same"                          # NONPAPER: no R1 key
    assert rows["paper:ex. 1:Genesis 1:1"]["effect"] == "rekeyed" and rows["paper:ex. 1:Genesis 1:1"]["r1_wrong"] == "no"
    assert m["summary"]["sample:mikra"]["changed_r1_wrong"] == {"yes": 1, "no": 0, "unknown": 0}
    assert verify(cf / "dev") == []
    # R1 against itself: no effect at all
    (cf / IDN.FORMS_NAME).write_text(FORMS_YAML, encoding="utf-8")
    shutil.rmtree(cf / "dev")
    m0 = IDN.dev_effects(cf, w["repo"], w["lex"], git=GIT, labels=labels, gold_dir=tmp_path / "gold", paper_path=paper)
    assert all(v["effects"]["same"] == v["n"] for v in m0["summary"].values())


def test_supplement_strata_by_candidate_registry_and_ordinal(r2world, tmp_path, monkeypatch):
    w = r2world
    new_yaml = LEX_YAML.replace("{lemma: מולא, voice: passive}", "{lemma: מולא, voice: passive}, {lemma: צריך, voice: active}")
    (tmp_path / "new.yaml").write_text(new_yaml, encoding="utf-8")
    new = L.load(tmp_path / "new.yaml", tmp_path / "forms.yaml")
    m = S.supplement("mikra", w["repo"], w["lex"], new, approval="D-TEST", size=4, git=GIT, out_root=tmp_path / "s", progress=False)
    s = pq.read_table(tmp_path / "s" / "mikra" / m["sample_id"] / "sample.parquet").to_pylist()
    assert {x["candidate"] for x in s} == {"I-1"} and all(x["stratum"].startswith("I-1/") for x in s)
    assert all(0 < x["pi"] <= 1 for x in s) and m["items_sha256"] == G.items_fingerprint(s)
    sid = m["sample_id"]
    monkeypatch.setattr(G, "FROZEN_SUPPLEMENTS", {"mikra": {sid: {"items_sha256": "WRONG"}}})
    with pytest.raises(S.ScoreError):                                            # registered, other items: STOP
        S.supplement("mikra", w["repo"], w["lex"], new, approval="D-TEST", size=4, git=GIT, out_root=tmp_path / "s2", progress=False)
    monkeypatch.setattr(G, "FROZEN_SUPPLEMENTS", {"mikra": {sid: {"items_sha256": m["items_sha256"]}}})
    m2 = S.supplement("mikra", w["repo"], w["lex"], new, approval="D-TEST", size=4, git=GIT, out_root=tmp_path / "s3", progress=False)
    assert m2["frozen_check"] == {"items_match": True}                           # a second draw (e.g. the package) matches
    with pytest.raises(S.ScoreError):                                            # an ordinal is never reused
        S.supplement("mikra", w["repo"], w["lex"], new, approval="D-TEST", size=5, git=GIT, out_root=tmp_path / "s4", progress=False)
    assert S._allocate(10, {"I-1/A": 50, "I-1/HOMOGRAPH": 50}) == {"I-1/HOMOGRAPH": 1, "I-1/A": 9}   # HOMOGRAPH <= 10%


def test_screen_draw_is_outside_every_sample_and_deterministic(r2world, tmp_path, monkeypatch):
    from hebloc.loc import draws as DR

    w = r2world
    gd = tmp_path / "gold"
    (gd / "mikra" / "mikra-test").mkdir(parents=True)
    pq.write_table(pa.table({"sent_id": ["mikra:d0:1:0"]}), gd / "mikra" / "mikra-test" / "sample.parquet")
    monkeypatch.setattr(G, "FROZEN_SAMPLES", {"mikra": {"sample_id": "mikra-test"}})
    aff = {"מלא.I": {"מילא"}}
    with pytest.raises(DR.DrawError):
        DR.screen("mikra", w["repo"], w["lex"], aff, approval=None, git=GIT, candidate_sha256="c", gold_dir=gd,
                  quality_dir=tmp_path / "q", out_root=tmp_path / "d1", progress=False)
    m = DR.screen("mikra", w["repo"], w["lex"], aff, approval="D-TEST", git=GIT, candidate_sha256="c", gold_dir=gd,
                  quality_dir=tmp_path / "q", out_root=tmp_path / "d1", progress=False)
    rows, _ = DR.read_ids(tmp_path / "d1" / "screen" / "mikra" / m["draw_id"])
    assert rows and not any(r["instance_key"].startswith("mikra:d0:1:0|") for r in rows)     # the sample's sentence is out
    assert m["shortfall"] == {"מלא.I": DR.SCREEN_PER_KEY - len(rows)}
    m2 = DR.screen("mikra", w["package"], w["lex"], aff, approval="D-TEST", git=GIT, candidate_sha256="c", gold_dir=gd,
                   quality_dir=tmp_path / "q", out_root=tmp_path / "d2", progress=False)
    assert m2["items_sha256"] == m["items_sha256"] and m2["draw_id"] == m["draw_id"]     # repo == package


def test_review_template_audit_draws_and_the_i5_report(r2world, tmp_path):
    from hebloc.loc import draws as DR
    from hebloc.loc import report as RP

    w = r2world
    m = _extract(w, w["repo"], "all-verbs", "a")
    folder = _folder(w, "a", m)
    _resolve_all(w, folder, ("R0",))
    C.classify(folder, "R0", w["lex"], R.load_config(), git=GIT, progress=False)
    for k in (1, 2):
        rv = DR.review(folder, "R0", git=GIT, out_root=tmp_path / f"r{k}")
        tp = DR.template(folder, git=GIT, out_root=tmp_path / f"t{k}", size=4, min_tokens=1, min_per_value=1)
        au = DR.audit(folder, "R0", git=GIT, out_root=tmp_path / f"a{k}")
    assert rv["items_sha256"] == DR.review(folder, "R0", git=GIT, out_root=tmp_path / "r3")["items_sha256"]
    rows, _ = DR.read_ids(tmp_path / "r1" / "review" / "mikra" / rv["draw_id"])
    assert all(not r["verb_key"] or ":" in r["verb_key"] for r in rows)          # non-lexicon units only
    trows, tman = DR.read_ids(tmp_path / "t1" / "template" / "mikra" / tp["draw_id"])
    assert len(trows) == 4 and tman["population_by_value"]
    adir = tmp_path / "a1" / "audit" / "mikra" / au["draw_id"]
    head = open(adir / "ids.csv", encoding="utf-8-sig").readline()
    assert "outcome" not in head and (adir / "audit_key.csv").exists()          # outcomes stay in the local key file
    RP.report(folder, "R0", w["lex"], git=GIT)
    fl = list(csv.DictReader(open(folder / "report-R0" / "function_lemma.csv", encoding="utf-8-sig")))
    cov = {r["what"] for r in csv.DictReader(open(folder / "report-R0" / "coverage.csv", encoding="utf-8-sig"))}
    assert "function_lemma" in cov and isinstance(fl, list)


def test_exposure_covers_supplements_and_screen_readings(r2world, tmp_path, monkeypatch):
    from hebloc.loc import exposure as EX

    w = r2world
    gd = tmp_path / "gold"
    cols = {"sample_id": [], "item_id": [], "sent_id": [], "piece_idx": [], "word_idx": [], "verb_key": [], "split": [], "agreement": []}
    for sid, item, unit in (("mikra-test", "MI0001", 1), ("mikra-s1-x", "MIS1001", 10)):
        (gd / "mikra" / sid).mkdir(parents=True)
        t = {k: list(v) for k, v in cols.items()}
        for k, v in (("sample_id", sid), ("item_id", item), ("sent_id", f"mikra:d0:{unit}:0"), ("piece_idx", 0), ("word_idx", 0),
                     ("verb_key", "מלא.I"), ("split", "dev"), ("agreement", False)):
            t[k].append(v)
        pq.write_table(pa.table(t), gd / "mikra" / sid / "sample.parquet")
    monkeypatch.setattr(EX, "FROZEN_SAMPLES", {"mikra": {"sample_id": "mikra-test"}})
    monkeypatch.setattr(EX, "FROZEN_SUPPLEMENTS", {"mikra": {"mikra-s1-x": {"items_sha256": "x"}}})
    dd = tmp_path / "draws" / "screen" / "mikra" / "mikra-screen-x"
    dd.mkdir(parents=True)
    (dd / "ids.csv").write_text("item_id,instance_key,verb_key,stratum\nSCMI0001,mikra:d0:10:0|0|2,x,y\n", encoding="utf-8")
    rows = EX.compute(w["lex"], w["repo"], gold_dir=gd, quality_dir=tmp_path / "q", manual_path=tmp_path / "none.csv",
                      draws_dir=tmp_path / "draws")
    hit = {(r["item_id"], r["level"]) for r in rows}
    assert ("MIS1001", "SENTENCE") in hit and not any(r["item_id"] == "MI0001" for r in rows)


# ============================================================================================ C1 part 2 (D-071)
def test_i3_per_key_equals_full_i3_on_named_keys_and_r1_elsewhere(tmp_path):
    """D-071: I-3 applied to a set of entry ids gives exactly the full I-3 result on those entries and R1's on the
    others; True / False are unchanged; an existing candidate id is unchanged without i3_keys."""
    import hashlib

    from hebloc.loc import ident as IDN

    (tmp_path / "lex.yaml").write_text(I3_LEX, encoding="utf-8")
    lex = L.load(tmp_path / "lex.yaml", tmp_path / "none.yaml")
    inv = _inv([("צריך", "צריך", 60), ("צריך", "צריכ1", 1), ("צריך", "צריכ2", 1), ("מילא", "מלא", 10), ("מילא", "מילא", 10)])
    r1, full = L.build_forms(lex, inv), L.build_forms(lex, inv, established_self_foreign=True)
    only = L.build_forms(lex, inv, established_self_foreign=frozenset({"צרר.S"}))
    other = L.build_forms(lex, inv, established_self_foreign=frozenset({"מלא.I"}))
    assert only["forms"]["צרר.S"] == full["forms"]["צרר.S"] != r1["forms"]["צרר.S"]
    assert other["forms"]["צרר.S"] == r1["forms"]["צרר.S"] and other["ambiguous"] == r1["ambiguous"]
    every = L.build_forms(lex, inv, established_self_foreign=frozenset(e.id for e in lex.entries))
    assert every["forms"] == full["forms"] and every["ambiguous"] == full["ambiguous"]
    assert L.build_forms(lex, inv, established_self_foreign=frozenset())["forms"] == r1["forms"]
    old = hashlib.sha256(f"{IDN.IDENT_VERSION}|I-3|a|b".encode()).hexdigest()[:10]
    assert IDN.candidate_id(["I-3"], "a", "b") == f"I-3-{old}"                    # existing ids unchanged
    p = IDN.candidate_id(["I-1", "I-3", "I-4"], "a", "b", ["צרר.S"])
    assert p.startswith("I-1+I-3p+I-4-") and p != IDN.candidate_id(["I-1", "I-3", "I-4"], "a", "b", ["מלא.I"])


def _cand_folder(path: Path, lex_yaml: str, forms_yaml: str, cands: list[str]) -> Path:
    path.mkdir(parents=True)
    (path / "locative_verbs.yaml").write_text(lex_yaml, encoding="utf-8")
    (path / "locative_verb_forms.yaml").write_text(forms_yaml, encoding="utf-8")
    (path / "manifest.json").write_text(json.dumps({"candidates": cands}), encoding="utf-8")
    return path


def test_ident_supplement_effects_attribution_dev_only_and_refusals(r2world, tmp_path, monkeypatch):
    """D-071: each supplement dev item is re-identified by each candidate alone; precision per candidate x corpus;
    only dev rows; R1 must not identify a supplement item; the drawn-from candidate must identify every item."""
    from hebloc.loc import ident as IDN

    w = r2world
    lex1 = LEX_YAML.replace("{lemma: נשלח, voice: passive}]", "{lemma: נשלח, voice: passive}, {lemma: רואה, voice: active}]")
    f4 = "meta: {lexicon_file_sha256: null}\nforms:\n  מלא.I: [ימלא, ראה]\n"
    c1 = _cand_folder(tmp_path / "c" / "I-1", lex1, FORMS_YAML, ["I-1"])
    c4 = _cand_folder(tmp_path / "c" / "I-4", LEX_YAML, f4, ["I-4"])
    c14 = _cand_folder(tmp_path / "c" / "I-1+I-4", lex1, f4, ["I-1", "I-4"])
    k4, k5, k7 = "mikra:d0:4:0|0|0", "mikra:d0:5:0|0|0", "mikra:d0:7:0|0|0"
    sid = "mikra-s1-test"
    gd = tmp_path / "gold"
    sd = gd / "mikra" / sid
    sd.mkdir(parents=True)
    (sd / "manifest.json").write_text(json.dumps({"new_lexicon_sha256": IDN.load(c14).sha256}), encoding="utf-8")

    def sample(rows):
        with open(sd / "sample.csv", "w", encoding="utf-8", newline="") as f:
            wr = csv.DictWriter(f, fieldnames=["item_id", "instance_key", "split", "candidate", "gold_stratum", "verb_key", "weight"])
            wr.writeheader()
            wr.writerows(rows)

    base = [{"item_id": "MIS1001", "instance_key": k4, "split": "dev", "candidate": "I-1", "gold_stratum": "A", "verb_key": "שלח.S", "weight": 2},
            {"item_id": "MIS1002", "instance_key": k5, "split": "dev", "candidate": "I-4", "gold_stratum": "A", "verb_key": "מלא.I", "weight": 1},
            {"item_id": "MIS1003", "instance_key": k7, "split": "validation", "candidate": "I-4", "gold_stratum": "A", "verb_key": "x", "weight": 1}]
    sample(base)
    monkeypatch.setattr(G, "FROZEN_SUPPLEMENTS", {"mikra": {sid: {"items_sha256": "x"}}})
    labels = {"mikra": [{"sample_id": sid, "instance_key": k4, "is_target_verb": "Y", "silver_status": "agreed", "split": "dev"},
                        {"sample_id": sid, "instance_key": k5, "is_target_verb": "N", "silver_status": "abstained", "split": "dev"}]}
    folders = {"I-1": c1, "I-4": c4, "I-1+I-4": c14}
    m = IDN.supplement_effects(folders, w["repo"], w["lex"], git=GIT, labels=labels, gold_dir=gd, out=tmp_path / "o1")
    s = m["summary"]["by_candidate"]
    assert m["n_items"] == 2                                                     # the validation item is never read
    assert (s["I-1:mikra"]["n"], s["I-1:mikra"]["Y"], s["I-1:mikra"]["passes"]) == (1, 1, True)
    assert (s["I-4:mikra"]["n"], s["I-4:mikra"]["N"], s["I-4:mikra"]["passes"]) == (1, 1, False)   # abstained still read
    assert s["I-1+I-4:mikra"]["n"] == 2 and s["I-1+I-4:mikra"]["precision"] == 0.5
    assert s["I-1+I-4:mikra"]["weighted_precision"] == round(2 / 3, 4)
    assert m["summary"]["by_stratum"]["I-1:mikra"] == {"n": 1, "Y": 1, "N": 0, "unknown": 0}
    assert verify(tmp_path / "o1") == []
    bad = {"mikra": labels["mikra"] + [{"sample_id": sid, "instance_key": k7, "is_target_verb": "Y", "split": "validation"}]}
    with pytest.raises(IDN.IdentError):                                          # never another split
        IDN.supplement_effects(folders, w["repo"], w["lex"], git=GIT, labels=bad, gold_dir=gd, out=tmp_path / "o2")
    with pytest.raises(IDN.IdentError):                                          # the drawn-from candidate is required
        IDN.supplement_effects({"I-1": c1, "I-4": c4}, w["repo"], w["lex"], git=GIT, labels=labels, gold_dir=gd, out=tmp_path / "o3")
    sample(base + [{"item_id": "MIS1004", "instance_key": "mikra:d0:1:0|0|0", "split": "dev", "candidate": "I-1",
                    "gold_stratum": "A", "verb_key": "מלא.I", "weight": 1}])
    with pytest.raises(IDN.IdentError):                                          # R1 identifies it: not a new token
        IDN.supplement_effects(folders, w["repo"], w["lex"], git=GIT, labels=labels, gold_dir=gd, out=tmp_path / "o4")
    p = IDN._precision({"n": 5, "Y": 4, "N": 0, "unknown": 1})
    assert p["passes"] and p["passes_unknown_Y"] and p["passes_unknown_N"] and not p["bound_flip"]
    p = IDN._precision({"n": 4, "Y": 3, "N": 0, "unknown": 1})                   # 3/3 known; 3/4 = 0.75 if unknown = N
    assert p["passes"] and not p["passes_unknown_N"] and p["bound_flip"]


def test_ident_screen_tally_hash_checked_ids_equal_and_rule(tmp_path):
    from hebloc.loc import ident as IDN
    from hebloc.loc import silver as SV

    items_sha = "c1965bbc54" + "0" * 54
    d = tmp_path / "draws" / "mikra-screen-x"
    d.mkdir(parents=True)
    (d / "manifest.json").write_text(json.dumps({"kind": "screen", "corpus": "mikra", "items_sha256": items_sha,
                                                 "affected": {"צרר.S": ["צריך"], "גלל.S": ["x"]}}), encoding="utf-8")
    ids = [{"item_id": f"SC{i}", "instance_key": f"mikra:d0:{i}:0|0|0", "verb_key": "צרר.S|~form", "stratum": "צרר.S"} for i in range(5)]
    with open(d / "ids.csv", "w", encoding="utf-8", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["item_id", "instance_key", "verb_key", "stratum"])
        wr.writeheader()
        wr.writerows(ids)
    jid = SV.job_id("instances", "mikra", purpose="screen", ids_sha256=items_sha)
    fd = tmp_path / "final" / "other" / jid
    fd.mkdir(parents=True)
    sv = fd / f"{jid}_silver.csv"
    labs = ["Y", "Y", "Y", "N", ""]

    def write_silver(rows):
        with open(sv, "w", encoding="utf-8", newline="") as f:
            wr = csv.DictWriter(f, fieldnames=["item_id", "instance_key", "label_source", "is_target_verb", "member", "silver_status"])
            wr.writeheader()
            wr.writerows(rows)

    write_silver([{"item_id": r["item_id"], "instance_key": r["instance_key"], "label_source": "ai", "is_target_verb": v,
                   "member": "", "silver_status": "agreed"} for r, v in zip(ids, labs)])
    fz = tmp_path / "FROZEN_SILVER.json"
    with pytest.raises(IDN.IdentError):                                          # hash not recorded (SG2)
        IDN.screen_tally([d], git=GIT, final_dir=tmp_path / "final", frozen_path=fz.with_name("none.json"), out=tmp_path / "o0")
    fz.write_text(json.dumps({"jobs": {jid: {"placed": {sv.name: file_sha256(sv)}}}}), encoding="utf-8")
    m = IDN.screen_tally([d], git=GIT, final_dir=tmp_path / "final", frozen_path=fz, out=tmp_path / "o1")
    k = m["keys"]["צרר.S:mikra"]
    assert (k["n"], k["Y"], k["unknown"], k["applies"], k["applies_unknown_Y"], k["bound_flip"]) == (5, 3, 1, True, False, True)
    assert m["keys"]["גלל.S:mikra"]["n"] == 0 and m["keys"]["גלל.S:mikra"]["applies"] is None
    assert verify(tmp_path / "o1") == []
    write_silver([{"item_id": "SC9", "instance_key": "mikra:d0:9:0|0|0", "label_source": "ai", "is_target_verb": "Y",
                   "member": "", "silver_status": "agreed"}])
    fz.write_text(json.dumps({"jobs": {jid: {"placed": {sv.name: file_sha256(sv)}}}}), encoding="utf-8")
    with pytest.raises(IDN.IdentError):                                          # items differ from the draw
        IDN.screen_tally([d], git=GIT, final_dir=tmp_path / "final", frozen_path=fz, out=tmp_path / "o2")


def test_ident_decide_both_corpora_and_voters():
    from hebloc.loc import ident as IDN

    def prec(y, n_, u=0):
        return IDN._precision({"n": y + n_ + u, "Y": y, "N": n_, "unknown": u})

    supp = {"by_candidate": {"I-1:mikra": prec(2, 0), "I-1:modern": prec(2, 1),            # 0.67 in Modern: fails
                             "I-4:mikra": prec(9, 1), "I-4:modern": prec(8, 2)}}
    def key(e, c, n, y, u=0):
        return {f"{e}:{c}": {"entry": e, "corpus": c, "n": n, "Y": y, "N": n - y - u, "unknown": u,
                             "applies": None if not n else y <= 3, "applies_unknown_Y": None if not n else y + u <= 3}}
    scr = {**key("A.S", "mikra", 15, 1), **key("A.S", "modern", 15, 3),
           **key("B.S", "mikra", 15, 0), **key("B.S", "modern", 15, 9),
           **key("C.S", "mikra", 0, 0), **key("C.S", "modern", 15, 2, u=2),
           **key("D.S", "mikra", 0, 0), **key("D.S", "modern", 0, 0)}
    d = IDN.decide(supp, scr)
    assert not d["I-1"]["adopted"] and d["I-4"]["adopted"]
    assert d["i3_keys"] == ["A.S", "C.S"] and d["I-3"]["keys"]["D.S"]["no_voter"]
    assert d["adopted"] == ["I-3", "I-4"]
    assert any("C.S" in f for f in d["flags"])                                   # 2 + 2 unknown = 4 > 3: flagged
    d2 = IDN.decide({"by_candidate": {"I-1:mikra": prec(2, 0), "I-4:mikra": prec(1, 0), "I-4:modern": prec(1, 0)}}, {})
    assert not d2["I-1"]["adopted"] and any("I-1: no labelled item" in f for f in d2["flags"])   # no Modern item: cannot pass


# ============================================================================================ G4 (D-072)
def test_ident_freeze_byte_copy_registry_and_refusals(r2world, tmp_path):
    """D-072: the decided candidate is copied byte for byte next to R1, with a new manifest (no local paths); refused
    for another approval, another candidate, a tampered file, a lexicon that is not R1's, or a second freeze; the frozen
    folder is verified against the registry on every use."""
    from hebloc.loc import ident as IDN
    from hebloc.store.io import read_json

    w = r2world
    inv = _inv([("מילא", "מלא", 10), ("מילא", "מילא", 10), ("שלח", "שלח", 20)])
    m = IDN.build(["I-2"], w["lex"], inv, git=GIT, out_root=tmp_path / "ident", lexicon_path=tmp_path / "lex.yaml")
    src = tmp_path / "ident" / m["candidate_id"]
    cand = IDN.load(src)
    names = (IDN.LEXICON_NAME, IDN.FORMS_NAME, "changes.csv")
    reg = {"decision": "D-TEST", "candidate_id": m["candidate_id"],
           "candidate_manifest_sha256": file_sha256(src / "manifest.json"), "lexicon_version": "lexicon-v2",
           "forms_rule": cand.forms_meta["rule_version"], "i3_keys": [], "files": {n: file_sha256(src / n) for n in names},
           "lexicon_sha256": cand.sha256, "r1_lexicon_sha256": w["lex"].sha256}
    kw = {"git": GIT, "reg": reg, "root": tmp_path / "cfg", "r1_lexicon_path": tmp_path / "lex.yaml"}
    with pytest.raises(IDN.IdentError):
        IDN.frozen(reg, tmp_path / "cfg")                                       # not frozen yet
    with pytest.raises(IDN.IdentError):
        IDN.freeze(src, approval="D-OTHER", **kw)                               # another decision
    other = tmp_path / "other.yaml"
    other.write_bytes((tmp_path / "lex.yaml").read_bytes() + b"\n")
    with pytest.raises(IDN.IdentError):
        IDN.freeze(src, approval="D-TEST", **{**kw, "r1_lexicon_path": other})  # lexicon-v2 must be R1's bytes
    assert not (tmp_path / "cfg").exists() or not any((tmp_path / "cfg").iterdir())
    mf = IDN.freeze(src, approval="D-TEST", **kw)
    dest = IDN.frozen(reg, tmp_path / "cfg")
    assert all((dest / n).read_bytes() == (src / n).read_bytes() for n in names)
    assert IDN.load(dest).sha256 == cand.sha256 == mf["lexicon_sha256"] and verify(dest) == []
    man = (dest / "manifest.json").read_text(encoding="utf-8")
    assert str(tmp_path) not in man and str(tmp_path).replace("\\", "\\\\") not in man      # no local paths
    assert read_json(dest / "manifest.json")["source"]["candidate_manifest_sha256"] == reg["candidate_manifest_sha256"]
    with pytest.raises(IDN.IdentError):
        IDN.freeze(src, approval="D-TEST", **kw)                                # frozen once
    with open(dest / IDN.FORMS_NAME, "ab") as f:
        f.write(b"# edited\n")
    with pytest.raises(IDN.IdentError):
        IDN.frozen(reg, tmp_path / "cfg")                                       # verified on every use
    shutil.rmtree(tmp_path / "cfg")
    with open(src / "changes.csv", "ab") as f:
        f.write(b"x\n")
    with pytest.raises(IDN.IdentError):
        IDN.freeze(src, approval="D-TEST", **kw)                                # a tampered source
    assert not (tmp_path / "cfg" / m["candidate_id"]).exists()


def test_frozen_identification_is_r1_lexicon_plus_the_i3_rows():
    """D-072 (G4): the frozen folder matches its registry; lexicon-v2 = R1's lexicon bytes; R1 (the config) is unchanged;
    the forms differ from R1 by exactly the rows of changes.csv, all on the six I-3 keys."""
    from hebloc.loc import ident as IDN

    reg = IDN.FROZEN_IDENTIFICATION
    if not (IDN.frozen_folder() / "manifest.json").exists():
        pytest.skip("the identification is not frozen yet (G4)")
    folder = IDN.frozen()
    assert (folder / IDN.LEXICON_NAME).read_bytes() == L.LEXICON_PATH.read_bytes()
    r1, fz = L.load(), IDN.load(folder)
    assert r1.sha256 == reg["r1_lexicon_sha256"] and fz.sha256 == reg["lexicon_sha256"]
    assert fz.forms_meta["rule_version"] == "forms-v3" == reg["forms_rule"] and not L.forms_stale(fz, folder / IDN.LEXICON_NAME)
    assert verify(folder) == []
    got = [(r["entry"], r["host"], r["change"], r["r1"], r["candidate"])
           for r in IDN.changes(r1, fz, pa.table({"host": [], "n": [], "corpus": []}))]
    with open(folder / "changes.csv", encoding="utf-8-sig", newline="") as f:
        want = [(r["entry"], r["host"], r["change"], r["r1"], r["candidate"]) for r in csv.DictReader(f)]
    assert sorted(got) == sorted(want) and len(want) == 10
    assert sorted({e for e, *_ in want}) == sorted(reg["i3_keys"])


# ============================================================================================ G6 (D-075)
def _bw(w, cons, sp="subs", lex=None, vs=None):
    """A BHSA word dict as ``pilot.bhsa.ortho_groups`` reads it (one word per orthographic word)."""
    return {"w": w, "g_cons_utf8": cons, "qere_utf8": None, "trailer_utf8": " ", "qere_trailer_utf8": None,
            "sp": sp, "language": "Hebrew", "lex_utf8": lex, "vs": vs}


def _dt(sid, w, surface, upos, lemma):
    return {"sent_id": sid, "piece_idx": 0, "word_idx": w, "sent_word_idx": w, "ws_idx": w, "surface": surface,
            "upos": upos, "lemma": lemma, "lemma_blank": False, "host": surface, "prefix": None}


def test_bhsa_override_rule(r2world):
    from hebloc.loc import bhsa_ident as BI

    lex = r2world["lex"]
    truth_ix, mapped = BI.truth_index(lex, {"שלח.S": {"שלח"}, "שלח.I": {"שלח"}, "מלא.I": {"מלא"}})
    assert mapped == {"שלח.S", "שלח.I", "מלא.I"} and truth_ix[("שלח", "piel")] == {"שלח.I"}
    fz = lambda m, k=None: {"verb_key": k or "|".join(m), "members": m, "tilde": [], "match_method": "lemma", "voice": "active"}
    toks = {"s1": [_dt("s1", 0, "שלח", "VERB", "שלח"), _dt("s1", 1, "ספר", "NOUN", "ספר")],      # rekeyed by BHSA
            "s2": [_dt("s2", 0, "ימלא", "NOUN", "ימלא"), _dt("s2", 1, "מים", "NOUN", "מים")],      # non-VERB added
            "s3": [_dt("s3", 0, "שלח", "VERB", "שלח"), _dt("s3", 1, "יד", "NOUN", "יד")],          # BHSA: not a verb
            "s4": [_dt("s4", 0, "שלח", "VERB", "שלח"), _dt("s4", 1, "ספר", "NOUN", "ספר")],        # verse not aligned
            "s5": [_dt("s5", 0, "רץ", "VERB", "רץ"), _dt("s5", 1, "ספר", "NOUN", "ספר")]}          # unmapped entry kept
    frozen = {("s1", 0, 0): fz(["שלח.I", "שלח.S"]), ("s3", 0, 0): fz(["שלח.S"]), ("s4", 0, 0): fz(["שלח.S"]),
              ("s5", 0, 0): fz(["רוץ.S"])}
    words = {"s1": [_bw(1, "שלח", "verb", "שלח", "piel"), _bw(2, "ספר")],
             "s2": [_bw(1, "ימלא", "verb", "מלא", "pual"), _bw(2, "מים")],
             "s3": [_bw(1, "שלח", "subs", "שלח"), _bw(2, "יד")],
             "s4": [_bw(1, "אבג"), _bw(2, "דהו"), _bw(3, "זחט")],
             "s5": [_bw(1, "רץ", "verb", "רוץ", "qal"), _bw(2, "ספר")]}
    rows, c = BI.override_rows(toks, frozen, words, truth_ix, mapped, BI.lemma_voices(lex))
    by = {(r["sent_id"], r["word_idx"]): r for r in rows}
    assert by[("s1", 0)]["verb_key"] == "שלח.I" and by[("s1", 0)]["origin"] == "bhsa" and by[("s1", 0)]["voice"] == "active"
    assert by[("s2", 0)]["verb_key"] == "מלא.I" and by[("s2", 0)]["voice"] == "passive"     # by the BHSA stem
    assert ("s3", 0) not in by                                                              # dropped: BHSA says no verb
    assert by[("s4", 0)]["origin"] == "frozen:verse_not_aligned"
    assert by[("s5", 0)]["origin"] == "frozen:unmapped_entries"
    assert c["bhsa_rekeyed"] == 1 and c["added_non_verb"] == 1 and c["dropped_not_true"] == 1
    assert c["verses_not_aligned"] == 1 and c["rows"] == 4
    assert rows == sorted(rows, key=lambda r: (r["sent_id"], r["piece_idx"], r["word_idx"]))


def _override_folder(w, rows, lex_sha) -> Path:
    from hebloc.loc import bhsa_ident as BI
    from hebloc.loc.manifest import write_manifest

    d = w["tmp"] / "ovr"
    d.mkdir()
    pq.write_table(pa.Table.from_pylist(rows, schema=BI.OVERRIDE_SCHEMA), d / BI.OVERRIDE_FILE)
    write_manifest(d, what="test override", git=GIT, source=None, extra={"override_id": "t", "lexicon_sha256": lex_sha})
    return d


def test_extract_with_bhsa_override_and_deterministic_classes(r2world):
    from hebloc.loc import bhsa_ident as BI

    w = r2world
    umap = U.UnitMap.load(w["umap_path"], allow_unaudited=True)
    o = lambda u, wi, k: {"sent_id": f"mikra:d0:{u}:0", "piece_idx": 0, "word_idx": wi, "verb_key": k, "members": k.split("|"),
                          "tilde": [], "match_method": "bhsa", "voice": "active", "origin": "bhsa"}
    # שלח (unit 2) rekeyed to שלח.S; a NOUN token (unit 1, המיכל) taken; יש + צריך (units 6, 7) as one key: two function classes
    ovr = _override_folder(w, [o(1, 2, "מלא.I"), o(2, 0, "שלח.S"), o(6, 0, "מלא.I"), o(7, 0, "מלא.I")], w["lex"].sha256)
    base = _extract(w, w["repo"], "lexicon", "base")
    m = X.extract("mikra", w["repo"], w["lex"], umap, w["flist"], mode="lexicon", git=GIT, out_root=w["tmp"] / "b",
                  progress=False, ident_override=ovr)
    assert "-bhsa-" in m["output_id"] and m["output_id"] != base["output_id"]
    assert base["output_id"] == X.output_id("mikra", "lexicon", w["lex"], umap, w["flist"], None)   # default ids unchanged
    inst = {r["instance_id"]: r for r in _table(_folder(w, "b", m), "instances")}
    assert set(inst) == {"mikra:d0:1:0|0|2", "mikra:d0:2:0|0|0", "mikra:d0:6:0|0|0", "mikra:d0:7:0|0|0"}
    assert inst["mikra:d0:1:0|0|2"]["upos"] == "NOUN" and inst["mikra:d0:2:0|0|0"]["verb_key"] == "שלח.S"
    with pytest.raises(X.ExtractError):
        X.extract("modern", w["repo"], w["lex"], umap, w["flist"], mode="lexicon", git=GIT, out_root=w["tmp"] / "m",
                  progress=False, ident_override=ovr)
    # classes: function_class of a key with two function classes is deterministic (sorted, '|'), and compare() runs
    folder, bfolder = _folder(w, "base", base), _folder(w, "b", m)
    for f in (folder, bfolder):
        R.resolve(f, "R0", w["lex"], R.load_config(), git=GIT, noun_types_path=w["types"], progress=False)
        C.classify(f, "R0", w["lex"], R.load_config(), git=GIT, progress=False)
    prof = [r for r in pq.read_table(bfolder / "classes-R0" / "verb_profiles.parquet").to_pylist() if r["verb_key"] == "מלא.I"]
    assert prof and all(r["function_class"] == "EXISTENTIAL|MODAL_IMPERSONAL" for r in prof if r["view"] == "full")
    s = BI.compare(folder, bfolder, "R0", git=GIT)
    assert {"frozen", "bhsa", "class_changed", "verdict_changed", "conclusion_changes"} <= set(s)
    assert (bfolder / "compare-R0" / "comparison.csv").exists() and verify(bfolder / "compare-R0") == []


# ============================================================================================ D-076 (diagnosis)
def test_diagnose_reads_dev_only_and_do_rule():
    from hebloc.loc import diagnose as DG

    for split in ("validation", "test"):
        with pytest.raises(DG.DiagnoseError):
            DG.read_dev("mikra", split)                                     # never validation / test labels
    info = {"do_idx": {"3"}, "subj_idx": {"5"}, "suffix": True, "pp_idx": set()}
    assert DG.do_hit("3", info) == (True, True)
    assert DG.do_hit("5", info) == (False, True)                            # passive subject index: the scorer's artefact
    assert DG.do_hit("subject", info) == (True, True) and DG.do_hit("suffix", info) == (True, True)
    assert DG.do_hit("7", info) == (False, False) and DG.do_hit("3", None) == (False, False)
    assert DG._frame_class("INSUFFICIENT_EVIDENCE") == "NO_STRONG_EVIDENCE" and DG._frame_class("A/B") == "A/B"


def test_diagnose_views_reproduce_primary_identity_and_bootstrap_is_deterministic(r2world):
    from hebloc.loc import diagnose as DG

    w = r2world
    m = _extract(w, w["repo"], "lexicon", "base")
    folder = _folder(w, "base", m)
    R.resolve(folder, "R0", w["lex"], R.load_config(), git=GIT, noun_types_path=w["types"], progress=False)
    C.classify(folder, "R0", w["lex"], R.load_config(), git=GIT, progress=False)
    con = DG._views(folder, "R0")
    rows, summ = DG.identity_views(con)
    assert summ["m1_reproduces_primary"] and summ["m1_mismatches"] == []
    assert all(r["m2"] in ("IDENTITY_ATTESTED", "COUNTEREXAMPLE", "NOT_TESTABLE") for r in rows)
    crow, csum = DG.class_views(con)
    assert csum["keys"] == len(crow) and all(r["class_strong"] in ("A", "B", "A/B", "NO_STRONG_EVIDENCE") for r in crow)
    prof = DG.extract_profile(con)
    assert prof["decided_AB"] >= prof["decided_by_weak_rules"]
    items = [{"item_id": f"i{n}", "cap_key": f"k{n % 4}", "abstained": False, "gold_frame": g, "outcome": o}
             for n, (g, o) in enumerate([("A", "A"), ("B", "UNDETERMINED"), ("A", "B"), ("B", "B"), ("A", "A"), ("B", "A")] * 3)]
    assert DG.clustered_f1(items) == DG.clustered_f1(items) and DG.clustered_f1(items)["clusters"] == 4


# ============================================================================================ D3b (D-077): extract-r2.1
from hebloc.loc import bhsa_morph as BM  # noqa: E402
from hebloc.loc import morph as MO  # noqa: E402

#: sha256 of morph.forms() over every root of the R1 and the frozen (G4) lexicons x 3 templates x {(), ("inf_n",)},
#: recorded BEFORE the D3b refactor (forms() = the union of analyses(); identification bytes unchanged)
FORMS_GOLDEN = "908386f545b0b00b7b50aee04346c00d6f2ecc2122ba9e26bd36f876ff004810"


def _forms_golden(roots) -> str:
    import hashlib

    h = hashlib.sha256()
    for root in sorted(roots):
        for t in ("Simple", "Intensive", "Causative"):
            for ex in ((), ("inf_n",)):
                try:
                    fs = sorted(MO.forms(root, t, exclude_kinds=ex))
                except ValueError:
                    fs = ["<ValueError>"]
                h.update(f"{root}|{t}|{','.join(ex)}|{'|'.join(fs)}\n".encode())
    return h.hexdigest()


def test_d3b_forms_unchanged_and_union_of_analyses():
    from hebloc.loc import ident as IDN

    r1 = L.load()
    fz = IDN.load(IDN.resolve_folder("frozen"))
    roots = {e.root for e in r1.entries} | {e.root for e in fz.entries}
    assert _forms_golden(roots) == FORMS_GOLDEN
    for e in r1.entries:
        assert set(MO.analyses(e.root, e.template)) == MO.forms(e.root, e.template)


@pytest.mark.parametrize("members,host,want", [
    ([("שלח", "Simple")], "ישלחהו", ("Gender=Masc|Number=Sing|Person=3", None)),
    ([("שלח", "Simple")], "ישלחני", ("Number=Sing|Person=1", None)),
    ([("בוא", "Causative")], "יביאום", ("Gender=Masc|Number=Plur|Person=3", None)),
    ([("שלח", "Simple")], "ישלחך", ("Number=Sing|Person=2", None)),
    ([("שלח", "Simple")], "שלחו", (None, None)),                 # perf 3pl or perf 3ms + ו: ambiguous
    ([("שלח", "Simple")], "לשלחו", (None, None)),                # infinitive + suffix: excluded
    ([("שלח", "Simple")], "שלחני", (None, None)),                # perf + suffix, but also infinitive + suffix
    ([("שלח", "Simple")], "תשלחנה", (None, None)),               # impf 3fp or impf + נה
    ([("שלח", "Simple")], "נשלחתי", (None, "passive")),
    ([("שלח", "Simple")], "נשלח", (None, None)),                 # nifal or impf 1p
    ([("הלך", "Intensive")], "התהלכתי", (None, "middle")),
    ([("שלח", "Simple"), ("שלח", "Intensive")], "ישלחהו", ("Gender=Masc|Number=Sing|Person=3", None)),
    ([("שלח", "Simple"), ("קום", "Causative")], "ישלחהו", (None, None)),   # a member without an analysis: no decision
    ([("שלח", "Simple")], None, (None, None)),
])
def test_d3b_decide(members, host, want):
    assert MO.decide(members, host) == want


LEX21_YAML = """
meta: {methodology: S56-v1, stated_counts: {A: 1, B: 1}, discrepancies: []}
entries:
- {id: שלח.S, root: שלח, template: Simple, citation: שלח, gloss: send, class: A, status: core, putting_removal: UNKNOWN,
   dicta_lemmas: [{lemma: שלח, voice: active}]}
- {id: הלך.I, root: הלך, template: Intensive, citation: הילך, gloss: walk, class: B, status: core, putting_removal: UNKNOWN,
   dicta_lemmas: [{lemma: התהלך, voice: active}]}
"""
FORMS21_YAML = "meta: {lexicon_file_sha256: null}\nforms: {}\n"


def _sentences21() -> list:
    P = {"prefix": "ה", "prefix_upos": ["DET"]}
    return [
        # 1 וישלחהו אל העיר: no Dicta suffix -> S1 adds a DO suffix (3ms)
        [("וישלחהו", "שלח", "VERB", -1, "root", {"prefix": "ו", "prefix_upos": ["CCONJ"]}),
         ("אל", "אל", "ADP", 2, "case", {}), ("העיר", "עיר", "NOUN", 0, "obl", P)],
        # 2 ישלחהו את הספר: a noun DO exists -> no S1
        [("ישלחהו", "שלח", "VERB", -1, "root", {}), ("את", "את", "ADP", 2, "case:acc", {}), ("הספר", "ספר", "NOUN", 0, "obj", P)],
        # 3 ישלחני: Dicta's own suffix -> do_source dicta
        [("ישלחני", "שלח", "VERB", -1, "root", {"suffix": "PRON", "suffix_feats": "Number=Sing|Person=1"})],
        # 4 נשלחתי מן העיר (lemma voice active): S2 -> passive; no longer a lone-MIN partitive candidate
        [("נשלחתי", "שלח", "VERB", -1, "root", {}), ("מן", "מן", "ADP", 2, "case", {}), ("העיר", "עיר", "NOUN", 0, "obl", P)],
        # 5 האיש התהלכתי: S2 -> middle, so the subject becomes a PASSIVE_SUBJ
        [("האיש", "איש", "NOUN", 1, "nsubj", P), ("התהלכתי", "התהלך", "VERB", -1, "root", {})],
        # 6 ושלחו מן הבית: perf / imp ambiguity -> no S1; stays a lone-MIN complement
        [("ושלחו", "שלח", "VERB", -1, "root", {"prefix": "ו", "prefix_upos": ["CCONJ"]}),
         ("מן", "מן", "ADP", 2, "case", {}), ("הבית", "בית", "NOUN", 0, "obl", P)],
    ]


@pytest.fixture()
def r21world(tmp_path, monkeypatch):
    monkeypatch.setattr(G, "FROZEN_SAMPLES", {})
    return _build_world(tmp_path, _sentences21(), LEX21_YAML, FORMS21_YAML)


def _x21(w, sub, **kw):
    umap = U.UnitMap.load(w["umap_path"], allow_unaudited=True)
    m = X.extract("mikra", w["repo"], w["lex"], umap, w["flist"], mode="lexicon", git=GIT, out_root=w["tmp"] / sub,
                  progress=False, **kw)
    f = w["tmp"] / sub / "mikra" / m["output_id"]
    return m, {r["instance_id"]: r for r in _table(f, "instances")}, _table(f, "arguments")


def _iid(u, w):
    return f"mikra:d0:{u}:0|0|{w}"


def test_d3b_extract_r21_s1_s2(r21world):
    m0, i0, a0 = _x21(r21world, "r20")
    m1, i1, a1 = _x21(r21world, "r21", version="r2.1")
    assert m0["extract_version"] == "extract-r2.0" and "components" not in m0 and "-r21-" not in m0["output_id"]
    assert m1["extract_version"] == "extract-r2.1" and "-r21-" in m1["output_id"] and m1["components"]["applied"]
    assert "do_source" not in next(iter(i0.values())) and "do_source" not in a0[0]
    # S1
    s = i1[_iid(1, 0)]
    assert (s["do_kind"], s["do_source"], s["has_do"]) == ("suffix", "morph", True) and i0[_iid(1, 0)]["do_kind"] == "none"
    sa = [a for a in a1 if a["instance_id"] == _iid(1, 0) and a["slot"] == "DO"]
    assert len(sa) == 1 and sa[0]["do_source"] == "morph" and sa[0]["pron_feats"] == "Gender=Masc|Number=Sing|Person=3"
    assert i1[_iid(2, 0)]["do_kind"] == "noun" and i1[_iid(2, 0)]["do_source"] == "dicta"
    assert not [a for a in a1 if a["instance_id"] == _iid(2, 0) and a["do_kind"] == "suffix"]
    assert i1[_iid(3, 0)]["do_source"] == "dicta" and i1[_iid(3, 0)]["do_kind"] == "suffix"
    # S2
    p = i1[_iid(4, 0)]
    assert (p["voice"], p["voice_source"]) == ("passive", "morph") and i0[_iid(4, 0)]["voice"] == "active"
    assert i0[_iid(4, 0)]["lone_min_complement"] and "partitive_candidate" in i0[_iid(4, 0)]["flags"]
    assert not p["lone_min_complement"] and "partitive_candidate" not in p["flags"]
    mid = i1[_iid(5, 1)]
    assert (mid["voice"], mid["do_kind"], mid["do_source"]) == ("middle", "passive_subject", "dicta")
    assert i0[_iid(5, 1)]["do_kind"] == "none"
    # untouched
    assert i1[_iid(6, 0)]["do_kind"] == "none" and i1[_iid(6, 0)]["lone_min_complement"]
    assert i1[_iid(6, 0)]["voice_source"] == "lemma" and i1[_iid(6, 0)]["do_source"] is None
    for iid in (_iid(3, 0), _iid(6, 0)):
        assert {k: v for k, v in i1[iid].items() if k in i0[iid]} == i0[iid]
    assert m1["counts"]["morph"]["s1_do_added"] == 1 and m1["counts"]["morph"]["s2_voice_morph"] == 2


def test_d3b_extract_r21_switches_and_scope(r21world, monkeypatch):
    _, i, _ = _x21(r21world, "off", version="r2.1", s1=False, s2_scope="off")
    assert all(r["do_source"] != "morph" and r["voice_source"] != "morph" for r in i.values())
    _, i, _ = _x21(r21world, "um", version="r2.1", s2_scope="unknown_mixed")
    assert i[_iid(4, 0)]["voice"] == "active" and i[_iid(1, 0)]["do_source"] == "morph"   # lemma voice active: out of scope
    with pytest.raises(X.ExtractError):
        _x21(r21world, "bad", s2_scope="off")                                              # switches are r2.1 options
    with pytest.raises(X.ExtractError):
        _x21(r21world, "bad2", version="r2.1", s2_scope="some")
    # not a MORPH corpus (Ori, D3b: Mikra only): the r2.0 rows, plus the source columns
    monkeypatch.setattr(X, "MORPH_CORPORA", ())
    m0, i0, a0 = _x21(r21world, "r20")
    m, i, a = _x21(r21world, "nomorph", version="r2.1")
    assert not m["components"]["applied"] and m["counts"]["morph"]["s1_do_added"] == 0
    for iid, r in i0.items():
        assert {k: v for k, v in i[iid].items() if k in r} == r
    assert [{k: v for k, v in x.items() if k != "do_source"} for x in a] == a0


def test_d3b_r20_output_id_unchanged(r21world):
    import hashlib

    umap = U.UnitMap.load(r21world["umap_path"], allow_unaudited=True)
    lex, fl = r21world["lex"], r21world["flist"]
    key = "|".join(["extract-r2.0", "mikra", "lexicon", lex.sha256, str(umap.sha256), str(umap.audit.get("status")),
                    str(umap.allow_unaudited), str(fl.sha256), ""])
    base = X.output_id("mikra", "lexicon", lex, umap, fl, None)
    assert base == f"mikra-lexicon-{hashlib.sha256(key.encode()).hexdigest()[:10]}"
    assert X.output_id("mikra", "lexicon", lex, umap, fl, None, comps=X.components()) != base
    assert X.output_id("mikra", "lexicon", lex, umap, fl, None, comps=X.components(s1=False)) != \
        X.output_id("mikra", "lexicon", lex, umap, fl, None, comps=X.components())


def test_d3b_extract_r21_deterministic(r21world):
    _, i1, a1 = _x21(r21world, "d1", version="r2.1")
    _, i2, a2 = _x21(r21world, "d2", version="r2.1")
    assert i1 == i2 and a1 == a2


def _bm_row(**kw):
    r = {"dicta_suffix": False, "s1": False, "s2_voice": None, "ident_voice": "active", "final_voice": "active",
         "t_suffix": False, "t_voice": "active"}
    r.update(kw)
    return r


def test_d3b_bhsa_morph_truth_tally_decide():
    v = {"language": "Hebrew", "sp": "verb", "prs": "W", "vt": "wayq", "vs": "qal"}
    assert BM.suffix_truth(v) and not BM.suffix_truth({**v, "prs": "absent"}) and not BM.suffix_truth({**v, "vt": "infc"})
    assert not BM.suffix_truth({**v, "sp": "subs"}) and BM.voice_truth({**v, "vs": "nif"}) == "passive"
    assert BM.voice_truth({**v, "vs": "hit"}) == "middle" and BM.voice_truth({**v, "sp": "subs"}) is None
    rows = ([_bm_row(s1=True, t_suffix=True)] * 19 + [_bm_row(s1=True)] + [_bm_row(dicta_suffix=True, t_suffix=True)] * 2
            + [_bm_row(s2_voice="passive", t_voice="passive", final_voice="passive")] * 9
            + [_bm_row(s2_voice="passive", final_voice="passive")]
            + [_bm_row(s2_voice="passive", ident_voice="unknown", t_voice="passive", final_voice="passive")] * 5)
    m = BM.tally(rows)
    assert m["suffix"]["s1"] == {"n_flagged": 20, "n_correct": 19, "n_true": 21, "precision": 0.95, "recall": 0.9048}
    assert m["voice"]["s2_active_subset"]["precision"] == 0.9 and m["voice"]["s2_all"]["n"] == 15
    d = BM.decide(m)
    assert d["s1"]["on"] and d["extract_r21_flags"] == {"s1": True, "s2_scope": "all"}
    # active subset below 0.90 -> the pre-registered fallback scope; that scope's precision decides
    rows2 = rows + [_bm_row(s2_voice="passive", final_voice="passive")]
    d2 = BM.decide(BM.tally(rows2))
    assert d2["s2"]["fallback_to_unknown_mixed"] and d2["extract_r21_flags"]["s2_scope"] == "unknown_mixed"
    rows3 = [r for r in rows2 if r["ident_voice"] != "unknown"] + [_bm_row(s2_voice="middle", ident_voice="mixed", t_voice="passive")]
    d3 = BM.decide(BM.tally(rows3 + [_bm_row(s1=True)]))
    assert d3["extract_r21_flags"] == {"s1": False, "s2_scope": "off"}
    assert BM.decide(BM.tally([]))["extract_r21_flags"] == {"s1": False, "s2_scope": "off"}   # no evidence: off


def test_d3b_bhsa_morph_refuses_wrong_input(r21world):
    m, _, _ = _x21(r21world, "r20")
    with pytest.raises(BM.BhsaMorphError):
        BM._check_input(r21world["tmp"] / "r20" / "mikra" / m["output_id"], r21world["lex"])
    m, _, _ = _x21(r21world, "um", version="r2.1", s2_scope="unknown_mixed")
    with pytest.raises(BM.BhsaMorphError):
        BM._check_input(r21world["tmp"] / "um" / "mikra" / m["output_id"], r21world["lex"])
    m, _, _ = _x21(r21world, "ok", version="r2.1")
    assert BM._check_input(r21world["tmp"] / "ok" / "mikra" / m["output_id"], r21world["lex"])["corpus"] == "mikra"


def test_d3b_score_do_hit_corrected():
    assert S.do_hit_corrected("5", False, {"5"}) and not S.do_hit_corrected("5", False, {"4"})
    assert S.do_hit_corrected("suffix", True, set()) and not S.do_hit_corrected("subject", False, {"5"})


# ============================================================================================ D3c (D-077): noun types v2
def _noun_job(root: Path, corpus: str, rows: list[tuple[str, str, str]]) -> Path:
    """A frozen SILVER noun job folder (FROZEN.json + qc.json + final CSV), rows = (lemma, type, silver_status)."""
    jf = root / f"noun-{corpus}-rX"
    (jf / "final").mkdir(parents=True)
    qc = f"q-{corpus}"
    p = jf / "final" / f"noun_types_{corpus}.csv"
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["lemma", "type", "corpus_source", "proposed_by", "reviewed_by", "review_mode", "silver_status", "note"])
        for lem, t, s in rows:
            w.writerow([lem, t, corpus, "claude_code", f"auto-qc:{qc}", "automated", s, f"A={t}; B={t}"])
    (jf / "qc.json").write_text(json.dumps({"qc_id": qc, "stops": []}), encoding="utf-8")
    (jf / "FROZEN.json").write_text(json.dumps({"job_id": jf.name, "files": {f"final/{p.name}": file_sha256(p)}}),
                                    encoding="utf-8")
    return jf


@pytest.fixture()
def noun_jobs(tmp_path):
    return [_noun_job(tmp_path, "c1", [("a", "LOCATION", "agreed"), ("b", "LOCATION", "agreed"), ("c", "ANIMATE", "agreed"),
                                       ("d", "LOCATION", "agreed")]),
            _noun_job(tmp_path, "c2", [("a", "UNCLEAR", "abstained"), ("b", "LOCATUM", "agreed"), ("c", "UNCLEAR", "agreed"),
                                       ("d", "UNCLEAR", "agreed")]),
            _noun_job(tmp_path, "c3", [("c", "ANIMATE", "agreed"), ("d", "LOCATUM", "agreed"), ("e", "LOCATUM", "agreed")])]


def test_d3c_build_rule_v1_equals_the_o3_merge(noun_jobs, tmp_path):
    from hebloc.loc import nouns as N

    seq = tmp_path / "seq.yaml"
    for jf in noun_jobs:
        assert N.merge(N._job_final(jf), seq, automated=jf)["ok"]
    r = N.build_types(noun_jobs, tmp_path / "v1.yaml", rule="v1")
    assert (tmp_path / "v1.yaml").read_bytes() == seq.read_bytes()
    assert r["cross_corpus_conflicts"] == 4 and r["type_over_unclear"] == 0


def test_d3c_conflict_rule_v2(noun_jobs, tmp_path):
    from hebloc.loc import nouns as N

    r = N.build_types(noun_jobs, tmp_path / "v2.yaml", rule="v2")
    t = N.load_types(tmp_path / "v2.yaml")
    assert t["a"]["type"] == "LOCATION" and t["a"]["silver_status"] == N.V2_STATUS       # type vs abstained -> type
    assert t["c"]["type"] == "ANIMATE" and t["c"]["corpus_source"] == "c1; c2; c3"       # type vs UNCLEAR -> type
    assert t["b"]["type"] == "UNCLEAR" and t["b"]["silver_status"] == "cross_corpus_conflict"   # two types -> UNCLEAR
    assert t["d"]["type"] == "UNCLEAR" and t["d"]["silver_status"] == "cross_corpus_conflict"
    assert t["e"]["type"] == "LOCATUM" and t["e"]["silver_status"] == "agreed"
    assert r["type_over_unclear_lemmas"] == ["a", "c"] and r["cross_corpus_conflicts"] == 2
    assert N.build_types(noun_jobs, tmp_path / "v2b.yaml", rule="v2")["sha256"] == r["sha256"]   # deterministic


def test_d3c_build_refuses_frozen_v1_and_unfrozen_inputs(noun_jobs, tmp_path):
    from hebloc.loc import nouns as N

    with pytest.raises(N.NounsError, match="frozen noun-type file"):
        N.build_types(noun_jobs, N.NOUN_TYPES_PATH, rule="v2")
    with pytest.raises(N.NounsError, match="rule"):
        N.build_types(noun_jobs, tmp_path / "x.yaml", rule="v3")
    p = N._job_final(noun_jobs[0])
    p.write_text(p.read_text(encoding="utf-8-sig") + "z,LOCATION,c1,claude_code,auto-qc:q-c1,automated,agreed,x\n",
                 encoding="utf-8-sig")
    with pytest.raises(N.NounsError, match="not the frozen final file"):
        N.build_types(noun_jobs, tmp_path / "x.yaml", rule="v2")


def test_d3c_noun_type_registry(tmp_path):
    from hebloc.loc import nouns as N

    assert N.types_file("v1") == N.NOUN_TYPES_PATH                    # the frozen v1 (O3) matches its registered sha
    assert N.types_file("v2") == N.NOUN_TYPES_V2_PATH                 # the approved v2 (D3c) matches its registered sha
    f = tmp_path / "nt.yaml"
    f.write_text("nouns: []\n", encoding="utf-8")
    reg = {"v2": {"path": f, "decision": "t", "sha256": None}}
    with pytest.raises(N.NounsError, match="not registered"):
        N.types_file("v2", reg)
    reg["v2"]["sha256"] = file_sha256(f)
    assert N.types_file("v2", reg) == f
    f.write_text("nouns: [x]\n", encoding="utf-8")
    with pytest.raises(N.NounsError, match="differs"):
        N.types_file("v2", reg)
    with pytest.raises(N.NounsError, match="must be one of"):
        N.types_file("v9", reg)
    assert R.roles_dirname("R0") == "roles-R0" and R.roles_dirname("R0", "v1") == "roles-R0"
    assert R.roles_dirname("R0", "v2") == "roles-R0.ntv2"


def test_d3c_list_nouns_r3(r21world):
    from hebloc.loc import nouns as N
    from hebloc.loc.silver import BLIND_COLUMNS, job_id

    m, inst, args = _x21(r21world, "off", version="r2.1", s1=False, s2_scope="off")
    folder = r21world["tmp"] / "off" / "mikra" / m["output_id"]
    v1 = r21world["tmp"] / "v1.yaml"
    v1.write_text("nouns:\n- {lemma: ספר, type: LOCATUM}\n", encoding="utf-8")
    lm = N.list_nouns_r3(folder, out_root=r21world["tmp"] / "nouns", git=GIT, v1_path=v1)
    assert lm["list_version"] == "nouns-r3" and lm["list_id"].startswith("mikra-nouns-r3-")
    assert job_id("noun", "mikra", list_version=lm["list_version"]) == "noun-mikra-r3"
    expect: dict[str, int] = {}
    for a in args:
        i = inst[a["instance_id"]]
        if (i["in_full_view"] and i["in_lexicon"] and a["head_upos"] in ("NOUN", "PROPN")
                and a["slot"] in ("DO", "PASSIVE_SUBJ", "PP") and a["head_lemma"] != "ספר"):
            expect[a["head_lemma"]] = expect.get(a["head_lemma"], 0) + 1
    out = r21world["tmp"] / "nouns" / "mikra" / lm["list_id"]
    with open(out / "nouns_to_label.csv", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert expect and {r["lemma"]: int(r["n"]) for r in rows} == expect      # v1 lemmas excluded; one row per lemma
    assert set(BLIND_COLUMNS["noun"][1:]) <= set(rows[0]) and lm["n_typed_in_v1"] == 1
    assert lm["coverage_of_untyped"] == 1.0 and not verify(out)
    m1, _, _ = _x21(r21world, "on", version="r2.1")                         # S1 on: not the pre-registered config
    with pytest.raises(N.NounsError, match="pre-registered"):
        N.list_nouns_r3(r21world["tmp"] / "on" / "mikra" / m1["output_id"], out_root=r21world["tmp"] / "n2", git=GIT, v1_path=v1)
    m0, _, _ = _x21(r21world, "r20")
    with pytest.raises(N.NounsError, match="extract-r2.1"):
        N.list_nouns_r3(r21world["tmp"] / "r20" / "mikra" / m0["output_id"], out_root=r21world["tmp"] / "n3", git=GIT, v1_path=v1)


def test_d3c_r3_coverage_cut():
    from hebloc.loc import nouns as N

    assert N.CUT_R3["mikra"] == {"min_n": 1, "max_rows": 2000}
    assert all(N.CUT_R3[c] == {"coverage": 0.95, "max_rows": 2000} for c in ("hazal", "medieval", "haskala", "modern"))


def test_d3c_resolve_refuses_unregistered_or_changed_v2(r21world, monkeypatch):
    from hebloc.loc import nouns as N

    m, _, _ = _x21(r21world, "off", version="r2.1", s1=False, s2_scope="off")
    folder = r21world["tmp"] / "off" / "mikra" / m["output_id"]
    monkeypatch.setitem(N.NOUN_TYPE_VERSIONS, "v2", {**N.NOUN_TYPE_VERSIONS["v2"], "sha256": None})
    with pytest.raises(R.ResolveError, match="not registered"):
        R.resolve(folder, "R0", r21world["lex"], R.load_config(), git=GIT, progress=False, noun_types="v2")
    monkeypatch.setitem(N.NOUN_TYPE_VERSIONS, "v2", {**N.NOUN_TYPE_VERSIONS["v2"], "sha256": "0" * 64})
    with pytest.raises(R.ResolveError, match="differs"):
        R.resolve(folder, "R0", r21world["lex"], R.load_config(), git=GIT, progress=False, noun_types="v2")
    assert not (folder / "roles-R0.ntv2").exists()


# ============================================================================================ D3d (D-077): resolver / classify r2.1
#: sha256 of the r2.0 decision / typing SQL, recorded before D3d (the r2.0 byte-regression, with the real-data check)
R20_DECIDE_SHA = {"R0": "3b0bfdb731c742124d95a08af71c784c5abbf17349c297b95f4506e761946d07",
                  "R1": "2c383b17b13ffd112b6c9d043d30ab1f1321dcbfe02c1a72cea2b77484f037bf",
                  "R2": "347b7e803a82d4ce627a2bb693623ffd2d13850a72dd340a1aa1a6256eaa2caf"}
R20_TYPES_SHA = {"R0": "a61c63f35ab3dfdd75eaec5e77fd290a8225f296b95396e2650bef829e9871e4",
                 "R1": "fae01a65b8f922401766819f6775f19eb0df0b043923e0dd0ac442ecce561b9b",
                 "R2": "892cd69b6ea83fe9521517abfc6da16820c36ea3dbbd7cb413eb15285a0188cb"}
_DET = {"prefix": "ה", "prefix_upos": ["DET"]}


def _d3d_sentences() -> list[list[tuple]]:
    """One rule per unit (1..14). Types: מיכל / עיר / בית LOCATION, מים / ספר / דם LOCATUM, איש ANIMATE; כסף, זהב untyped."""
    V = lambda f, l: (f, l, "VERB", -1, "root", {})  # noqa: E731
    ACC = lambda h: ("את", "את", "ADP", h, "case:acc", {})  # noqa: E731
    return [
        [V("מילא", "מילא"), ACC(2), ("המיכל", "מיכל", "NOUN", 0, "obj", _DET)],                                   # 1 do_only_location
        [V("שלח", "שלח"), ACC(2), ("הספר", "ספר", "NOUN", 0, "obj", _DET)],                                       # 2 do_only_locatum
        [V("שלח", "שלח"), ACC(2), ("העיר", "עיר", "NOUN", 0, "obj", _DET), ("אל", "אל", "ADP", 4, "case", {}),
         ("כסף", "כסף", "NOUN", 0, "obl", {}), ("אל", "אל", "ADP", 6, "case", {}), ("זהב", "זהב", "NOUN", 0, "obl", {})],  # 3 _multi_pp
        [V("מילא", "מילא"), ACC(2), ("המיכל", "מיכל", "NOUN", 0, "obj", _DET), ("מים", "מים", "NOUN", 0, "xcomp", {}),
         ("דם", "דם", "NOUN", 0, "xcomp", {})],                                                                    # 4 multiple_bare_np
        [V("שלח", "שלח"), ACC(2), ("הספר", "ספר", "NOUN", 0, "obj", _DET), ("אל", "אל", "ADP", 4, "case", {}),
         ("המים", "מים", "NOUN", 0, "obl", _DET)],                                                                 # 5 same_inherent_type
        [V("מילא", "מילא"), ACC(2), ("המיכל", "מיכל", "NOUN", 0, "obj", _DET),
         ("בכסף", "כסף", "NOUN", 0, "obl", {"prefix": "ב", "prefix_upos": ["ADP"]})],                              # 6 one-sided B
        [V("שלח", "שלח"), ACC(2), ("האיש", "איש", "NOUN", 0, "obj", _DET), ("אל", "אל", "ADP", 4, "case", {}),
         ("העיר", "עיר", "NOUN", 0, "obl", _DET)],                                                                 # 7 two-sided A (ANIMATE)
        [V("שלח", "שלח"), ACC(2), ("הספר", "ספר", "NOUN", 0, "obj", _DET), ("אל", "אל", "ADP", 4, "case", {}),
         ("העיר", "עיר", "NOUN", 0, "obl", _DET)],                                                                 # 8 two-sided A
        [V("מילא", "מילא"), ACC(2), ("המיכל", "מיכל", "NOUN", 0, "obj", _DET), ("מים", "מים", "NOUN", 0, "xcomp", {})],  # 9 bare_np
        [V("מילא", "מילא"), ("מן", "מן", "ADP", 2, "case", {}), ("הדם", "דם", "NOUN", 0, "obl", _DET)],           # 10 partitive
        [V("שלח", "שלח"), ACC(2), ("האיש", "איש", "NOUN", 0, "obj", _DET), ("אל", "אל", "ADP", 4, "case", {}),
         ("כסף", "כסף", "NOUN", 0, "obl", {})],                                                                    # 11 animate_or_unclear_pair
        [V("הניח", "הניח"), ACC(2), ("הספר", "ספר", "NOUN", 0, "obj", _DET)],                                     # 12 weak only (non-lexicon)
        [V("אכל", "אכל"), ACC(2), ("הכסף", "כסף", "NOUN", 0, "obj", _DET)],                                       # 13 do_only_untyped
        [V("שלח", "שלח"), ACC(2), ("העיר", "עיר", "NOUN", 0, "obj", _DET),
         ("בספר", "ספר", "NOUN", 0, "obl", {"prefix": "ב", "prefix_upos": ["ADP"]})],                              # 14 two-sided B
    ]


D3D_EXPECTED = {  # unit: (outcome, r2.0 reason, r2.1 reason, tier)
    1: ("B", "do_only_location", "do_only_location", "weak"),
    2: ("A", "do_only_locatum", "do_only_locatum", "weak"),
    3: ("B", "do_only_location_multi_pp", "do_only_location_multi_pp", "weak"),
    4: ("AMBIGUOUS", "multiple_bare_np", "multiple_bare_np", None),
    5: ("AMBIGUOUS", "same_inherent_type", "same_inherent_type", None),
    6: ("B", "complementary", "complementary_one_sided", "strong"),
    7: ("A", "complementary", "complementary_two_sided", "strong"),
    8: ("A", "complementary", "complementary_two_sided", "strong"),
    9: ("B", "bare_np", "bare_np", "strong"),
    10: ("A", "partitive", "partitive", "weak"),
    11: ("UNDETERMINED", "animate_or_unclear_pair", "animate_or_unclear_pair", None),
    12: ("A", "do_only_locatum", "do_only_locatum", "weak"),
    13: ("UNDETERMINED", "do_only_untyped", "do_only_untyped", None),
    14: ("B", "complementary", "complementary_two_sided", "strong"),
}


@pytest.fixture()
def d3dworld(tmp_path, monkeypatch):
    monkeypatch.setattr(G, "FROZEN_SAMPLES", {})
    return _build_world(tmp_path, sentences=_d3d_sentences())


def _resolve_r(w, folder: Path, resolver: str) -> dict[str, dict]:
    cfg = R.load_config(resolver=resolver)
    R.resolve(folder, "R0", w["lex"], cfg, git=GIT, noun_types_path=w["types"], progress=False)
    return {r["instance_id"]: r for r in _table(folder / R.roles_dirname("R0", None, resolver), "roles")}


def _unit(u: int) -> str:
    return f"mikra:d0:{u}:0|0|0"


def _unreason(r: str) -> str:
    return "complementary" if r in ("complementary_two_sided", "complementary_one_sided") else r


def test_d3d_r20_sql_is_byte_identical():
    import hashlib

    h = lambda s: hashlib.sha256(s.encode()).hexdigest()  # noqa: E731
    for v in R.VARIANTS:
        assert h(R._decide_sql(v, 0.2)) == h(R._decide_sql(v, 0.2, "r2.0")) == R20_DECIDE_SHA[v], v
        assert h(R._types_sql(v != "R0", v == "R2")) == R20_TYPES_SHA[v], v
    with pytest.raises(R.ResolveError, match="resolver must be"):
        R._decide_sql("R0", 0.2, "r9")


def test_d3d_every_rule_and_its_tier(d3dworld):
    w = d3dworld
    folder = _folder(w, "a", _extract(w, w["repo"], "all-verbs", "a"))
    r20, r21 = _resolve_r(w, folder, "r2.0"), _resolve_r(w, folder, "r2.1")
    for u, (o, why20, why21, tier) in D3D_EXPECTED.items():
        a, b = r20[_unit(u)], r21[_unit(u)]
        assert (a["outcome"], a["reason"]) == (o, why20), u
        assert (b["outcome"], b["reason"], b["tier"]) == (o, why21, tier), u
        assert "tier" not in a
    assert r20[_unit(3)]["location_arg_idx"] is not None and r20[_unit(3)]["locatum_arg_idx"] is None
    assert r21[_unit(7)]["do_type"] == "ANIMATE" and r21[_unit(7)]["pp_type"] == "LOCATION"   # ANIMATE counts as typed
    assert r21[_unit(6)]["pp_type"] == "UNCLEAR"
    man = json.loads((folder / "roles-R0.r21" / "manifest.json").read_text(encoding="utf-8"))
    assert man["resolver_version"] == R.RESOLVER_VERSION_R21 and man["resolver_id"] == "rules-R0@s56-v1+r2.1"
    assert man["tiers"]["strong"] == list(R.STRONG_REASONS_R21) and man["tier_counts"] == {"-": 4, "strong": 5, "weak": 5}
    assert verify(folder / "roles-R0.r21") == []


@pytest.mark.parametrize("world", ["r2world", "d3dworld"])
def test_d3d_outcomes_unchanged_and_tier_defined_by_the_reason(world, request):
    w = request.getfixturevalue(world)
    folder = _folder(w, "a", _extract(w, w["repo"], "all-verbs", "a"))
    r20, r21 = _resolve_r(w, folder, "r2.0"), _resolve_r(w, folder, "r2.1")
    assert set(r20) == set(r21) and r20
    cols = ("outcome", "locatum_arg_idx", "location_arg_idx", "decided_by", "do_type", "pp_type")
    for k, a in r20.items():
        b = r21[k]
        assert tuple(a[c] for c in cols) == tuple(b[c] for c in cols), k
        assert _unreason(b["reason"]) == a["reason"], k
        exp = ("strong" if b["reason"] in R.STRONG_REASONS_R21 else "weak" if b["reason"] in R.WEAK_REASONS_R21 else None)
        assert b["tier"] == (exp if b["outcome"] in ("A", "B") else None), k
        if a["reason"] == "complementary":
            two = b["do_type"] not in (None, "UNCLEAR") and b["pp_type"] not in (None, "UNCLEAR")
            assert b["reason"] == ("complementary_two_sided" if two else "complementary_one_sided"), k
    if world == "r2world":        # the R0 suffix object of unit 9 is UNCLEAR: one-sided
        assert r21[_unit(9)]["reason"] == "complementary_one_sided" and r21[_unit(1)]["reason"] == "complementary_two_sided"


def test_d3d_resolver_r21_reads_no_preposition():
    banned = {"p_exact", "p_family", "signature", "flags"}
    sql = R._types_sql(False, False) + R._decide_sql("R0", 0.2, "r2.1")
    for b in banned:
        assert b not in sql, b


@pytest.mark.parametrize("world", ["r2world", "d3dworld"])
def test_d3d_rule_zero_r21_by_permuting_every_preposition(world, request):
    w = request.getfixturevalue(world)
    folder = _folder(w, "a", _extract(w, w["repo"], "all-verbs", "a"))
    perm = _permuted_copy(w, folder)
    base, shuf = _resolve_r(w, folder, "r2.1"), _resolve_r(w, perm, "r2.1")
    for k, r in base.items():
        s = shuf[k]
        if "partitive" in r["decided_by"] or "partitive" in s["decided_by"] or "partitive_guard" in r["decided_by"] + s["decided_by"]:
            assert r["location_arg_idx"] is None and s["location_arg_idx"] is None
            continue
        assert (r["outcome"], r["reason"], r["tier"], r["locatum_arg_idx"], r["location_arg_idx"]) == \
               (s["outcome"], s["reason"], s["tier"], s["locatum_arg_idx"], s["location_arg_idx"]), k


def test_d3d_config_r21_equals_r20_apart_from_meta_and_tiers(tmp_path):
    a, b = R.load_config(), R.load_config(resolver="r2.1")
    for k in ("variants", "induced_location", "partitive", "classes"):
        assert a[k] == b[k], k
    assert {k for k in b if not k.startswith("_")} - {k for k in a if not k.startswith("_")} == {"tiers"}
    assert (a["_resolver"], b["_resolver"]) == ("r2.0", "r2.1") and b["meta"]["version"] == R.RESOLVER_VERSION_R21
    txt = R.CONFIG_PATH_R21.read_text(encoding="utf-8")
    bad = tmp_path / "bad.yaml"
    bad.write_text(txt.replace("version: resolver-r2.1", "version: resolver-r2.0"), encoding="utf-8")
    with pytest.raises(R.ResolveError, match="meta.version"):
        R.load_config(bad, resolver="r2.1")
    bad.write_text(txt.replace(", partitive]", "]"), encoding="utf-8")
    with pytest.raises(R.ResolveError, match="tiers differ"):
        R.load_config(bad, resolver="r2.1")
    with pytest.raises(R.ResolveError, match="meta.version"):
        R.load_config(R.CONFIG_PATH, resolver="r2.1")
    with pytest.raises(R.ResolveError, match="resolver must be"):
        R.load_config(resolver="r9")


def test_d3d_r21_is_r0_only_and_classify_needs_the_matching_config(d3dworld):
    w = d3dworld
    folder = _folder(w, "a", _extract(w, w["repo"], "all-verbs", "a"))
    for v in ("R1", "R2"):
        with pytest.raises(R.ResolveError, match="R0 only"):
            R.resolve(folder, v, w["lex"], R.load_config(resolver="r2.1"), git=GIT, noun_types_path=w["types"], progress=False)
    _resolve_r(w, folder, "r2.1")
    with pytest.raises(C.ClassifyError, match="written by resolver-r2.1"):
        C.classify(folder, "R0.r21", w["lex"], R.load_config(), git=GIT, progress=False)
    with pytest.raises(C.ClassifyError, match="no roles"):
        C.classify(folder, "R0.r21.ntv2", w["lex"], R.load_config(resolver="r2.1"), git=GIT, progress=False)
    assert R.roles_resolver(folder, "R0.r21") == "r2.1"
    with pytest.raises(R.ResolveError, match="no roles"):
        R.roles_resolver(folder, "R0")


def _classes(folder: Path, tag: str) -> list[dict]:
    return pq.read_table(folder / f"classes-{tag}" / "verb_classes.parquet").to_pylist()


def test_d3d_classify_strong_first(d3dworld):
    from hebloc.loc import diagnose as DG

    w = d3dworld
    folder = _folder(w, "a", _extract(w, w["repo"], "all-verbs", "a"))
    _resolve_r(w, folder, "r2.0")
    _resolve_r(w, folder, "r2.1")
    C.classify(folder, "R0", w["lex"], R.load_config(), git=GIT, progress=False)
    m = C.classify(folder, "R0.r21", w["lex"], R.load_config(resolver="r2.1"), git=GIT, progress=False)
    assert m["classify_version"] == C.CLASSIFY_VERSION_R21 and m["class_rule"] == "strong_first"
    assert m["resolver_id"] == "rules-R0@s56-v1+r2.1" and verify(folder / "classes-R0.r21") == []
    old, new = _classes(folder, "R0"), _classes(folder, "R0.r21")
    sel = lambda r: (r["level"], r["view"], r["scope"], r["k"], r["verb_key"])  # noqa: E731
    assert [sel(r) for r in old] == [sel(r) for r in new]
    for a, b in zip(old, new):                         # the r2.0 class is kept; the counts add up
        assert b["class_all_evidence"] == a["class"] and b["n_a"] == a["n_a"] and b["n_b"] == a["n_b"]
        assert b["n_a"] == b["n_a_strong"] + b["n_a_weak"] and b["n_b"] == b["n_b_strong"] + b["n_b_weak"]
        if b["n_a"] + b["n_b"] == 0:                   # no A / B evidence: exactly r2.0
            assert (b["class"], b["class_basis"]) == (a["class"], a["class_basis"])
        assert "class_all_evidence" not in a and "identity_verdict_m2" not in a
    k1 = {r["verb_key"]: r for r in new if (r["level"], r["view"], r["scope"], r["k"]) == ("unit", "full", "all", 1)}
    k2 ={r["verb_key"]: r for r in new if (r["level"], r["view"], r["scope"], r["k"]) == ("unit", "full", "all", 2)}
    milla = k1["מלא.I"]                                # strong B (6, 9), weak A (10) + weak B (1)
    assert (milla["class"], milla["class_all_evidence"]) == ("B", "A/B") and milla["class_basis"] == "B>=k,no_A"
    assert (milla["n_a_strong"], milla["n_b_strong"], milla["n_a_weak"], milla["n_b_weak"]) == (0, 2, 1, 1)
    shlh = next(k for k in k1 if "שלח" in k)         # strong A (7, 8) + strong B (14): A/B
    assert k1[shlh]["class"] == "A/B" and k1[shlh]["identity_verdict"] is not None
    assert k1[shlh]["identity_verdict_m2"] == "NOT_TESTABLE"         # the B family rests on one instance
    assert (k2[shlh]["class"], k2[shlh]["class_basis"], k2[shlh]["class_all_evidence"]) == \
           ("INSUFFICIENT_EVIDENCE", "frames_below_k", "A/B")          # reading 5: strong counts decide at k = 2
    hnh = next(k for k in k1 if "הניח" in k)          # weak evidence only
    assert (k1[hnh]["class"], k1[hnh]["class_basis"], k1[hnh]["class_all_evidence"]) == ("A", "weak_only", "A")
    akl = next(k for k in k1 if "אכל" in k)           # no A / B at all: as r2.0
    assert k1[akl]["class"] == k1[akl]["class_all_evidence"] == "INSUFFICIENT_EVIDENCE"
    rows, _ = DG.identity_views(DG._views(folder, "R0.r21"))   # m = 1 / 2 = the D2 view (a) definition
    assert rows and all(r["m1"] == r["primary"] for r in rows)
    for r in rows:
        assert r["m2"] == k1[r["verb_key"]]["identity_verdict_m2"], r["verb_key"]


def test_d3d_classify_r20_unchanged_on_r20_roles(r2world):
    """classify on r2.0 roles: the same columns and rows as before D3d (no r2.1 column)."""
    w = r2world
    folder = _folder(w, "a", _extract(w, w["repo"], "all-verbs", "a"))
    _resolve_all(w, folder, ("R0",))
    m = C.classify(folder, "R0", w["lex"], R.load_config(), git=GIT, progress=False)
    assert m["classify_version"] == C.CLASSIFY_VERSION and m["resolver_id"] == R.resolver_id("R0") and "class_rule" not in m
    cols = pq.read_schema(folder / "classes-R0" / "verb_classes.parquet").names
    assert cols[:8] == ["level", "view", "scope", "k", "verb_key", "class", "class_basis", "class_without_partitive"]
    assert not {"class_all_evidence", "n_a_strong", "identity_verdict_m2", "fa2"} & set(cols)


def test_d3d_roles_tags_and_folders():
    assert R.roles_dirname("R0", "v2", "r2.1") == "roles-R0.r21.ntv2" and R.roles_dirname("R0", None, "r2.1") == "roles-R0.r21"
    assert R.roles_dirname("R0") == "roles-R0" and R.roles_dirname("R0", "v2") == "roles-R0.ntv2"
    assert R.parse_roles("R0.r21.ntv2") == {"variant": "R0", "resolver": "r2.1", "noun_types": "v2"}
    assert R.parse_roles("R2") == {"variant": "R2", "resolver": "r2.0", "noun_types": "v1"}
    for bad in ("R3", "R0.ntv2.r21", "R0.r22", "", "roles-R0"):
        with pytest.raises(R.ResolveError, match="expected"):
            R.parse_roles(bad)
    from argparse import Namespace

    from hebloc import cli
    from hebloc.loc import diagnose as DG

    assert cli._roles_tag(Namespace(roles=None, variant=None)) == "R0"
    assert cli._roles_tag(Namespace(roles="R0.r21.ntv2", variant="R0")) == "R0.r21.ntv2"
    with pytest.raises(R.ResolveError, match="different variants"):
        cli._roles_tag(Namespace(roles="R0.r21", variant="R1"))
    assert DG.run_id({"git_commit": "a0e6678xyz"}) == "diagnose-d076-a0e6678"            # the D-076 id is unchanged
    assert DG.run_id({"git_commit": "a0e6678xyz"}, "R0.r21.ntv2") == "diagnose-d076-a0e6678-R0.r21.ntv2"
    assert {"complementary_two_sided", "complementary_one_sided"} <= set(DG.STRONG_REASONS)


def test_d3d_score_roles_is_dev_only(tmp_path):
    from hebloc import cli

    f = str(tmp_path / "x")
    for extra in (["--choose"], ["--final-test"], ["--split", "validation"], ["--split", "test"],
                  ["--label-source", "human"]):
        assert cli.main(["loc", "score", "--input", f, "--roles", "R0.r21.ntv2", *extra]) == 2, extra
    assert cli.main(["loc", "score", "--input", f, "--roles", "R9"]) == 2
    assert cli.main(["loc", "score", "--input", f, "--roles", "R0.r21", "--variant", "R1"]) == 2


def test_d3d_score_reads_a_roles_folder(d3dworld):
    w = d3dworld
    folder = _folder(w, "a", _extract(w, w["repo"], "all-verbs", "a"))
    _resolve_r(w, folder, "r2.1")
    gd = w["tmp"] / "goldfiles"
    _gold_file(gd, "mikra", "dev", [{"item_id": "MI0001", "instance_key": _unit(8), "split": "dev", "is_target_verb": "Y",
                                     "locative": "Y", "frame": "A", "do": "2", "pps": "4:אל"}])
    r = S.score("mikra", "dev", folder, gold_dir=gd, variants=("R0.r21",), label_source="human")
    assert list(r["sets"]["full"]["variants"]) == ["R0.r21"] and r["sets"]["full"]["variants"]["R0.r21"]["A"]["tp"] == 1


def test_d3d_r21_resolve_is_deterministic(d3dworld):
    w = d3dworld
    folder = _folder(w, "a", _extract(w, w["repo"], "all-verbs", "a"))
    copy = w["tmp"] / "copy" / folder.name
    shutil.copytree(folder, copy)
    _resolve_r(w, folder, "r2.1")
    _resolve_r(w, copy, "r2.1")
    for f in sorted((folder / "roles-R0.r21" / "roles").glob("*")):
        assert file_sha256(f) == file_sha256(copy / "roles-R0.r21" / "roles" / f.name), f.name
    with pytest.raises(R.ResolveError, match="already exists"):
        _resolve_r(w, folder, "r2.1")

# ============================================================================================ D3e (D-077): the ablation ladder
from hebloc.loc import diagnose as DG3  # noqa: E402
from hebloc.loc import ladder as LD  # noqa: E402

TYPES_V2_YAML = TYPES_YAML + "- {lemma: כסף, type: LOCATUM, reviewed_by: test}\n"


def _ladder_world(w, monkeypatch, *, dev_rows=None, paper_rows=None):
    """r2.0 + r2.1 extracts of the d3d world with L0-L3 roles and classes; the dev silver and the paper examples are
    synthetic (patched); noun types v2 = v1 + כסף LOCATUM."""
    from hebloc.loc import nouns as N

    umap = U.UnitMap.load(w["umap_path"], allow_unaudited=True)
    m0 = X.extract("mikra", w["repo"], w["lex"], umap, w["flist"], mode="all-verbs", git=GIT, out_root=w["tmp"] / "x20",
                   progress=False)
    m1 = X.extract("mikra", w["repo"], w["lex"], umap, w["flist"], mode="all-verbs", git=GIT, out_root=w["tmp"] / "x21",
                   progress=False, version="r2.1", s1=False, s2_scope="off")
    f0, f1 = w["tmp"] / "x20" / "mikra" / m0["output_id"], w["tmp"] / "x21" / "mikra" / m1["output_id"]
    (w["tmp"] / "types_v2.yaml").write_text(TYPES_V2_YAML, encoding="utf-8")
    monkeypatch.setattr(N, "types_file", lambda v, reg=None: w["tmp"] / "types_v2.yaml")
    cfg0, cfg1 = R.load_config(), R.load_config(resolver="r2.1")
    R.resolve(f0, "R0", w["lex"], cfg0, git=GIT, noun_types_path=w["types"], progress=False)
    R.resolve(f1, "R0", w["lex"], cfg0, git=GIT, noun_types_path=w["types"], progress=False)
    R.resolve(f1, "R0", w["lex"], cfg0, git=GIT, noun_types="v2", progress=False)
    R.resolve(f1, "R0", w["lex"], cfg1, git=GIT, noun_types="v2", progress=False)
    C.classify(f0, "R0", w["lex"], cfg0, git=GIT, progress=False)
    for tag, cfg in (("R0", cfg0), ("R0.ntv2", cfg0), ("R0.r21.ntv2", cfg1)):
        C.classify(f1, tag, w["lex"], cfg, git=GIT, progress=False)
    dev = dev_rows if dev_rows is not None else [
        {"item_id": f"MI{u:04d}", "sample_id": "s", "instance_key": _unit(u), "stratum": "PAPER", "is_target_verb": "Y",
         "locative": "Y", "frame": fr, "do": "2", "pps": ""}
        for u, fr in ((1, "B"), (2, "A"), (6, "B"), (8, "A"), (11, "A"), (13, "B"), (10, "A"))]
    monkeypatch.setattr(S, "load_gold", lambda corpus, split, **kw: [dict(r) for r in dev])
    pp = w["tmp"] / "paper.csv"
    with open(pp, "w", encoding="utf-8-sig", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=["instance_key", "entry_id", "frame", "where", "ref", "status", "frozen_split"])
        wr.writeheader()
        for r in (paper_rows if paper_rows is not None else
                  [{"instance_key": _unit(u), "entry_id": "x", "frame": fr, "where": f"ex. {u}", "ref": "", "status": "dev",
                    "frozen_split": ""} for u, fr in ((7, "A"), (8, "A"), (9, "B"), (14, "B"), (11, "B"))]):
            wr.writerow(r)
    monkeypatch.setattr(S, "PAPER_EXAMPLES", pp)
    dec = w["tmp"] / "decision.json"
    dec.write_text(json.dumps({"s1": {"precision": 0.8, "on": False}, "s2": {"scope_precision": 0.2, "scope": "off"}}),
                   encoding="utf-8")
    ex = {"mikra": {"r2.0": m0["output_id"], "r2.1": m1["output_id"]}}
    return f0, f1, ex, dec


def test_d3e_ladder_is_fixed_and_refuses_other_inputs(d3dworld, monkeypatch):
    f0, f1, ex, _ = _ladder_world(d3dworld, monkeypatch)
    with pytest.raises(LD.LadderError, match="not a pre-registered"):
        LD.check_inputs([f0, f1])                                         # the default ladder names the real extracts
    with pytest.raises(LD.LadderError, match="missing"):
        LD.check_inputs([f1], extracts=ex)
    assert LD.check_inputs([f0, f1], extracts=ex) == ({"mikra": {"r2.0": f0, "r2.1": f1}}, None, None)
    with pytest.raises(LD.LadderError, match="given twice"):
        LD.check_inputs([f0, f0, f1], extracts=ex)
    bad = {"mikra": {"r2.0": ex["mikra"]["r2.0"], "r2.1": ex["mikra"]["r2.0"]}}
    with pytest.raises(LD.LadderError, match="given twice|pre-registered flags"):
        LD.check_inputs([f0], extracts=bad)                               # an r2.0 extract in the r2.1 slot
    assert [s for s, _, _ in LD.STEPS] == ["L0", "L1", "L2", "L3"]
    assert [t for _, _, t in LD.STEPS] == ["R0", "R0", "R0.ntv2", "R0.r21.ntv2"]
    from hebloc import cli

    assert cli.main(["loc", "diagnose", "ladder", "--input", str(f0), "--roles", "R0.ntv2", "--dev"]) == 2


def test_d3e_ladder_reads_dev_only():
    for split in ("validation", "test"):
        with pytest.raises(DG3.DiagnoseError):
            DG3.read_dev("mikra", split)


def test_d3e_cause_direction_and_tiers():
    a = {"outcome": "UNDETERMINED", "reason": "do_only_untyped", "do_type": None, "pp_type": None, "extraction": (True,)}
    b = {**a, "outcome": "A", "reason": "do_only_locatum", "do_type": "LOCATUM"}
    assert LD.cause(a, b) == "noun_types: do None->LOCATUM, pp None->None; resolver_reason: do_only_untyped->do_only_locatum"
    assert LD.cause(a, dict(a)) == "unexplained" and LD.cause(None, a) == "identification"
    assert LD.cause(a, {**a, "extraction": (False,)}) == "extraction"
    assert LD.direction("A", "A", "B") == "right->wrong" and LD.direction("A", "B", "A") == "wrong->right"
    assert LD.direction("A", "B", "UNDETERMINED") == "wrong->wrong" and LD.direction("A", "A", "A") == "same"
    t = LD.tier_rollup({"complementary_two_sided": {"agree": 3, "n": 4}, "bare_np": {"agree": 1, "n": 1},
                        "partitive": {"agree": 0, "n": 2}, "idiom": {"agree": 0, "n": 1}})
    assert t["strong"] == {"agree": 4, "n": 5, "precision": 0.8} and t["weak"]["n"] == 2 and t["other"]["n"] == 1


def _fake_res(d0, d3, dr0=0.5, dr3=0.5, strong=(14, 16), u=(0.6, 0.5), tr=()):
    def step(d, dr, uu):
        return {"dev": {"decided": {"agree": d[0], "n": d[1]}, "extraction": {"do_recall_identified_corrected": dr}},
                "undetermined": {"share": uu}, "paper": {"by_tier": {"strong": {"agree": strong[0], "n": strong[1]}}},
                "classes": {"keys_without_class": 0, "ab_keys_with_m1_m2": {"ab_keys": 3, "m1": 3, "m2": 3}}}

    return {"steps": {"mikra": {"L0": step(d0, dr0, u[0]), "L3": step(d3, dr3, u[1])}},
            "transitions": {"mikra": {"dev": list(tr), "paper": []}},
            "integrity": {"frozen_hashes": {"x": {"ok": True}}, "l1_roles_equal_l0": {"mikra": {"rows_identical": True}},
                          "r21_rows_equal_r20": {"mikra": {"instances": {"equal": True}}}},
            "ac2": {"s1_on": False, "s2_scope": "off", "morph_rows_in_r21": {}}, "bhsa": {"L3": {"x": 1}}}


def test_d3e_criteria_readings():
    ac = LD.criteria(_fake_res((8, 10), (7, 10)))                     # one more wrong item: allowed (reading 2)
    p = ac["AC3"]["decided_precision"]["mikra"]
    assert p["met"] and p["floor"] == 0.7
    assert not LD.criteria(_fake_res((8, 10), (6, 10)))["AC3"]["decided_precision"]["mikra"]["met"]
    p13 = LD.criteria(_fake_res((8, 10), (9, 13)))["AC3"]["decided_precision"]["mikra"]
    assert p13["L3_precision"] == round(9 / 13, 4) and p13["met"] is False  # 0.692 < 0.7
    assert not ac["AC3"]["mikra_do_recall_corrected"]["rises"] and not ac["AC3"]["met"]   # reading 1: strict
    assert LD.criteria(_fake_res((8, 10), (8, 10), dr3=0.6))["AC3"]["met"]
    tr = [{"direction": "right->wrong", "cause": "unexplained"}]
    assert not LD.criteria(_fake_res((8, 10), (8, 10), dr3=0.6, tr=tr))["AC3"]["met"]   # reading 3
    assert ac["AC4"]["met"] and not LD.criteria(_fake_res((8, 10), (8, 10), strong=(13, 16)))["AC4"]["met"]
    assert ac["AC5"]["met"] and not LD.criteria(_fake_res((8, 10), (8, 10), u=(0.5, 0.5)))["AC5"]["met"]
    assert ac["AC2"]["met"] is False and ac["overall_by_the_letter"].startswith("NOT accepted")


def test_d3e_ladder_run_end_to_end_and_deterministic(d3dworld, monkeypatch):
    w = d3dworld
    f0, f1, ex, dec = _ladder_world(w, monkeypatch)
    res = LD.run([f0, f1], git=GIT, out_root=w["tmp"] / "lad1", extracts=ex, frozen={}, ac2_decision=dec)
    st = res["steps"]["mikra"]
    assert set(st) == {"L0", "L1", "L2", "L3"}
    assert res["integrity"]["l1_roles_equal_l0"]["mikra"]["rows_identical"]
    assert all(v["equal"] for v in res["integrity"]["r21_rows_equal_r20"]["mikra"].values())
    ts = res["transitions_summary"]["mikra"]["dev"]
    assert "L0->L1" not in ts                                             # L1 = L0 (same extraction rows, same resolver)
    assert ts["L1->L2"]["changed"] >= 1                                   # v2 types כסף: a do_only_untyped item decides
    assert "L2->L3" not in ts                                             # r2.1 never changes an outcome
    out = w["tmp"] / "lad1" / LD.run_id(GIT)
    rows = list(csv.DictReader(open(out / "transitions.csv", encoding="utf-8-sig")))
    assert rows and all(r["cause"] != "unexplained" for r in rows)
    assert any(r["cause"].startswith("noun_types") for r in rows)
    assert st["L3"]["classes"]["classify"].startswith("strong_first") and st["L0"]["classes"]["classify"].startswith("all")
    assert st["L3"]["paper"]["by_tier"]["strong"]["n"] >= 1
    assert res["criteria"]["AC2"]["met"] is False and "AC5" in res["criteria"]
    assert verify(out) == []
    res2 = LD.run([f0, f1], git=GIT, out_root=w["tmp"] / "lad2", extracts=ex, frozen={}, ac2_decision=dec)
    for f in sorted(out.glob("*.csv")):
        assert file_sha256(f) == file_sha256(w["tmp"] / "lad2" / LD.run_id(GIT) / f.name), f.name
    assert res2["criteria"] == res["criteria"]
    with pytest.raises(LD.LadderError, match="already exists"):
        LD.run([f0, f1], git=GIT, out_root=w["tmp"] / "lad1", extracts=ex, frozen={}, ac2_decision=dec)


def test_d3e_weak_share_reading(d3dworld, monkeypatch):
    w = d3dworld
    f0, f1, ex, _ = _ladder_world(w, monkeypatch)
    for tag, r21 in (("R0.ntv2", False), ("R0.r21.ntv2", True)):
        con = DG3._views(f1, tag)
        cr, _ = DG3.class_views(con)
        p = LD.class_profile(con, cr)
        exp_w = exp_c = 0
        for r in cr:
            if r["class"] not in ("A", "B", "A/B"):
                continue
            s, wk = r["n_a_strong"] + r["n_b_strong"], r["n_a_weak"] + r["n_b_weak"]
            if r21:
                exp_c += s if s else wk
                exp_w += 0 if s else wk
            else:
                exp_c += r["n_a"] + r["n_b"]
                exp_w += wk
        assert (p["weak_share_of_class_evidence"]["weak"], p["weak_share_of_class_evidence"]["counted"]) == (exp_w, exp_c)
        assert "weak_only_keys" in p and (("class_differs_from_all_evidence" in p) == r21)


# ============================================================================================ O5a (D-080): section5
from collections import Counter as _Counter  # noqa: E402
from collections import defaultdict as _defaultdict  # noqa: E402

from hebloc.loc import section5 as S5  # noqa: E402


def _s5_world(w) -> tuple[dict, Path]:
    """A frozen-style Mikra extract (lexicon mode, R0 roles, classes, report) and a copy relabelled as Modern."""
    from hebloc.loc import report as RP

    m = _extract(w, w["repo"], "lexicon", "s5")
    folder = _folder(w, "s5", m)
    R.resolve(folder, "R0", w["lex"], R.load_config(), git=GIT, noun_types_path=w["types"], progress=False)
    C.classify(folder, "R0", w["lex"], R.load_config(), git=GIT, progress=False)
    RP.report(folder, "R0", w["lex"], git=GIT)
    mod = w["tmp"] / "s5" / "modern" / "modern-lexicon-test"
    shutil.copytree(folder, mod)
    man = json.loads((mod / "manifest.json").read_text(encoding="utf-8"))
    man.update({"corpus": "modern", "output_id": "modern-lexicon-test"})
    (mod / "manifest.json").write_text(json.dumps(man, ensure_ascii=False), encoding="utf-8")
    return {"mikra": folder, "modern": mod}, w["tmp"] / "documents.parquet"


def test_section5_run_reconciles_is_deterministic_and_publishes(r2world):
    from hebloc.loc import diagnose as DG
    from hebloc.loc.manifest import write_csv

    w = r2world
    folders, catalog = _s5_world(w)
    inputs = S5.check_inputs(list(folders.values()), lex=w["lex"], corpora=("mikra", "modern"), expected_ids=None)
    assert list(inputs) == ["mikra", "modern"]
    res = S5.run(inputs, w["lex"], git=GIT, out_root=w["tmp"] / "o5a", catalog=catalog, diagnose_ref=None, check_paper_counts=False)
    assert res["reconciliation_ok"], res["reconciliation"]
    for c in ("mikra", "modern"):
        rec = res["reconciliation"][c]
        assert rec["m1_reproduces_primary"] and rec["table1_equals_report"] and rec["strata_cover_all_instances"]
        assert rec["outcomes_sum_to_instances"] and rec["classes_equal_classify_manifest"] and rec["identity_equals_report"]
    out = w["tmp"] / "o5a" / S5.run_id(GIT)
    assert verify(out) == []
    names = {p.name for p in out.glob("*.csv")}
    assert {"cross_period.csv", "cross_period_wide.csv", "verb_by_period.csv", "identity_m123.csv", "identity_paper_ab.csv",
            "identity_paper_ab_entries.csv", "base_rate.csv", "base_rate_summary.csv", "templates.csv", "table1.csv",
            "mh_predictions.csv", "mh_never_b.csv", "strong_classes.csv", "strata.csv"} <= names
    cp = list(csv.DictReader(open(out / "cross_period.csv", encoding="utf-8-sig")))
    assert {r["status"] for r in cp} <= set(S5.STATUS_LEGEND)
    assert {r["status"] for r in cp if r["section"] in ("identity_m", "strong_first")} == {"exploratory"}
    assert {r["status"] for r in cp if r["view"] == "curated"} == {"sensitivity"}
    inst = [r for r in cp if r["measure"] == "instances" and r["view"] == "full"]
    assert [r["corpus"] for r in inst] == ["mikra", "modern"] and inst[0]["n"] == inst[1]["n"]
    vb = list(csv.DictReader(open(out / "verb_by_period.csv", encoding="utf-8-sig")))
    assert vb and all(r["mikra_class"] == r["modern_class"] for r in vb)          # the copy has the same classes
    st = list(csv.DictReader(open(out / "strata.csv", encoding="utf-8-sig")))
    assert {r["stratum"] for r in st} == {"mikra.torah"} and all(r["subperiod"] == "" for r in st)   # no subperiod column
    # determinism: a second run writes byte-identical data files
    S5.run(inputs, w["lex"], git=GIT, out_root=w["tmp"] / "o5b", catalog=catalog, diagnose_ref=None, check_paper_counts=False)
    for f in sorted(out.iterdir()):
        if f.name != "manifest.json":
            assert file_sha256(f) == file_sha256(w["tmp"] / "o5b" / S5.run_id(GIT) / f.name), f.name
    with pytest.raises(S5.Section5Error, match="already exists"):
        S5.run(inputs, w["lex"], git=GIT, out_root=w["tmp"] / "o5a", catalog=catalog, diagnose_ref=None, check_paper_counts=False)
    pub = S5.publish(out, w["tmp"] / "results")
    assert verify(pub) == [] and (pub / "README.md").exists()
    with pytest.raises(S5.Section5Error, match="not empty"):
        S5.publish(out, w["tmp"] / "results")
    # the D-076 reference comparison is byte-strict, and skipped (None) without a reference file
    ref = w["tmp"] / "ref"
    ref.mkdir()
    ir, _ = DG.identity_views(DG._views(folders["mikra"], "R0"))
    assert S5._same_bytes_as(ir, ref / "identity_views_mikra.csv") is None
    write_csv(pa.Table.from_pylist(ir), ref / "identity_views_mikra.csv")
    assert S5._same_bytes_as(ir, ref / "identity_views_mikra.csv") is True
    assert S5._same_bytes_as(ir[:-1] or [{"x": 1}], ref / "identity_views_mikra.csv") is False


def test_section5_input_guards(r2world):
    w = r2world
    folders, _ = _s5_world(w)
    both = list(folders.values())
    with pytest.raises(S5.Section5Error, match="missing corpora"):
        S5.check_inputs([folders["mikra"]], lex=w["lex"], corpora=("mikra", "modern"), expected_ids=None)
    with pytest.raises(S5.Section5Error, match="given twice"):
        S5.check_inputs([folders["mikra"], folders["mikra"]], lex=w["lex"], corpora=("mikra", "modern"), expected_ids=None)
    with pytest.raises(S5.Section5Error, match="not the frozen primary extract"):
        S5.check_inputs(both, lex=w["lex"], corpora=("mikra", "modern"))
    other = L.Lexicon(w["lex"].meta, w["lex"].entries, w["lex"].forms, "0" * 64)
    with pytest.raises(S5.Section5Error, match="lexicon_sha256"):
        S5.check_inputs(both, lex=other, corpora=("mikra", "modern"), expected_ids=None)
    vcf = folders["modern"] / "classes-R0" / "verb_classes.csv"
    vcf.write_bytes(vcf.read_bytes() + b"\n")
    with pytest.raises(S5.Section5Error, match="does not verify"):
        S5.check_inputs(both, lex=w["lex"], corpora=("mikra", "modern"), expected_ids=None)


def _s5_lex() -> L.Lexicon:
    def e(i, t, k, st="core", mh=None):
        return L.Entry(id=i, root=i.split(".")[0], template=t, citation=i, gloss="g", klass=k, status=st,
                       putting_removal="REMOVAL", raw={"mh": mh} if mh else {})
    return L.Lexicon({}, [e("X.S", "Simple", "A/B", mh={"prediction": "preserved_alternation"}),
                          e("Y.I", "Intensive", "A/B", mh={"prediction": "lost_frame_A_survives"}),
                          e("Z.C", "Causative", "A/B"),
                          e("Q.S", "Simple", "A", mh={"prediction": "lost_frame_A_survives"}),
                          e("M.S", "Simple", None, st="mh_supplement", mh={"prediction": "mh_manner_locative"}),
                          e("N.S", "Simple", None, st="mh_supplement", mh={"prediction": "mh_manner_locative"}),
                          e("P.C", "Causative", "B")], {}, "x" * 64)


def _vrow(cls, pc, na, nb, ver=None):
    return {"class": cls, "paper_class": pc, "paper_comparable": True, "n_tokens": na + nb, "n_a": na, "n_b": nb,
            "identity_verdict": ver, "identity_family": None, "identity_verdict_al_as_b": ver, "putting_removal": "REMOVAL"}


def test_section5_paper_ab_base_rate_templates_and_mh():
    lex = _s5_lex()
    assert S5.members("X.S|~form|~W") == ["X.S"] and S5.members("X.S|Z.C") == ["X.S", "Z.C"]
    assert S5.is_exact("X.S") and not S5.is_exact("X.S|~form")
    vc = {"X.S": _vrow("A", "A/B", 3, 0), "Y.I|~form": _vrow("A/B", "A/B", 2, 1, "IDENTITY_ATTESTED"),
          "Q.S": _vrow("A", "A", 4, 0), "P.C": _vrow("B", "B", 0, 2)}
    fams = _defaultdict(lambda: {"A": _Counter(), "B": _Counter()})
    fams["X.S"]["A"].update({"B": 3})
    fams["Y.I|~form"]["A"].update({"MIN": 2})
    fams["Y.I|~form"]["B"].update({"MIN": 1})
    fams["Q.S"]["A"].update({"LE": 3, "B": 1})
    fams["P.C"]["B"].update({"B": 2})
    keys, ents, summ = S5.paper_ab_rows("mikra", vc, fams, lex)
    by = {r["verb_key"]: r for r in keys}
    assert by["X.S"]["m1"] == "NOT_TESTABLE" and by["X.S"]["class"] == "A"      # paper A/B, ours A: no Frame B
    assert by["Y.I|~form"]["m1"] == "IDENTITY_ATTESTED" and by["Y.I|~form"]["expl_m2"] == "NOT_TESTABLE"
    assert summ["m1_equals_primary_on_A/B_keys"] and summ["entries"] == 3 and summ["entries_absent"] == 2
    eb = {r["entry"]: r for r in ents}
    assert eb["Y.I"]["class"] == "ABSENT" and eb["Y.I"]["any_key_attested"] and eb["Z.C"]["keys_with_entry"] == 0
    _, bsum = S5.base_rate_rows("mikra", vc, fams)
    g = {(r["grouping"], r["group"]): r for r in bsum}
    assert g[("our_class", "A: Location PP (Frame A)")]["n_pp"] == 7                # X.S 3 B + Q.S 3 LE + 1 B
    assert g[("our_class", "A: Location PP (Frame A)")]["share_B_or_MIN"] == round(4 / 7, 4)
    assert g[("paper_class", "A/B: Location PP (Frame A)")]["n_pp"] == 5             # X.S 3 + Y.I 2
    assert g[("our_class", "B: Locatum PP (Frame B)")]["top_family"] == "B"
    tr = {(r["scope"], r["class"], r["template"]): r for r in S5.template_rows("mikra", vc, lex.by_id())}
    assert tr[("all_keys", "A", "S")]["n"] == 2 and tr[("all_keys", "A", "S")]["share_of_single_template_keys"] == 1.0
    assert tr[("exact_core_keys", "A/B", "I")]["n"] == 0 and tr[("all_keys", "A/B", "I")]["n"] == 1
    prow, prec = S5.paper_template_rows(lex)
    assert not prec["lexicon_core_equals_paper_listed"]
    assert {r["scope"] for r in prow} == {"paper_listed", "paper_stated", "lexicon_core"}
    modern = {"X.S": _vrow("A/B", "A/B", 5, 5), "Y.I": _vrow("A/B", "A/B", 9, 1), "Q.S": _vrow("A", "A", 3, 0),
              "M.S": _vrow("A/B", "none", 2, 4), "N.S": _vrow("B", "none", 0, 3), "P.C": _vrow("B", "B", 0, 4)}
    k2 = {"X.S": _vrow("A/B", "A/B", 5, 5), "Y.I": _vrow("A", "A/B", 9, 1), "M.S": _vrow("A/B", "none", 2, 4)}
    vcs = {"modern": modern, "modern_k2": k2, "modern_k3": {}, "mikra": {"Q.S": _vrow("A", "A", 1, 0)}}
    mr, nb, ms = S5.mh_rows(vcs, lex, {"Y.I": "A"})
    v = {r["entry"]: r for r in mr}
    assert v["X.S"]["verdict_k1"] == "consistent"                                  # preserved: A/B
    assert v["Y.I"]["verdict_k1"] == "inconsistent" and v["Y.I"]["verdict_k2"] == "consistent"   # lost: A/B at k1, A at k2
    assert v["Y.I"]["expl_modern_class_strong"] == "A"
    assert v["Q.S"]["verdict_k1"] == "consistent" and v["Q.S"]["verdict_k2"] == "insufficient_evidence"
    assert v["M.S"]["verdict_k1"] == "consistent" and v["M.S"]["verdict_k2"] == "consistent"     # Frame A attested
    assert v["N.S"]["verdict_k1"] == "inconsistent"                                # only Frame B
    assert v["M.S"]["verdict_k3"] == "insufficient_evidence"
    assert ms["predictions"]["lost_frame_A_survives"] == {"consistent": 1, "inconsistent": 1}
    nbb = {r["entry"]: r for r in nb}
    assert set(nbb) == {"X.S", "Y.I", "Z.C", "Q.S"}                                 # paper A or A/B only
    assert not any(r["violates_paper_class"] for r in nb) and nbb["Z.C"]["modern_class_k1"] == "ABSENT"
    modern["Q.S"] = _vrow("B", "A", 0, 3)
    _, _, ms2 = S5.mh_rows(vcs, lex)
    assert ms2["never_B"]["violating_entries_paper"] == ["Q.S"] and ms2["never_B"]["modern_B_vs_mikra"] == 1


def test_section5_cli_refusals(capsys):
    from hebloc import cli

    assert cli.main(["loc", "section5", "run", "--dev"]) == 2                      # --ident frozen is required
    assert "--ident frozen" in capsys.readouterr().out
    assert cli.main(["loc", "section5", "run", "--dev", "--ident", "frozen", "--variant", "R1"]) == 2
    assert cli.main(["loc", "section5", "run", "--dev", "--ident", "frozen"]) == 2   # no inputs: missing corpora
    assert "missing corpora" in capsys.readouterr().out
