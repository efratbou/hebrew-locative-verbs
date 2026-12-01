"""Publication-hygiene inspection of commits BEFORE they are pushed anywhere (D-082 checkpoint B, D-083).

Report-only tool outside `src/`. Read-only on the repo. It inspects EVERY blob version introduced by the commits of
a range (not only the final tree), because once a commit reaches GitHub it cannot be fully withdrawn: a pull
request's commits stay in the base repository (`refs/pull/<n>/head`) even after a force-push or a deleted fork.

    uv run python scripts/publication_hygiene.py --range origin/main..HEAD --profile s6

Checks (any FAIL -> exit 1; nothing is pushed until it passes):
- paths: no forbidden path or type (corpora, data/, parquet, archives, SILVER label / pass / job files, transcripts,
  access logs, QC files, audit or example sheets, outbox, course documents, team identity); with `--profile s6` (or
  `--allow`), every touched path must be a permitted one, and with `--add-only` (implied by s6) only added, never
  modified or deleted;
- size: no blob over 2,000,000 bytes (the limit of tests/test_repo_hygiene.py);
- secrets (keys, tokens, passwords) and local user paths (C:\\Users\\<name>) inside any text blob;
- corpus text: no span of 8 or more consecutive Hebrew words (niqqud removed) that occurs in any of the five corpora
  (text_norm and text_raw of every unit). The scan carries its own positive control: real 8-grams taken from each
  corpus must be found, or the scan is reported as broken.
Reported, not failed: the author / committer emails of the range (use your GitHub noreply address), binary blobs
(a PDF is checked through the Markdown it is built from).

Corpus source (`--corpus-root`): a folder holding `<corpus>/*.parquet` with `sent_id`, `text_norm`, `text_raw`:
`data/units` (default, if present) or the analysis package's `data/sentences`.
"""
import argparse
import json
import random
import re
import subprocess
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

N = 8
MAX_BYTES = 2_000_000
CORPORA = ("mikra", "hazal", "medieval", "haskala", "modern")
HEB_WORD = re.compile(r"[א-ת]+")
MARKS = re.compile(r"[֑-ֽֿ-ׇ]")  # niqqud + te'amim

PROFILES = {
    "s6": [r"^docs/SECTION_6(_SUPPLEMENT)?\.md$", r"^docs/pdf/SECTION_6(_SUPPLEMENT)?\.pdf$", r"^results/s6/",
           r"^scripts/section6_[A-Za-z0-9_]+\.py$"],
}
FORBIDDEN_PATH = [
    (r"^corpora/", "corpus file"), (r"^data/", "data/ file"), (r"\.parquet$", "parquet"),
    (r"\.(pptx|docx|xlsx|zip|7z|rar|tar|gz|duckdb|sqlite|jsonl)$", "binary / archive / transcript type"),
    (r"^(?!docs/pdf/).*\.pdf$", "PDF outside docs/pdf/"), (r"(^|/)\.env", "env file"),
    (r"_silver\.csv$", "SILVER label file"), (r"silver/(jobs|final|received|canary)/", "silver job data"),
    (r"(^|/)passes?/", "silver pass data"), (r"items\.json$", "silver job input (corpus text)"),
    (r"transcript", "transcript"), (r"access(_log)?\.json$", "access log"), (r"identity\.json$", "team identity"),
    (r"pilot_audit(_words)?\.csv$", "D-042 audit sheet"), (r"_examples\.csv$", "example-sentence sheet"),
    (r"(^|/)sheets?/", "sheet folder"), (r"FAILURE_REASONS", "QC failure reasons"), (r"QC_STOP", "QC stop file"),
    (r"(^|/)outbox/", "outbox"), (r"(^|/)incoming/", "incoming delivery"),
    (r"project\.pdf|DoronDubnov|nlp-intro", "course document"),
]
SECRET = re.compile(r"(sk-[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{20,}|github_pat_|AKIA[0-9A-Z]{16}|BEGIN [A-Z ]*PRIVATE KEY|"
                    r"(api[_-]?key|secret|password|passwd|token)\s*[:=]\s*['\"][^'\"]{8,})", re.I)
USERPATH = re.compile(r"[A-Za-z]:[\\/]+Users[\\/]+[^\\/\s\"'`]+", re.I)


def norm_words(text: str) -> list[str]:
    return HEB_WORD.findall(MARKS.sub("", text.replace("־", " ")))


def git(repo, *args, binary=False):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=True)
    return r.stdout if binary else r.stdout.decode("utf-8", "replace")


def scan_file(args):
    path, firsts, ngrams = args
    import pyarrow.parquet as pq

    hits = defaultdict(set)
    pf = pq.ParquetFile(path)
    for batch in pf.iter_batches(columns=["sent_id", "text_norm", "text_raw"], batch_size=50_000):
        d = batch.to_pydict()
        for sid, tn, tr in zip(d["sent_id"], d["text_norm"], d["text_raw"]):
            for text in {tn or "", tr or ""}:
                w = norm_words(text)
                for i in range(len(w) - N + 1):
                    if w[i] in firsts:
                        g = " ".join(w[i:i + N])
                        if g in ngrams and len(hits[g]) < 3:
                            hits[g].add(sid)
    return path, {g: sorted(s) for g, s in hits.items()}


def controls(files_by_corpus: dict) -> dict:
    """Two real 8-grams from the first file of every corpus (the scan must find them)."""
    import pyarrow.parquet as pq

    rnd = random.Random(7)
    out = {}
    for c, files in files_by_corpus.items():
        texts = pq.ParquetFile(files[0]).read_row_group(0, columns=["text_norm"]).column(0).to_pylist()
        picked = []
        for t in rnd.sample(texts, min(500, len(texts))):
            w = norm_words(t or "")
            if len(w) >= N + 2:
                picked.append(" ".join(w[1:1 + N]))
            if len(picked) == 2:
                break
        for g in picked:
            out[g] = c
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--repo", type=Path, default=Path("."))
    ap.add_argument("--range", required=True, help="commits to inspect, e.g. origin/main..HEAD")
    ap.add_argument("--profile", choices=sorted(PROFILES))
    ap.add_argument("--allow", action="append", default=[], help="regex of a permitted path (repeatable)")
    ap.add_argument("--add-only", action="store_true")
    ap.add_argument("--corpus-root", type=Path, action="append",
                    help="folder with <corpus>/*.parquet (default: data/units, else the package's data/sentences)")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--out", type=Path, help="write the full report (JSON) here; keep it outside the repo or in data/")
    a = ap.parse_args()
    repo = a.repo.resolve()
    allow = a.allow + (PROFILES[a.profile] if a.profile else [])
    add_only = a.add_only or a.profile == "s6"

    roots = a.corpus_root or [p for p in (repo / "data" / "units", repo / "data" / "share" / "hebloc-analysis-pack" /
                                          "data" / "sentences") if p.exists()][:1]
    files_by_corpus = {}
    for c in CORPORA:
        fs = sorted(str(f) for r in roots for f in (r / c).rglob("*.parquet"))
        if not fs:
            raise SystemExit(f"no corpus files for {c} under {roots}: pass --corpus-root")
        files_by_corpus[c] = fs

    commits = git(repo, "rev-list", "--reverse", a.range).split()
    if not commits:
        raise SystemExit(f"the range {a.range} has no commits")
    emails = sorted(set(git(repo, "log", "--format=%ae%n%ce", a.range).split()))
    blobs, touched = {}, defaultdict(set)
    for c in commits:
        for line in git(repo, "diff-tree", "-r", "--no-commit-id", "-M", "--root", c).splitlines():
            meta, *paths = line.split("\t")
            _, _, _, new_sha, status = meta.split()
            p = paths[-1]
            touched[p].add(status[0])
            if status[0] != "D":
                blobs.setdefault(new_sha, set()).add((c[:7], p))

    fail = defaultdict(list)
    for p, st in sorted(touched.items()):
        for pat, why in FORBIDDEN_PATH:
            if re.search(pat, p, re.I):
                fail["forbidden_path"].append(f"{p}: {why}")
        if allow and not any(re.search(r, p) for r in allow):
            fail["not_permitted"].append(p)
        if add_only and st - {"A"}:
            fail["not_add_only"].append(f"{p}: {''.join(sorted(st))}")
    ngrams, lines, binary = {}, {}, []
    for sha, locs in blobs.items():
        paths = sorted({p for _, p in locs})
        size = int(git(repo, "cat-file", "-s", sha).strip())
        if size > MAX_BYTES:
            fail["too_large"].append(f"{paths}: {size:,} bytes")
        raw = git(repo, "cat-file", "-p", sha, binary=True)
        if b"\x00" in raw[:8000]:
            binary.append(paths)
            continue
        text = raw.decode("utf-8", "replace")
        for m in SECRET.finditer(text):
            fail["secret"].append(f"{paths}: {m.group(0)[:40]}")
        for u in sorted(set(USERPATH.findall(text))):
            fail["user_path"].append(f"{paths}: {u}")
        for ln, line in enumerate(text.splitlines(), 1):
            w = norm_words(line)
            if len(w) >= N:
                lines[(sha, ln)] = w
                for i in range(len(w) - N + 1):
                    ngrams.setdefault(" ".join(w[i:i + N]), True)

    ctrl = controls(files_by_corpus)
    wanted = set(ngrams) | set(ctrl)
    firsts = {g.split(" ", 1)[0] for g in wanted}
    corpus_of = {f: c for c, fs in files_by_corpus.items() for f in fs}
    matched = defaultdict(lambda: defaultdict(list))
    print(f"scanning {len(ngrams):,} Hebrew 8-grams of {len(blobs)} blob versions against "
          f"{len(corpus_of)} corpus files ...", flush=True)
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        for path, hits in ex.map(scan_file, [(f, firsts, wanted) for f in corpus_of]):
            for g, sids in hits.items():
                matched[g][corpus_of[path]].extend(sids)
    control_found = {g: c in matched.get(g, {}) for g, c in ctrl.items()}
    if not all(control_found.values()):
        fail["scan_broken"].append(f"positive control not found: {[g for g, ok in control_found.items() if not ok]}")

    spans = []
    for (sha, ln), w in lines.items():
        flags = [(" ".join(w[i:i + N]) in matched) for i in range(len(w) - N + 1)]
        i = 0
        while i < len(flags):
            if not flags[i]:
                i += 1
                continue
            j, corp = i, set()
            while j < len(flags) and flags[j]:
                corp |= set(matched[" ".join(w[j:j + N])])
                j += 1
            spans.append({"paths": sorted({p for _, p in blobs[sha]}), "line": ln, "words": j - i + N - 1,
                          "corpora": sorted(corp)})
            i = j
    for s in spans:
        fail["corpus_text"].append(f"{s['paths']} line {s['line']}: {s['words']} words from {s['corpora']}")

    report = {"range": a.range, "commits": len(commits), "paths": len(touched), "blob_versions": len(blobs),
              "hebrew_8grams": len(ngrams), "corpus_files": len(corpus_of), "corpus_roots": [str(r) for r in roots],
              "positive_control": f"{sum(control_found.values())}/{len(control_found)}",
              "permitted_paths": allow, "add_only": add_only, "emails": emails, "binary_blobs": binary,
              "fail": {k: v for k, v in fail.items()}}
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "fail"}, ensure_ascii=False))
    for k, v in fail.items():
        for item in v[:20]:
            print(f"FAIL {k}: {item}")
    print("PUBLICATION HYGIENE: PASS" if not fail else
          f"PUBLICATION HYGIENE: FAIL ({sum(len(v) for v in fail.values())} finding(s)) - push nothing")
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
