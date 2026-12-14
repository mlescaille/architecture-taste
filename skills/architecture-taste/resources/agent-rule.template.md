<!--
  Portable compact agent rule (< 3 KB).
  Drop directly into AGENTS.md, CLAUDE.md, GEMINI.md, .agents/rules/architecture-taste.md,
  or .github/copilot-instructions.md.
  For Cursor (.cursor/rules/architecture-taste.mdc), prepend:
  ---
  description: Architectural taste contract for this codebase
  alwaysApply: true
  ---
-->
# Architecture Taste Contract

> Full rationale, trade-offs, and evidence live in [`ARCHITECTURE_TASTE.md`](<relative-path-to/ARCHITECTURE_TASTE.md>). Read it before designing new features, modules, or refactors.

## Core Trade-Offs (Even-Overs)
- **<Value A>** even over **<Alternative B>**: <1-line rule>
- **<Value C>** even over **<Alternative D>**: <1-line rule>
- **<Value E>** even over **<Alternative F>**: <1-line rule>

## Hard Boundaries & Abstraction Bar
- <Dependency direction / boundary rule>
- <Error & validation edge rule>
- <Abstraction threshold rule, e.g., 3+ callers before extracting>
- <Testing posture, e.g., real local DB / fakes over mocks>

## Anti-Taste (Do NOT Write)
- Do not <LLM trap / rejected pattern 1>.
- Do not <LLM trap / rejected pattern 2>.
- Do not <LLM trap / rejected pattern 3>.
- Do not <LLM trap / rejected pattern 4>.

## Exemplars vs. Quarantine
- **Imitate**: `<golden-path-1>`, `<golden-path-2>`, `<golden-test-path>`
- **Do NOT imitate (legacy)**: `<legacy-path-1>`
