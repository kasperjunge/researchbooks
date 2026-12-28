# Field records

The following example is fictional. Use real, verified citations in a research project.

## Field map

Keep the objective in field.md across goal revisions. Use the body to explain which results are comparable, what remains disputed and what would change your assessment. Search entries record discovery. Links in the body indicate scientific reliance and trigger review.

```markdown
---
objective: Understand how urban cooling is measured and explained.
next_search: Look for paired street measurements during heatwaves.
searches:
  - date: 2026-12-01
    where: Municipal archive
    query: street shade midday temperature
    limits: One district and one language. Abstracts only.
    sources: [L001]
---
# Urban cooling

The [district survey](literature/L001.md) measures pavement temperature.
Its headline result cannot answer our question about
[pedestrian exposure](concepts/C001.md).
```

Append new searches, including inconclusive ones. A search can have an empty sources list. Preserve useful earlier distinctions when updating the synthesis.

## Literature

Use one stable record per work under literature/. Reading status is queued, abstract, partial or full. Queued records require only citation, source and status in addition to the ID. They may appear in search logs but cannot support claims. Record exact locations and versions. Pin local copies via artifacts if available.

```markdown
---
id: L001
status: abstract
citation: A. Example (2025), District shade survey
source: Municipal archive, report 42, abstract
claims: The authors report cooler pavement under trees.
assessment: The abstract gives no air temperature or matching procedure.
---
# District shade survey

## Question and method

How does noon pavement temperature differ between shaded and exposed streets?
Only the summary of the comparison was accessible.

## Relevance and follow-up

Obtain the methods appendix. Check site selection before using this as a baseline.
```

When available, describe the evidence, assumptions, uncertainty, limitations, links to related studies and alternative interpretations. Use literature links for work the assessment relies on. Cite a specific observation in an EV record with `literature: [L001]` before using it as evidence for a finding.

## Concepts

```markdown
---
id: C001
status: disputed
definition: Heat experienced by a pedestrian along a specified route and time.
literature: [L001]
---
# Pedestrian exposure

A surface reading alone omits air temperature, radiation and duration.
Compare alternative operational definitions before pooling results.
```

A concept can be working, disputed, established or retired. Use `concepts: [C001]` when a record relies on a definition. Use `related_concepts` to navigate without implying dependence. When splitting or merging, retain old IDs as retired, add `supersedes: [C001]` to successors and revisit affected claims. Avoid circular dependencies.

## Provisional contribution

When comparing a finding with prior work, add these fields to its existing front matter.

```yaml
contribution: extension
literature: [L001]
comparison: We measured air and surface temperature together in a second district.
```

Choose known, replication, extension, challenge, synthesis, potentially_original or uncertain. All except uncertain require a comparison and examined literature. State the bounds of your search. Keep evidence links even when the contribution assessment changes.
