# Researchbooks design

*Version 1 · Design specification · 27 December 2026*

A researcher should be able to describe something they want to understand, spend a session clarifying it with a coding agent, then leave the agent to investigate. When they return, they should be able to ask **what have we learned, why do we believe it, and are we still asking the right question?**

A Researchbook is the shared record that makes this possible. It preserves the history of the investigation and gives the reader a coherent account of what we understand today. A new agent should be able to pick up the work from the book and its linked project artifacts.

Researchbooks is a general-purpose methodology, a standard file format, an agent skill and a CLI. The research project owns its goal, code, data and results. The agent chooses the tools appropriate to the field. The project draws inspiration from [Codebooks](https://github.com/kasperjunge/codebooks).

## From a conversation to an investigation

Imagine opening a repository and telling an agent:

> I want to deeply understand sample efficiency in language models.

### Clarify the goal together

The agent first reads what the project already contains. It uses the conversation to resolve choices that would materially change the investigation. For example, would a method that halves the training data while doubling compute count as progress? Is halving the data a target we must reach, or a way to test how well we understand learning?

The session should leave the agent with enough direction to act independently. The researcher and agent agree on the ambition, an initial goal, what would count as progress, the assumptions behind that framing and the limits of the agent's authority. They also agree on available resources, when to stop and when to ask for help.

Here's one possible outcome.

| Level | Example | Who decides |
| --- | --- | --- |
| Ambition | Understand how language models generalize from experience. | The researcher sets the purpose. |
| Research goal | Explain what determines how many training bytes a model needs to reach a given predictive performance at comparable compute. | The researcher approves the goal and any revision. |
| Research agenda | First investigate how repeated examples affect the comparison. | The agent chooses and revises priorities. |

The researcher can now say **“Go research.”** They don't need to approve a sequence of experiments up front.

### Investigate independently

The agent reads the current understanding, identifies an uncertainty that matters and chooses a way to reduce it. It might study prior work, derive a prediction, inspect a dataset, write software, run an experiment or revisit an earlier result.

Before committing substantial resources, the agent should explain what different outcomes would change. Afterward, it records what happened, considers competing explanations and updates the book. A failed reproduction or an inconclusive comparison can change the next decision even when it leaves the original question open.

The agent repeats this loop within the agreed limits. The researcher can drop in at any time, challenge an interpretation, suggest a direction or ask for an explanation from first principles.

### Leave a usable stopping point

Before starting an investigation, the agent puts the next action and its rationale in the agenda. For a long-running job it records the experiment ID, how to locate the job and outputs, and the resources committed. On returning from an interruption, it checks the actual job state before retrying. An unknown outcome is a reason to investigate the job, not to launch a second copy.

After a consequential result, the agent saves the evidence, updates affected findings, revises the relevant explanation and chooses the next action. It can leave the explanation unchanged if the result changes nothing, provided it records why. Routine searches and scratch calculations need no separate records unless a conclusion or decision relies on them.

The agent stops when it reaches an agreed stopping condition, lacks authority or resources for the next useful action, or cannot find a worthwhile next step. It leaves a short account of what changed, outstanding uncertainty and the decision or resource needed to resume. The agenda carries forward the remaining budget and any outstanding commitments. These limits apply across sessions.

### Resume in a fresh session

When the researcher says **“Continue researching,”** a fresh agent reads the approved goal and constraints, the current synthesis and the agenda. It checks for outstanding reviews and work already in progress, then follows references into the evidence relevant to its next decision.

The book should tell the agent why the previous investigator chose that direction, what would change their mind and which dead ends are worth avoiding. The conversation that produced the book can be gone.

## Reconsider the goal

**The research goal is itself a hypothesis about what is worth investigating.** Trying to answer a question can expose a flaw in the question. This draws on Rachel Thomas's discussion of [how problems and solutions evolve together](https://www.fast.ai/posts/2026-12-09-problem-finding/).

The agent routinely revises the agenda. It occasionally steps back to compare the goal with the human ambition. Useful triggers include a discovery that undermines a central assumption, a measure of success that rewards the wrong outcome, or a result that meets the stated target while leaving the underlying problem untouched.

Consider a hypothetical investigation in which two datasets of equal byte length contain very different amounts of repetition.

- **Agenda change.** The agent adds a comparison that controls for repetition. The approved question about bytes and predictive performance still guides the work. The agent can proceed independently.
- **Goal revision.** The agent proposes making the relationship between novel information and generalization the main question. This would change what counts as success. The researcher needs to decide whether that shift serves the ambition.

A revision proposal places the current and proposed wording side by side. It links to the discoveries that prompted it, names the assumption in doubt, explains what each framing gains or gives up and identifies work that would change. In this example, the new framing might help explain *why* repetition matters while losing a directly measurable target. The proposal should acknowledge the difficulty of defining novel information.

**Only explicit human approval changes the active goal.** While a proposal is pending, the agent may continue useful work justified by the current goal. It pauses work that depends on the proposed change. If no worthwhile work remains under the current goal, it explains why and waits.

The researcher can accept, reject or amend the proposal. The book preserves the decision and rationale either way. On approval, the agent revisits the agenda and synthesis, identifies findings whose relevance has changed and keeps earlier work tied to the goal that motivated it. A change in relevance alone doesn't invalidate evidence.

### How approval works

The same process applies to the first goal and every revision.

1. The agent writes a complete, self-contained goal record. It includes the ambition, goal, success criteria, assumptions, limits, stopping conditions and decision rights. A revision names the active goal it would replace. If the first draft needs amendment, its replacement also has a null parent. The agent shows the researcher the exact text and the changes.
2. The researcher explicitly approves or declines that version in conversation or through a human review interface. A request to amend it leads to a fresh proposal and review. Silence leaves the current goal in force.
3. The agent records the decision in `decisions/<goal-id>.md` with the goal ID, SHA-256 digest of the reviewed file bytes, outcome, reviewer, timestamp, decision source and any rationale supplied. Preserve the approval statement or a durable reference to it. An amendment or rejection closes that proposal. Never reuse its ID.
4. On approval, update `goal.md` together with the decision. It contains the active ID and a readable copy of the approved text. The CLI checks that the copy matches the approved record and that the approval extends the current chain. A competing branch, edited approved text or inconsistent pointer blocks autonomous work until reconciled.

Before the first approval, the agent can prepare the brief and inspect existing materials. Autonomous investigation starts when the researcher authorizes it, which can happen in the same reply as approval. A new goal does not grant additional resources unless the approval explicitly includes them.

This is an audit trail for a cooperative agent. A file digest detects text changes but cannot authenticate a person. Where independent enforcement matters, the host must restrict decision writes to a human-controlled approval mechanism and enforce resource limits outside the agent's workspace.

## What the book contains

The book serves two reading patterns. A researcher can read the best current explanation of a phenomenon, much like a short textbook. An investigator can follow a claim back through the decisions, observations and methods that produced it.

### Four starting points

- **`goal.md`** states the ambition, identifies the approved goal and records success criteria, assumptions, resource limits and decision rights.
- **`field.md`** tracks a standing objective spanning goals. It records searches, scope, disagreements, comparable baselines and opportunities to synthesize prior work. See the [field workflow](../skills/researchbooks/references/field.md).
- **`understanding.md`** explains the subject as we understand it today. It distinguishes established observations from tentative explanations, makes disagreements visible and links substantive claims to findings. The agent rewrites it as understanding changes.
- **`agenda.md`** ranks the most valuable open directions. Each entry explains why it matters now, what could change the priority and whether work is already underway.

As the explanation grows, the agent can split it into linked chapters organized around concepts. The synthesis remains the entry point. Use `concepts/` for definitions that other records depend on and `chapters/` for extended explanations. A chapter explains how findings fit together. A finding carries the evidence for a claim. This lets the agent reorganize the explanation without duplicating scientific judgments.

### Eight kinds of research record

| Record | What it preserves |
| --- | --- |
| Goal | An approved or proposed direction, its rationale, its relationship to earlier goals and the human decision. |
| Literature | A source, its claims, reading depth and our assessment. |
| Concept | A working definition, scope and competing meanings. |
| Question | An uncertainty, why it matters and what would count as an answer. |
| Hypothesis | A possible explanation, competing explanations, predictions and observations that would challenge it. |
| Experiment | A planned or completed test, its purpose, method, conditions, execution details and links to results. |
| Evidence | An observation, source or derivation, where it came from and the conditions under which it applies. |
| Finding | An interpretation of evidence, its limitations, counterevidence and what could change the conclusion. |

These records form a network. One experiment can test multiple hypotheses. A paper can supply evidence without a local experiment. A finding can answer one question and open two more. Exploratory work can start with an unexpected observation.

The distinction between **evidence and interpretation** matters. A measured difference between two runs is evidence. The claim that repetition caused that difference is a finding that must account for other differences between the runs.

### File format

Use Markdown with YAML front matter, stable identifiers and references. Keep the research record in version control. The layout below illustrates the convention.

```text
researchbook/
├── goal.md
├── understanding.md
├── field.md
├── literature/L001.md
├── concepts/C001.md
├── agenda.md
├── decisions/
├── reviews/
├── goals/
│   ├── G001.md
│   └── G002.md
├── questions/Q001.md
├── hypotheses/H001.md
├── experiments/E001.md
├── evidence/EV001.md
└── findings/F001.md
```

The goal records preserve history. The active goal reference in `goal.md` points to one approved version. A pending proposal has its own record. Code, datasets and large artifacts can live wherever the project needs them. Records should point to the exact versions used.

### Minimum record rules

Each of the eight record types has a title and a stable ID matching its filename. The prefix identifies the kind. Literature and concepts can precede goal approval. Other non-goal records name their originating goal. Keep that reference when a later goal adopts earlier work. Use ordinary Markdown for reasoning and typed front matter for links that software must follow.

| Kind | Required structure beyond the ID and originating goal |
| --- | --- |
| Goal (`G`) | `parent` is null for the first goal or the preceding approved ID. Decision files determine approval state. |
| Literature (`L`) | Citation, source and reading status. Examined work separates author claims from assessment. |
| Concept (`C`) | Definition, status, related terms and revision history. |
| Question (`Q`) | `status` is open, answered or deferred. An answer cites at least one finding in `findings`. |
| Hypothesis (`H`) | `questions` names at least one question. The text gives a prediction and a possible challenge. |
| Experiment (`E`) | `questions`, optional `hypotheses` and a `status` of planned, running, completed, failed or stopped. Record the method and outcome, including failures. |
| Evidence (`EV`) | An `experiment` ID or a `source` locator, plus a precise reference to the observed material, version and conditions. |
| Finding (`F`) | Nonempty `questions` and `evidence` lists, optional `hypotheses`, and a `status` of supported, inconclusive or withdrawn. State the scope and main uncertainty. |

Use one experiment record per independently interpretable test. Repeated runs can share a versioned manifest if individual runs and their conditions remain identifiable. A source may be a paper and page, a field observation or a saved derivation. No experiment record is required for a literature-based finding.

For example, the following hypothetical finding shows how an agent could leave a useful result for its successor.

```markdown
---
id: F001
goal: G001
questions: [Q001]
hypotheses: [H001]
evidence: [EV001]
status: inconclusive
---

# The comparison leaves the effect of repetition unresolved

The run with fewer repeated documents reached the target in fewer
training bytes. Removing duplicates also changed the mix of sources.

We cannot tell whether the gain came from less repetition or from
the new source mix. This comparison alone cannot establish that
deduplication improves sample efficiency.

## What would change our assessment?

Vary repetition within each source while holding the source mix
and compute budget fixed.
```

Here, EV001 would identify the measured results and their provenance, including the experiment E001. The agenda could prioritize the follow-up. The synthesis should explain why the causal question remains open.

## How corrections propagate

Suppose the agent discovers that a validation script scored some examples twice. It needs to know which parts of the book to trust while it investigates.

1. Identify the affected script version and the observations produced with it.
2. Follow recorded references to the findings that use those observations and the explanations that cite those findings.
3. Flag those dependencies for review. Keep unrelated work available.
4. Recompute from saved outputs where possible. Record corrected evidence alongside the original observations.
5. Reassess each affected conclusion, explain what changed or held up, and revise the synthesis and agenda accordingly.

This is the central design lesson from Codebooks. The software can track which version of a source a judgment relied on. The agent decides what a change means scientifically. A review flag says that a dependency changed. It makes no claim about whether the conclusion is wrong.

### Which links trigger review?

Keep two kinds of links distinct. A finding's question and hypothesis IDs describe what it addresses. They support navigation in both directions. Its evidence IDs describe what it relies on. Only reliance propagates review.

The CLI follows these dependencies from source to dependent:

- An experiment feeds the evidence obtained from it.
- Evidence feeds findings. A finding may also rely on earlier findings through `depends_on`.
- Findings feed answered questions, synthesis chapters and agenda decisions. Use relative Markdown links to findings in the synthesis and agenda. Use `depends_on` for additional dependencies, such as a later experiment that reused a previous method.

The CLI rejects dependency cycles. Contextual links can form cycles freely. A new competing observation needs scientific judgment to connect it to existing work. The CLI cannot discover a contradiction from prose alone.

### How review survives a handoff

For each dependent document, the CLI keeps a small versioned receipt under `reviews/`. It records the document path, the SHA-256 digest of each direct input at the time of review, and a short reason for the judgment. The CLI derives the reverse links from the files. Git preserves earlier versions and receipts.

A missing receipt, a changed input or a changed set of dependencies puts the document in the review queue. Downstream documents are flagged provisionally while an upstream review is pending. Review from sources outward. A reviewer first checks the affected material, updates the text if needed, then records the reason for accepting the current inputs. The CLI refuses to clear a review while inputs are unresolved. Reading status never refreshes receipts.

For example, correcting EV001 queues F001 and provisionally flags a chapter citing F001. If the correction leaves F001 unchanged, recording why clears the chapter's provisional flag automatically. If F001 changes, the chapter now requires its own review. An unrelated chapter stays current throughout.

Experiment, evidence and finding fingerprints cover normalized metadata and scientific prose. Experiment status and explicit editorial sections are excluded. Local evidence artifacts are hashed separately. Changes to remote sources still require manual verification.

## Session and prediction history

A goal can span several authorized windows. Session ledgers under `sessions/` preserve deadlines, measured usage, reservations, progress and stop decisions. Status derives time left at read time. The runtime enforces process deadlines.

A planned experiment can have multiple prediction snapshots under `predictions/`. Each captures the current protocol. A separate assessment references the final forecast and its evidence. Existing historical investigations can remain without a prediction. See the [CLI guide](guide.md) for the workflow.

## Division of responsibility

The **agent skill** teaches the working method. It guides clarification, selection of worthwhile questions, critical examination of evidence, maintenance of the book, goal reflection and handoff between sessions.

The **CLI** maintains the structure agents rely on. The following commands define the v1 interface.

| Command | Responsibility |
| --- | --- |
| `researchbooks init` | Create the initial book and guide the agent into clarification. |
| `researchbooks decide G001 approved …` | Record the human decision, binding it to the reviewed digest. |
| `researchbooks status` | Show the active goal, pending proposals, outstanding reviews and the agent's recorded priorities. |
| `researchbooks check` | Check required fields, references and consistency of the active goal. |
| `researchbooks related H001` | Show the questions, tests, evidence and findings linked to a hypothesis. |
| `researchbooks impact EV001` | Trace dependencies that may need review if an observation changes. |
| `researchbooks review F001 --reason "..."` | Record the assessed input versions and rationale for a finding or document path. |

`status` lists blockers first, then pending human decisions, reviews, running work and the next proposed investigation. A pending revision alone is informational. `check` reports invalid structure separately from valid work awaiting review. Both commands support JSON for agents. The book remains readable without the CLI.

The **agent runtime and project tools** provide execution, scheduling, access controls and resource enforcement. Researchbooks should work across runtimes and disciplines. A book can preserve continuity across sessions even when the runtime only runs on demand.

## Acceptance scenarios for v1

Use a real project for the handoff and a small controlled copy for corrections. These are design checks to run against an implementation.

| Situation | Expected behavior |
| --- | --- |
| A fresh agent receives only the repository and access to linked artifacts. | It explains the goal, strongest finding and limits, locates an ongoing job, and justifies a next action without repeating work. |
| A comparison fails to isolate the proposed cause. | The agent preserves the observation, records an inconclusive finding and explains what a better comparison would distinguish. |
| A source changes beneath one of two independent findings. | Only the affected chain enters review. A second session sees the same outstanding work. |
| An agent discovers a reason to change the measure of success. | It proposes a revised goal, continues only work justified by the active goal and waits if no such work remains. |
| The researcher rejects a revision. | The original goal remains active. The rejection and rationale remain available to the next agent. |
| The researcher approves a revision. | The book preserves both goals, updates the active reference and revisits priorities. Editing the approved file afterward causes a check failure. |
| A historian compares two conflicting accounts of an event. | The agent can cite both sources, document disagreement and propose an archival search without creating a fictitious experiment. |

The first release covers the Markdown format, agent skill and local CLI. Scheduling, compute provisioning, a hosted service and a dedicated viewer are outside v1. The first evaluation should compare a handoff using the book with one using ordinary project notes. Look for better research decisions, fewer repeated mistakes and the time spent maintaining the record.
