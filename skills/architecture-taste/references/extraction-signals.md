# Forensic Extraction Signals

Architectural taste is rarely written down accurately in READMEs. It is encoded in **structure, boundaries, git refactors, and conspicuous absences**. Use this guide to mine all 8 dimensions systematically.

---

## The 8 Dimensions of Architectural Taste

### 1. Core Trade-Offs ("Even-Over" Axes)
Look for recurring decisions where two respectable engineering philosophies collide:

| Tension Axis | Examples of Sides Taken |
| :--- | :--- |
| **Explicitness vs. Conciseness** | Verbose straight-line code vs. DSLs/decorators/metaprogramming |
| **Duplication vs. Indirection** | Copy-paste until 3+ callers vs. early DRY base classes/helpers |
| **Compile-time vs. Runtime** | Branded types, codegen, strict schemas vs. dynamic maps/reflection |
| **Colocation vs. Layering** | Feature slices (`billing/{handler,db,test}`) vs. horizontal layers (`controllers/`, `services/`, `repositories/`) |
| **Boring Tech vs. Bespoke Core** | Standard SQL/stdlib everywhere vs. custom engines/protocols for the core differentiator |
| **Fail-Fast vs. Graceful Degradation** | Crash/panic on invariant breach vs. fallback values and soft recovery |
| **Local Reasoning vs. Global Reuse** | Self-contained modules with shallow call stacks vs. deep framework hooks/middleware chains |

**How to verify**: Find at least 2 concrete places in the codebase where the author paid a *visible cost* to uphold side A over side B. Taste is only real when you pay a price for it.

---

### 2. Complexity Budget & System Layout
Every well-crafted system deliberately concentrates complexity in a few places so the rest stays effortless.
- **Inspect file-size distribution** from `arch_recon.py`:
  - A few dense kernel files (500–1500 lines) + dozens of tiny leaf files (<150 lines) → *"Dense core, thin edges"* taste.
  - Uniformly small files (80–200 lines) → *"Aggressive decomposition / shallow files"* taste.
  - A few large cohesive modules with few cross-file jumps → *"Locality over fragmentation"* taste.
- **Inspect call depth & wiring**: How many files must you open to trace one request or command end-to-end?
- **Check where "magic" is allowed**: Maybe macro/codegen magic is confined to one `schema/` package while business logic has zero magic.

---

### 3. Boundaries, Seams & Error Flow
Inspect where data crosses module, process, or trust boundaries:
- **Dependency direction**: Does domain/core import infrastructure (DB, HTTP, SDKs), or are dependencies inverted via interfaces/callbacks/ports?
- **Boundary payloads**: Plain immutable structs/records, rich domain objects, or raw JSON/dicts?
- **Validation location**: *"Parse, don't validate"* at the outer edge (so inner code trusts typed data), or defensive checks inside every helper?
- **Error philosophy**:
  - Typed result unions (`Result<T, E>`, discriminated unions, Go `error` wrapping) vs. thrown exceptions.
  - Custom domain error taxonomy vs. opaque errors with contextual wrapping.
  - Where errors are logged vs. swallowed vs. translated to user-facing responses.

---

### 4. Abstraction Threshold & Composition
Determine the exact bar required before this codebase introduces a new abstraction:
- **Functions vs. Classes vs. Modules**: Plain functions + data structs, or stateful OOP classes, or actor/process boundaries?
- **Interface/Trait timing**: Defined at the consumer (Go-style narrow interfaces), defined upfront (Java-style `IFoo`/`FooImpl`), or avoided in favor of concrete types / function parameters?
- **Inheritance vs. Composition**: Flat composition only, or deliberate base classes/mixins?
- **Configuration & Extension**: Hardcoded clarity vs. plugin registries/config flags/strategy tables.
- **Naming taste**: Short idiomatic names vs. explicit domain-rich names; avoidance of vague suffixes (`Manager`, `Helper`, `Util`, `Processor`, `Handler` soup).

---

### 5. State, Side Effects & Concurrency
- **State ownership**: Single source of truth, immutable snapshots, explicit state machines/enums, or mutable entity graphs?
- **Side-effect isolation**: Pure core + imperative shell, or pragmatic inline I/O?
- **Concurrency model**: Structured concurrency, queues/workers, channels/actors, event loops, locks, or single-threaded simplicity?
- **Caching & performance**: Skeptical of caches until measured, or aggressive caching/memoization with explicit invalidation rules?

---

### 6. Dependencies & Operational Restraint
Inspect `package.json`, `Cargo.toml`, `go.mod`, `pyproject.toml`, Dockerfiles, and CI:
- **Dependency bar**: Minimalist/stdlib-first (writes 40 lines instead of adding a package) vs. ecosystem-leveraging (adopts battle-tested libraries freely)?
- **Wrapper policy**: Uses third-party SDKs directly, or wraps external vendors behind thin local adapters?
- **Observability & ops taste**: Structured logging, metrics, tracing, migrations, feature flags: what is mandatory for every new subsystem vs. omitted?

---

### 7. Verification & Testing Philosophy
Inspect test directories, helpers, fixtures, and CI scripts:
- **Test pyramid shape**: Integration/contract tests against real local DBs/HTTP servers, or fast isolated unit tests, or snapshot/golden-file tests, or property/fuzz tests?
- **Mocking posture**: *"Never mock what you don't own"* / in-memory fakes / real containers, or standard mocking frameworks?
- **What earns a test**: Critical invariants and edge cases only, or strict coverage targets across every helper?
- **Test readability**: Inline setup (DAMP: descriptive and meaningful phrases) vs. shared test factories/fixtures (DRY).

---

### 8. Anti-Taste & Conspicuous Absences
What is **not** here is often the strongest signal for preventing LLM regressions:
- **Check git history for deletions & refactors** (from `arch_recon.py`):
  - Commits titled `refactor:`, `simplify:`, `remove`, `inline`, `flatten`, `drop`, `replace X with Y` reveal *aesthetic allergies* (patterns that irritated the authors enough to rip out).
  - Run `git show <hash> --stat` and read 3–5 of the most revealing refactor diffs.
- **Check conspicuous absences**:
  - In TS/JS: no ORM, no class-based services, no barrel `index.ts` re-exports, no `any`, no Redux/Zustand, no decorators?
  - In Python: no metaclasses, no heavy inheritance, Pydantic/dataclasses at edges only, no monkeypatch-heavy tests?
  - In Go: no DI framework, no `pkg/`/`internal/` over-nesting, no generic repository interfaces?
  - In Rust: no `.unwrap()` outside tests, no premature `Arc<Mutex<_>>`, no macro DSLs?
- **Separate taste from "haven't needed it yet"**: If an absence might simply be due to early project stage, flag it as a **Calibration Question** rather than asserting it as settled taste.

---

## Separating Taste from Legacy Debt

Codebases are geological layers. Never average old debt and new craft into muddled prose!

Look for **evolutionary gradients**:
1. Compare the **3 newest features/modules** against the **3 oldest**.
2. Look for explicit comments (`// TODO(legacy)`, `// deprecated`, `// old pattern`) or `legacy/` / `v1/` folders.
3. Look for half-completed migrations (e.g., 70% of routes use the new typed validation pipeline, 30% still parse manually).
4. Record the newer, actively expanded pattern as **Emerging/Target Taste** and flag the older pattern for **Legacy Quarantine**, then confirm during Calibration.
