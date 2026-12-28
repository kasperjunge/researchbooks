# From competing explanations to a research decision

Run `researchbooks inquiry --json` to see the strategy, queue, theories, tests, findings and past reflections. Status includes a compact summary. Existing books need no migration. Create records as needed. The examples below assume a newly approved goal and the first IDs of each type. Replace example results with actual observations.

## Compare explanations

```sh
researchbooks new Q "What cools a shaded street?" --body "Consider noon surface temperatures."
researchbooks new T "Shade blocks sunlight" \
  --fields '{questions: [Q001], assumptions: Comparable surfaces, explains: Midday cooling, falsifier: No effect beneath opaque shade}' \
  --body "Less absorbed light reduces warming."
researchbooks new T "Leaves release water" \
  --fields '{questions: [Q001], assumptions: Water is available, explains: Tree cooling, falsifier: Equal cooling without transpiration}' \
  --body "Evaporation removes heat."
researchbooks new E "Compare trees and awnings" \
  --fields '{questions: [Q001], expectations: {T001: Similar cooling, T002: Cooler beneath trees}}' \
  --body "Match shade and paving. Compare paired noon readings at ten sites."
```

Theories have status working, contested or retired. Use literature and depends_on for sources. Write findings that support or challenge a theory separately to avoid circular dependencies. Use the same measurement and define what would distinguish the predictions. The CLI checks distinct text. The researcher judges whether it describes a real disagreement.

Review the theories and method before recording a forecast. The prediction preserves the protocol, including the competing expectations, and fingerprints the theories. Substantive changes surface as drift. Preserve earlier theory versions in version control.

```sh
researchbooks review E001 --reason "Both predictions refer to the same matched sites."
researchbooks predict E001 "Trees will be at least one degree cooler on average."
```

Set status to running when starting authorized work. After collecting observations, record the evidence. Include local artifacts when available.

```sh
researchbooks new EV "Paired readings" --fields '{experiment: E001}' \
  --body "The mean difference was 1.2 degrees across ten matched pairs."
researchbooks review EV001 --reason "Checked pair identities and the mean against field notes."
researchbooks finish E001 --outcome "The observed difference exceeded one degree."
researchbooks new F "Trees were cooler in these pairs" \
  --fields '{evidence: [EV001], status: supported, supports: [T002], challenges: [T001], maturity: prospective, scope: Ten sites at noon, limitations: Wind was uncontrolled, justification: Forecast recorded before measurement}' \
  --body "The direction favors evaporative cooling. Wind could also explain the result."
```

Finish uses all evidence attached to the running experiment. Inspect it first. It requires a plain top-level `status: running` and refuses drift or pending input reviews. For a subset of evidence, unusual YAML or deviations, use the manual outcome workflow. No command grants authority to execute research or signs off on a scientific review automatically.

## Assess strength and replicate

The finding's status records the conclusion. Maturity describes the basis for it. Choose the most informative applicable label and explain the other dimensions in prose.

- `exploratory` describes an initial observation.
- `retrospective` describes an explanation or comparison chosen after seeing data.
- `prospective` requires cited evidence from an assessed prediction.
- `replicated` requires cited evidence from both a completed original and a completed linked repeat. Explain whether the result held and which sources of variation were independent.
- `generalized` needs a reasoned account of which changes of setting were tested.
- `mechanism` needs a causal account, discriminating interventions and remaining alternatives.

Every label requires scope, limitations and justification. The CLI checks provenance and required text. It cannot certify independence, generalization or causality. Unclassified findings remain readable. The theory view counts only supported findings with current reviews under supports and challenges.

```sh
researchbooks new E "Repeat in another district" \
  --fields '{replicates: E001, changed: District and sites, held_fixed: Measurement time and matching rules}' \
  --body "Repeat the paired protocol with ten new sites."
```

Questions default to those of the original experiment for repeats and the union of source experiments for findings backed entirely by experimental evidence. Supply explicit questions to narrow the claim. Review the new method and freeze a fresh forecast before launch. Cite both evidence IDs in the later finding.

## Reconsider priorities

```sh
researchbooks reflect --progress "The contrast held at the original sites." \
  --priority "Test transfer to another district before issuing citywide guidance." \
  --alternative "Instrument wind first. This costs more and addresses mechanism." \
  --revisit "Reconsider wind measurements if the paired difference disappears." \
  --finding F001
```

Repeat --finding for each relevant result. The command records the active goal and finished, failed and stopped experiments considered so far. Review its dependencies and update the agenda. The advisory reminder appears with a new goal, after three further finished experiments, or when the latest reflection needs review. A question may occur in multiple experiments and an experiment may address multiple questions. Counts measure attention, not scientific value. Check the revisit condition yourself. Goal revisions still need a separate human decision.

## Retrospective annotations

Suppose a completed experiment repeated an earlier protocol before structured links were available. Compare the original methods and evidence. Leave both experiment files intact. For example, if E002 repeated E001 and EV002 belongs to the later run, use the following command.

```sh
researchbooks annotate E002 --replicates E001 \
  --changed "District and sites" --held-fixed "Time and matching rules" \
  --theory T001 "Matched shade suggests similar cooling." \
  --theory T002 "Evaporation suggests cooler readings under trees." \
  --evidence EV002 --reason "Both reports use the same paired measurement protocol."
researchbooks related E002
researchbooks inquiry --json
```

Supply a replication, one or more interpretations, or both. Each replication needs a different completed original, what changed and what stayed fixed. Repeat `--evidence` to link source observations. The command allocates a fresh ID, records the current UTC time and retains the target's originating goal even after a goal revision. Existing books gain the folder on first use.

Inspect the returned record and its sources. If justified, run `researchbooks review A001 --reason "Verified matching rules and site independence against the reports."` Use the actual ID. The review covers the annotation itself and its inputs. Edits trigger review again. Use version control to preserve history.

In `inquiry`, inspect `annotations` for the text and review state. Reviewed links appear under `retrospective_tests` for theories and `retrospective_replication_of` for repeated experiments. Protocol expectations and forecast history remain unchanged. A later interpretation cannot establish a prospective prediction.

To use the replication in a finding, cite `annotations: [A001]` and `evidence: [EV001, EV002]`. Assess whether the outcome replicated and describe the scope, limitations and justification before setting `maturity: replicated`. Review the finding and affected downstream records. A replication link alone makes no claim that the result held.
