# Project Exploration Charter

**Status:** Working charter. This captures the goals and working rules agreed so far; it does not select the final architecture or implementation.

## Purpose of this phase

This is a complex, long-lived personal data project. The first phase is exploration and feasibility, not implementation. We will clarify what the project should do, investigate how it could work, compare approaches, and make the important product and technical decisions before building.

The project’s existing product and feature ideas are inputs to this exploration. We should assess how each could be built and whether it belongs in the initial scope.

## What we need to decide

Exploration should produce evidence-based proposals and decisions for:

- Product goals, users (initially the project owner), features, and first release scope.
- The project and repository structure.
- Data sources, ingestion, transformations, and a common representation across different formats.
- Candidate approaches for making personal information useful, including semantic representations and credible alternatives.
- Application architecture and technology choices.
- Privacy, security, local versus hosted operation, and control of personal data.
- Operating cost, maintenance burden, dependency health, and expected longevity.
- A recovery and upgrade path if a dependency or service is deprecated, or if the project is resumed after a year or longer.

No final technology, architecture, or data representation is chosen by this charter.

## Working rules

1. **Explore before committing to implementation.** Explain the problem and relevant options, research them, then decide.
2. **Challenge proposals constructively.** The owner’s suggestions are important inputs, not assumed technical conclusions. If a better approach may fit, explain it and compare trade-offs before recommending a choice.
3. **Use existing work as reference material.** Look for existing projects, tools, papers, and established patterns that address similar needs. Describe what they do and what we can learn from them. Adapt ideas to this project’s requirements; do not copy a design just because it exists.
4. **Make decisions traceable.** Document the question, options considered, evidence, recommendation, rationale, costs and risks, and what would cause us to revisit the decision. Record only confirmed choices in [the decision log](DECISIONS.md); keep proposals and unresolved questions clearly labeled.
5. **Check long-term feasibility.** For consequential choices, consider recurring financial cost, maintenance effort, data portability, dependency/service status, replacement options, and how to restore functionality after a long pause.
6. **Avoid premature certainty.** Label facts, assumptions, hypotheses, and open questions distinctly. Revise a decision when new evidence warrants it, and document the change.

## Personal data lifecycle requirement

Personal data should have a clearly separated lifecycle and storage boundary. Imported source data belongs in a dedicated data area, separate from application code and project documentation. The intended workflow is:

1. Import personal data into the data area.
2. Process it into whatever representations the eventual system needs.
3. Allow the owner to remove the imported source data after processing, if they choose.
4. Keep the useful project functionality available without depending on the removed source files.

The desired outcome is that deleting imported files does not leave the application broken or require those files to be present for normal use. The exact meaning of “processed,” what derived representations remain, and how deletion works must be designed and verified before implementation.

**Important distinction to investigate:** processing data, indexing it, creating embeddings or summaries, and training model weights are different mechanisms. A system may still retain personal information in derived indexes, caches, logs, backups, or model parameters after source files are removed. Therefore, source-file deletion alone must not be described as complete personal-data deletion. Research must map every retained representation, how it can be inspected or deleted, and what “no longer dependent on the source data” means in practice.

## Semantic data is a hypothesis to evaluate

A semantic representation may help connect information across sources and support meaningful questions. It is a candidate approach, not a settled requirement or an assumption that it is best. Compare it with plausible alternatives, such as structured records, full-text search, retrieval-augmented generation, a knowledge graph, embeddings, or combinations of these. Evaluate them against accuracy, traceability to sources, update and deletion behavior, privacy, cost, complexity, and maintainability.

## Feasibility and longevity questions

For each major component, investigate:

- What must keep running, and what external services or accounts does it depend on?
- What are realistic setup and recurring costs at the expected scale?
- Which dependencies or services have a meaningful deprecation or lock-in risk?
- Can data and configuration be exported in portable formats?
- Could the project be restored after a year with available documentation and reproducible setup?
- What would need to be upgraded or replaced, and can that be done without losing the project’s data or core behavior?
- How will deletion requests propagate through derived data, caches, logs, and backups?

## Deliverables for the exploration phase

Before committing to the first implementation, aim to create focused documents covering:

- Product goals, feature inventory, and proposed first-release scope.
- Data sources and a data-ingestion / transformation plan.
- Data lifecycle, privacy, retention, and deletion design.
- Architecture and repository structure options.
- Technology evaluation and a recommended stack.
- Existing project and tool landscape.
- Feasibility, operating-cost, dependency, and longevity assessment.
- A decision record that links major choices to evidence and explains when to revisit them.

These are planning deliverables; their exact names and order can change as the exploration proceeds.
