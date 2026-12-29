# ![Researchbooks](assets/readme-banner.png)

**A tool to help agents make novel discoveries through research.**

Researchbooks gives you and your coding agent a shared research notebook in
Markdown. You agree on a goal. The agent records what it tried, what it found
and what to do next. When a source changes, the CLI shows which conclusions
need another look.

## One corrected reading changes the answer

In the [two streets example](examples/cool-streets/), the prediction was that
the shaded street would be at least **1 °C cooler** at noon.

| Reading | Shaded | Exposed | Difference |
| --- | ---: | ---: | ---: |
| Original | 29.0 °C | 30.2 °C | 1.2 °C |
| Corrected | 29.8 °C | 30.2 °C | 0.4 °C |

The shaded street was still cooler. But the [original finding](examples/cool-streets/researchbook/findings/F001.md)
no longer holds. Even though the filename stayed the same, Researchbooks
flags the [evidence](examples/cool-streets/researchbook/evidence/EV001.md)
for review and shows that the finding is waiting on it.

## Try it

With Python 3.11+ and [uv](https://docs.astral.sh/uv/), run this fictional
example in a shell. The first run downloads dependencies. No agent or API key
is required.

```sh
git clone https://github.com/kasperjunge/researchbooks.git
cd researchbooks
demo=$(mktemp -d)
cp -R examples/cool-streets/. "$demo/"
cp "$demo/results/corrected.csv" "$demo/results/temperatures.csv"
uv run --locked researchbooks --book "$demo/researchbook" check
```

Look for `EV001` under `Reviews` and `F001` waiting for `EV001`.
`Valid: True` means the book is structurally sound. You still decide
whether the evidence supports the claim. [Inspect the review queue](examples/cool-streets/).

## Start your own investigation

[Install the CLI and agent skill](docs/guide.md#start-a-project), then open
your project and give your coding agent a question.

```text
Use Researchbooks to investigate why some streets stay cooler than others.
Ask me what I want to measure. Survey public sources, then show me the
proposed goal, what would count as progress and when you'd stop.
Wait for my approval before running experiments.
```

In a fresh chat, ask the agent to read the book and explain what's still
open. Your agent does the research. The CLI works locally and never calls
a model. It records approvals and limits but cannot enforce a spending cap.

**Alpha.** Keep your book under version control and use one writer at a time.
Commands and file formats may change.

[Guide](docs/guide.md) · [Agent skill](skills/researchbooks/SKILL.md) · [Design](docs/design.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [MIT](LICENSE)
