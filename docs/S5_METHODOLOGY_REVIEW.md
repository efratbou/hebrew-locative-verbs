# §5 methodology review against `project.pdf` (2026-11-25)

**Status: accepted by Ori on 2026-11-25. Decision: [D-078](decisions.md): Option A plus the reporting-only items of
Option B.**
- r2.0 (R0, noun types v1, the frozen identification) stays the primary §5 pipeline.
- No further F1 optimization or architectural redesign.
- The G5 / G6 results are unchanged.
- The strong-evidence and m = 2 views are **exploratory sensitivity analyses, not confirmatory proof**.
- D4 and the old 807-item EA audit stay paused.
- The next stage is H1: the frozen pipeline on Hazal, Medieval and Haskala ([STAGES.md](STAGES.md) §3).

This document is the review exactly as approved, copied from the session's plan file, because plan files are not
durable (STAGES.md, top note). Its §9 lists options. What Ori actually chose is recorded in D-078, which governs
wherever the two differ: in particular, EA is **paused**, not cancelled or replaced.

**How the review was done.**
- **Read-only.** No code, config, data, silver job or ledger was changed, and nothing was run, annotated or advanced.
- **No item-level validation or test label was read.**
- **Sources:**
  - `project.pdf` (all of it) and the Doron & Dubnov paper (all of it);
  - EFRAT_SECTION_6 §1, §4–§6 (S56-v1);
  - `docs/S56_R2.md` §1–§13;
  - STAGES §3–§4, the roadmap, D-061 and D-076;
  - a listing of `data/loc/`.

All scores quoted below are **agreement with SILVER** (or with the paper, or with BHSA), never accuracy (D-061).

---

## Bottom line
**The low F1 does not stop us from completing §5. What does stop us is coverage.**
- §5 explicitly requires *all the other corpora*. Hazal, Medieval and Haskala have **no §5 output at all**
  (`data/loc/` has only `mikra/` and `modern/`).
- §1, §7, §8, §9 and §10 have not started.
- §5 sets no performance threshold. The F1 targets come from our own evaluation design, and the headline
  instance-level F1 measures something narrower than the paper's claim.

**Recommendation: A, plus a small set of B items that only change reporting** (§9 below). Stop the F1 work and run
the frozen r2.0 on the three missing corpora. Then report at the verb level, with the robustness views clearly
labelled, and move on to the sections not yet started.

---

## 1. What §5 actually requires (project.pdf p. 2–3)
Verbatim duties: first on Mikra, **then on all the other corpora**:
1. Find all the locative verbs.
2. Classify them **automatically, by syntactic structure**, into the paper's categories.
3. Find the preposition in each structure and check whether it is identical.
4. Produce statistics.
5. Compare with the paper.

| Mandatory (in project.pdf) | Our own methodological choice (not required) |
|---|---|
| Mikra, then Hazal, Medieval, Haskala and Modern | Closed lexicon (paper verbs + the §8 MH list) as the reading of "all locative verbs" |
| Automatic classification into A / B / A/B | Local resolver with noun types, rule zero, variants R0/R1/R2 |
| Preposition identity per structure | The "attested in both frames" verdict; k and m thresholds |
| Statistics; comparison with the paper | Full view as primary, curated view as secondary |
| — | **Any annotation or gold set**; dev / validation / test splits; macro-F1; once-only ledgers; McNemar choice; silver protocol; audits; supplements; the D-series gates |

Related sections:
- §1.2 asks students to *read about* Accuracy, Precision, Recall and F-measure. They are required as measures only
  in **§7**, the classifiers with 10-fold cross-validation.
- §8 explicitly asks students to integrate Dicta's LLMs, "or any other AI tool".
- §11 rewards personal initiative.

## 2. Is there a performance threshold?
**No.** project.pdf has no minimum for accuracy, precision, recall, F1, κ or anything else, in §5 or anywhere.

Judge sufficiency by three questions:
1. **Validity for the research question.** The paper's claims are about verbs: which verbs alternate, and do
   alternating verbs *allow* the same preposition (an existence claim). The relevant measures are:
   - the precision of the *decided* frame instances;
   - how many independent instances support each verdict.

   Instance-level recall on a random sample of every occurrence is not the relevant measure.
2. **Transparency.** Every number traces back to `sent_id`, abstentions are explicit, and limitations are stated.
3. **Completeness.** Every mandatory part is delivered.

## 3. Are §5's requirements met? Gap analysis
| Requirement | Status | Evidence |
|---|---|---|
| Mikra: find, classify, identity, stats, compare | **Done** (r2.0, G6) | S56_R2 §11: classes, identity 39/22/39, class = paper 0.202, BHSA sensitivity |
| Modern | **Mostly done** (extract, roles, classes, identity, G6 test) | §11.2 (Modern column); the §8 predictions (preserved alternations; Frame A survives; new manner alternators) are *not yet tabulated* (planned for O5) |
| **Hazal, Medieval, Haskala** | **MISSING** | No extract exists. O4/O5 wait on G7 and Adi's workflow. Parses and v1 noun types (213 / 199 / 315 historical lemmas) already exist |
| Cross-period comparison (the diachronic path) | **Missing** | Planned at O5 |

*Note added 2026-11-25 (D-079; the review text above is unchanged):* Ori owns all of §5, and H1 runs the three
historical corpora centrally. O4 / O5 no longer wait on G7 or on an Adi workflow.
| Comparison with the paper: lists, examples, template proportions, Table 1 never B | Partly done | Class agreement and the Table-1-as-B count exist for Mikra. Template proportions are not yet reported |
| Statistics | Done for 2 of 5 corpora | report-R0 |
| Evaluation | Not required. Ours exists, with stated limits | G5 / G6 ledgers |

Other sections:
- **§1** (summaries and literature): not started.
- **§7** (classifiers: the only section that *requires* P/R/F/Acc): not started.
- **§8** (AI integration): not started as a section, although our silver work is an §8 asset.
- **§9** (report) and **§10** (submission): not started beyond §2–§4.

## 4. Do the low scores undermine the research questions?
**They undermine some conclusions, not all. A rigorous submission is possible.**

**What the low scores do undermine (state these plainly):**
- *Per-verb classes as a test of the paper's lists.*
  - A and B are **negative-evidence** classes: A means "no B was found".
  - At k = 1, one false B decision turns an A verb into A/B.
  - Test precision for B decisions in Mikra is 3/19, so 60 paper-A keys come out as A/B (§11.2).
  - Class = paper 0.202 therefore says more about our pipeline than about the paper.
- *Counts of COUNTEREXAMPLE verdicts as evidence against identity.* 21 of the 22 Mikra counterexamples rest on a
  single role-PP instance and vanish at m = 2 (§12.2).

**What survives (the convincing core):**
- **Precision of strong-tier decisions.** The complementary rule and the bare-NP rule are precise on every set we
  have:
  - dev: 4/5 in Mikra and 7/8 in Modern;
  - paper examples: 14/16 at L0 and 18/20 at L3.

  The weak DO-only and partitive rules are close to chance (4/11 and 6/10). The verdicts can be built on the strong
  tier.
- **Identity at m ≥ 2 is mostly consistent with the paper:**
  - Mikra: 19 attested : 5 counterexamples;
  - Modern: 170 : 19;
  - the same pattern holds under BHSA identification (20 : 8) and at L3.

  These views were defined in D-076 *after* G6 was seen. They must be labelled **exploratory sensitivity
  analyses**, not confirmatory results.
- **Silver quality is not the bottleneck.** Silver matches the paper on 44/46 anchor items, and κ ≥ 0.92.
- **The data is complete.** All 12,016 Mikra and 2.07M Modern occurrences are extracted, with explicit
  abstention. The low recall comes from UNDETERMINED (44–56% of items), not from wrong answers.

**The honest framing.** "Automatic syntax-based classification abstains on about half of the instances. Where it
decides by strong evidence it agrees with the silver and with the paper about 85–90% of the time. On that evidence,
preposition identity is mostly attested and rarely contradicted. Per-verb class reproduction of the paper is poor,
for identified, structural reasons."

That framing is a legitimate research result, and §11 explicitly values reporting where a method breaks.

**Two weaknesses to address in the report (no new annotation is needed for either):**
- **(a) Base rate.** "Some preposition family shared" is easy to satisfy when ב is everywhere. Add a contrast: the
  preposition distribution by frame for A/B verbs versus the Location PP of A verbs and the Locatum PP of B verbs
  (fn 15 predicts more varied prepositions for A verbs).
- **(b) Circularity of the class condition.** Identity is computed only for verbs *we* classed A/B. Also report
  identity for the paper's own 45 A/B verbs, so that the test does not depend on our noisy classes.

## 5. Can a significant improvement be had without a redesign?
**Not one that can be demonstrated.**
- **The ceiling is structural.**
  - About 41% of Mikra tokens lack an argument in the sentence.
  - The supplement and NONPAPER strata cannot be identified by design (macro-F1 0.0 at every ladder step).
  - Mikra object suffixes cannot be read reliably: S1 reached precision 0.805 against BHSA.
- **D3 already tried the realistic focused fixes.**
  - Noun types v2 gave Mikra dev 0.137 → 0.169, with overlapping confidence intervals.
  - In Modern it added more wrong decisions than right ones.
- **We cannot prove any gain now.**
  - Validation and test are used up.
  - Any new method needs a new independent silver sample (D4), and the dev samples are tiny (16–22 decided items).
- **An LLM role classifier (context-aware) would probably raise agreement with silver, for the wrong reason.**
  - The silver was made by Claude, so a Claude-based resolver shares its biases, and the gain would be partly
    circular.
  - Running it on all 2.07M Modern instances is not feasible without a paid API (D-054). It also breaks our own
    rule: no labelling at run time.
- **A local DictaLM is feasible only on a subset.** For example, Mikra full-frame instances (DO + PP), a few
  thousand, on CPU. That is the natural **§8 deliverable**: an evaluated LLM annotator compared with the rules and
  the silver. It is not a §5 redesign.
- **A hybrid has the same evaluation problem.** For example, an LLM only on UNDETERMINED full frames. It would also
  re-open the frozen chain.

## 6. AI-only annotation: does it comply?
**project.pdf contains no conflict:**
- It never requires manual annotation, a gold set or human validation for §5.
- §5 requires *automatic* classification, and our classification is automatic. The silver only *evaluates* it.
- §8 invites AI tools.

**Risks that are real and not covered by project.pdf (stated, not assumed away):**
1. **Course AI policy.** Any policy on AI-generated data or text is not in project.pdf and could not be checked
   here. This is the one point that should be **confirmed with the lecturer**, with full disclosure.
2. **Grader expectations.** The project's goal is "experiencing a research process" (§11), and §1.1 demands that
   the students understand every detail of the paper. A project with zero manual data work may be judged as weaker
   personal engagement. The report text, the linguistic analysis and the error interpretation must visibly be the
   students' own.
3. **Same-family circularity.** Annotator and developer are both Claude. This is disclosed already (EFRAT §6), and
   the anchor (44/46 against the paper) is the only external check for Mikra. **Modern has no external anchor.**

None of these makes the current results non-compliant. Item 1 is the only open question.

## 7. Would I choose this architecture from scratch?
**The core pipeline: yes.** It runs:
1. Dicta trees;
2. DO / PP / bare-NP extraction;
3. a role resolver that never reads the preposition (rule zero);
4. verb classes with explicit abstention;
5. the identity test.

Frame A and Frame B have the same surface syntax (V DO P NP), so a preposition-blind role step is unavoidable, and
ours is the right kind.

**What I would do differently:**
- **Verb-level and decided-precision metrics as the headline**, not instance macro-F1 on a random sample that
  includes strata unidentifiable by design.
- **Strong-evidence classes and m ≥ 2 identity** as the pre-registered primary.
- **Run all five corpora early with v1**, then refine. We spent about 20 stages perfecting Mikra while three
  mandatory corpora stayed unrun.
- **Much lighter process.** The ledgers, supplements, isolation protocol and D-gates are disproportionate for a
  course mini-project.

**Is changing the architecture now justified? No.** The core is sound. The problems are the choice of headline
metric and the coverage, and both can be fixed in reporting and execution.

## 8. Impact of each option
| | A (keep r2.0) | B (reporting views + optional small audit) | C (LLM / redesign) |
|---|---|---|---|
| Efrat's §6 | Unblocked as soon as `s56-v1` is tagged (E7–E12 unchanged) | Same; optional small EA instead of the 807-item one | Blocked; §6 reruns on the new resolver; new silver for her |
| Frozen G5 / G6 | Unchanged | Unchanged (new views are labelled exploratory) | Superseded; needs D4 (new dev/val/test silver for both corpora) |
| Other sections | Time freed for §1, §7, §8, §9, §10 | Almost the same | §7–§9 squeezed |
| Reproducibility | Intact | Intact (views computed from frozen outputs) | New chain; LLM outputs harder to reproduce |
| Schedule (Claude Code sessions, rough) | ~6–9: historical runs 1–2, §8 predictions + cross-corpus tables 2–3, G7 tag 1, §5 write-up 2–3 | A + 1–2 (views); +3–5 if a small precision audit | 15–30+ plus Efrat's silver rounds |
| Scientific benefit | Complete, honest §5 | **Best benefit per hour**: claims rest on strong evidence | Uncertain, partly circular, cannot be proven on the used-up test |
| Main risk | Weak per-verb class results (state them) | Post-hoc views read as confirmatory (label them) | Not finishing the assignment |

**Biggest schedule lever (a team decision, not mine).** G7 plans an M5-style distributed workflow for Adi's
stage-2 corpora. Compute is minutes: Modern extract + resolve + classify takes about 20 minutes; the historical
corpora are smaller. Ori could run all corpora centrally on one code path, and Adi could take a non-compute share
instead, such as the §1 period summaries or §7. This saves building and testing Adi's workflow.

*Note added 2026-11-25:* decided by D-079. Ori runs all corpora centrally, Adi has no §5 role, and her role in other
sections is not decided there.

## 9. Final recommendation: **A, with limited B items that change reporting only**
1. **Close the F1 track.**
   - r2.0 (R0, v1, frozen identification) stays the primary result.
   - r2.1 / L3 and noun types v2 are kept as documented sensitivity results.
   - No D4.
   - EA: either cancel it, or replace the 807-item draw with a small pre-registered audit of the instances that
     decide identity at m ≥ 2 (all counterexamples + a sample of attested). That audit directly measures the
     precision the main claim rests on.
2. **G7 (lightweight).** Tag `s56-v1` so Efrat can run E7–E12. Decide the Adi question above.
3. **Run the frozen pipeline on Hazal, Medieval and Haskala** (O4). This is the mandatory gap. Historical results
   are descriptive. Optional: a small silver precision check per corpus (a pre-registered option at CHECKPOINT 2).
4. **Central §5 statistics** (O5), from existing outputs, no tuning:
   - per-corpus identity at m = 1 / 2 / 3;
   - strong-first classes as a labelled sensitivity;
   - identity on the paper's own A/B verbs;
   - the base-rate contrast of preposition distributions (§4 above);
   - template proportions against the paper;
   - Table 1 verbs never B;
   - the §8 MH predictions;
   - the diachronic table across the five corpora.
5. **Then §1, §8, §7 and §9.** §8 can be built from what exists:
   - the silver protocol, κ and the anchor;
   - optionally, a local DictaLM on a small Mikra full-frame subset, as an evaluated annotator.

   Ask the lecturer the single AI-policy question (§6 item 1).

Not recommended:
- **B as further pipeline tuning.** The gains are not demonstrable.
- **C.** It costs most of the remaining project time for an unprovable and partly circular gain, and it blocks §6.

