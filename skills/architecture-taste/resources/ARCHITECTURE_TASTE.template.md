---
name: <project-or-taste-name>
scope: <single-repo | multi-repo-synthesis>
extracted_from:
  - <repo-name-or-path>
stack: [<primary-languages-and-runtimes>]
calibrated: <true | false>
last_updated: <YYYY-MM-DD>
---

# Architecture Taste: <Project / System Name>

> **For Agents**: This document defines the *architectural taste* of this system: the trade-offs, boundaries, restraint, and exemplars that govern how changes should be designed. Read this before proposing designs, creating new modules, introducing abstractions, or adding dependencies.

---

## 1. Taste Thesis

<!-- 3–5 crisp sentences capturing the architectural soul of the system.
     What kind of codebase is this trying to be? What does it optimize for at the expense of what? -->

---

## 2. Core Trade-Offs ("Even-Over" Principles)

<!-- Every principle MUST pass the Opposite Test: a reasonable engineer elsewhere could defend the opposite.
     Anchor each principle in concrete codebase evidence or author calibration. -->

1. **`<Preferred Value>` even over `<Reasonable Alternative>`**
   - **Rule**: <Concrete behavioral guidance for agents>
   - **Evidence**: `<path/to/file>` / `<git pattern or [Calibrated with author]>`
2. **`<Preferred Value>` even over `<Reasonable Alternative>`**
   - **Rule**: <Concrete behavioral guidance for agents>
   - **Evidence**: `<path/to/file>`
3. **`<Preferred Value>` even over `<Reasonable Alternative>`**
   - **Rule**: <Concrete behavioral guidance for agents>
   - **Evidence**: `<path/to/file>`

---

## 3. Complexity Budget & System Layout

- **Where complexity belongs (dense core)**: `<modules/paths>` (<why density/rigor is concentrated here>)
- **Where code must stay flat and boring (thin edges)**: `<modules/paths>` (<expected simplicity, line/depth norms>)
- **Feature layout**: <e.g., Vertical feature slices in `src/features/<name>/` vs. horizontal layers; how a new feature should be organized>
- **Typical change scope**: <Typical blast radius and file-touch pattern for a well-scoped feature>

### Proven Patterns in Use
<!-- Map recognized good-software patterns (see references/good-software-patterns.md) to exact paths/symbols in this repo, including what invariant or trap they guard against. -->

| Pattern | Where Used (`path` / symbol) | Local Adaptation & Guarded Trap |
| :--- | :--- | :--- |
| `<e.g., Prune at Edge, Query in WASM>` | `<path/to/router.ts>, <path/to/wasm-client.ts>` | `<How it is adapted here + what trap it guards against>` |
| `<e.g., Honest Partial Failure>` | `<path/to/scatter-gather.ts>` | `<Timeout bound + explicit partial metadata>` |

---

## 4. Boundaries, Data Flow & Error Model

- **Dependency direction**: <What may import what; what must never import what>
- **Boundary payloads**: <Plain data structs/DTOs vs. domain objects; mutability expectations>
- **Validation edge**: <e.g., Parse once at entry boundary into typed domain values; inner functions assume valid types>
- **Error philosophy**: <Typed results vs. exceptions; wrapping & context conventions; where errors are logged vs. returned>

---

## 5. Abstraction & Composition Rules

- **Abstraction threshold**: <e.g., Wait for 3 concrete callers before extracting a shared helper or interface>
- **Default unit of organization**: <Plain functions + structs / cohesive modules / classes / actors>
- **Interface & indirection rules**: <When interfaces/traits are warranted vs. forbidden>
- **Naming taste**: <Domain-grounded naming norms; banned generic suffixes if any>
- **File granularity**: <When to split a file vs. keep cohesive logic together>

---

## 6. State, Effects & External Dependencies

- **State ownership**: <Single source of truth, state machine/enum modeling, immutability norms>
- **Side-effect & I/O isolation**: <Where DB/network/filesystem calls live vs. pure logic>
- **Concurrency & lifecycle**: <Preferred primitives and cleanup/cancellation rules>
- **Dependency bar**: <Threshold for adding a third-party package; stdlib vs. library posture; vendor wrapping policy>

---

## 7. Verification & Testing Taste

- **Primary test style**: <e.g., Integration/contract tests against real local SQLite/HTTP over mock-heavy unit tests>
- **Mocking posture**: <What may be faked/stubbed vs. never mocked>
- **What earns a test**: <Invariants, boundary contracts, state transitions, regressions, and what stays exempt from ceremony tests>
- **Test readability & layout**: <Colocated vs. separate directory; DAMP inline setup vs. shared factories>

---

## 8. Anti-Taste & LLM Default Traps

<!-- Explicit guardrails against generic LLM habits and patterns this codebase actively rejects. -->

Do **NOT**:
- **<Anti-pattern 1>**: <Why it clashes here and what to do instead>
- **<Anti-pattern 2>**: <Why it clashes here and what to do instead>
- **<Anti-pattern 3>**: <Why it clashes here and what to do instead>
- **<Anti-pattern 4>**: <Why it clashes here and what to do instead>
- **<Anti-pattern 5>**: <Why it clashes here and what to do instead>

---

## 9. Canonical Exemplars & Legacy Quarantine

### Golden Exemplars (Imitate These)
| Area | Path | Why It Exemplifies Our Taste |
| :--- | :--- | :--- |
| `<e.g., Feature slice>` | `<path/to/file>` | `<What specific choices to copy>` |
| `<e.g., Core domain / state>` | `<path/to/file>` | `<What specific choices to copy>` |
| `<e.g., Boundary / adapter>` | `<path/to/file>` | `<What specific choices to copy>` |
| `<e.g., Test suite>` | `<path/to/file>` | `<What specific choices to copy>` |

### Legacy Quarantine (Do NOT Imitate)
| Path | Why It Exists / What to Use Instead |
| :--- | :--- |
| `<path/to/legacy>` | `<Legacy pattern; model new code after <golden-path> instead>` |

---

## 10. Agent Decision Protocol

Before writing non-trivial code, run this 5-point check:
1. **Find the nearest Golden Exemplar** in Section 9 and mirror its shape; never copy from Legacy Quarantine.
2. **Check the Abstraction Threshold** (Section 5) before creating a new class, interface, wrapper, or shared util.
3. **Check Boundary Direction** (Section 4) before adding a cross-module import or moving validation/error handling.
4. **Check Anti-Taste** (Section 8) against your planned diff to strip out speculative boilerplate.
5. **Check the Dependency Bar** (Section 6) before introducing any new package or config knob.
