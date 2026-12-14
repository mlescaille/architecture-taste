# architecture-taste

An open, multi-agent skill that studies existing codebases (and git history) to extract their real **architectural taste** into a portable `ARCHITECTURE_TASTE.md` spec, plus an optional compact agent rule (`< 3 KB`) for `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, Cursor `.mdc`, or GitHub Copilot.

Most architecture docs fail coding agents because they read like folder inventories or generic advice ("write clean, modular code"). When an agent adds a feature without knowing a codebase's real trade-offs, it falls back to average boilerplate: extra service layers, speculative wrappers, mock-heavy tests, or copying the oldest legacy file it happens to grep first.

`architecture-taste` extracts what actually governs strong changes in a repo:

- **Trade-offs (`X` even over `Y`)** that pass the **Opposite Test** (a competent engineer elsewhere could defend the opposite choice).
- **Complexity budgets** (where density belongs and where code stays flat).
- **Boundaries, error models, abstraction thresholds, and dependency bars** anchored in real files and git refactors.
- **Proven good-software patterns in use**, mapped to exact paths and guarded traps, alongside clear **when to skip it** boundaries.
- **Golden Exemplars vs. Legacy Quarantine**, telling agents which files to imitate and which legacy files to leave alone.
- **Anti-Taste guardrails** tailored to block default LLM habits that clash with the repo.

Works across **Antigravity, Claude Code, OpenAI Codex, Cursor, Windsurf, GitHub Copilot, OpenCode, and Cline**. Uses only Python 3 standard library (`arch_recon.py`, zero pip installs, strictly read-only and offline).

## Install

### Option 1: Universal Agent Skills CLI (`npx skills`)

Installs into Antigravity, Claude Code, Codex, Cursor, Windsurf, Copilot, OpenCode, Cline, and other Agent Skills clients automatically:

```bash
npx skills add mlescaille/architecture-taste
```

### Option 2: Claude Code native plugin

Inside Claude Code:

```text
/plugin marketplace add mlescaille/architecture-taste
/plugin install architecture-taste@mlescaille-architecture-taste
```

### Option 3: Manual or symlink install per client

Clone once and copy (or symlink) `skills/architecture-taste` into whichever agent client(s) you use:

```bash
git clone https://github.com/mlescaille/architecture-taste.git

# Antigravity (global)
cp -R architecture-taste/skills/architecture-taste ~/.gemini/config/skills/architecture-taste

# Claude Code (global)
cp -R architecture-taste/skills/architecture-taste ~/.claude/skills/architecture-taste

# OpenAI Codex (global)
cp -R architecture-taste/skills/architecture-taste ~/.codex/skills/architecture-taste

# Cursor (global)
cp -R architecture-taste/skills/architecture-taste ~/.cursor/skills/architecture-taste

# Team-shared inside any repository (Antigravity / Codex / universal)
cp -R architecture-taste/skills/architecture-taste /path/to/your-repo/.agents/skills/architecture-taste

# GitHub Copilot (repository-local)
cp -R architecture-taste/skills/architecture-taste /path/to/your-repo/.github/skills/architecture-taste
```

Requires **Python 3.10+** (standard library only) for `scripts/arch_recon.py`.

## Five Modes

| Mode | Purpose | Example Prompt |
| :--- | :--- | :--- |
| **1. Extract (Single Repo)** | Run `arch_recon.py`, read high-signal files and refactor commits, calibrate ambiguities, and emit `ARCHITECTURE_TASTE.md` + optional rule | *"Use `architecture-taste` to learn the architectural taste of this repo and generate `ARCHITECTURE_TASTE.md`."* |
| **2. Synthesize (Multi-Repo)** | Compare 2+ admired repos to separate invariant portable taste from domain-scoped choices, stack idioms, and productive tensions | *"Synthesize shared architectural taste across `~/code/repo-a` and `~/code/repo-b` for my new service."* |
| **3. Calibrate (Interactive)** | Ask 3 to 6 codebase-grounded questions before finalizing so accidental legacy debt never gets codified as law | *(Runs automatically during Modes 1 and 2 unless you request an autonomous pass.)* |
| **4. Taste-Check (Review)** | Audit a git diff, PR, RFC, or plan against `ARCHITECTURE_TASTE.md` and the nearest Golden Exemplar across 7 lenses (`ALIGNED`, `DRIFT`, `VIOLATION`) | *"Run an `architecture-taste` check on my current git diff."* |
| **5. Pattern-Fit / Catalog** | Map proven good-software patterns in a repo, check when to use vs. when to skip a pattern for a new design, or append newly discovered patterns | *"Which patterns from `architecture-taste` fit this design, and when should I skip them?"* |

## Emitted Rule Targets (Multi-Agent)

When you ask the skill to emit an optional compact rule (`< 3 KB`) alongside `ARCHITECTURE_TASTE.md`, it adapts to whichever client(s) your repo uses:

- `AGENTS.md` (Codex, OpenCode, Antigravity, universal)
- `CLAUDE.md` (Claude Code)
- `.agents/rules/architecture-taste.md` or `GEMINI.md` (Antigravity)
- `.cursor/rules/architecture-taste.mdc` (Cursor, with `alwaysApply: true` frontmatter)
- `.github/copilot-instructions.md` (GitHub Copilot)

## Worked Example: Tanis

See a full extracted spec and compact agent rule produced from [mlescaille/tanis](https://github.com/mlescaille/tanis) (a cell-based federated AML knowledge graph on Cloudflare Durable Objects, Counting Bloom Filters, and in-browser Oxigraph WASM):

- Full portable spec: [examples/tanis/ARCHITECTURE_TASTE.md](./examples/tanis/ARCHITECTURE_TASTE.md)
- Compact always-on agent rule (`< 3 KB`): [examples/tanis/agent-rule.md](./examples/tanis/agent-rule.md)

## Repository Layout

```text
architecture-taste/
├── .claude-plugin/
│   ├── marketplace.json                      # Claude Code plugin marketplace catalog
│   └── plugin.json                           # Claude Code plugin manifest
├── skills/architecture-taste/
│   ├── SKILL.md                              # Skill entrypoint, 4 Core Laws, mode workflows
│   ├── scripts/
│   │   └── arch_recon.py                     # Zero-dependency repo topology & git archaeology scanner
│   ├── references/
│   │   ├── extraction-signals.md             # 8 forensic dimensions + separating taste from debt
│   │   ├── multi-repo-synthesis.md           # Cross-repo comparison protocol
│   │   ├── calibration-interview.md          # Short author calibration flow
│   │   ├── taste-review-rubric.md            # 7-lens review rubric with exemplar rewrites
│   │   └── good-software-patterns.md         # Curated pattern catalog (usages, when to use/skip)
│   └── resources/
│       ├── ARCHITECTURE_TASTE.template.md    # Portable spec template
│       └── agent-rule.template.md            # Compact (< 3 KB) multi-agent rule template
├── examples/tanis/                           # Real extracted spec + compact rule from mlescaille/tanis
├── tests/                                    # Unit tests for arch_recon.py (Python stdlib unittest)
├── LICENSE
└── README.md
```

## Running the Recon Script Directly

You can run the reconnaissance script standalone on one or more repositories (Markdown or `--json`):

```bash
python3 skills/architecture-taste/scripts/arch_recon.py --repo /path/to/repo
python3 skills/architecture-taste/scripts/arch_recon.py --repo /path/to/repo-a --repo /path/to/repo-b --json
```

Run the test suite:

```bash
python3 -m unittest discover -s tests -v
```

## License

[MIT](./LICENSE)
