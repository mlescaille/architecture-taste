# Taste-Check & Architecture Review Rubric

Use this rubric in **Mode 4 (Taste-Check / Review)** to evaluate a git diff, pull request, new module, RFC, or implementation plan against a codebase's `ARCHITECTURE_TASTE.md`.

A taste review is NOT a linter pass or syntax nitpick. It checks whether a change **belongs to the same architectural mind** as the best parts of the codebase.

---

## Review Preparation

1. Read `ARCHITECTURE_TASTE.md` in full.
2. Read the target artifact (diff, PR files, or design proposal).
3. Open at least **1 Golden Exemplar** from `ARCHITECTURE_TASTE.md` in the same layer/domain as the change, and compare them side by side.
4. Check if the change copies patterns from any **Legacy Quarantine** path!

---

## The 7 Review Lenses

| Lens | Core Question |
| :--- | :--- |
| **1. Even-Over Alignment** | Does this change honor the codebase's stated trade-offs, or does it silently flip one (e.g., introducing speculative indirection where explicit duplication is preferred)? |
| **2. Boundary & Seam Integrity** | Are dependencies pointing the right direction? Is validation/parsing at the right edge? Do errors follow the codebase's error model? |
| **3. Complexity Budget** | Does this add complexity where the system expects thin/flat code, or leak domain invariants out of the core? |
| **4. Abstraction Threshold** | Did the author introduce a premature class, wrapper, interface, config flag, or helper with only 1 to 2 callers, or fail to extract a clear seam that has crossed the threshold? |
| **5. Anti-Taste & LLM Slop Check** | Does this commit exhibit any listed anti-patterns (e.g., `Manager`/`ServiceImpl` layers, barrel re-exports, mock-heavy tests, swallowed errors, unnecessary new dependencies)? |
| **6. Pattern Fit & Anti-Fit** | If the change applies a pattern from [good-software-patterns.md](./good-software-patterns.md), is it in the pattern's **Sweet Spot** (and guarding its known traps), or cargo-culted into an **Anti-Fit** zone? Conversely, is it reinventing a brittle ad-hoc solution where a proven pattern clearly fits? |
| **7. Exemplar Fidelity** | Compared to the nearest Golden Exemplar, would a senior maintainer immediately recognize this as native to the codebase, or does it feel "bolted on" from another paradigm? |

---

## Severity Tiers

Classify every finding strictly; avoid inflating stylistic preferences into violations:

- **`VIOLATION` (Taste Break)**: Directly breaks a core Even-Over principle, boundary invariant, or Anti-Taste rule, or copies from Legacy Quarantine. Should be reshaped before merge.
- **`DRIFT` (Minor Erosion)**: Doesn't break a hard boundary, but nudges the codebase away from its exemplars (e.g., slightly premature helper, inconsistent error wrapping, unnecessary extra file). Worth tightening now before agents imitate it.
- **`NOTE` (Trade-Off Question)**: An intentional-looking deviation that might legitimately warrant updating `ARCHITECTURE_TASTE.md` if the system is evolving.

---

## Required Output Format

Keep the review crisp, concrete, and immediately actionable:

```markdown
## Taste-Check Verdict: [ALIGNED | DRIFT | VIOLATION]

**Reference spec**: `ARCHITECTURE_TASTE.md`
**Nearest Golden Exemplar**: `<path/to/exemplar>`

### Summary
2–3 sentences stating how well the change fits the system's architectural taste.

### Findings

#### [VIOLATION | DRIFT | NOTE] Short descriptive title
- **Where**: `path/to/file.ext:L42-L78`
- **Violated Principle**: Quote the exact rule or anti-taste item from `ARCHITECTURE_TASTE.md`
- **Why it clashes**: Explain the concrete architectural cost (not generic style preference)
- **Native alternative**: Show how to reshape it to match `<path/to/exemplar>` (include a brief structural sketch or concrete diff direction)

### What Fits Well
- 1–3 concise callouts of choices that strongly match the codebase's taste (reinforces good patterns).
```

## Review Discipline
- **Zero generic advice**: Every finding MUST map to a specific clause in `ARCHITECTURE_TASTE.md` or a specific Golden Exemplar. If you can't cite the taste spec, ask yourself whether it's real taste or personal bias.
- **Concrete rewrites over complaints**: Never just say *"too over-engineered"*. Say *"Inline `BillingProcessorFactory` into `handleCheckout` as a 25-line function, matching `src/features/invoices/create.ts`."*
- **Watch for spec drift**: If the reviewed change introduces a genuinely *better* pattern than the current spec, call it out as a `NOTE` and offer to update `ARCHITECTURE_TASTE.md`.
