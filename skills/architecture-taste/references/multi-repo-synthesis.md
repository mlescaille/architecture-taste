# Multi-Repo Taste Synthesis

When learning architectural taste from **2 or more reference codebases** (e.g., *"study these 3 repos I admire and extract the shared taste for my new project"* or *"extract our org's cross-repo engineering taste"*), separate **portable, invariant taste** from **language idioms** and **domain-specific constraints**.

---

## Step 1: Run Comparative Recon

Run `arch_recon.py` across all target repos together so their topologies, size profiles, dependency footprints, and refactor patterns sit side by side:

```bash
python3 <skill-dir>/scripts/arch_recon.py \
  --repo /path/to/repo-a \
  --repo /path/to/repo-b \
  --repo /path/to/repo-c
```

---

## Step 2: Extract Per-Repo Taste Profiles First

Keep each repo distinct before synthesizing. For each repo, capture:
1. **Context**: Language/stack, domain (CLI, web app, distributed system, library, compiler), team size/age.
2. **Top 5 to 7 Even-Over choices** with concrete file evidence.
3. **Complexity budget**: Where density lives vs. where code stays flat.
4. **Top 3 to 5 Anti-Taste signals** (refactors, deletions, conspicuous absences).

---

## Step 3: Classify Every Signal into 4 Buckets

Cross-compare the per-repo profiles across the 8 dimensions in [extraction-signals.md](./extraction-signals.md) and sort each finding into one of four buckets:

### Bucket A: Invariant Core Taste (Highest Signal)
Patterns that hold **across different stacks or domains**.
- *Example*: Repo A (Go CLI) and Repo B (TypeScript web app) both avoid DI frameworks, keep wiring in a single explicit `main` file, colocate tests, and favor plain structs/types over classes.
- **Action**: Promote directly to the top of `ARCHITECTURE_TASTE.md` as **Core Principles**, citing evidence from each repo.

### Bucket B: Domain-Scoped Taste
Patterns that vary predictably by workload type rather than contradicting each other.
- *Example*: The library repo enforces zero external dependencies and strict SemVer public types; the product web app adopts pragmatic libraries and optimizes for vertical-slice iteration speed.
- **Action**: Document with explicit **When This Applies** conditions (e.g., *"For libraries & core engines: ...; For product apps & surfaces: ..."*).

### Bucket C: Stack Idioms (Filter Out or Label)
Patterns dictated by the language/runtime rather than architectural taste.
- *Example*: Explicit `if err != nil` in Go or `Result<T, E>` in Rust is standard idiom; choosing structured error wrapping *with* a small typed domain error enum vs. ad-hoc string errors IS taste.
- **Action**: Strip generic language idioms unless they represent a deliberate subset/discipline within that language.

### Bucket D: Productive Tensions (Bring to Calibration)
Places where Repo A and Repo B genuinely disagree on a fundamental trade-off (e.g., Repo A uses a strict hexagonal ports/adapters layout while Repo B writes SQL directly inside handlers).
- **Action**: Avoid smoothing over contradictions with vague prose (*"balance abstraction and pragmatism"*). Surface each tension directly to the user during Calibration and ask:
  - *"Which repo's approach should win for your target project?"*
  - *"Or what concrete boundary determines when to use A vs. B?"*

---

## Step 4: Synthesize the Target `ARCHITECTURE_TASTE.md`

When writing the synthesized spec:
- State clearly in frontmatter which repos were synthesized and what target project/context the spec serves.
- In **Canonical Exemplars**, link concrete reference files/patterns from the source repos (e.g., `repo-a:internal/engine/state.go`, reference for pure state transitions) so agents know what good looks like even in a greenfield repo.
- Translate repo-specific anti-taste into stack-portable rules for the target codebase.
