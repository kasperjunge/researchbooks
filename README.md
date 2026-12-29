# ![Researchbooks](assets/readme-banner.png)

**A tool to help agents make novel discoveries through research.**

You bring a question. Your agent investigates it over as many sessions as
it takes. Researchbooks keeps the findings, the evidence behind them and
the questions worth pursuing next in your project.

## What is Researchbooks?

Researchbooks combines an [agent skill](skills/researchbooks/SKILL.md) with
a local CLI. The skill teaches your agent how to plan an investigation,
test competing explanations and revise its conclusions. The CLI connects
each finding to its evidence and flags conclusions for review when the
underlying files change.

Together they maintain a **researchbook**, a directory of plain-text files
that lives alongside your code and data. You can read it on GitHub, review
changes in Git or hand it to another agent.

## What can my agent do with it?

Take a real research question from [Sample Efficiency](https://github.com/kasperjunge/sample-efficiency).

> How can language models learn more from less experience?

You and your agent agree on what would count as progress, how much compute
it can use and when it should stop. Within those limits, the agent can
choose what to investigate next.

1. **Find an open question.** Survey prior work and narrow the problem.
   Does training on one passage help a model predict another because the
   two passages share short sequences of tokens?
2. **Design a test.** Record what each explanation predicts before running
   the experiment. Keep the results, including failed attempts.
3. **State exactly what the evidence supports.** In this project, the model
   got better at completing certain token pairs after one training update.
   Those positions made up just 1.05% of the targets. Whether the model
   improved across the whole passage remained unclear.
4. **Choose the next experiment.** Would the improvement survive further
   training? Record why that question matters so the next session can
   pick up there.

[Read the current explanation](https://github.com/kasperjunge/sample-efficiency/blob/main/researchbook/understanding.md)
or trace [finding F040](https://github.com/kasperjunge/sample-efficiency/blob/main/researchbook/findings/F040.md)
back to [its evidence](https://github.com/kasperjunge/sample-efficiency/blob/main/researchbook/evidence/EV041.md).

## What does a researchbook look like?

Start with `understanding.md` to catch up on the investigation. Open
`agenda.md` to see where it's going. Here's a simplified tree.

```text
researchbook/
├── goal.md            # What are we trying to discover?
├── field.md           # What do others already know?
├── understanding.md   # What have we learned so far?
├── agenda.md          # What should we investigate next, and why?
├── literature/        # Prior work and sources
├── questions/         # Open research questions
├── theories/          # Competing explanations
├── experiments/       # Protocols and outcomes
├── predictions/       # Predictions recorded before seeing results
├── evidence/          # Observations and links to data
├── findings/          # Conclusions, scope and limitations
├── reviews/           # Checks on evidence and findings
├── goals/             # Proposed research goals
└── decisions/         # Your decisions on those proposals
```

[Browse the Sample Efficiency researchbook](https://github.com/kasperjunge/sample-efficiency/tree/main/researchbook).

## How do I get started?

### 1. Install the CLI and skill

With Python 3.11+ and [uv](https://docs.astral.sh/uv/), run these commands
from the root of your research project. This example installs the skill
for Codex. For other agents, copy the [skill folder](skills/researchbooks)
to your agent's skills directory instead.

```sh
src=$(mktemp -d)
git clone https://github.com/kasperjunge/researchbooks.git "$src/researchbooks"
uv tool install "$src/researchbooks"
mkdir -p .agents/skills
cp -R "$src/researchbooks/skills/researchbooks" .agents/skills/
researchbooks init
```

### 2. Give your agent a question

Start a new agent session in the project. Try this prompt or substitute
your own question.

> Use Researchbooks to investigate how language models can learn more from
> less training data. Survey prior work and tell me where the evidence is
> weakest. Ask me what compute we can afford. Propose a research goal, a
> first experiment and a stopping rule. Wait for my approval before running
> experiments.

Review the proposal in `researchbook/goals/G001.md`. Once you agree on the
goal and limits, tell the agent to record your decision and begin.

### 3. Follow the investigation

```sh
researchbooks status   # Current work and blockers
researchbooks inquiry  # Questions, competing predictions and evidence
researchbooks check    # Broken links and records that need review
```

In a fresh session, ask your agent to read the researchbook and explain
which finding it trusts least and what experiment would change its mind.

## Try it

See what happens when a measurement changes in the fictional
[two streets example](examples/cool-streets/). This demo uses a temporary
copy and needs no agent or API key. Run it in the same shell after step 1.

```sh
demo=$(mktemp -d)
cp -R "$src/researchbooks/examples/cool-streets/." "$demo/"
cp "$demo/results/corrected.csv" "$demo/results/temperatures.csv"
researchbooks --book "$demo/researchbook" check
```

The corrected reading cuts the temperature difference from 1.2 °C to
0.4 °C. The shaded street is still cooler, but the original claim of at
least 1 °C no longer holds. Look for evidence `EV001` under `Reviews` and
finding `F001` waiting on it. A book can pass structural checks even when
a conclusion needs another look.

**Alpha.** Keep your book under version control and use one writer at a time.
The CLI runs locally and never calls a model. Your agent runs the research.
The CLI records resource limits but cannot enforce a spending cap.

[Guide](docs/guide.md) · [Agent skill](skills/researchbooks/SKILL.md) · [Design](docs/design.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [MIT](LICENSE)
