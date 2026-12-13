# Interactive Calibration Protocol

Code alone shows **what exists**, not always **what the author is proud of**. A 2-minute calibration interview prevents the #1 failure mode of automated architecture docs: codifying accidental legacy debt as permanent law.

---

## When to Run Calibration

- **Default**: Run after Forensic Reading (Step 2) and *before* writing the final `ARCHITECTURE_TASTE.md`.
- **Skip only if**: The user explicitly asked for a non-interactive / autonomous pass (e.g., *"just extract it without asking questions"*), in which case mark uncertain items with `[Needs author confirmation]` in the generated doc.

---

## Rules for High-Signal Calibration

1. **Be Brief & Concrete**: Ask **3 to 6 targeted questions max**, never a generic questionnaire. Every question MUST reference specific files, patterns, or contradictions you actually observed.
2. **Prefer Structured Choices**: Use interactive multiple-choice prompts if your client supports them, or present concise numbered options in plain text with a recommended default grounded in your forensic evidence, so the user can calibrate in seconds.
3. **Focus on the 4 Ambiguity Types** below, and skip questions the codebase already answers unambiguously.

---

## The 4 High-Value Ambiguity Types

### 1. Intentional Taste vs. Legacy Debt
When you see two competing patterns in the same repo (often old vs. new):
> *"Older handlers in `src/api/v1/` use controller classes + repository interfaces, while newer routes in `src/features/billing/` use plain functions calling SQL directly. Should `src/features/billing/` be the canonical taste and `src/api/v1/` quarantined as legacy?"*

### 2. Deliberate Restraint vs. "Haven't Needed It Yet"
When a major pattern or tool is conspicuously absent:
> *"There is no ORM and no global state manager. Is this deliberate taste agents should defend (even as the app grows), or just a reflection of current scale?"*

### 3. Aspirational Shifts (What You Want Agents to STOP Imitating)
Ask once about hidden regrets the git history doesn't show:
> *"Are there any files, helpers, or patterns currently in the repo that look established but you actively want agents to stop copying?"*

### 4. Multi-Repo Tensions (Mode 2 Only)
When reference repos disagree on a meaningful axis:
> *"`repo-a` isolates all external I/O behind narrow interfaces; `repo-b` calls SDKs directly and tests against local emulators. Which posture should win for this taste spec?"*

---

## Final Calibration Check (Output Scope)

In the same short pass (do not add an extra round-trip), confirm output preferences if not already specified:
- Destination path for `ARCHITECTURE_TASTE.md` (default: repo root).
- Whether to also emit a condensed `< 3 KB` agent rule and which client format(s) to target (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.agents/rules/architecture-taste.md`, `.cursor/rules/architecture-taste.mdc`, or `.github/copilot-instructions.md`).

---

## Recording Calibrated Decisions

In `ARCHITECTURE_TASTE.md`:
- Set `calibrated: true` in frontmatter when the author answered calibration questions (or `calibrated: false` if extracted autonomously).
- Tag author-confirmed quarantine/aspirational rules clearly so future readers know they were intentional choices, not guesses.
