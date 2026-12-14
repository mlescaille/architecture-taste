---
name: architecture-taste
description: >-
  Learn architectural taste from one or more existing codebases and distill it
  into a portable ARCHITECTURE_TASTE.md spec (plus an optional compact agent
  rule) so coding agents make decisions aligned with the codebase's real
  trade-offs, boundaries, and restraint. Includes a curated library of
  proven good-software patterns (with real-world and open-source reference
  usages, when to use them, and when to skip them), interactive calibration
  (separating intentional taste from legacy debt), and taste-check reviews of PRs, diffs,
  or designs. Use when the user asks to extract architectural taste, identify
  or apply proven software architecture patterns, synthesize shared taste
  across reference repos, or review code/designs against an architecture taste
  spec.
---

# Architecture Taste

Distill the **underlying architectural taste** of real codebases into an actionable spec for AI agents: the concrete trade-offs, boundaries, complexity budgets, canonical exemplars, and anti-patterns that define how strong changes in a system are built.

## Core Laws of Taste Extraction

Every statement written into `ARCHITECTURE_TASTE.md` must obey four laws:

1. **The Opposite Test (No Platitudes)**: Every principle must take a side where a reasonable engineer on another team could defend the opposite. Format core principles as **`X` even over `Y`** (for example, *"Explicit duplication over speculative abstraction"*). If the opposite sounds absurd (*"write unmaintainable code"*), delete it.
2. **Evidence-Anchored**: Ground every claim in observed code, module seams, dependencies, or git history (refactors, deletions, migrations). Distinguish **verified taste** from **legacy debt** and **unverified hypotheses**.
3. **Exemplars & Quarantine Beat Prose**: Agents imitate the first file they read. Always identify **Golden Exemplars** (files to model new work after) and **Legacy Quarantine** (files agents must avoid copying).
4. **Anti-Taste Counters LLM Defaults**: Explicitly state what this architecture rejects, especially default LLM habits (speculative layers, premature abstractions, wrapper utilities, mock-heavy tests, defensive boilerplate).

## Modes

Choose the mode that matches the user's request (modes can be chained):

| Mode | When to Use | Reference |
| :--- | :--- | :--- |
| **1. Extract (Single Repo)** | Distill taste from one codebase, its structure, and git history | [extraction-signals.md](./references/extraction-signals.md) |
| **2. Synthesize (Multi-Repo)** | Study 2+ reference repos/systems to extract shared portable taste | [multi-repo-synthesis.md](./references/multi-repo-synthesis.md) |
| **3. Calibrate (Interactive)** | Interview the author to separate deliberate taste from legacy debt and resolve tensions | [calibration-interview.md](./references/calibration-interview.md) |
| **4. Taste-Check (Review)** | Audit a diff, PR, RFC, or implementation plan against an existing `ARCHITECTURE_TASTE.md` | [taste-review-rubric.md](./references/taste-review-rubric.md) |
| **5. Pattern-Fit / Catalog** | Identify where proven good-software patterns are used in a repo, recommend patterns for a new design (checking when to use vs. when to skip each), or capture a newly discovered pattern into the library | [good-software-patterns.md](./references/good-software-patterns.md) |

---

## Workflow: Extract & Synthesize (Modes 1 & 2)

### Step 1: Automated Reconnaissance
Run the read-only recon script [scripts/arch_recon.py](./scripts/arch_recon.py) (from this skill's directory) against each target repo to inspect topology, file-size distribution, manifest/dependency signals, and git refactor archaeology before reading files blindly:

```bash
python3 <skill-dir>/scripts/arch_recon.py --repo /path/to/repo
```

For multi-repo synthesis, pass `--repo` multiple times:

```bash
python3 <skill-dir>/scripts/arch_recon.py --repo /path/to/repo-a --repo /path/to/repo-b
```

### Step 2: Forensic Reading (High-Signal Sampling)
Read [extraction-signals.md](./references/extraction-signals.md) (and [multi-repo-synthesis.md](./references/multi-repo-synthesis.md) for 2+ repos). Skip uniform skimming; sample the highest-signal artifacts:
- **Entrypoints & wiring** (main, router, composition root, CLI entry)
- **2 to 3 core domain modules** (where the real logic lives)
- **2 to 3 vertical slices / features** (oldest vs. newest to see how taste evolved)
- **Boundary seams** (API/RPC handlers, DB/storage adapters, error types, schema validation)
- **Representative test suites** (what gets tested, fakes vs. mocks vs. real infra)
- **Refactor & deletion commits** flagged by `arch_recon.py` (`git show --stat` and targeted diffs; what authors bothered to tear out or rewrite is pure signal of taste)
- **Conspicuous absences** (no ORM, no DI container, no barrel files, no Redux, no base classes; note what is deliberately missing)
- **Recognized good-software patterns**: cross-check [good-software-patterns.md](./references/good-software-patterns.md) to identify which proven patterns the codebase already employs, point to the exact files/symbols where each is used, and note any local adaptations or guarded traps

### Step 3: Interactive Calibration (Mode 3)
Unless the user explicitly asked for an autonomous pass, pause before finalizing and run a tight calibration pass following [calibration-interview.md](./references/calibration-interview.md):
- Surface **3 to 6 crisp ambiguities** where the codebase alone cannot distinguish *deliberate taste* from *legacy debt* or *accidental constraint*.
- Ask whether any files should be added to **Legacy Quarantine** or promoted to **Golden Exemplars**.
- Confirm whether the user also wants a condensed agent rule file generated alongside `ARCHITECTURE_TASTE.md`.

### Step 4: Author Output Artifacts
1. **Primary Artifact (`ARCHITECTURE_TASTE.md`)**: Populate [ARCHITECTURE_TASTE.template.md](./resources/ARCHITECTURE_TASTE.template.md).
   - Default destination: `<repo-root>/ARCHITECTURE_TASTE.md` (for single repo) or the user-specified path (for multi-repo synthesis).
   - Keep it dense, concrete, and scannable (target ~150 to 350 lines). Every rule should help an agent make a real coding decision.
2. **Optional Condensed Agent Rule**: If requested (or confirmed during calibration), generate a compact rule (under **3 KB** so it stays light on agent context and rule budgets) using [agent-rule.template.md](./resources/agent-rule.template.md), placing it where the user's coding agent(s) auto-load rules:
   - **Universal / Codex / OpenCode / Antigravity**: a clearly delimited section in `AGENTS.md`
   - **Antigravity**: `.agents/rules/architecture-taste.md` or `GEMINI.md`
   - **Claude Code**: a clearly delimited section in `CLAUDE.md`
   - **Cursor**: `.cursor/rules/architecture-taste.mdc` (with `alwaysApply: true` frontmatter)
   - **GitHub Copilot**: `.github/copilot-instructions.md`
   - Always point back to `ARCHITECTURE_TASTE.md` for full rationale, patterns, and exemplars.

### Step 5: Self-Verification (Taste Quality Gate)
Before presenting the finished artifacts, audit every bullet in `ARCHITECTURE_TASTE.md`:
- [ ] **Opposite Test**: Could a competent engineer on another project argue the opposite of each core principle? (Cut any platitude.)
- [ ] **Evidence Check**: Does every major claim cite concrete paths, patterns, or git evidence (or clearly mark `[Calibrated with author]`)?
- [ ] **Exemplar & Quarantine Check**: Are there concrete file paths agents should imitate AND paths they should avoid copying?
- [ ] **Anti-Taste Check**: Does it explicitly block the top 5+ generic LLM defaults that would clash with this architecture?
- [ ] **Actionability Check**: Could an agent adding a new feature tomorrow decide *where to put files, when to abstract, how to handle errors, and how to test* using only this doc?

---

## Workflow: Taste-Check / Review (Mode 4)

When asked to review a diff, PR, branch, RFC, or design plan against an architecture's taste:

1. Locate and read the project's `ARCHITECTURE_TASTE.md` (if none exists yet, offer to run a quick Mode 1 extraction first).
2. Read [taste-review-rubric.md](./references/taste-review-rubric.md).
3. Inspect the target diff, files, or design proposal alongside the nearest **Golden Exemplar** in `ARCHITECTURE_TASTE.md`.
4. Score against the 7 rubric lenses (Trade-offs, Boundary Integrity, Complexity Budget, Abstraction Threshold, Anti-Taste / LLM Slop, Pattern Fit & When to Skip, Exemplar Fidelity) and report findings with concrete, exemplar-backed rewrites.

---

## Workflow: Pattern-Fit & Library Growth (Mode 5)

Use [good-software-patterns.md](./references/good-software-patterns.md) when the user wants to:
1. **Map patterns in an existing codebase**: Scan the codebase against the Pattern Recognition Mapping Table, point out the exact files/symbols where each pattern is used, call out partial implementations or unguarded traps, and note which patterns deliberately do *not* apply.
2. **Design a new system or refactor**: Match the user's constraints against each pattern's **When to Use It** and **When to Skip It** criteria, recommending only patterns that clearly pay for their complexity and citing real-world and open-source reference implementations so the agent can study working code.
3. **Capture a new pattern**: When a project reveals a reusable pattern that produces strong software, append a new card to [good-software-patterns.md](./references/good-software-patterns.md) using the card format at the bottom of that file (Core Tension, How It Works, Where It Is Used, When to Use It, When to Skip It, Hard-Won Fixes).

---

## Reference Index

- **Curated good-software patterns**: [references/good-software-patterns.md](./references/good-software-patterns.md)
- **Forensic extraction methodology**: [references/extraction-signals.md](./references/extraction-signals.md)
- **Multi-repo synthesis protocol**: [references/multi-repo-synthesis.md](./references/multi-repo-synthesis.md)
- **Author calibration interview**: [references/calibration-interview.md](./references/calibration-interview.md)
- **Taste-check review rubric**: [references/taste-review-rubric.md](./references/taste-review-rubric.md)
- **Portable taste spec template**: [resources/ARCHITECTURE_TASTE.template.md](./resources/ARCHITECTURE_TASTE.template.md)
- **Compact agent rule template**: [resources/agent-rule.template.md](./resources/agent-rule.template.md)
- **Reconnaissance script**: [scripts/arch_recon.py](./scripts/arch_recon.py)
