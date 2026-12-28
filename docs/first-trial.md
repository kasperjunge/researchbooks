# What the first autonomous trial taught us

> Historical notes from an earlier prototype. The [current CLI](guide.md) now records session limits, tracks local files and preserves predictions.

We used Researchbooks to investigate sample efficiency in language models. One agent resumed a previous investigation, followed its agenda, reused data and recorded further findings. This was a continuity test within one conversation. A fresh-agent handoff and a comparison with plain notes still need testing.

## What worked

The book separated a broad ambition from a numerical milestone. The researcher delegated experiments while retaining authority over the goal. The recorded agenda pointed to a stronger baseline comparison after the first small-model trials. The observation that a schedule change closed some of the loss gap at a fixed budget could then be distinguished from the much stronger claim that it halved the data requirement.

## Where the design failed

The first session stopped after about ten minutes of an agreed hour. The agent declared the trial complete and the time forfeited. The CLI accepted a structurally valid book. We updated the skill to continue through the research window while useful authorized work fits. The budget and continuation still live in prose.

We made three isolated edits on temporary copies of the book, starting with an empty review queue. These are counts of documents flagged, including provisional dependents.

| Edit | Documents flagged |
| --- | ---: |
| Correct a score in the evidence record EV009 | 9 |
| Append an editorial sentence to experiment E005 | 16 |
| Change only the cooldown score in a linked JSON result | 0 |

An unchanged Markdown link hid a change to the underlying artifact. Whole-file fingerprints treated a wording change as a potential methodological revision. Upstream review can clear many provisional flags, but the queue alone does not distinguish the cases.

## Next design tests

1. Separate session authority from scientific goals. Record a deadline, caps, outstanding commitments and reason for stopping. Have status report remaining time and ask the agent to explain an early finish against the agenda. A CLI cannot enforce runtime limits on its own.
2. Allow evidence to pin local artifact digests. Test that changing only a cited result prompts review of affected findings while unrelated findings stay current.
3. Separate a versioned prediction and protocol from run status and later commentary. Preserve what the agent expected before seeing results. Compare review burden before adding more record types.

A useful handoff test would give a fresh agent the book and project files, with no chat history. Ask it what is still authorized, what can be reused and what evidence would justify a stronger conclusion.
