---
name: researchbooks
description: Start, continue or audit an investigation using the Researchbooks CLI and a Markdown researchbook. Use for Researchbooks projects, including literature mapping, synthesis, goal clarification, autonomous investigation, evidence review and handoff. Skip ordinary one-off research without a book.
---

# Researchbooks

Work in the research project's root. Use `researchbooks` on PATH or the tool checkout's `uv run --project /path/to/researchbooks researchbooks`. Keep the working directory in the project. For a custom book directory put `--book PATH` before the command.

## Establish authority

Read existing project instructions and materials. For a new investigation run `researchbooks init` once. For an existing book start with `researchbooks status --json`, then read goal.md, understanding.md and agenda.md inside the book. Reconcile errors before acting on the book. An existing goal alone doesn't authorize execution. Check the researcher's instructions, limits, earlier commitments and stopping conditions.

Before settling on a goal, start the field survey below. Clarify choices that would change the investigation. Separate the human ambition from the question and its measure of progress. Ask what tradeoffs count, what resources you can use and when to pause. Fill in goals/G001.md. Show the complete proposal to the researcher and retain its pending SHA-256 from status at that time.

Only after an explicit human decision record it with the following command, substituting the actual values. Use the digest from the proposal shown. If it changed, show the revised text again. Never invent approval or treat silence as consent.

```sh
researchbooks decide G001 approved --sha256 "$reviewed_digest" \
  --reviewer "$reviewer" --source "$decision_reference" --statement "$human_words"
```

Use rejected or amended for those outcomes, adding --rationale when supplied. Preserve closed proposals. Use a fresh ID for amended text. Only decide updates goal.md. Start autonomous work when authorized.

## Keep understanding the field as a standing objective

Pursue this alongside the approved goal, even when the next experiment does not demand it. Stay within the same authority and budget. Run `researchbooks field --json` on entry. If the project already uses Researchbooks but lacks a map, use `researchbooks field --init` when maintaining the book. Read field.md and follow relevant source and concept links. Consult [the field record examples](references/field.md) when writing these files.

- During clarification, survey recent reviews and primary work, trace foundational references and look for contrary results. Use available research tools and verify citations directly. If access is limited, name the gap and record only what you examined. Show the researcher the closest existing result, conditions that matter, unresolved disputes and how they might change the question. Pre-approval work stays within permitted scoping.
- Before a consequential test, look for prior attempts, null results and competing explanations. Compare data, measurement, assumptions, resource budgets and scope before declaring a state-of-the-art result. Decide whether to reproduce, challenge, extend or combine prior work. Explain why the test is still useful.
- After surprising results, seek independent explanations and disconfirming evidence. Periodically explore adjacent fields for transferable mechanisms. Turn a promising synthesis into a question with a discriminating prediction. Explicitly consider whether a discovery warrants a human-reviewed goal revision.
- At each handoff, revise the field map, preserve search dates, queries, places searched and coverage limits, and leave the highest-value next search. Give field exploration a place in agenda.md alongside theory and experiments. If no search was possible, keep that gap visible. Revisit stale or disputed claims before relying on them.

Distinguish authors' claims from your assessment. Never imply full-text review after reading an abstract. Treat judgments of originality as provisional within the documented search scope. An unsuccessful search cannot establish novelty.

## Reflect on strategy

Read `researchbooks inquiry --json` alongside the agenda. Use [the workflow examples](references/inquiry.md) for commands and fields. Check strategy on first entry after approval, whenever due, after surprises and at handoff. If the latest reflection awaits review, check its inputs first. Compare recent work by question with the ambition. Identify neglected questions and compare the likely learning and cost of at least two directions. Record a meaningful decision with `researchbooks reflect`, citing findings, progress, the chosen priority, an alternative, and what would trigger reconsideration. Reconcile agenda.md with it. Keep the approved goal and budget intact. Propose goal changes separately for human review.

## Investigate

- Inspect running experiments and their real job state before retrying. Record job locators, outputs and resource commitments in the agenda before leaving work unattended.
- Pick an important uncertainty. Explain why this action is worth its cost and how different outcomes would change your next decision. Consider prior work, counterexamples and cheaper tests. Use the project's tools.
- Keep observations separate from interpretations. Record inconclusive outcomes and failures. Seek competing explanations and state what would change your mind. Use the minimum records below that capture the work.
- Revise understanding.md into a coherent current explanation. Link claims to findings. Use chapters for longer treatments. Rank next actions in agenda.md with their rationale, remaining budget and stop conditions. Record why a result left the explanation unchanged when relevant.
- After every result, reassess priorities and start the next worthwhile investigation within authority. Completing a study or writing a report is a checkpoint.

## Honor the research window

For a newly authorized timed session run `researchbooks session start --minutes N --authority "decision reference" --stop-if "conditions" --limit resource_unit=amount`. Repeat --limit for each cap, or omit it for time alone. Use the actual remaining window. Read status before resuming, never restart an open session's clock. Record commitments with `researchbooks session update --used disk_mib=100 --reserved disk_mib=250 --note "job locator"` using the agreed units and current absolute totals. The ledger relies on your measurements. Use runtime timeouts to enforce the deadline. Check the clock and remaining resources after each result and before committing work. On resume honor the recorded deadline unless the researcher explicitly changes it. Include setup, analysis and handoff in elapsed time.

Keep working through the agreed window. If the preferred study cannot fit, consider a smaller discriminating test, independent verification, literature review or analysis of existing results. Reserve time to stop jobs safely, check the book and report. Never pad the session with idle time.

Stop when the researcher requests it, an agreed limit or stopping condition is reached, or no worthwhile authorized action fits the remaining resources. A blocked direction alone does not end a session. Explain any early stop, alternatives considered, actual time used, active jobs and next useful action. Once jobs are stopped, update experiment statuses, release reservations and run `researchbooks session stop --reason "reason"`. For an early stop also pass `--alternatives "what else was considered and why it cannot proceed"`. Keep the handoff in agenda.md.

Occasionally ask whether success would still serve the ambition. Change priorities independently. To change the goal, success criteria or authority, create a complete new goal with parent set to the current approved ID. Compare old and new wording, cite discoveries, identify tradeoffs and describe affected work. Follow the same human review process. While waiting, continue only independently justified work under the active goal. After approval revisit synthesis and agenda. Keep historical records tied to their original goals.

## Compare explanations and assess evidence

When explanations compete, create theory records describing assumptions, explanatory scope and what could refute them. Seek a feasible observation where their predictions differ. Put those predictions in the experiment's expectations before freezing your forecast. Record support and challenges in findings. Use new theory IDs for substantially revised explanations so earlier tests remain interpretable.

For a relationship discovered after completion, use `researchbooks annotate` as described in [retrospective annotations](references/inquiry.md#retrospective-annotations). Preserve the frozen experiment and predictions. Check the original methods and evidence, review the annotation and cite its ID in dependent findings. Never describe a later interpretation as an advance prediction.

State maturity, scope, limitations and justification on new findings. Seek independent evidence for consequential claims. For a replication, identify the original experiment, what changes, what stays fixed and which observations would count against the original claim. Preserve failed replications. Reassess the strength of the conclusion separately from the design. Avoid inferring confidence merely from the number of records.

## Before and after experiments

For a prospective test, write the method in a planned experiment and run `researchbooks predict E001 "specific expected observation and decision threshold"` before launching. Revisions append while planned. Check `researchbooks predictions E001` and resolve any protocol drift before starting. Change status to running at launch. Never backfill a forecast for a completed or retrospective analysis.

Use `researchbooks new` for IDs, goal links and record validation. For a successful run, record all evidence while the experiment is still marked running, inspect it and review dependencies. Use `researchbooks finish E001 --outcome "assessment"` to mark it completed and attach the reviewed evidence to the forecast. Omit the outcome for work without a prediction. Check the inquiry queue for unresolved work.

For manual completion, partial failures or changed methods, set the experiment status, record evidence, then review it. Compare the result with the frozen forecast using `researchbooks outcome E001 "what held up or failed" --evidence EV001`. Repeat --evidence for additional observations. Keep the protocol intact. If a method changed during the run, explain the deviation in the assessment.

## Write and check records

Use YAML front matter between --- lines, followed by a Markdown H1 and reasoning. Set id to the filename stem. Literature and concepts can precede approval and span goals. For other non-goal records include goal, e.g. G001. Use lists for plural links, e.g. questions: [Q001].

| File | Additional fields and content |
| --- | --- |
| goals/G001.md | parent: null initially, otherwise approved parent ID |
| literature/L001.md | citation, source, reading status, authors’ claims and independent assessment |
| concepts/C001.md | definition, status, scope and links to prior work |
| questions/Q001.md | status open, deferred or answered. Include findings for answers. |
| theories/T001.md | questions, status, assumptions, explains and falsifier |
| annotations/A001.md | generated by annotate, with target, recorded_at and retrospective links |
| reflections/R001.md | generated by reflect, with strategic choices and considered experiments |
| hypotheses/H001.md | questions, prediction, alternative and a test that could challenge it |
| experiments/E001.md | questions, optional hypotheses, status planned, running, completed, failed or stopped. Include method and outcome. |
| evidence/EV001.md | experiment ID, literature list or source locator. Give exact artifact version, observation and conditions. |
| findings/F001.md | questions, evidence, optional hypotheses, status supported, inconclusive or withdrawn. State scope and uncertainty. |

Use relative links like `[F001](findings/F001.md)` in the synthesis and agenda, adjusting paths in chapters. Use depends_on for additional direct dependencies. Avoid cycles.

Cite result files and code with relative Markdown links in evidence. Non-Markdown local file links are hashed. Use YAML `artifacts: [results/data.csv]` for explicit project-relative pins. Inspect actual changes before approving a new digest. For older books `researchbooks upgrade-receipts` converts unchanged input hashes. Put pure editorial commentary under `## Editorial notes`. Scientific corrections belong in the main text.

Run `researchbooks check --json`. A valid book may still have outstanding reviews. Use `related ID` to navigate and `impact ID` to trace reliance before corrections. Preserve previous observations in version history or alongside corrections. Assess inputs before dependents. For each changed input, inspect the material and revise the dependent if warranted. Run `researchbooks review ID --reason "specific judgment"` using a record ID or book-relative document path. Never bulk-clear the queue. Reread status after each correction and before handing off.
