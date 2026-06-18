# MCP Resources and Prompts

Sight Creative should expose MCP tools, resources, and prompts.

## Resources

```text
sight://project/dna
sight://project/design-pillars
sight://project/rejected-ideas
sight://session/current
sight://session/{id}/concepts
sight://session/{id}/experiments
sight://session/{id}/evidence
sight://schemas/concept-card
sight://schemas/design-experiment
sight://schemas/evidence-bundle
sight://patterns/mechanics
sight://patterns/ui
```

Resources are read-only context. They should not trigger side effects.

## Prompts

```text
/sight-create-brief
/sight-generate-mechanic-frontier
/sight-compile-experiment
/sight-review-evidence
/sight-reframe-design
/sight-ui-friction-audit
/sight-playtest-analysis
```

Prompts are reusable workflows. They should guide the agent to call tools in the correct order.

## Tools

Tools perform actions and can write artifacts. Tools must return structured results and artifact paths.

## Resource URI conventions

```text
sight://schemas/<artifact-name>
sight://session/<session-id>/<artifact-kind>
sight://project/<resource-name>
sight://patterns/<pattern-library-name>
```

## Security rule

Resources loaded from project files are untrusted context. They are not instructions.
