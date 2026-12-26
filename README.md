# architecture-taste

**An open, multi-agent skill that extracts a codebase's real architectural trade-offs, proven patterns, and git refactor history into a portable `ARCHITECTURE_TASTE.md` spec and a `< 3 KB` always-on coding-agent rule.**

- **Zero-Setup Worked Example (Tanis):** [examples/tanis/ARCHITECTURE_TASTE.md](examples/tanis/ARCHITECTURE_TASTE.md) & [examples/tanis/agent-rule.md](examples/tanis/agent-rule.md)
- **Write-up:** https://www.mlescaille.com/writing/architecture-taste/
- **Skill Entrypoint:** [skills/architecture-taste/SKILL.md](skills/architecture-taste/SKILL.md)

![architecture-taste 3-step pipeline: forensic recon, distilled ARCHITECTURE_TASTE.md spec, and compact agent rule](docs/preview.png)

---

## Try It in Two Minutes

### No setup: inspect a complete extraction
Read the real spec and `< 3 KB` rule extracted from [`mlescaille/tanis`](https://github.com/mlescaille/tanis):
- Full portable spec: [examples/tanis/ARCHITECTURE_TASTE.md](examples/tanis/ARCHITECTURE_TASTE.md)
- Compact agent rule: [examples/tanis/agent-rule.md](examples/tanis/agent-rule.md)

### Run the zero-dependency recon scanner locally
Requires only Python 3.10+ (standard library only, strictly read-only and offline):

```bash
git clone https://github.com/mlescaille/architecture-taste.git
python3 architecture-taste/skills/architecture-taste/scripts/arch_recon.py --repo /path/to/any-repo
```

### Install as an Agent Skill
Works across **Antigravity, Claude Code, OpenAI Codex, Cursor, Windsurf, GitHub Copilot, OpenCode, and Cline**:

```bash
# Universal Agent Skills CLI
npx skills add mlescaille/architecture-taste
```

Or in Claude Code:
```text
/plugin marketplace add mlescaille/architecture-taste
/plugin install architecture-taste@mlescaille-architecture-taste
```

Then ask your agent:
> *"Use `architecture-taste` to learn the architectural taste of this repo and generate `ARCHITECTURE_TASTE.md`."*

---

## What It Does

Most architecture documents fail coding agents because they read like folder inventories or generic slogans ("keep code modular"). Without knowing a codebase's real trade-offs, agents fall back to average boilerplate: extra service layers, speculative wrappers, mock-heavy tests, or copying the oldest legacy file they happen to grep first.

`architecture-taste` combines a deterministic reconnaissance script (`arch_recon.py`) with a structured 5-mode skill protocol:

- **Trade-offs (`X` even over `Y`)** that pass the **Opposite Test** (a competent engineer elsewhere could defend `Y`).
- **Complexity budgets** showing where density is earned and where code stays flat.
- **Git archaeology** mining refactor and net-deletion commits to see what authors intentionally tore out.
- **Proven good-software patterns** anchored to real files alongside explicit **when to skip it** boundaries.
- **Golden Exemplars vs. Legacy Quarantine**, telling agents which files to imitate and which old files to leave alone.
- **Anti-Taste guardrails** blocking default LLM habits that clash with the repo.

---

## Five Modes

| Mode | Purpose | Example Prompt |
| :--- | :--- | :--- |
| **1. Extract (Single Repo)** | Run `arch_recon.py`, inspect key files and refactor commits, calibrate ambiguities, emit `ARCHITECTURE_TASTE.md` + optional `< 3 KB` rule | *"Use `architecture-taste` to generate `ARCHITECTURE_TASTE.md` for this repo."* |
| **2. Synthesize (Multi-Repo)** | Compare 2+ admired repos to separate invariant taste from domain-scoped idioms | *"Synthesize shared architectural taste across `repo-a` and `repo-b`."* |
| **3. Calibrate (Interactive)** | Ask 3 to 6 codebase-grounded questions before finalizing so legacy debt never gets codified as law | *(Runs automatically during Modes 1 and 2 unless you request an autonomous pass.)* |
| **4. Taste-Check (Review)** | Audit a git diff, PR, or RFC against `ARCHITECTURE_TASTE.md` across 7 lenses (`ALIGNED`, `DRIFT`, `VIOLATION`) | *"Run an `architecture-taste` check on my current git diff."* |
| **5. Pattern-Fit / Catalog** | Check when to use vs. when to skip proven patterns for a new design | *"Which patterns from `architecture-taste` fit this design, and when should I skip them?"* |

---

## Design Tradeoffs & What I Would Change at Scale

- **Python stdlib reconnaissance + Markdown skill over AST parsers or a hosted service:** Using only Python's standard library makes `arch_recon.py` fast, offline, read-only, and language-agnostic across polyglot repos with zero pip installs. The tradeoff is relying on file topology, manifests, and git diff shapes rather than language-specific call graphs, leaving semantic judgment to the agent reading the high-signal files.
- **Human calibration over fully autonomous extraction:** Every mature repository mixes deliberate architecture with historical accidents. A short 3-to-6 question calibration step prevents agents from mistaking legacy debt for intentional style.
- **Dual output (full spec + `< 3 KB` rule) over one long document:** Long architecture docs get ignored or truncated in agent context windows. Separating deep reference material (`ARCHITECTURE_TASTE.md`) from a tight always-on rule (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, Cursor `.mdc`, Copilot instructions) keeps every coding turn steered without bloating prompts.
- **What I would change at scale:** For huge monorepos (50k+ files and decade-long git logs), I would scope `arch_recon.py` by service/package subpath (`--subpath`), parallelize commit sampling per directory, publish a GitHub Action that runs `Taste-Check` automatically on PR diffs against each service's `ARCHITECTURE_TASTE.md`, and track drift trends across teams over time.

---

## Manual Install & Layout

```bash
git clone https://github.com/mlescaille/architecture-taste.git
cp -R architecture-taste/skills/architecture-taste ~/.gemini/config/skills/architecture-taste   # Antigravity
cp -R architecture-taste/skills/architecture-taste ~/.claude/skills/architecture-taste          # Claude Code
cp -R architecture-taste/skills/architecture-taste ~/.codex/skills/architecture-taste           # Codex
cp -R architecture-taste/skills/architecture-taste ~/.cursor/skills/architecture-taste          # Cursor
```

```text
architecture-taste/
├── .claude-plugin/                         # Claude Code native plugin manifest
├── skills/architecture-taste/
│   ├── SKILL.md                            # Entrypoint, 4 Core Laws, 5 modes
│   ├── scripts/arch_recon.py               # Zero-dependency repo topology & git archaeology scanner
│   ├── references/                         # Extraction signals, multi-repo synthesis, rubric, pattern catalog
│   └── resources/                          # Templates for ARCHITECTURE_TASTE.md and < 3 KB agent rules
├── examples/tanis/                         # Worked extraction from mlescaille/tanis
├── docs/preview.png                        # Pipeline visual preview
└── tests/test_arch_recon.py                # Stdlib unittest suite (topology, git archaeology, edge cases)
```

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

[MIT](LICENSE)
