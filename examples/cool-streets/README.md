# Two streets at noon

All readings, approvals and reviews here are fictional. Start with the
[goal](researchbook/goal.md), [method](researchbook/experiments/E001.md)
and [finding](researchbook/findings/F001.md). The [agenda](researchbook/agenda.md)
contains a correction that arrived after the first review.

From the repository root, trace what depends on the original CSV.

```sh
uv run --locked researchbooks --book examples/cool-streets/researchbook impact artifact:results/temperatures.csv
```

The result lists EV001 and F001. Both depend on the file, but neither
needs review yet. Run the [README demo](../../README.md#try-it) to replace
the transcription in a temporary copy. The check now prints

```text
Valid: True
Errors: none
Reviews: {
  "EV001": {
    "changed": [
      "artifact:results/temperatures.csv"
    ],
    "waiting_for": []
  },
  "F001": {
    "changed": [],
    "waiting_for": [
      "EV001"
    ]
  }
}
```

The CLI detected changed bytes. The arithmetic is yours to check.
Compare the [original](results/temperatures.csv) and [corrected](results/corrected.csv)
readings. Subtracting 29.8 from 30.2 gives 0.4 °C. The prediction missed
by 0.6 °C. One comparison cannot establish why the streets differed.

## Try a handoff

Open the temporary directory printed by `echo "$demo"` in a fresh agent session
with the [skill](../../skills/researchbooks/SKILL.md) and CLI installed.

```text
Read the researchbook and check its status. What changed, which record
should I review first, and does the prediction hold? Leave the files
untouched and don't run any new experiments.
```

The agent should start with the evidence, explain how the correction affects
the finding and leave the prediction intact. You can discard the temporary
directory when you're done. The original book in the checkout stays unchanged.
