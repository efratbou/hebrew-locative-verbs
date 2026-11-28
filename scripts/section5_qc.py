"""Numeric QC for the §5 chapter (docs/SECTION_5.md) and its supplement
(docs/SECTION_5_SUPPLEMENT.md), O5b, D-081.

Every number either file takes from the results carries a hidden tag right after it:
    <!--e:EVIDENCE_ID-->   a value in results/loc/section5_figures/evidence_map.csv
    <!--p:PAGE-->          a number quoted from the paper (checked by hand against the PDF)
This script
  1. checks every e-tag: the printed value must equal the evidence value (formatting rules below);
  2. scans both files for numbers WITHOUT a tag; each must be a structural number
     (section, table, figure, page, footnote, example, k / m, 95% intervals) or repeat a tagged
     value printed in either file; anything else is reported as untraced;
  3. rewrites the traceability table (supplement section נ3, between the APPENDIX-A markers).
Exit code 1 if any check fails.

Run:  uv run python scripts/section5_qc.py [--no-write]
Formatting rules: "12,016" = 12016; "69.0%" = share 0.690 (within 0.05 percentage points);
"0.202" = 0.2023 rounded to the printed decimals; "3/19" exact; "a–b" ranges against "[lo, hi]";
"11 (55.0%)" against "11 (0.55)"; Hebrew class labels against their codes.
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "SECTION_5.md"
SUPP = ROOT / "docs" / "SECTION_5_SUPPLEMENT.md"
DOCS = [("פרק", DOC), ("משלים", SUPP)]
EMAP = ROOT / "results" / "loc" / "section5_figures" / "evidence_map.csv"

LABELS = {"עדות לא מספקת": "INSUFFICIENT_EVIDENCE", "אין עדות חזקה": "NO_STRONG_EVIDENCE",
          "אין מפתח": "ABSENT"}
NUM = r"\d[\d,]*(?:\.\d+)?%?"
PRINTED = re.compile(
    r"(`[^`]+`|\d+/\d+|" + NUM + r"\s*\(\d+(?:\.\d+)?%\)|" + NUM + r"–" + NUM + r"|" + NUM +
    r"|\d+/\d+|R\d|A/B|A|B|" + "|".join(LABELS) + r")\s*$")
TAG = re.compile(r"<!--([ep]):(.*?)-->")


def fnum(s: str) -> float:
    return float(s.replace(",", "").rstrip("%"))


def match(printed: str, value: str) -> bool:
    p = printed.strip().strip("`").replace("\\|", "|")
    v = value.strip()
    if p in LABELS:
        return LABELS[p] == v
    if p == v:
        return True
    m = re.fullmatch(r"(\d+)\s*\((\d+(?:\.\d+)?)%\)", p)
    if m:
        mv = re.fullmatch(r"(\d+)\s*\(([\d.]+)\)", v)
        return bool(mv) and m.group(1) == mv.group(1) and abs(float(m.group(2)) -
                                                              100 * float(mv.group(2))) <= 0.05 + 1e-9
    m = re.fullmatch(r"(" + NUM + r")–(" + NUM + r")", p)
    if m:
        mv = re.fullmatch(r"\[([\d.]+), ([\d.]+)\]", v)
        if not mv:
            return False
        return all(match(a, b) for a, b in zip(m.groups(), mv.groups()))
    try:
        fv = float(v)
    except ValueError:
        return False
    if p.endswith("%"):
        return abs(fnum(p) - 100 * fv) <= 0.05 + 1e-9
    if "." in p:
        d = len(p.split(".")[1])
        return abs(round(fv, d) - fnum(p)) < 10 ** -(d + 3) or abs(fv - fnum(p)) <= 0.5 * 10 ** -d + 1e-12
    return fnum(p) == fv


# Structural numbers: removed before the untraced-number scan.
STRUCTURAL = [
    r"\b5\.\d+(?:\.\d+)?[אב]?",                  # chapter sections, tables, figures
    r"טבלאות 5\.\d+–5\.\d+", r"איורים 5\.\d+–5\.\d+",
    r"עמ'\s*\d+(?:–\d+)?(?:\s*ו-\d+)?",           # paper pages
    r"הער(?:ה|ות)\s*\d+(?:\s*(?:ו-|–)\d+)?(?:,\s*עמ'\s*\d+(?:\s*ו-\d+)?)?",  # footnotes
    r"סעיף\s*\d+(?:\.\d+)*", r"סעיפים\s*\d+–\d+", r"פרק(?:ים)?\s*\d+(?:–\d+)?",
    r"דוגמה\s*\(\d+\)", r"טבלה\s*\d+", r"טבלאות\s*\d+(?:,\s*\d+)*\s*ו-\d+",
    r"\b[km]\s*=\s*\d", r"95%", r"\b[mk]\s*≥\s*\d",
    r"\bR[012]\b", r"\bF1\b", r"macro-F1", r"\bS56-v1\b", r"sha256", r"\b2017\b",
    r"Doron & Dubnov 2017", r"\d+\s*\+\s*\d+(?=\s*מופעים)",
    r"\(\d\)", r"\*\*\d\.", r"(?m)^\s*\d\.", r"p\s*=",
    r"נ\d", r"pp\. \d+–\d+",                      # supplement sections and tables; the citation
]


def check_doc(label: str, text: str, ev: dict, printed_values: set, rows: list, paper: list,
              errors: list) -> list:
    """Check the e-tags of one document; return the untagged-number scan text of its body."""
    body = re.sub(r"<!-- APPENDIX-A START -->.*?<!-- APPENDIX-A END -->", "", text, flags=re.S)
    blank = list(body)
    for m in TAG.finditer(body):
        kind, ref = m.groups()
        pm = PRINTED.search(body[:m.start()])
        if not pm:
            errors.append(f"[{label}] no printed value before tag {ref}")
            continue
        printed = pm.group(1)
        for i in range(pm.start(1), m.end()):
            blank[i] = " "
        for part in re.findall(r"\d[\d,]*(?:\.\d+)?%?", printed):
            printed_values.add(part.replace(",", ""))
        if kind == "p":
            paper.append((printed, ref))
            continue
        for one in ref.split(","):
            if one not in ev:
                errors.append(f"[{label}] unknown evidence id {one}")
                continue
            if not match(printed, ev[one]["value"]):
                errors.append(f"[{label}] MISMATCH {one}: printed {printed!r} vs evidence {ev[one]['value']!r}")
            rows.append((label, printed, one, ev[one]))
    scan = TAG.sub("", "".join(blank))
    scan = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", scan)            # image links
    scan = re.sub(r"\[[^\]]*\]\([^)]*\)", "", scan)              # links
    scan = re.sub(r"`[^`]*`", "", scan)                        # code spans (keys, file names)
    for pat in STRUCTURAL:
        scan = re.sub(pat, " ", scan)
    return scan


def main() -> int:
    write = "--no-write" not in sys.argv
    ev = {r["id"]: r for r in csv.DictReader(open(EMAP, encoding="utf-8-sig"))}
    texts = {label: path.read_text(encoding="utf-8") for label, path in DOCS}
    errors, rows, paper = [], [], []
    printed_values: set = set()
    scans = {label: check_doc(label, texts[label], ev, printed_values, rows, paper, errors)
             for label, _ in DOCS}

    # untraced numbers in both bodies (a repeat may refer to a value tagged in either file)
    untraced, repeats = [], []
    for label, scan in scans.items():
        for m in re.finditer(NUM, scan):
            tok = m.group(0).rstrip(",.")
            if tok in ("0",):
                continue
            key = tok.replace(",", "")
            line = scan[max(0, m.start() - 40):m.end() + 20].replace("\n", " ")
            (repeats if key in printed_values else untraced).append((label, tok, line))

    # the traceability table (supplement, section נ3)
    files: dict = {}
    first: dict = {}
    for label, printed, eid, r in rows:
        files.setdefault((printed, eid), [])
        if label not in files[(printed, eid)]:
            files[(printed, eid)].append(label)
        first.setdefault((printed, eid), r)
    lines = [
        "כל מספר בפרק ובקובץ זה שנלקח מן התוצאות מסומן בתג נסתר, והסקריפט `scripts/section5_qc.py` "
        "בודק שהוא זהה לערך שבמפת הראיות. הטבלה נבנית מחדש מן התגים בכל הרצה.", "",
        "| # | הערך | מופיע ב- | מזהה הראיה | מקור | בורר | שדה | מעמד |",
        "|---|---|---|---|---|---|---|---|"]
    for n, ((printed, eid), r) in enumerate(first.items(), 1):
        lines.append(f"| {n} | {printed.replace('|', '¦')} | {' + '.join(files[(printed, eid)])} | `{eid}` | "
                     f"`{r['source']}` | {r['selector'].replace('|', '¦')} | {r['field']} | {r['status']} |")
    lines += ["", "**מספרים שצוטטו מן המאמר** (נבדקו מול המאמר):", "",
              "| הערך | עמוד במאמר |", "|---|---|"]
    for printed, page in sorted(set(paper), key=lambda t: (int(t[1]), t[0])):
        lines.append(f"| {printed} | {page} |")
    appendix = "\n".join(lines)
    if write:
        new = re.sub(r"(<!-- APPENDIX-A START -->\n).*?(<!-- APPENDIX-A END -->)",
                     lambda mm: mm.group(1) + appendix + "\n" + mm.group(2), texts["משלים"], flags=re.S)
        SUPP.write_text(new, encoding="utf-8")

    print(f"tagged values checked: {len(rows)} (distinct {len(first)}); paper numbers: {len(set(paper))}")
    for label, _ in DOCS:
        print(f"  {label}: {sum(1 for r in rows if r[0] == label)} tagged values")
    print(f"errors: {len(errors)}")
    for e in errors:
        print("  ", e)
    print(f"untagged numbers that repeat a tagged value: {len(repeats)}")
    for label, tok, line in repeats:
        print(f"   [{label}] {tok:>10} | {line}")
    print(f"untraced numbers: {len(untraced)}")
    for label, tok, line in untraced:
        print(f"   [{label}] {tok:>10} | {line}")
    return 1 if errors or untraced else 0


if __name__ == "__main__":
    raise SystemExit(main())
