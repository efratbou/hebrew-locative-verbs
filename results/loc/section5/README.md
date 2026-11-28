# §5 central statistics (section5-o5-v1; O5a, D-080)

Report code over the frozen r2.0 outputs (resolver-r2.0, variant R0, `config/noun_types.yaml` v1, `--ident frozen`). Nothing frozen was changed; no SILVER, gold, validation or test data was read.

- The §5 keys are the lexicon entries (lexicon mode: `unit_id` = `verb_key`; the unit links matter only for §6). A key `X|~form|~Y` is entry X with ambiguous partners; `X|Z` holds two entries.
- Hazal, Medieval and Haskala are descriptive only: they have no SILVER, and parser accuracy was measured on Mikra only. Comparisons with SILVER (G5 / G6) are agreement, never accuracy.
- No class / identity audit was run at O5 (D-080); the exploratory views are robustness evidence, not proof.

## Status column

- `primary`: S56-v1 definitions on r2.0 R0, k = 1, m = 1 (D-078 item 1)
- `sensitivity`: pre-specified in S56-v1: k = 2 / 3, the curated view
- `descriptive`: reporting-only addition after G6 (D-078 item 4): counts, no test
- `exploratory`: defined after the G6 aggregates were known (D-078 item 3): m = 2 / 3, dominant family, strong-first
- A column whose name starts with `expl_` is exploratory, whatever the row's status.

## Inputs

- mikra: `mikra-lexicon-050bcb214f` (extract manifest sha256 `c2ed4d2428ecd03e50077d3cea8f772b5d75f9400edb5c67f349e13675eb7d9e`)
- hazal: `hazal-lexicon-5e96e5fef0` (extract manifest sha256 `b1b7edf1abecc1f9d429c341116a036192813df4f931b64a2ab129561eb0c8fb`)
- medieval: `medieval-lexicon-b3831ff285` (extract manifest sha256 `655a2cbfc96fa2ac921eb52df9f878dc804ee9d772d19428c5790a447448e659`)
- haskala: `haskala-lexicon-449ebadb17` (extract manifest sha256 `bed03c7d2972f516b641e974619702198b6569c0e6f9c398c91521216f13ada5`)
- modern: `modern-lexicon-809d3c3aef` (extract manifest sha256 `775474ace934fe18507c5e6e23a64ecd8c6ff138725cdc6fe94cdf1a6008bfdb`)

## Tables

- `cross_period.csv` (long; full = primary, curated = sensitivity) and `cross_period_wide.csv` (full view, one column pair per corpus): instances, outcomes (Wilson 95%), classes, class = paper, identity (strict and על-as-ב; attested split by shared family), k = 2 / 3 changes, flags; `identity_m` / `strong_first` rows are exploratory.
- `verb_by_period.csv`: per key, the class, tokens, frame counts and identity verdict in every corpus.
- `identity_m123.csv`: per A/B key, identity at m = 1 (= primary) / 2 / 3 and the dominant-family view.
- `identity_paper_ab.csv` / `identity_paper_ab_entries.csv`: identity on the paper's own A/B verbs (keys whose paper class is A/B; the 45 core entries by their exact key).
- `base_rate.csv` / `base_rate_summary.csv`: role-PP families of A/B keys (both frames) vs A keys' Location PP and B keys' Locatum PP (fn 15), by our class and by the paper's class.
- `templates.csv`: template (S / I / C) proportions per class vs the paper (listed and stated counts).
- `table1.csv`: Table 1 verbs should never be B (§3.2.1).
- `mh_predictions.csv` / `mh_never_b.csv`: the §8 Modern Hebrew predictions; BH A / (B) verbs never B in MH.
- `strong_classes.csv`: strong-first vs all-rule classes (exploratory).
- `strata.csv`: outcome shares per catalog stratum (and Haskala subperiod).

Reconciliation: OK (`summary.json` → `reconciliation`).
