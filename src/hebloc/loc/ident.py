"""Phase C identification CANDIDATES (D-059 addendum, pre-registered rules I-1 … I-5; code D-065, stage C0).

A candidate is a FOLDER ``data/loc/ident/<candidate id>/`` holding its own ``locative_verbs.yaml`` and
``locative_verb_forms.yaml`` (the same file names as the config, so ``Lexicon.sha256`` is comparable), ``changes.csv``
(what differs from R1, per entry x host, with token counts; lemmas and forms only, no corpus text) and
``manifest.json`` (the rules, inputs and hashes). It never touches the R1 config files: R1 stays the default
everywhere, and a candidate is used only by naming its folder (``--ident <folder>`` on ``loc extract | resolve |
classify | stats | gold supplement``).

G4 (D-072) freezes the decided candidate NEXT TO R1, in ``config/ident/<candidate id>/`` (``freeze``; registry
``FROZEN_IDENTIFICATION``), byte-identical to the candidate; it is used as ``--ident frozen`` (verified by ``frozen``).

The candidates (the rules are fixed; they are DECIDED on dev silver at C1, never here):
- I-1 ``lexicon-v2`` draft: the P5 variant evidence (frozen job ``variant``) applied where both passes agree;
  ``undecided`` rows are not applied. Built at C1 (C0 only tests the code on synthetic evidence).
- I-2 lemma-only partners ``~<root>.<T>`` (hebloc.loc.lexicon ``lemma_partners``; hebloc.loc.identify).
- I-3 forms-v3: an established self-lemma is foreign (``established_self_foreign``); decided per key by the sense
  screen (hebloc.loc.draws).
- I-4 V2 generated forms for clean keys (``generated="clean_keys"``).
- I-5 is report-only (the ``function_lemma`` flag, hebloc.loc.report): no candidate folder.
"""

from __future__ import annotations

import csv
import hashlib
import json
import shutil
from collections import defaultdict
from pathlib import Path

import pyarrow as pa
import yaml

from hebloc.loc import lexicon as L
from hebloc.loc.manifest import write_csv, write_manifest
from hebloc.paths import CONFIG_DIR, DATA_DIR
from hebloc.store.io import atomic_write_text, file_sha256, read_json

IDENT_VERSION = "ident-c1"      # c1 (D-067): the I-1 draft maps the variant job's chosen base to its lexicon id
IDENT_DIR = DATA_DIR / "loc" / "ident"
#: the forms options of each candidate (I-1 is a lexicon file, not a forms option)
OPTIONS = {"I-2": {"lemma_partners": True}, "I-3": {"established_self_foreign": True}, "I-4": {"generated": "clean_keys"}}
CANDIDATES = ("I-1", "I-2", "I-3", "I-4")
LEXICON_NAME = L.LEXICON_PATH.name
FORMS_NAME = L.FORMS_PATH.name
V2_OTHER = "another verb or meaning (P5 SILVER evidence, D-061)"


class IdentError(Exception):
    pass


def parse_candidates(text: str) -> list[str]:
    cands = sorted({c.strip().upper() for c in (text or "").split(",") if c.strip()})
    bad = [c for c in cands if c not in CANDIDATES]
    if not cands or bad:
        raise IdentError(f"--candidate must list some of {', '.join(CANDIDATES)} (I-5 is report-only); got {text!r}")
    return cands


def candidate_id(cands: list[str], lexicon_sha: str, inventory_sha: str, i3_keys: list[str] | None = None) -> str:
    """``i3_keys`` (D-071): I-3 applied only to these entries; the id then names ``I-3p`` and hashes the sorted key list.
    Without it the id is exactly as before (every existing candidate keeps its id)."""
    s = f"{IDENT_VERSION}|{'+'.join(cands)}|{lexicon_sha}|{inventory_sha}"
    if i3_keys is not None:
        s += "|i3_keys:" + ",".join(sorted(i3_keys))
    h = hashlib.sha256(s.encode()).hexdigest()[:10]
    name = "+".join("I-3p" if (c == "I-3" and i3_keys is not None) else c for c in cands)
    return f"{name}-{h}"


def inventory_fingerprint(inventory) -> str:
    rows = sorted(zip(inventory["corpus"].to_pylist(), inventory["lemma"].to_pylist(), inventory["host"].to_pylist(),
                      inventory["n"].to_pylist()), key=lambda r: tuple("" if x is None else str(x) for x in r))
    return hashlib.sha256(json.dumps(rows, ensure_ascii=False).encode()).hexdigest()


# ============================================================================================ I-1 (lexicon-v2 draft)
def entry_of_base(lemma: str, base: str, links: dict | None, ids: set[str]) -> tuple[str | None, str]:
    """D-067 (C1): the variant passes name the BASE they chose among the row's candidates (``נתן``), not a lexicon id
    (``נתן.S``). Map it exactly through the frozen unit map: the candidate of ``lemma`` with that base, and its
    ``paper_entries``. Returns ``(entry id, "")`` when exactly one id results, else ``(None, reason)``: no paper entry
    on that base (``no_paper_entry``) or several (``several_entries``) are NOT applied (as ``undecided``)."""
    if base in ids:
        return base, ""
    if links is None:
        return None, "unknown_entry"
    cands = [c for c in ((links.get(lemma) or {}).get("candidates") or []) if c.get("base") == base]
    pe = sorted({p for c in cands for p in (c.get("paper_entries") or [])})
    if len(pe) == 1 and pe[0] in ids:
        return pe[0], ""
    return None, ("no_paper_entry" if not pe else "several_entries" if len(pe) > 1 else "unknown_entry")


def lexicon_v2_draft(lexicon_text: str, evidence_rows: list[dict], links: dict | None = None) -> tuple[str, dict]:
    """Apply the P5 variant evidence to the lexicon YAML (the I-1 candidate). Only rows whose two passes agree
    (``agree`` true, ``suggestion`` = ``<decision>:<entry>``) are applied; ``undecided`` rows are not. ``<entry>`` is
    a lexicon id or, as the variant job writes it, the chosen base, mapped by :func:`entry_of_base` through ``links``
    (the frozen unit map's ``links``; D-067). Returns the new YAML text and a summary. The draft is validated by the
    caller (``lexicon.problems``); a problem is a refusal, never a silent fix (adding a flag is Ori's lexicon decision,
    G4)."""
    raw = yaml.safe_load(lexicon_text)
    by_id = {e["id"]: e for e in raw.get("entries") or []}
    applied = defaultdict(list)
    skipped = defaultdict(int)
    skipped_rows = defaultdict(list)
    for r in evidence_rows:
        agree = str(r.get("agree", "")).strip().lower() in ("true", "1", "yes")
        sug = (r.get("suggestion") or "").strip()
        lemma = (r.get("lemma") or "").strip()
        if not agree or not sug or sug == "undecided" or ":" not in sug:
            skipped["undecided"] += 1
            continue
        decision, entry = sug.split(":", 1)
        if decision == "exclude":
            applied["exclude"].append(lemma)     # not added to any entry (R1 does not list it either)
            continue
        entry, why = entry_of_base(lemma, entry, links, set(by_id))
        if entry is None:
            skipped[why] += 1
            skipped_rows[why].append(f"{lemma}->{sug.split(':', 1)[1]}")
            continue
        e = by_id[entry]
        if decision == "dicta_lemma":
            va, vb = (r.get("voice_a") or "").strip(), (r.get("voice_b") or "").strip()
            voice = va if va == vb and va in L.VOICES else "active"
            e.setdefault("dicta_lemmas", [])
            if lemma not in {d.get("lemma") for d in e["dicta_lemmas"]}:
                e["dicta_lemmas"].append({"lemma": lemma, "voice": voice})
                applied["dicta_lemma"].append(f"{lemma}->{entry}")
        elif decision == "shared_lemma":
            e.setdefault("shared_lemmas", [])
            if lemma not in {d.get("lemma") for d in e["shared_lemmas"]}:
                e["shared_lemmas"].append({"lemma": lemma, "other": V2_OTHER})
                applied["shared_lemma"].append(f"{lemma}->{entry}")
        else:
            skipped["unknown_decision"] += 1
    meta = raw.setdefault("meta", {})
    meta["lexicon_version"] = "v2-draft"
    meta["draft_of"] = "lexicon-v2 (Phase C candidate I-1; D-059 P5; Ori decides at G4, file level)"
    text = ("# Phase C candidate I-1 (lexicon-v2 DRAFT; hebloc.loc.ident). Not the config; Ori decides at G4.\n"
            + yaml.safe_dump(raw, allow_unicode=True, sort_keys=False, width=200))
    return text, {"applied": {k: len(v) for k, v in applied.items()}, "skipped": dict(skipped),
                  "applied_rows": {k: sorted(v) for k, v in applied.items()},
                  "skipped_rows": {k: sorted(v) for k, v in skipped_rows.items()}}


def _read_csv(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


# ============================================================================================ build
def _zone(lex_forms: dict, lex_amb: dict, eid: str, host: str) -> str:
    if host not in set(lex_forms.get(eid, [])):
        return "absent"
    p = lex_amb.get(eid, {}).get(host)
    return ("ambiguous:" + " ".join(p)) if p else "clean"


def changes(r1: L.Lexicon, cand: L.Lexicon, inventory) -> list[dict]:
    """Per entry x host: R1's zone vs the candidate's (absent / clean / ~partners), the I-2 lemma partners, and the
    host's VERB tokens per corpus (pooled inventory). Lemmas and forms only."""
    by_host: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for host, n, c in zip(inventory["host"].to_pylist(), inventory["n"].to_pylist(), inventory["corpus"].to_pylist()):
        if host:
            by_host[host][c] += n
    rows = []
    ids = sorted({e.id for e in cand.entries} | {e.id for e in r1.entries})
    for eid in ids:
        hosts = (set(r1.forms.get(eid, [])) | set(cand.forms.get(eid, [])) | set((cand.lemma_partners or {}).get(eid, {})))
        for h in sorted(hosts):
            z1, z2 = _zone(r1.forms, r1.ambiguous, eid, h), _zone(cand.forms, cand.ambiguous, eid, h)
            lp = " ".join((cand.lemma_partners or {}).get(eid, {}).get(h, []))
            if z1 == z2 and not lp:
                continue
            kind = ("lemma_partner" if z1 == z2 else "added" if z1 == "absent" else "removed" if z2 == "absent"
                    else "zone_changed")
            rows.append({"entry": eid, "host": h, "change": kind, "r1": z1, "candidate": z2, "lemma_partners": lp,
                         **{f"n_{c}": by_host[h].get(c, 0) for c in ("mikra", "hazal", "medieval", "haskala", "modern")},
                         "n_total": sum(by_host[h].values())})
    return rows


def build(cands: list[str], r1: L.Lexicon, inventory, *, git: dict, out_root: Path = IDENT_DIR,
          lexicon_path: Path = L.LEXICON_PATH, variant_evidence: Path | None = None, inventory_info: dict | None = None,
          units_path: Path | None = None, i3_keys: list[str] | None = None) -> dict:
    """Write one candidate folder (any combination of I-1 … I-4) from the CURRENT config lexicon and the pooled
    inventory. Refused if the folder exists or the draft lexicon is invalid. ``i3_keys`` (D-071, C1 part 2): I-3 is
    applied only to these entry ids (the keys whose sense screen passed); every other entry keeps R1's forms rule."""
    if "I-1" in cands and variant_evidence is None:
        raise IdentError("I-1 needs --variant-evidence <the frozen variant job's paper_variants_evidence.csv> (stage C1)")
    if i3_keys is not None:
        if "I-3" not in cands:
            raise IdentError("--i3-keys needs I-3 in --candidate")
        i3_keys = sorted(set(i3_keys))
        if not i3_keys:
            raise IdentError("--i3-keys is empty: build the candidate without I-3 instead")
        unknown = sorted(set(i3_keys) - {e.id for e in r1.entries})
        if unknown:
            raise IdentError(f"--i3-keys names entries that are not in the lexicon: {unknown}")
    lex_text = Path(lexicon_path).read_text(encoding="utf-8")
    i1 = None
    if "I-1" in cands:
        from hebloc.loc import units as U

        units_path = Path(units_path or U.UNITS_PATH)                      # D-067: base -> entry id, exactly
        lex_text, i1 = lexicon_v2_draft(lex_text, _read_csv(Path(variant_evidence)),
                                        links=U.load_raw(units_path).get("links") or {})
    lex_sha = hashlib.sha256(lex_text.encode("utf-8")).hexdigest()
    cid = candidate_id(cands, lex_sha, inventory_fingerprint(inventory), i3_keys)
    out = Path(out_root) / cid
    if (out / "manifest.json").exists():
        raise IdentError(f"{out} already exists (a candidate is built once; it is identical by design)")
    out.mkdir(parents=True, exist_ok=True)
    lpath, fpath = out / LEXICON_NAME, out / FORMS_NAME
    if "I-1" in cands:
        atomic_write_text(lex_text, lpath)
    else:
        shutil.copyfile(lexicon_path, lpath)
    draft = L.load(lpath, out / "absent.yaml", validate=False)
    probs = L.problems(draft)
    if probs:
        shutil.rmtree(out)
        raise IdentError("the candidate lexicon is invalid (a lexicon decision for Ori at C1/G4, never fixed here):\n  "
                         + "\n  ".join(probs[:20]))
    opts: dict = {}
    for c in cands:
        opts.update(OPTIONS.get(c, {}))
    if i3_keys is not None:
        opts["established_self_foreign"] = list(i3_keys)          # D-071: I-3 per key
    esf = frozenset(i3_keys) if i3_keys is not None else bool(opts.get("established_self_foreign"))
    L.write_forms(draft, inventory, fpath, inventory_info, lexicon_path=lpath, candidates=cands,
                  generated=opts.get("generated", L.FORMS_GENERATED_POLICY),
                  established_self_foreign=esf,
                  lemma_partners=bool(opts.get("lemma_partners")))
    cand = L.load(lpath, fpath)
    ch = changes(r1, cand, inventory)
    write_csv(pa.Table.from_pylist(ch) if ch else pa.table({"entry": [], "host": [], "change": []}), out / "changes.csv")
    by_kind: dict[str, int] = defaultdict(int)
    for r in ch:
        by_kind[r["change"]] += 1
    return write_manifest(out, what=f"Phase C identification candidate {'+'.join(cands)} (never the config)", git=git,
                          source={"lexicon_file": str(lexicon_path), "lexicon_file_sha256": file_sha256(Path(lexicon_path)),
                                  "variant_evidence": str(variant_evidence) if variant_evidence else None,
                                  "variant_evidence_sha256": file_sha256(Path(variant_evidence)) if variant_evidence else None,
                                  "units_file": str(units_path) if units_path else None,
                                  "units_file_sha256": file_sha256(units_path) if units_path else None,
                                  "inventory": inventory_info or {}},
                          extra={"candidate_id": cid, "candidates": cands, "ident_version": IDENT_VERSION, "options": opts,
                                 **({"i3_keys": i3_keys} if i3_keys is not None else {}),
                                 "r1_lexicon_sha256": r1.sha256, "candidate_lexicon_sha256": cand.sha256,
                                 "forms_rule": cand.forms_meta.get("rule_version"), "i1": i1,
                                 "changes_by_kind": dict(by_kind), "n_changes": len(ch),
                                 "tokens_affected": {c: sum(r[f"n_{c}"] for r in ch)
                                                     for c in ("mikra", "hazal", "medieval", "haskala", "modern")},
                                 "decided": "at C1 on dev silver by the pre-registered rules (D-059 addendum); never here"})


def load(folder: Path) -> L.Lexicon:
    """The candidate lexicon of a folder (refused if the folder is not a built candidate)."""
    folder = Path(folder)
    if not (folder / "manifest.json").exists() or not (folder / LEXICON_NAME).exists() or not (folder / FORMS_NAME).exists():
        raise IdentError(f"{folder} is not a candidate folder (hebloc loc ident build)")
    return L.load(folder / LEXICON_NAME, folder / FORMS_NAME)


def lexicon_paths(folder: Path | None) -> tuple[Path, Path]:
    if folder is None:
        return L.LEXICON_PATH, L.FORMS_PATH
    return Path(folder) / LEXICON_NAME, Path(folder) / FORMS_NAME


# ============================================================================================ G4: the frozen identification
FROZEN_ROOT = CONFIG_DIR / "ident"
FROZEN_NAME = "frozen"          # --ident frozen
#: G4 (D-072): the identification frozen for R2. It sits NEXT TO R1 (config/locative_verbs.yaml +
#: config/locative_verb_forms.yaml stay byte-identical: their lexicon_sha256 keys the frozen samples, the supplements and
#: the noun lists). The files are byte copies of the candidate decided at C1 part 2 (D-071), so ``lexicon_sha256`` is
#: the candidate's. ``lexicon-v2`` = R1's lexicon bytes (its ``meta.lexicon_version`` stays ``r1``: the bytes are
#: hashed); ``forms-v3`` = I-3 on the six keys whose sense screen passed.
FROZEN_IDENTIFICATION = {
    "decision": "D-072",
    "candidate_id": "I-3p-ee9b370a92",
    "candidate_manifest_sha256": "3b4d02fde67bb47f2287c0d6d041e2ee26fac20adf8e98ad16c5a6445bf3e0bf",
    "lexicon_version": "lexicon-v2",
    "forms_rule": "forms-v3",
    "i3_keys": ["גלל.S", "ידה.I", "כפר.S", "נזל.C", "צרר.S", "רוה.C"],
    "files": {LEXICON_NAME: "2c703641262622d3ad2442da6abda9ba895cccd239a1551d0f572b522416f89a",
              FORMS_NAME: "cde20d2eda0bc8d17cf19f86eec80ffa8e8d0faf84031d5702e08e396cbb2716",
              "changes.csv": "7d35217f49869fc217799643ae08ae19802052763f19579e5b70dbf399471ab9"},
    "lexicon_sha256": "74940f4a88a9ac089b317d46689a0dc294f93ab335a91b846b2b520ea3a30074",
    "r1_lexicon_sha256": "826929982d216049a488ab9fcd5c091b7b4d4673f228a85e9ed7cbdb5e792c59",
}


def frozen_folder(reg: dict = FROZEN_IDENTIFICATION, root: Path = FROZEN_ROOT) -> Path:
    return Path(root) / reg["candidate_id"]


def frozen(reg: dict = FROZEN_IDENTIFICATION, root: Path = FROZEN_ROOT) -> Path:
    """The frozen identification folder, after checking every file against the registry (refused on any mismatch)."""
    folder = frozen_folder(reg, root)
    if not (folder / "manifest.json").exists():
        raise IdentError(f"{folder} does not exist: the identification is not frozen yet (G4: loc ident freeze)")
    bad = [n for n, sha in reg["files"].items() if not (folder / n).exists() or file_sha256(folder / n) != sha]
    if bad:
        raise IdentError(f"the frozen identification {folder} differs from the registry ({reg['decision']}): {bad}")
    lex = L.load(folder / LEXICON_NAME, folder / FORMS_NAME)
    if lex.sha256 != reg["lexicon_sha256"]:
        raise IdentError(f"the frozen identification's lexicon_sha256 is {lex.sha256}, not {reg['lexicon_sha256']}")
    return folder


def resolve_folder(ident: str | None) -> Path | None:
    """``--ident``: None (R1, the config), ``frozen`` (the G4 identification, verified) or a candidate folder."""
    if not ident:
        return None
    return frozen() if ident == FROZEN_NAME else Path(ident)


def freeze(src: Path, *, approval: str, git: dict, reg: dict = FROZEN_IDENTIFICATION, root: Path = FROZEN_ROOT,
           r1_lexicon_path: Path = L.LEXICON_PATH) -> dict:
    """G4 (D-072): copy the decided candidate's files, byte for byte, to ``config/ident/<candidate id>/`` and write a
    new manifest (the candidate's own manifest holds local absolute paths; only its sha256 is recorded). Refused
    unless the approval names the registry's decision, the source is exactly the registered candidate (its manifest
    and every file hash), its lexicon is R1's lexicon byte for byte (lexicon-v2 = R1), and nothing is frozen yet."""
    src = Path(src)
    if approval != reg["decision"]:
        raise IdentError(f"--approval must be Ori's decision {reg['decision']} (got {approval!r})")
    mp = src / "manifest.json"
    if not mp.exists():
        raise IdentError(f"{src} is not a candidate folder")
    if file_sha256(mp) != reg["candidate_manifest_sha256"]:
        raise IdentError(f"{mp} is not the registered candidate's manifest ({reg['candidate_id']})")
    man = read_json(mp)
    if man.get("candidate_id") != reg["candidate_id"]:
        raise IdentError(f"{src} is candidate {man.get('candidate_id')}, not {reg['candidate_id']}")
    bad = [n for n, sha in reg["files"].items()
           if not (src / n).exists() or file_sha256(src / n) != sha or (man.get("files") or {}).get(n, {}).get("sha256") != sha]
    if bad:
        raise IdentError(f"the candidate's files differ from the registry / its manifest: {bad}")
    if (src / LEXICON_NAME).read_bytes() != Path(r1_lexicon_path).read_bytes():
        raise IdentError("the candidate's lexicon is not R1's lexicon byte for byte (lexicon-v2 = R1's lexicon, D-071)")
    dest = frozen_folder(reg, root)
    if dest.exists():
        raise IdentError(f"{dest} already exists (the identification is frozen once)")
    dest.mkdir(parents=True)
    try:
        for n in reg["files"]:
            shutil.copyfile(src / n, dest / n)
        lex = L.load(dest / LEXICON_NAME, dest / FORMS_NAME)
        if lex.sha256 != reg["lexicon_sha256"]:
            raise IdentError(f"the frozen lexicon_sha256 is {lex.sha256}, not {reg['lexicon_sha256']}")
        if lex.forms_meta.get("rule_version") != reg["forms_rule"]:
            raise IdentError(f"the forms rule is {lex.forms_meta.get('rule_version')}, not {reg['forms_rule']}")
        if L.forms_stale(lex, dest / LEXICON_NAME):
            raise IdentError("the forms file was generated from another lexicon")
    except Exception:
        shutil.rmtree(dest)
        raise
    return write_manifest(dest, what=f"the frozen identification for R2 ({reg['decision']}, G4): {reg['lexicon_version']} + "
                                     f"{reg['forms_rule']}, next to R1 (the config files stay R1)", git=git,
                          source={"candidate_id": reg["candidate_id"], "candidate_manifest_sha256": reg["candidate_manifest_sha256"],
                                  "candidate_git_commit": man.get("git_commit"), "candidate_ident_version": man.get("ident_version"),
                                  "candidate_created_utc": man.get("created_utc")},
                          extra={"decision": reg["decision"], "approval": approval, "stage": "G4",
                                 "lexicon_version": reg["lexicon_version"], "forms_rule": reg["forms_rule"],
                                 "i3_keys": list(reg["i3_keys"]), "lexicon_sha256": lex.sha256,
                                 "r1_lexicon_sha256": reg["r1_lexicon_sha256"],
                                 "changes_by_kind": man.get("changes_by_kind"), "n_changes": man.get("n_changes"),
                                 "tokens_affected": man.get("tokens_affected")})


# ============================================================================================ C1: dev effects
DEV_SPLIT = "dev"
EFFECTS = ("same", "rekeyed", "dropped", "added")


def _key_parts(instance_key: str) -> tuple[str, int, int]:
    sent_id, piece, word = instance_key.rsplit("|", 2)
    return sent_id, int(piece), int(word)


def dev_items(*, gold_dir: Path | None = None, paper_path: Path | None = None) -> list[dict]:
    """The C1 items: the frozen samples' DEV split (Mikra, Modern) and the paper examples whose status is ``dev``.
    Nothing of another split is returned (D-057 / P8: validation and test are read only at G5 / G6)."""
    from hebloc.loc import gold as G
    from hebloc.loc import score as S

    out = []
    for corpus, fz in sorted(G.FROZEN_SAMPLES.items()):
        p = Path(gold_dir or G.GOLD_DIR) / corpus / fz["sample_id"] / "sample.csv"
        for r in _read_csv(p):
            if r["split"] != DEV_SPLIT:
                continue
            out.append({"kind": "sample", "corpus": corpus, "item_id": r["item_id"], "instance_key": r["instance_key"],
                        "stratum": r["stratum"], "sample_verb_key": r["verb_key"], "paper_entry": ""})
    for r in _read_csv(Path(paper_path or S.PAPER_EXAMPLES)):
        if r["status"] != DEV_SPLIT:
            continue
        out.append({"kind": "paper", "corpus": "mikra", "item_id": f"paper:{r['where']}:{r['ref']}",
                    "instance_key": r["instance_key"], "stratum": "", "sample_verb_key": "", "paper_entry": r["entry_id"]})
    return out


def _tokens_of(items: list[dict], source) -> dict[str, tuple]:
    """(lemma, host, upos) of each item's token, by (sent_id, piece_idx, word_idx)."""
    from hebloc.loc.source import connect

    con = connect()
    out: dict[str, tuple] = {}
    for corpus in sorted({x["corpus"] for x in items}):
        want = [x for x in items if x["corpus"] == corpus]
        parts = [_key_parts(x["instance_key"]) for x in want]
        con.register("want", pa.table({"sent_id": [p[0] for p in parts], "piece_idx": [p[1] for p in parts],
                                       "word_idx": [p[2] for p in parts], "instance_key": [x["instance_key"] for x in want]}))
        for run in source.runs(corpus):
            rel = source.tokens_sql(run, ("sent_id", "piece_idx", "word_idx", "lemma", "host", "upos"))
            for k, lemma, host, upos in con.sql(
                    f"SELECT w.instance_key, t.lemma, t.host, t.upos FROM {rel} t "
                    "JOIN want w USING (sent_id, piece_idx, word_idx)").fetchall():
                out[k] = (lemma, host, upos)
        con.unregister("want")
    return out


def dev_effects(folder: Path, source, r1: L.Lexicon, *, git: dict, labels: dict[str, list[dict]] | None = None,
                gold_dir: Path | None = None, paper_path: Path | None = None) -> dict:
    """C1 (D-067): R1 vs the candidate ``folder`` on every dev item and dev paper example. Per item: R1's key and the
    candidate's (the same identification function, two indexes), the effect (same / rekeyed / dropped / added) and its
    label: the dev SILVER ``is_target_verb`` (hash-checked by ``score.load_gold``; only the dev split can be read) or,
    for a paper example, the paper's verb (R1 right iff the entry is one of R1's members). Writes
    ``<folder>/dev/dev_effects.csv`` + ``summary.json`` + manifest (ids, keys and labels; no corpus text)."""
    from hebloc.loc import identify as ID
    from hebloc.loc import score as S

    folder = Path(folder)
    cand = load(folder)
    items = dev_items(gold_dir=gold_dir, paper_path=paper_path)
    if labels is None:
        labels = {c: S.load_gold(c, DEV_SPLIT) for c in sorted({x["corpus"] for x in items if x["kind"] == "sample"})}
    lab = {(c, r["instance_key"]): r for c, rows in labels.items() for r in rows if r.get("split", DEV_SPLIT) == DEV_SPLIT}
    toks = _tokens_of(items, source)
    i1, ic = ID.build_index(r1), ID.build_index(cand)
    rows, problems = [], []
    for x in items:
        t = toks.get(x["instance_key"])
        if t is None:
            problems.append(f"token not found: {x['instance_key']}")
            continue
        a, b = ID.identify(i1, *t), ID.identify(ic, *t)
        ka, kb = (a or {}).get("verb_key", ""), (b or {}).get("verb_key", "")
        # a NONPAPER item (§6, key lemma:<lemma> / form:<form>) has no R1 lexicon key; a candidate may add one
        nonpaper = x["sample_verb_key"].startswith(("lemma:", "form:"))
        if x["kind"] == "sample" and ka != ("" if nonpaper else x["sample_verb_key"]):
            problems.append(f"R1 key {ka!r} != the frozen sample's {x['sample_verb_key']!r} ({x['item_id']})")
        effect = ("same" if ka == kb else "dropped" if not kb else "added" if not ka else "rekeyed")
        if x["kind"] == "sample":
            g = lab.get((x["corpus"], x["instance_key"])) or {}
            itv, status = g.get("is_target_verb", ""), g.get("silver_status", "missing")
            r1_wrong = {"N": "yes", "Y": "no"}.get(itv, "unknown")
        else:
            itv, status = "", "paper"
            r1_wrong = "no" if x["paper_entry"] in (a or {}).get("members", []) else "yes"
        rows.append({**{k: x[k] for k in ("kind", "corpus", "item_id", "instance_key", "stratum", "paper_entry")},
                     "sample_key": x["sample_verb_key"],
                     "lemma": t[0], "match_method_r1": (a or {}).get("match_method", ""), "r1_key": ka, "cand_key": kb,
                     "effect": effect, "is_target_verb": itv, "silver_status": status, "r1_wrong": r1_wrong})
    if problems:
        raise IdentError("dev effects refused:\n  " + "\n  ".join(problems[:20]))
    summ: dict = {}
    for kind in ("sample", "paper"):
        for corpus in sorted({r["corpus"] for r in rows if r["kind"] == kind}):
            sub = [r for r in rows if r["kind"] == kind and r["corpus"] == corpus]
            summ[f"{kind}:{corpus}"] = {
                "n": len(sub), "effects": {e: sum(r["effect"] == e for r in sub) for e in EFFECTS},
                "r1_wrong": {w: sum(r["r1_wrong"] == w for r in sub) for w in ("yes", "no", "unknown")},
                "changed_r1_wrong": {w: sum(r["r1_wrong"] == w for r in sub if r["effect"] != "same")
                                     for w in ("yes", "no", "unknown")}}
    out = folder / "dev"
    out.mkdir(exist_ok=True)
    write_csv(pa.Table.from_pylist(rows), out / "dev_effects.csv")
    atomic_write_text(json.dumps(summ, ensure_ascii=False, indent=1), out / "summary.json")
    return write_manifest(out, what=f"C1 dev effects of candidate {folder.name} (dev split + dev paper examples only)",
                          git=git, source={"candidate": folder.name,
                                           "candidate_manifest_sha256": file_sha256(folder / "manifest.json"),
                                           "r1_lexicon_sha256": r1.sha256, "source": source.kind,
                                           "labels": "dev SILVER via score.load_gold (frozen_file_ok)"},
                          extra={"summary": summ, "n_items": len(rows)})


# ============================================================================================ C1 part 2 (D-071)
# The pre-registered rules (D-059 addendum) applied to the supplement DEV silver and the I-3 sense screens, with the
# readings Ori fixed at C1 part 2 (D-071):
#   1. the lexicon / forms file is shared, so BOTH corpora must pass (I-1 / I-4: >= 0.80 in Mikra AND Modern; I-3: the
#      rule holds in every corpus with screened instances of the key; a corpus with none does not vote);
#   2. attribution by re-identification: candidate X's precision is over the supplement dev items that X ALONE
#      identifies (the same identification function as dev_effects); the stratum labels are reported alongside;
#   3. precision = the raw share (D-057's threshold); the calibrated-weight estimate and a Wilson interval are reported,
#      never used for the decision;
#   4. is_target_verb is read from every final row, whatever its silver_status (identification, as the scorer does);
#      an empty value is left out and counted, and the decision is also shown under both bounds (unknown = Y / N).
PRECISION_MIN = 0.80                    # D-059 addendum: "stratum dev precision in the supplement >= 0.80" (D-057)
PART2_DIR = IDENT_DIR / "C1-part2"
PART2_CORPORA = ("mikra", "modern")     # the two corpora with a frozen sample, a supplement and a screen


def wilson(k: int, n: int, z: float = 1.96) -> list[float] | None:
    if not n:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def _tally(vals: list[str]) -> dict:
    return {"n": len(vals), "Y": sum(v == "Y" for v in vals), "N": sum(v == "N" for v in vals),
            "unknown": sum(v not in ("Y", "N") for v in vals)}


def _precision(t: dict, weights: list[tuple[str, float]] | None = None) -> dict:
    """Raw precision over the known labels, its bounds (unknown = N / unknown = Y), the rule at each, Wilson."""
    y, k, u = t["Y"], t["Y"] + t["N"], t["unknown"]
    p = y / k if k else None
    lo = y / (k + u) if (k + u) else None
    hi = (y + u) / (k + u) if (k + u) else None
    out = {**t, "precision": None if p is None else round(p, 4), "bound_unknown_N": None if lo is None else round(lo, 4),
           "bound_unknown_Y": None if hi is None else round(hi, 4), "wilson95": wilson(y, k),
           "passes": p is not None and p >= PRECISION_MIN,
           "passes_unknown_N": lo is not None and lo >= PRECISION_MIN,
           "passes_unknown_Y": hi is not None and hi >= PRECISION_MIN}
    if weights is not None:
        wk = sum(w for v, w in weights if v in ("Y", "N"))
        out["weighted_precision"] = round(sum(w for v, w in weights if v == "Y") / wk, 4) if wk else None
    out["bound_flip"] = len({out["passes"], out["passes_unknown_N"], out["passes_unknown_Y"]}) > 1
    return out


def supplement_effects(candidates: dict[str, Path], source, r1: L.Lexicon, *, git: dict,
                       labels: dict[str, list[dict]] | None = None, gold_dir: Path | None = None,
                       out: Path = PART2_DIR / "supplement") -> dict:
    """C1 part 2 (D-071): every DEV item of every registered supplement (gold.FROZEN_SUPPLEMENTS), re-identified by
    R1 (must give no key: a supplement holds new tokens only) and by each named candidate folder (``name -> folder``,
    the name being the candidate's ``+``-joined list). The candidate the supplement was drawn from (same lexicon
    sha256 as the supplement manifest's ``new_lexicon_sha256``) must identify every item. Labels: the dev SILVER of
    the supplement (``score.load_gold``, hash-checked; only the dev split can be read). Writes
    ``supplement_effects.csv`` + ``summary.json`` + manifest (ids, keys, labels; no corpus text)."""
    from hebloc.loc import gold as G
    from hebloc.loc import identify as ID
    from hebloc.loc import manifest as M
    from hebloc.loc import score as S

    gdir = Path(gold_dir or G.GOLD_DIR)
    cands = {name: load(Path(f)) for name, f in sorted(candidates.items())}
    idx = {name: ID.build_index(lex) for name, lex in cands.items()}
    i1 = ID.build_index(r1)
    items, sources, problems = [], {}, []
    for corpus in sorted(G.FROZEN_SUPPLEMENTS):
        for sid in sorted(G.FROZEN_SUPPLEMENTS[corpus]):
            folder = gdir / corpus / sid
            man = M.read_json(folder / "manifest.json")
            drawn_from = [n for n, lex in cands.items() if lex.sha256 == man.get("new_lexicon_sha256")]
            if not drawn_from:
                problems.append(f"{sid}: none of the named candidates has its new lexicon "
                                f"{str(man.get('new_lexicon_sha256', ''))[:12]}")
            sources[sid] = {"corpus": corpus, "sample_csv_sha256": file_sha256(folder / "sample.csv"),
                            "drawn_from": drawn_from[0] if drawn_from else None}
            for r in _read_csv(folder / "sample.csv"):
                if r["split"] != DEV_SPLIT:
                    continue
                items.append({"corpus": corpus, "sample_id": sid, "item_id": r["item_id"], "instance_key": r["instance_key"],
                              "supplement_stratum": r["candidate"], "gold_stratum": r["gold_stratum"],
                              "supplement_key": r["verb_key"], "weight": float(r["weight"])})
    if problems:
        raise IdentError("supplement effects refused:\n  " + "\n  ".join(problems))
    if labels is None:
        labels = {c: S.load_gold(c, DEV_SPLIT) for c in sorted({x["corpus"] for x in items})}
    if any(r.get("split", DEV_SPLIT) != DEV_SPLIT for rows in labels.values() for r in rows):
        raise IdentError("a label row of another split than dev was given: refused (D-057 / P8)")
    lab = {(c, r.get("sample_id", ""), r["instance_key"]): r for c, rows in labels.items() for r in rows}
    toks = _tokens_of(items, source)
    rows = []
    for x in items:
        t = toks.get(x["instance_key"])
        if t is None:
            problems.append(f"token not found: {x['instance_key']}")
            continue
        if ID.identify(i1, *t):
            problems.append(f"R1 identifies the supplement item {x['item_id']} (a supplement holds new tokens only)")
        keys = {n: (ID.identify(ix, *t) or {}).get("verb_key", "") for n, ix in idx.items()}
        df = sources[x["sample_id"]]["drawn_from"]
        if not keys[df]:
            problems.append(f"{x['item_id']}: the candidate it was drawn from ({df}) does not identify it")
        g = lab.get((x["corpus"], x["sample_id"], x["instance_key"]))
        rows.append({**{k: x[k] for k in ("corpus", "sample_id", "item_id", "instance_key", "supplement_stratum",
                                         "gold_stratum", "supplement_key")},
                     "lemma": t[0], "host": t[1], **{f"key[{n}]": keys[n] for n in sorted(keys)},
                     "is_target_verb": (g or {}).get("is_target_verb", ""),
                     "silver_status": (g or {}).get("silver_status", "missing"), "weight": x["weight"]})
    if problems:
        raise IdentError("supplement effects refused:\n  " + "\n  ".join(problems[:20]))
    summ: dict = {"by_candidate": {}, "by_stratum": {}, "missing_labels": sum(r["silver_status"] == "missing" for r in rows)}
    for corpus in sorted({r["corpus"] for r in rows}):
        sub = [r for r in rows if r["corpus"] == corpus]
        for n in sorted(cands):
            mine = [r for r in sub if r[f"key[{n}]"]]
            summ["by_candidate"][f"{n}:{corpus}"] = _precision(_tally([r["is_target_verb"] for r in mine]),
                                                                [(r["is_target_verb"], r["weight"]) for r in mine])
        for st in sorted({r["supplement_stratum"] for r in sub}):
            summ["by_stratum"][f"{st}:{corpus}"] = _tally([r["is_target_verb"] for r in sub if r["supplement_stratum"] == st])
    Path(out).mkdir(parents=True, exist_ok=True)
    write_csv(pa.Table.from_pylist(rows), Path(out) / "supplement_effects.csv")
    atomic_write_text(json.dumps(summ, ensure_ascii=False, indent=1), Path(out) / "summary.json")
    return write_manifest(Path(out), what="C1 part 2: supplement DEV items re-identified per candidate (D-071)", git=git,
                          source={"candidates": {n: {"folder": Path(f).name,
                                                     "manifest_sha256": file_sha256(Path(f) / "manifest.json"),
                                                     "lexicon_sha256": cands[n].sha256} for n, f in sorted(candidates.items())},
                                  "supplements": sources, "r1_lexicon_sha256": r1.sha256, "source": source.kind,
                                  "labels": "supplement dev SILVER via score.load_gold (frozen_file_ok)"},
                          extra={"summary": summ, "n_items": len(rows), "threshold": PRECISION_MIN,
                                 "readings": "D-071: attribution by re-identification; raw precision decides; "
                                             "weighted + Wilson reported; unknown left out, both bounds shown"})


def screen_tally(draws: list[Path], *, git: dict, final_dir: Path | None = None, frozen_path: Path | None = None,
                 out: Path = PART2_DIR / "screen") -> dict:
    """C1 part 2 (D-071): per I-3 screen draw folder, the received SILVER file of its job (``screen-<corpus>-<items
    hash>``; hash-checked by ``frozen_file_ok`` and must belong to that job), whose items must equal the draw's
    ``ids.csv`` exactly. Per key (the draw's ``stratum`` = the entry) and corpus: n, Y, N, unknown and the
    pre-registered rule (the change applies when <= SCREEN_MAX_VERB are the verb), also with unknown = Y. A key the
    draw lists as affected but with no instance is reported with n = 0 (it has no vote)."""
    from hebloc.loc import draws as DR
    from hebloc.loc import silver as SV

    fdir = Path(final_dir or SV.FINAL_DIR)
    fpath = Path(frozen_path or SV.FROZEN_PATH)
    rows, sources, problems = [], {}, []
    for d in sorted(Path(x) for x in draws):
        ids, man = DR.read_ids(d)
        if man.get("kind") != "screen":
            problems.append(f"{d}: not a screen draw")
            continue
        corpus = man["corpus"]
        jid = SV.job_id("instances", corpus, purpose="screen", ids_sha256=man["items_sha256"])
        f = fdir / "other" / jid / f"{jid}_silver.csv"
        if not f.exists():
            problems.append(f"{f}: not received")
            continue
        ok, who = SV.frozen_file_ok(f, fpath)
        if not ok or who != jid:
            problems.append(f"{f.name}: refused ({who})")
            continue
        lab = _read_csv(f)
        if any(r.get("label_source") != "ai" for r in lab):
            problems.append(f"{f.name}: every SILVER row must have label_source = ai")
        if sorted((r["item_id"], r["instance_key"]) for r in lab) != sorted((r["item_id"], r["instance_key"]) for r in ids):
            problems.append(f"{f.name}: its items differ from the draw's ids.csv ({d.name})")
            continue
        by_id = {r["item_id"]: r for r in lab}
        sources[d.name] = {"corpus": corpus, "job_id": jid, "silver_sha256": file_sha256(f),
                           "ids_sha256": file_sha256(d / "ids.csv"), "items_sha256": man["items_sha256"],
                           "affected": sorted(man.get("affected", {}))}
        for r in ids:
            g = by_id[r["item_id"]]
            rows.append({"corpus": corpus, "draw_id": d.name, "item_id": r["item_id"], "instance_key": r["instance_key"],
                         "entry": r["stratum"], "verb_key": r["verb_key"], "is_target_verb": g.get("is_target_verb", ""),
                         "member": g.get("member", ""), "silver_status": g.get("silver_status", "")})
    if problems:
        raise IdentError("screen tally refused:\n  " + "\n  ".join(problems))
    keys: dict = {}
    for name, s in sorted(sources.items()):
        corpus = s["corpus"]
        for e in sorted({x["entry"] for x in rows if x["draw_id"] == name} | set(s["affected"])):
            t = _tally([x["is_target_verb"] for x in rows if x["draw_id"] == name and x["entry"] == e])
            y, u = t["Y"], t["unknown"]
            keys[f"{e}:{corpus}"] = {**t, "entry": e, "corpus": corpus,
                                     "applies": None if not t["n"] else y <= DR.SCREEN_MAX_VERB,
                                     "applies_unknown_Y": None if not t["n"] else y + u <= DR.SCREEN_MAX_VERB,
                                     "bound_flip": bool(t["n"]) and (y <= DR.SCREEN_MAX_VERB) != (y + u <= DR.SCREEN_MAX_VERB)}
    Path(out).mkdir(parents=True, exist_ok=True)
    write_csv(pa.Table.from_pylist(rows), Path(out) / "screen_items.csv")
    atomic_write_text(json.dumps(keys, ensure_ascii=False, indent=1), Path(out) / "summary.json")
    return write_manifest(Path(out), what="C1 part 2: the I-3 sense screens per key (D-071)", git=git,
                          source={"draws": sources, "frozen_silver_sha256": file_sha256(fpath)},
                          extra={"keys": keys, "n_items": len(rows), "max_verb": DR.SCREEN_MAX_VERB,
                                 "rule": f"per key and corpus: the I-3 change applies when <= {DR.SCREEN_MAX_VERB} of the "
                                         "screened instances are the verb (is_target_verb = Y); fewer than 15: decided on "
                                         "what exists (D-070)"})


def decide(supplement_summary: dict, screen_keys: dict, *, corpora: tuple[str, ...] = PART2_CORPORA) -> dict:
    """The C1 part 2 decisions (D-071 readings). I-1 / I-4: adopted iff ``passes`` in EVERY corpus (a corpus with no
    labelled item that the candidate alone identifies cannot pass). I-3: per key, the corpora with screened instances
    vote; the change applies iff every voter applies it; a key with no voter keeps R1. Bound flips are listed."""
    out: dict = {"I-1": {}, "I-4": {}, "I-3": {"keys": {}}, "flags": []}
    for cand in ("I-1", "I-4"):
        per = {c: supplement_summary["by_candidate"].get(f"{cand}:{c}") for c in corpora}
        adopted = all(p is not None and p["passes"] for p in per.values())
        out[cand] = {"per_corpus": per, "adopted": adopted,
                     "adopted_unknown_N": all(p is not None and p["passes_unknown_N"] for p in per.values()),
                     "adopted_unknown_Y": all(p is not None and p["passes_unknown_Y"] for p in per.values())}
        if len({adopted, out[cand]["adopted_unknown_N"], out[cand]["adopted_unknown_Y"]}) > 1:
            out["flags"].append(f"{cand}: the decision depends on the unknown labels")
        for c, p in per.items():
            if p is None or not (p["Y"] + p["N"]):
                out["flags"].append(f"{cand}: no labelled item that it alone identifies in {c} (cannot pass)")
    for e in sorted({v["entry"] for v in screen_keys.values()}):
        votes = {v["corpus"]: v for v in screen_keys.values() if v["entry"] == e and v["n"]}
        applies = bool(votes) and all(v["applies"] for v in votes.values())
        applies_u = bool(votes) and all(v["applies_unknown_Y"] for v in votes.values())
        out["I-3"]["keys"][e] = {"voters": {c: {k: v[k] for k in ("n", "Y", "N", "unknown", "applies")}
                                            for c, v in sorted(votes.items())},
                                 "applies": applies, "applies_unknown_Y": applies_u, "no_voter": not votes}
        if applies != applies_u:
            out["flags"].append(f"I-3 {e}: the decision depends on the unknown labels")
    out["I-3"]["applied_keys"] = sorted(e for e, v in out["I-3"]["keys"].items() if v["applies"])
    out["i3_keys"] = out["I-3"]["applied_keys"]
    out["adopted"] = [c for c in ("I-1", "I-3", "I-4") if (out["i3_keys"] if c == "I-3" else out[c]["adopted"])]
    return out


def decide_and_write(*, git: dict, part2: Path = PART2_DIR) -> dict:
    """Read the two summaries written by :func:`supplement_effects` and :func:`screen_tally`, apply :func:`decide`,
    write ``<part2>/decision/decision.json`` + manifest."""
    from hebloc.loc import manifest as M

    sp, sc = Path(part2) / "supplement", Path(part2) / "screen"
    for f in (sp / "manifest.json", sc / "manifest.json"):
        if not f.exists():
            raise IdentError(f"{f} not found: run loc ident supplement and loc ident screen first")
    if M.verify(sp) or M.verify(sc):
        raise IdentError("the supplement / screen outputs do not verify (loc verify): refused")
    d = decide(json.loads((sp / "summary.json").read_text(encoding="utf-8")),
               json.loads((sc / "summary.json").read_text(encoding="utf-8")))
    out = Path(part2) / "decision"
    out.mkdir(parents=True, exist_ok=True)
    atomic_write_text(json.dumps(d, ensure_ascii=False, indent=1), out / "decision.json")
    return write_manifest(out, what="C1 part 2: the I-1 / I-3 / I-4 decisions by the pre-registered rules (D-059 addendum; "
                                    "readings D-071)", git=git,
                          source={"supplement_manifest_sha256": file_sha256(sp / "manifest.json"),
                                  "screen_manifest_sha256": file_sha256(sc / "manifest.json")},
                          extra={"adopted": d["adopted"], "i3_keys": d["i3_keys"], "flags": d["flags"]})
