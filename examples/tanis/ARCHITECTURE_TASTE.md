---
name: tanis
scope: single-repo
extracted_from:
  - https://github.com/mlescaille/tanis
stack: [TypeScript, Cloudflare Workers, Durable Objects SQLite, React, Oxigraph WASM, Python, pyoxigraph]
calibrated: true
last_updated: 2026-12-09
---

# Architecture Taste: Tanis

> **For Agents**: This document defines the architectural taste of [Tanis](https://github.com/mlescaille/tanis): the trade-offs, boundaries, restraint, patterns, and exemplars that govern how changes should be designed. Read this before proposing designs, creating new modules, introducing abstractions, or adding dependencies.

---

## 1. Taste Thesis

Tanis is a cell-based federated AML knowledge graph built to prove two engineering claims in production: regional data can stay strictly isolated inside sovereign vaults while cross-border lookups still run in single-digit milliseconds, and exploratory graph queries belong in an embedded browser WASM engine once the active slice is hydrated. The codebase prizes mechanical clarity, minimal runtime dependencies, and deterministic verification over framework ergonomics or layered enterprise abstractions. Every distributed-systems invariant (zero false negatives on Bloom routing, atomic write-time ontology validation, honest partial failures) is enforced directly in code and verified empirically against an independent Python oracle.

---

## 2. Core Trade-Offs ("Even-Over" Principles)

1. **`Sovereign cell isolation + edge Bloom pruning` even over `Centralized graph databases`**
   - **Rule**: Keep regional quads strictly partitioned inside per-jurisdiction `RegionCellDO` instances with zero shared central tables. Cross-region discovery happens via compact 6 KB hashed Bloom filters published to KV, never by pooling customer records.
   - **Evidence**: `apps/edge-api/src/region-cell-do.ts`, `apps/edge-api/src/index.ts`, `docs/architecture.md`
2. **`Client-side WASM querying over a frozen slice` even over `Custom backend filter and query endpoints`**
   - **Rule**: Keep the edge API narrow (pruned 1-hop and 2-hop slice retrieval). Push ad-hoc exploratory SPARQL 1.1 queries, filtering, and citation checks into in-browser Oxigraph WASM over the hydrated snapshot.
   - **Evidence**: `apps/web/src/oxigraph-client.ts`, `apps/web/src/components/SparqlConsole.tsx`
3. **`Native platform APIs and raw synchronous SQLite` even over `Frameworks, ORMs, and SDK wrappers`**
   - **Rule**: Use Cloudflare Workers native `fetch`, synchronous `ctx.storage.sql.exec()`, Web Crypto `crypto.subtle`, and raw `fetch()` for Gemini calls rather than adding HTTP frameworks, ORMs, or vendor SDKs. `apps/edge-api` carries only one runtime dependency (`zod`).
   - **Evidence**: `apps/edge-api/package.json`, `apps/edge-api/src/bloom.ts`, `apps/edge-api/src/copilot.ts`
4. **`Honest partial visibility with named missing cells` even over `All-or-nothing failures or silent omissions`**
   - **Rule**: Bound every cross-cell fan-out with per-cell timeouts (`Promise.allSettled` + `withTimeout`). Return verified quads from healthy cells alongside `telemetry.partial: true` and the exact `cellsUnavailable` list.
   - **Evidence**: `apps/edge-api/src/index.ts`
5. **`Deterministic symbolic invariants + zero-key fallbacks` even over `Best-effort LLM outputs`**
   - **Rule**: Validate every write batch atomically against the AML ontology before touching SQLite (HTTP 422 on violation). Parse LLM query plans through strict Zod schemas and fall back seamlessly to `deterministicPlan()` whenever `GEMINI_API_KEY` is absent or model output is malformed.
   - **Evidence**: `apps/edge-api/src/ontology.ts`, `apps/edge-api/src/copilot.ts`, `tools/kg-sim/verify_local.py`
6. **`Cohesive single-responsibility files (200 to 680 LOC)` even over `Micro-file fragmentation and repository layers`**
   - **Rule**: Keep an actor or domain primitive cohesive inside one readable file (`apps/edge-api/src/` has 8 source files total) rather than splitting into `controllers/`, `services/`, `repositories/`, and `mappers/`.
   - **Evidence**: `apps/edge-api/src/` topology (`region-cell-do.ts`, `directory-do.ts`, `bloom.ts`, `ontology.ts`, `copilot.ts`)

---

## 3. Complexity Budget & System Layout

- **Where complexity belongs (dense core)**: `apps/edge-api/src/region-cell-do.ts` (synchronous SQLite transactions, `entity_refs` ref-counting, 4-bit CBF maintenance, live `genN -> genN+1` evacuation) and `apps/edge-api/src/directory-do.ts` (monotonic `(generation, filterEpoch)` fencing and KV Alarm write-coalescing).
- **Where code must stay flat and boring (thin edges)**: Pure domain helpers (`bloom.ts`, `ontology.ts`), HTTP request parsing in `index.ts`, API client wrappers in `apps/web/src/api.ts`, and standalone Python scripts in `tools/kg-sim/`.
- **Workspace layout**: Four isolated packages with clear boundaries: `apps/edge-api` (Workers + DO runtime), `apps/web` (React + Vite + Oxigraph WASM workbench), `ontology/` (canonical W3C Turtle schema), and `tools/kg-sim` (Python + `pyoxigraph` seeder, ground-truth oracle, and production benchmark).
- **Typical change scope**: A new edge capability typically touches `types.ts`, one domain module (`ontology.ts` or `bloom.ts`), the owning DO or `index.ts`, and its test in `test/bloom-and-ontology.test.ts`.

### Proven Patterns in Use

| Pattern | Where Used (`path` / symbol) | Local Adaptation & Guarded Trap |
| :--- | :--- | :--- |
| **Prune at the Edge, Query Locally in WASM** | `apps/edge-api/src/bloom.ts`, `index.ts`, `apps/web/src/oxigraph-client.ts`, `SparqlConsole.tsx` | 48,000-bit (6 KB) Kirsch-Mitzenmacher CBFs prune 95.5% of vaults; Oxigraph WASM runs SPARQL 1.1 in ~0.6 ms locally. Guards delete-induced false negatives via `entity_refs` ref-counting and never decrementing saturated (`15`) counters. |
| **Control Plane vs. Data Plane Separation** | `apps/edge-api/src/directory-do.ts`, `region-cell-do.ts`, `index.ts` | `DirectoryDO` stays off the fast read path by publishing a ~72 KB consolidated manifest to `ROUTING_KV` while offering `consistency: "strict"` directly against `DirectoryDO`. Guards Cloudflare KV's 1 write/sec/key `429` limit via a `1100 ms` DO Alarm cooldown. |
| **Deterministic Symbolic Gate** | `apps/edge-api/src/ontology.ts` (`validateQuadsBatch`), `copilot.ts` (`QueryPlanSchema`) | Atomic write-time check rejects unknown predicates, non-positive amounts, self-transfers, and foreign jurisdiction `aml:Account` writes with HTTP 422 before SQLite writes occur. |
| **Honest Partial Failure** | `apps/edge-api/src/index.ts` (`Promise.allSettled`, `withTimeout`) | Quarantined, errored, or timed-out cells (`1500 ms`) appear explicitly in `telemetry.cellsUnavailable` with `telemetry.partial: true`. |
| **Functional Core + Independent Oracle** | `apps/edge-api/src/bloom.ts`, `ontology.ts`, `tools/kg-sim/verify_local.py`, `benchmark.py` | Pure TS primitives tested directly in Vitest; `pyoxigraph` ground-truth oracle independently verifies 0 false negatives against live Cloudflare DOs. |
| **Parse, Don't Validate** | `apps/edge-api/src/index.ts` (`QueryBodySchema`, `ChaosBodySchema`), `ontology.ts` | Request payloads are parsed once via Zod at the Worker boundary; internal DO RPC methods operate on typed contracts from `types.ts`. |

---

## 4. Boundaries, Data Flow & Error Model

- **Dependency direction**: Pure modules (`bloom.ts`, `ontology.ts`, `types.ts`) have zero Cloudflare runtime or I/O imports. `region-cell-do.ts`, `directory-do.ts`, and `copilot.ts` depend on pure modules. `index.ts` wires HTTP routes and DO RPC stubs. `apps/web` communicates exclusively over `/api/*` JSON/N-Quads and never imports from `apps/edge-api`.
- **Boundary payloads**: Plain JSON records and W3C N-Quads strings (`types.ts`). Only salted SHA-256 Bloom bitsets cross from regional cells into the global routing manifest; raw PII/accounts stay cell-local.
- **Validation edge**: Validate HTTP bodies once with Zod in `index.ts`; validate quad batches atomically with `validateQuadsBatch()` at the start of `RegionCellDO.ingestQuads()`.
- **Error philosophy**: Return structured HTTP status codes (`400` malformed request, `422` ontology violation with machine-readable violation codes, `409` evacuating/quarantined write rejection). Inside scatter-gather reads, isolate cell failures with `Promise.allSettled` and surface them in `telemetry.cellsUnavailable` rather than throwing away healthy results.

---

## 5. Abstraction & Composition Rules

- **Abstraction threshold**: Wait for 3 concrete call sites or a clear pure-vs-I/O seam before extracting a module or helper.
- **Default unit of organization**: Plain functions and typed interfaces for domain logic (`bloom.ts`, `ontology.ts`, `copilot.ts`, `oxigraph-client.ts`). Use classes only when required by the platform (`RegionCellDO extends DurableObject`, `DirectoryDO extends DurableObject`) or to encapsulate tight binary buffer state (`CountingBloomFilter`).
- **Interface & indirection rules**: Avoid `IFoo`/`FooImpl` pairs, DI containers, and barrel `index.ts` re-export chains. Import directly from the defining module.
- **Naming taste**: Domain-grounded names matching distributed-systems and RDF vocabulary (`RegionCellDO`, `DirectoryDO`, `filterEpoch`, `discoveredBridges`, `validateQuadsBatch`). Avoid generic suffixes (`Manager`, `Service`, `Helper`, `Util`).
- **File granularity**: Keep related protocol logic together in one cohesive file (150 to 700 LOC) rather than scattering one-function files.

---

## 6. State, Effects & External Dependencies

- **State ownership**: Each `RegionCellDO` is the single transactional owner of its jurisdiction's quads, `entity_refs`, and 4-bit CBF. `DirectoryDO` owns logical-to-physical cell mappings (`eu-west -> eu-west:gen2`), status, and manifest versions. `ROUTING_KV` is a derived read cache, never the source of truth.
- **Side-effect & I/O isolation**: Inside Durable Objects, execute related SQLite reads/writes synchronously without interleaving `await` so implicit SQLite atomicity holds. Offload cross-DO filter sync and KV flushes to debounced DO Alarms (`350 ms` per cell, `1100 ms` in `DirectoryDO`).
- **Concurrency & lifecycle**: Single-threaded DO serializability handles per-cell writes; cross-cell reads use bounded parallel `Promise.allSettled` with explicit timeouts. Client WASM initialization uses a lazy module-level promise singleton (`ensureOxigraphReady`).
- **Dependency bar**: High bar. `apps/edge-api` keeps 1 prod dependency (`zod`); `apps/web` keeps 4 (`react`, `react-dom`, `lucide-react`, `oxigraph`). Write 50 lines of clean TypeScript over pulling in a heavy library.

---

## 7. Verification & Testing Taste

- **Primary test style**: Direct unit tests on pure mathematical/semantic cores (`vitest`) paired with an independent ground-truth oracle (`tools/kg-sim/verify_local.py`) and a live dual-mode production benchmark (`tools/kg-sim/benchmark.py` comparing Bloom routing against naive 12-cell fan-out).
- **Mocking posture**: Zero mock frameworks. Test pure algorithms (`CountingBloomFilter`, `hashEntity`, `validateQuadsBatch`, `parseNQuads`) with real inputs and empirical FPR bounds; verify distributed behavior against real `wrangler dev` or live Cloudflare Workers.
- **What earns a test**: Mathematical invariants (zero false negatives, retraction safety, empirical FPR within theoretical bounds), ontology rejection rules (foreign jurisdiction, self-transfer, unknown predicate), and end-to-end recall parity against the naive oracle.
- **Test layout**: Small dedicated `test/` folder in `apps/edge-api` plus executable verification scripts in `tools/kg-sim/`.

---

## 8. Anti-Taste & LLM Default Traps

Do **NOT**:
- **Route normal reads or writes through `DirectoryDO`**: That recreates the single global Durable Object bottleneck Tanis was built to avoid. Fast reads use `ROUTING_KV`; writes talk straight to `RegionCellDO`.
- **Interleave `await` inside related DO SQLite mutations**: Calling `await` between quad insertion, `entity_refs` updates, and CBF persistence breaks DO SQLite atomicity.
- **Add a backend SPARQL or ad-hoc filter endpoint**: Exploratory queries over an active ring belong in client-side Oxigraph WASM (`apps/web/src/oxigraph-client.ts`), keeping regional vaults narrow and cheap.
- **Index `Transfer` or `Alert` IRIs into the Bloom filter**: Only cross-cell bridge entities and accounts (`BLOOM_INDEXED_PREFIXES` in `ontology.ts`) enter the 48,000-bit filter; indexing high-cardinality local transactions destroys bit density and FPR.
- **Install web frameworks, ORMs, state libraries, or AI SDKs**: Stay on native Workers `fetch`, synchronous DO SQLite, Zod, React local state, and direct Gemini REST calls with deterministic fallback.
- **Silently omit timed-out or quarantined cells**: Always report degraded cells explicitly in `telemetry.cellsUnavailable` with `telemetry.partial: true`.
- **Grow `apps/web/src/App.tsx` further**: Extract new workbench views into self-contained components rather than adding more state and JSX into `App.tsx`.

---

## 9. Canonical Exemplars & Legacy Quarantine

### Golden Exemplars (Imitate These)
| Area | Path | Why It Exemplifies Our Taste |
| :--- | :--- | :--- |
| **Pure algorithmic core** | `apps/edge-api/src/bloom.ts` | Zero dependencies, Web Crypto SHA-256, documented math constants, allocation-free bitset probe (`testBitset`). |
| **Write-time symbolic guard** | `apps/edge-api/src/ontology.ts` | Closed class/predicate allowlists, explicit Bloom scope predicates, pure batch validator returning structured violations. |
| **Control-plane actor** | `apps/edge-api/src/directory-do.ts` | Monotonic `(generation, filterEpoch)` fencing and alarm-coalesced KV publishing that handles KV rate limits cleanly. |
| **Client WASM engine** | `apps/web/src/oxigraph-client.ts` | Lazy WASM initialization singleton, discriminated union result type, zero coupling to React UI state. |
| **LLM with deterministic fallback** | `apps/edge-api/src/copilot.ts` | Strict Zod validation (`QueryPlanSchema`) over Gemini JSON output with automatic fallback to `deterministicPlan()`. |
| **Invariant + oracle verification** | `apps/edge-api/test/bloom-and-ontology.test.ts` & `tools/kg-sim/verify_local.py` | Zero mocks; tests empirical FPR, retraction safety, ontology rejections, and cross-cell ground-truth recall. |

### Legacy Quarantine / Do-Not-Imitate
| Path | Why It Exists / What to Use Instead |
| :--- | :--- |
| `apps/web/src/App.tsx` (728 LOC) | Early all-in-one workbench orchestrator that accumulated tab state and API glue. Model new UI features after focused components like `apps/web/src/components/SparqlConsole.tsx` or `BloomTelemetry.tsx` instead of growing `App.tsx`. |
| `tools/demo-video/` | Remotion marketing/walkthrough video project with its own dependency tree. Never import from or couple runtime packages to `tools/demo-video/`. |

---

## 10. Agent Decision Protocol

Before writing non-trivial code in Tanis, run this 5-point check:
1. **Find the nearest Golden Exemplar** in Section 9 and mirror its shape; never add more sprawl to `apps/web/src/App.tsx`.
2. **Check Control vs. Data Plane**: Confirm new hot-path traffic never goes through `DirectoryDO` and any KV write burst respects the 1 write/sec/key limit via alarm coalescing.
3. **Check Atomicity & Boundaries**: Keep DO SQLite mutations synchronous (zero interleaved `await`), parse untrusted inputs once with Zod, and validate quads with `validateQuadsBatch()`.
4. **Check Anti-Taste** (Section 8): Strip out any speculative service/repository wrappers, ORMs, mocks, or backend query endpoints that belong in browser WASM.
5. **Verify the Invariant**: Add a pure Vitest invariant check or update the `pyoxigraph` oracle (`tools/kg-sim/verify_local.py`) to prove zero regressions.
