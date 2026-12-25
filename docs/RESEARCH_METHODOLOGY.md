# NEXUS Research Methodology

## Purpose

This document defines how NEXUS should turn a broad mission into conclusions that are transparent, appropriately qualified and open to correction.

## 1. Define the mission

Before research begins, record:

- The central question and intended decision or understanding.
- Scope, exclusions, geography and relevant time period.
- Definitions of ambiguous terms.
- Allowed and disallowed sources and tools.
- Required deliverables.
- What would count as meaningful evidence.
- Time, cost and compute budgets.
- Human approval requirements.

If the mission is ambiguous, the planner should expose assumptions or ask a focused clarification rather than silently inventing scope.

## 2. Decompose into answerable questions

Break the mission into a hierarchy of questions. Each question should have:

- A clear wording.
- A rationale for why it matters.
- A proposed method.
- Potential sources or datasets.
- Dependencies on other questions.
- A priority and completion criterion.

Keep the question tree versioned. New questions should be linked to the finding or gap that generated them.

## 3. Build a source plan

Prefer primary sources where available, then authoritative reviews and credible secondary sources. Depending on the domain, useful materials may include peer-reviewed research, official statistics, public records, technical standards, patents, historical archives, books and reputable reporting.

For each source, capture:

- Publisher or issuing institution.
- Author or responsible organization.
- Title and canonical identifier or URL.
- Publication and retrieval dates.
- Source type and relevant methodology.
- Version, archive location or content hash when possible.
- Known limitations, conflicts of interest and access restrictions.

A search-result snippet is a discovery aid, not sufficient evidence for a consequential claim. Inspect the source itself.

## 4. Extract atomic claims

Break documents into specific claims that can be assessed individually. Avoid treating an entire article or paper as one undifferentiated piece of evidence.

For each claim, record:

- Exact or carefully normalized statement.
- Claim type: empirical, historical, interpretive, causal, normative or predictive.
- Supporting evidence.
- Contradicting evidence.
- Scope and conditions.
- Confidence and rationale.
- Unresolved ambiguity.

Preserve quotations only when necessary, with source location and appropriate copyright limits.

## 5. Evaluate evidence

Assess evidence using criteria appropriate to the field:

- Directness: does the material address the claim?
- Authority: is the source qualified and accountable?
- Method: are methods and data transparent?
- Independence: are sources genuinely independent?
- Recency: could the information have changed?
- Replicability: can the result be checked?
- Bias and incentives: what may distort the source?
- Context: are date, geography, definitions and population aligned?

Do not convert a numerical score into false certainty. Explain why a source is strong or weak.

## 6. Seek disconfirmation

For each important hypothesis:

1. State what evidence would support it.
2. State what evidence would weaken or falsify it.
3. Search specifically for counterexamples and alternative explanations.
4. Check whether cited evidence is being interpreted outside its scope.
5. Ask an independent critic to review assumptions.
6. Record unresolved disagreement.

Do not let multiple agents repeat the same source and mistake repetition for independent corroboration.

## 7. Use experiments carefully

When an investigation permits computation or experiments:

- Define the hypothesis and expected observation first.
- Record code, versions, parameters, datasets and environment.
- Use deterministic seeds where meaningful.
- Isolate execution and enforce resource limits.
- Separate exploratory analysis from confirmatory testing.
- Preserve raw outputs and failure cases.
- Document limitations and replication steps.

A simulation demonstrates consequences of its assumptions; it does not prove that those assumptions describe reality.

## 8. Distinguish knowledge states

Every output should distinguish:

- **Established finding:** supported by strong, relevant and independently checkable evidence.
- **Supported interpretation:** a reasoned explanation that depends on stated assumptions.
- **Hypothesis:** a candidate explanation that still needs testing.
- **Forecast:** an estimate about a future outcome with assumptions and uncertainty.
- **Scenario:** a plausible conditional future, not a prediction.
- **Speculation:** an idea with insufficient evidence.
- **Unknown:** a question for which the available investigation cannot establish an answer.

Future timelines such as 2090 or 3099 must use forecast/scenario/speculation labels, never historical-fact labels.

## 9. Confidence and disagreement

Confidence should be claim-specific, justified and revisable. Do not average incompatible claims into a misleading consensus. Where experts or sources disagree, summarize the competing positions, their evidence and the reasons the disagreement remains unresolved.

## 10. Generate follow-up questions

New questions may arise from:

- Missing data.
- Contradictory sources.
- Unexpected observations.
- Unverified assumptions.
- A result that depends on a narrow condition.
- A promising but untested connection.

Rank candidate questions by relevance, expected information gain, feasibility, risk and resource cost. A human may approve, reject or reprioritize them.

## 11. Stopping criteria

A mission should pause or finish when one or more of the following apply:

- The defined deliverables and completion criteria are met.
- Additional work is unlikely to materially change the result.
- Evidence is exhausted within the permitted scope.
- The time, cost or compute budget is reached.
- Required data or permissions are unavailable.
- A safety or integrity issue requires human review.
- The user pauses or cancels the mission.

A stop should produce a clear report of what was answered, what remains unknown and what could be investigated next.

## 12. Reporting standard

A NEXUS report should contain:

1. Executive summary.
2. Mission scope and assumptions.
3. Method and source coverage.
4. Findings with claim-level citations.
5. Supporting and contradicting evidence.
6. Confidence and limitations.
7. Experiments and reproducibility details.
8. Unresolved questions.
9. Future scenarios, clearly labeled.
10. Recommended next research steps.

The report must not claim certainty beyond the evidence.
