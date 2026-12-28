# Researchbooks guide

## Start a project

From the Researchbooks checkout, install the CLI with [uv](https://docs.astral.sh/uv/).

```sh
uv tool install .
```

Switch to the project you want to investigate. Give your coding agent the [Researchbooks skill](../skills/researchbooks/SKILL.md). For Codex you can copy the [skill folder](../skills/researchbooks) into your research project's `.agents/skills/` directory. From the project root, ask the agent to start a Researchbook or initialize it yourself.

```sh
researchbooks init
researchbooks status
```

Try a prompt like this.

> I want to understand why some streets stay cooler than others in summer. Use Researchbooks to clarify the goal with me. Start with public data. Show me the proposal before you begin.

The agent drafts the first goal in `researchbook/goals/G001.md`. Review the wording, resource limits and stopping conditions together. Once you approve, the agent can record your decision using the proposal digest shown by status. You decide when to start. Later you can ask the agent to continue, explain its current understanding or propose a change of direction.

## Understand the field throughout the project

The agent maintains a second objective alongside the research goal. It surveys existing work before goal approval, checks prior attempts before experiments and revisits disagreements as results arrive. The CLI organizes the record. The agent performs the searches using its available tools.

```sh
researchbooks field --init
researchbooks field --json
```

New books include the field map. On an existing book, `--init` adds missing files and folders without replacing the map or changing the approved goal. Read `field.md` for current results, competing explanations and the next search. The CLI reports search coverage, queued and uncited sources, disputed concepts and provisional assessments of contributions.

See [field record examples](../skills/researchbooks/references/field.md) for the formats. Use `researchbooks related L001` to navigate and `researchbooks impact C001` before revising a definition.

## Choose the next investigation

Run `researchbooks inquiry --json` to see which questions received attention, where theories disagree, what evidence supports each finding and which reviews or outcomes are outstanding. Existing books work unchanged. The command leaves older findings unclassified until you assess them.

- **Strategy.** Use `researchbooks reflect` to record progress, a priority, an alternative and a condition for revisiting the decision. Status prompts reflection on a new goal, after three more finished experiments or when the latest reflection needs review. This reminder is advisory. Only a human decision can change the goal.
- **Theories.** Define competing explanations in `theories/`. Record their different predictions in the experimental protocol. Findings link back to the explanations they support or challenge.
- **Evidence.** Describe scope, limitations and the reasons for a maturity judgment. Link a replication to its original experiment and record what changed and what stayed fixed.
- **Bookkeeping.** `researchbooks new` assigns IDs, links the active goal, infers question links where possible and validates records. `researchbooks finish` completes a running experiment and attaches all its reviewed evidence to your forecast assessment.

See the [worked street-cooling example](../skills/researchbooks/references/inquiry.md) for a complete workflow, record fields and validation rules.

## Annotate completed experiments

When you recognize a replication or a connection to a theory after a run, record it separately. The following example assumes E002 repeated E001 and both have finished.

```sh
researchbooks annotate E002 --replicates E001 --changed "District" --held-fixed "Time and method" \
  --theory T001 "Cooling persisted with the same shade coverage." \
  --reason "Compared both field protocols and the paired measurements."
researchbooks inquiry --json
```

The command creates a dated Markdown record under `annotations/`. Review it before relying on the link. A finding can cite `annotations: [A001]` alongside evidence from both experiments to document a replication. The CLI keeps these later interpretations separate from the original protocol and forecasts. See [retrospective annotations](../skills/researchbooks/references/inquiry.md#retrospective-annotations) for review and provenance rules.

## Work with the book

Read `goal.md` for the approved brief, `understanding.md` for the current explanation and `agenda.md` for priorities and work in flight. Keep the whole book, including decisions and reviews, under version control. The CLI writes local files and leaves commits to your workflow.

| Command | Purpose |
| --- | --- |
| `researchbooks init` | Scaffold a new book without overwriting an existing directory. |
| `researchbooks status --json` | Inspect blockers, active goal, pending proposal digests, reviews, running jobs and agenda. |
| `researchbooks decide --help` | See how to record an explicit approval, rejection or amendment. |
| `researchbooks check` | Validate structure, references and goal history. A valid book may still need review. |
| `researchbooks related H001` | List direct links in both directions. |
| `researchbooks impact EV001` | Trace downstream dependencies before correcting evidence. |
| `researchbooks review F001 --reason "The corrected date still precedes the intervention."` | Record a judgment on current input versions. |

Use `--book PATH` before the command to select a different directory. Each command takes `--json`. Structural errors return a nonzero exit code. Check the blockers and reviews in status before proceeding.

The CLI checks recorded decisions against the exact goal text. It cannot authenticate the reviewer, enforce spending limits or run an agent in the background. Use the host runtime for those controls. Avoid concurrent writers to the same book.

## Run an authorized session

After the researcher approves a goal and authorizes a time window, record the actual agreement. These examples assume a 50-minute session and a 2 GiB storage cap.

```sh
researchbooks session start --minutes 50 --authority "Researcher approved the trial in chat" \
  --limit disk_mib=2048 --stop-if "Stop if local training is unavailable"
researchbooks session update --used disk_mib=281 --reserved disk_mib=600 --note "E001 is training"
researchbooks status --json
```

Each `--limit` names a resource and its unit. Repeat flags for multiple resources. Usage and reservations are absolute amounts. The agent reports them, and status computes the uncommitted balance and time left. Check the original deadline on resume. A note does not start a job. Record running work with `status: running` in the experiment.

After stopping jobs and updating their records, release reservations and record the reason. Early stops also require `--alternatives` describing what else could fit or why the researcher stopped work.

```sh
researchbooks session update --used disk_mib=750 --reserved disk_mib=0
researchbooks session stop --reason "Deadline reached"
researchbooks session history
```

## Preserve a prediction

Write the experiment method in a planned experiment first. Each prediction saves the protocol and the expectation together. A revised prediction appends a version while the experiment is still planned. Once results exist, place observations in evidence records and assess the prediction separately.

```sh
researchbooks predict E001 "The shaded sites will be at least 1 °C cooler at noon."
researchbooks predictions E001
# After completing E001, recording EV001 and reviewing its inputs
researchbooks outcome E001 "The 0.4 °C difference fell short of our prediction." --evidence EV001
```

Status shows version counts, protocol drift and whether an outcome exists. The local history in `predictions/` detects edits through linked file hashes. Commit it to Git for durable provenance. It cannot prove when someone first saw the data or prevent a writer from deleting history.

## Review evidence and files

In an evidence record, link to local data or scripts with Markdown, for example `[measurements](../../results/temperatures.csv)`. The CLI hashes relative non-Markdown file links automatically. To track other files, including Markdown sources, add `artifacts: [results/temperatures.csv, methods.md]` in the evidence front matter. Explicit paths start at the book's parent directory. Files must stay within that project. Remote sources need separate version references.

Run `researchbooks impact artifact:results/temperatures.csv` to see which records depend on the file. The first review pins its bytes. Later edits queue the evidence and its dependents. Inspect the new result, revise the evidence if warranted and record your review. Missing files fail validation.

Experiment status and sections headed exactly `## Editorial notes` are excluded from scientific fingerprints for experiments, evidence and findings. Keep methods, observations and interpretations outside those sections. Other prose edits can still trigger review.

**Existing books** can run `researchbooks upgrade-receipts` to convert byte-identical legacy inputs to scientific fingerprints. This retains prior reasons. Changed records and newly discovered files require review. The CLI leaves existing experiments without forecasts intact.

## Upgrade or remove

Back up your book and check the changes before upgrading. In an updated
Researchbooks checkout run `uv tool install --reinstall .` and refresh the
entire skill folder from that same revision, including its references.
The wheel contains the CLI only. Run `researchbooks check` in your project
and inspect outstanding reviews before continuing.

To remove the CLI run `uv tool uninstall researchbooks`. Remove the copied
skill separately. Your project's Markdown files remain in place.

## Troubleshooting

- **No book found** — Run from the directory containing `researchbook/`
  or pass `--book PATH` before the command.
- **Awaiting first human-approved goal** — Read the proposed goal together.
  Follow the [decision workflow](../skills/researchbooks/SKILL.md#establish-authority)
  only after the researcher decides.
- **Missing artifact** — Restore the file or correct its reference, then
  run `researchbooks check` again. Review changed evidence before relying on it.
