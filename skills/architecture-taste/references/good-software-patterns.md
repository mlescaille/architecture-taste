# Patterns That Produce Good Software

A curated library of **high-leverage architectural patterns** that consistently produce resilient, fast, verifiable, and maintainable software.

Every entry in this catalog:
- Resolves a **real architectural tension** (passes the Opposite Test)
- Names **where it is used** in production systems and open-source reference implementations
- Explicitly defines **When to Skip It** (when not to use the pattern) so agents avoid cargo-culting it where it hurts
- Captures **hard-won traps & fixes** learned from building and deploying it

Use this library during:
- **Extraction (Modes 1 & 2)**: Recognize which patterns a codebase already employs and map **exact file paths & symbols** into `ARCHITECTURE_TASTE.md`.
- **Taste-Check Review (Mode 4)**: Catch both missed high-leverage patterns and cargo-cult misuse where a pattern should be skipped.
- **Design / Pattern-Fit (Mode 5)**: Recommend proven architectural options for a new system or refactor, grounded in real exemplars.

---

## Pattern 1: Prune at the Edge, Query Locally in WASM
*(Cell-Isolated Slice Hydration + Client-Side Deterministic Engine)*

- **Core Tension**: `Strict partition isolation + sub-millisecond exploratory queries` even over `Centralized global DB or dozens of custom backend filter endpoints`
- **How It Works**:
  1. Partition global state into **sovereign, blast-radius-isolated cells** (zero shared central database).
  2. Each cell maintains and publishes a **compact, privacy-preserving membership summary** (e.g., Counting Bloom Filter or partition index) tagged with monotonic version tokens.
  3. An edge router probes all summaries in memory (microseconds), **prunes 90%+ of irrelevant partitions**, and runs a bounded scatter-gather against only the matching cells.
  4. Hydrate the returned **small working neighborhood** (hundreds to tens of thousands of facts/rows) once into an **embedded client-side WASM engine** (Oxigraph WASM, SQLite-WASM, DuckDB-WASM).
  5. Run arbitrary ad-hoc follow-up queries locally in `< 1 ms` over that frozen, deterministic snapshot with zero extra server round-trips.
- **Why It Produces Good Software**:
  - Eliminates unpredictable ad-hoc exploratory queries and cross-region fan-out tail latency on shared databases.
  - Shrinks backend API surface to one narrow slice-retrieval contract instead of dozens of custom filter/view endpoints.
  - Guarantees deterministic, snapshot-consistent answers across follow-up queries (critical for audits and AI copilots).
- **Where It Is Used**:
  - **In production ecosystems**:
    - **DuckDB-WASM**: HTTP range-sliced Parquet hydrated into browser WASM for zero-server ad-hoc SQL analytics.
    - **Local-first sync engines (Linear, ElectricSQL, PowerSync, Rocicorp Zero)**: replicate scoped user/workspace slices into client SQLite-WASM / IndexedDB so UI views query locally in `< 1 ms`.
    - **Linked Data Fragments & Comunica**: Approximate Membership Functions (Bloom filters) pruning federated RDF endpoints before traversal.
    - **Observable / Datasette Lite**: local browser engines operating over fetched scoped datasets.
  - **Open-source reference implementation: Tanis** ([mlescaille/tanis](https://github.com/mlescaille/tanis)):
    - *Sovereign regional cells & ref-counted 4-bit Counting Bloom Filter*: [`apps/edge-api/src/region-cell-do.ts`](https://github.com/mlescaille/tanis/blob/main/apps/edge-api/src/region-cell-do.ts) (SQLite `quads` + `entity_refs` + live `genN -> genN+1` evacuation) and [`apps/edge-api/src/bloom.ts`](https://github.com/mlescaille/tanis/blob/main/apps/edge-api/src/bloom.ts) (`hashEntity`, `testBitset`, 48,000-bit / 6 KB Kirsch-Mitzenmacher double hashing).
    - *Control-plane manifest, monotonic fencing & write coalescing*: [`apps/edge-api/src/directory-do.ts`](https://github.com/mlescaille/tanis/blob/main/apps/edge-api/src/directory-do.ts) (`publishCellFilter`, `publishManifestToKV`, `alarm` 1,100 ms cooldown).
    - *Edge Bloom pruning & 2-hop bounded scatter-gather*: [`apps/edge-api/src/index.ts`](https://github.com/mlescaille/tanis/blob/main/apps/edge-api/src/index.ts) (`testBitset` pruning 95.5% of vaults; P50 `7.0 ms` vs. `54.0 ms` naive fan-out; `fast` KV vs. `strict` DO consistency).
    - *Client-side WASM query engine*: [`apps/web/src/oxigraph-client.ts`](https://github.com/mlescaille/tanis/blob/main/apps/web/src/oxigraph-client.ts) (`buildLocalStore`, `runLocalSparql`) and [`apps/web/src/components/SparqlConsole.tsx`](https://github.com/mlescaille/tanis/blob/main/apps/web/src/components/SparqlConsole.tsx) (in-browser SPARQL 1.1 in `~0.6 ms` with 0 server round-trips).
    - *Local-first sibling: Lore* ([mlescaille/lore](https://github.com/mlescaille/lore)): on-device extraction and querying so sensitive personal artifacts never leave the client.
- **When to Use It**:
  - Any domain where the global dataset is huge or strictly partitioned, **yet a single user's working context is a small neighborhood** (`10^2` to `10^4` facts):
    - Regulated & cross-tenant investigations (AML/fraud rings, e-discovery, insurance claims, supply-chain provenance)
    - Verifiable AI copilots running deterministic checks over retrieved facts
    - Permission, lineage, and dependency explorers (authz graphs, data catalogs, build graphs)
    - Offline-first, privacy-sensitive personal tools
- **When to Skip It**:
  - Workloads requiring **full-dataset global aggregations** across millions of records at once (whole-network centrality/PageRank, global ML training, warehouse-wide BI rollups).
  - Simple CRUD apps where a single regional relational DB easily meets latency and isolation needs.
- **Known Traps & Hard-Won Fixes**:
  - *Standard Bloom filters cannot delete retracted facts*: track per-entity `ref_count` (`entity_refs`) inside each cell, mutate a 4-bit Counting Bloom Filter only on `0 -> 1` and `1 -> 0` transitions, and never decrement saturated (`15`) counters to preserve the **zero-false-negative invariant**.
  - *Out-of-order async filter pushes overwrite newer state*: fence every update with monotonic `(generation, epoch)` tokens at the coordinator.
  - *Burst writes trip edge KV rate limits (e.g., Cloudflare KV 1 write/sec/key `429`s)*: commit immediately to durable control-plane storage (for `strict` reads) and coalesce burst KV publishes behind a debounced Alarm/timer.

---

## Pattern 2: Control Plane vs. Data Plane Separation
*(Zero Global-Coordinator Bottleneck)*

- **Core Tension**: `Horizontally isolated, high-throughput data paths` even over `Simpler single-coordinator routing`
- **How It Works**:
  - Keep the **Control Plane** (low-QPS registry, placement, configuration, migrations, epochs) strictly off the hot request path.
  - Replicate compact, read-optimized snapshots of control-plane state (KV, CDN, local memory cache) to the **Data Plane** so normal reads/writes talk directly to their owning shard/cell.
  - Offer an explicit `strict` escape hatch that bypasses the cached snapshot when linearizable visibility is required.
- **Why It Produces Good Software**:
  - Prevents a single coordinator instance from becoming both a throughput bottleneck and a global single point of failure.
  - Keeps data-plane latency flat as tenant/cell count grows.
- **Where It Is Used**:
  - **In production ecosystems**: AWS Cell-Based Architectures (Route 53, Hyperplane, Shuffle Sharding), Kubernetes (`kube-apiserver` control plane vs. node kubelet/CNI data plane), Envoy + xDS, Cloudflare Workers/Durable Objects.
  - **Open-source reference implementation: Tanis** ([mlescaille/tanis](https://github.com/mlescaille/tanis)): [`directory-do.ts`](https://github.com/mlescaille/tanis/blob/main/apps/edge-api/src/directory-do.ts) (low-QPS `DirectoryDO` control plane) publishes consolidated ~72 KB manifests to `ROUTING_KV`, while [`index.ts`](https://github.com/mlescaille/tanis/blob/main/apps/edge-api/src/index.ts) talks directly via DO RPC to 12 independent `RegionCellDO` data-plane vaults ([`region-cell-do.ts`](https://github.com/mlescaille/tanis/blob/main/apps/edge-api/src/region-cell-do.ts)).
- **When to Use It**: Multi-tenant systems, distributed rate limiters, IAM/policy enforcement, cell-partitioned storage, edge routing.
- **When to Skip It**: Low-QPS internal tools or prototypes where one DB handles 100x peak load with zero contention.
- **Known Traps**: Test **static stability** by stopping control-plane updates and confirming the data plane keeps serving cleanly from its last-known-good snapshot.

---

## Pattern 3: Deterministic Symbolic Gate + Bounded Repair Loop
*(Untrusted-Output Verification & Quarantine)*

- **Core Tension**: `Deterministic structural, domain, and grounding invariants at ingestion` even over `Prompt-only guardrails or trusting probabilistic outputs`
- **How It Works**:
  1. Treat every LLM extraction (or untrusted external payload) as a **candidate**, never truth.
  2. Pass it through a fast, deterministic multi-layer gate:
     - **Layer 1 (Closed Schema)**: Reject invented fields/predicates and invalid datatypes (`sh:closed true`, strict Zod/Pydantic schemas).
     - **Layer 2 (Relational / Multi-Hop Invariants)**: Enforce cross-entity domain rules schemas alone miss (no self-transfers, acyclic ownership, canonical namespace/cell alignment).
     - **Layer 3 (Source Grounding)**: Verify cited quotes and numerical figures actually exist verbatim in the source artifact.
  3. On failure, feed the exact structured violation list back for a **bounded** number of repair rounds (e.g., max 3), recording the exact semantic diff per round.
  4. **Promote** only conforming artifacts; **Quarantine** anything still failing instead of silently dropping errors or polluting storage.
- **Why It Produces Good Software**:
  - Converts silent AI hallucinations and schema drift into loud, measurable, replayable defects.
  - Keeps verification latency in single-digit milliseconds and makes prompt/model changes objectively benchmarkable.
- **Where It Is Used**:
  - **In production ecosystems**: Compiler/type-checker-guided code synthesis, Lean/SMT neuro-symbolic loops, W3C SHACL (`pyshacl` / `pyoxigraph`) knowledge-graph ingestion gates, Stripe/Cloudflare strict schema validation pipelines.
  - **Open-source reference implementation: Tanis** ([mlescaille/tanis](https://github.com/mlescaille/tanis)): [`apps/edge-api/src/ontology.ts`](https://github.com/mlescaille/tanis/blob/main/apps/edge-api/src/ontology.ts) (`validateQuadsBatch` atomic write-time ontology guard rejecting invalid batches with `HTTP 422` before SQLite is touched) and [`apps/edge-api/src/copilot.ts`](https://github.com/mlescaille/tanis/blob/main/apps/edge-api/src/copilot.ts) (`QueryPlanSchema` Zod validation on LLM query plans with deterministic fallback).
- **When to Use It**: LLM-to-structured-data extraction, agent memory writes, regulated compliance ingestion, code/config generation pipelines.
- **When to Skip It**: Free-form creative ideation or exploratory chat where closed schemas destroy usefulness.

---

## Pattern 4: Externalized Policy Checkpoint & Cryptographic Attenuation
*("The Actor Never Grades Its Own Homework")*

- **Core Tension**: `Out-of-process, cryptographically verifiable authority checks` even over `In-process prompt rules or trust-the-caller middleware`
- **How It Works**:
  - Split **Issuer** (mints signed, narrow credentials), **Checkpoint** (external proxy/gateway that verifies signatures, scope, and delegation chains before forwarding), **Policy Decision Point (PDP)** (declarative policy engine like Cedar/OPA), and **Tamper-Evident Audit Log** (Merkle tree / append-only signed log).
  - Support **monotonic attenuation**: delegating to a sub-agent/worker can only *narrow* actions, resources, budgets, and TTL, never widen them.
  - Sign credentials asymmetrically (`Ed25519` / `ES256`) so verifiers only hold public keys and cannot forge tokens if compromised.
- **Why It Produces Good Software**:
  - Eliminates confused-deputy and prompt-injection privilege escalation by removing authority enforcement from the untrusted actor's process.
  - Makes every allow/deny decision cryptographically auditable after the fact.
- **Where It Is Used**:
  - **In production ecosystems**: SPIFFE/SPIRE + Envoy `ext_authz` + OPA/AWS Cedar, Google Macaroons / Biscuit tokens, OAuth 2.0 Token Exchange (RFC 8693 `act` chains), Certificate Transparency Merkle logs.
  - **Open-source reference implementation: Agent License** ([mlescaille/agent-town](https://github.com/mlescaille/agent-town)): `packages/core` (Ed25519 JWS licenses, attenuation, Merkle log verification), `services/checkpoint` (external tool-call interceptor), `services/pdp` (OpenID AuthZEN + Cedar), `policies/mandates.cedar`.
- **When to Use It**: Autonomous AI agent tool execution, multi-tenant API gateways, customer-support / internal admin IAM, cross-service delegation chains.
- **When to Skip It**: Purely internal function calls inside a single trusted security boundary.

---

## Pattern 5: Honest Partial Failure & Explicit Degraded Semantics

- **Core Tension**: `Transparent partial results with named unavailable domains` even over `Silent omissions or all-or-nothing cascading failures`
- **How It Works**:
  - Bound every remote fan-out with explicit per-call timeouts and settled aggregation (`Promise.allSettled` / cancellation contexts).
  - Return verified results from healthy shards alongside explicit, machine-readable degradation metadata (`partial: true`, `cellsUnavailable: [...]`).
  - Explicitly classify each path as **fail-open with local cap** (availability-first reads/rate-limiting) vs. **fail-closed** (authz, financial ledger commits, safety gates); never blindly default to one.
- **Why It Produces Good Software**:
  - Prevents one slow or dead region from turning into a global outage while ensuring users/investigators never mistake missing data for "nothing found."
- **Where It Is Used**:
  - **In production ecosystems**: Google Search / Amazon Dynamo scatter-gather, Cloudflare edge routing, Netflix resilience patterns.
  - **Open-source reference implementation: Tanis** ([mlescaille/tanis](https://github.com/mlescaille/tanis)): [`apps/edge-api/src/index.ts`](https://github.com/mlescaille/tanis/blob/main/apps/edge-api/src/index.ts) (`Promise.allSettled` + `withTimeout` returning `telemetry.partial` and `telemetry.cellsUnavailable`, verified via live fault injection and cell quarantine).
- **When to Use It**: Federated search, multi-region dashboards, observability/incident tools, distributed caches and rate limiters.
- **When to Skip It**: Atomic financial postings, invariant-critical writes, or security authorization decisions (those must fail-closed).

---

## Pattern 6: Functional Core, Imperative Shell + Deterministic Replay Seam

- **Core Tension**: `Pure domain logic + zero-key replayable testing` even over `I/O-coupled service classes with heavy mock suites`
- **How It Works**:
  - Keep hashing, validation, state transitions, diffing, and planning as **pure functions** over immutable data with zero network/DB/clock side effects.
  - Confine all I/O (SQLite, KV, HTTP, LLM SDKs) to a thin outer shell.
  - Define a tiny **narrow interface / `Protocol`** at external AI or network boundaries with a deterministic **zero-key Replay implementation** alongside the live adapter, plus an independent **ground-truth oracle** when verifying distributed algorithms.
- **Why It Produces Good Software**:
  - Tests run in milliseconds, never flake, require zero API keys or mocks-of-internals, and catch real semantic regressions.
- **Where It Is Used**:
  - **In production ecosystems**: Gary Bernhardt's *Functional Core, Imperative Shell*, Rust/Elm architectures, SQLite VFS, TigerBeetle deterministic simulation testing.
  - **Open-source reference implementation: Tanis** ([mlescaille/tanis](https://github.com/mlescaille/tanis)): pure [`apps/edge-api/src/bloom.ts`](https://github.com/mlescaille/tanis/blob/main/apps/edge-api/src/bloom.ts) and [`ontology.ts`](https://github.com/mlescaille/tanis/blob/main/apps/edge-api/src/ontology.ts) tested directly in [`test/bloom-and-ontology.test.ts`](https://github.com/mlescaille/tanis/blob/main/apps/edge-api/test/bloom-and-ontology.test.ts), deterministic fallback in [`copilot.ts`](https://github.com/mlescaille/tanis/blob/main/apps/edge-api/src/copilot.ts), and independent `pyoxigraph` ground-truth oracle in [`tools/kg-sim/verify_local.py`](https://github.com/mlescaille/tanis/blob/main/tools/kg-sim/verify_local.py) & [`benchmark.py`](https://github.com/mlescaille/tanis/blob/main/tools/kg-sim/benchmark.py).
- **When to Use It**: Distributed algorithms, parsers/validators, AI/LLM pipelines, billing/financial rules, state machines.
- **When to Skip It**: Thin pass-through CRUD handlers with zero branching logic (wrapping a single SQL statement in pure-core ceremony adds boilerplate).

---

## Pattern 7: Parse, Don't Validate & Single Source of Truth Contracts

- **Core Tension**: `Strict parsing once at trust boundaries into narrow canonical types` even over `Defensive null/string checks scattered through internal code`
- **How It Works**:
  - Validate and normalize untrusted input **once** at the outer edge (Zod, Pydantic, SHACL, Rust `TryFrom`, Astro Content Collections) into a narrow typed representation that makes illegal states unrepresentable.
  - Maintain a **single source of truth** for schema + publication/visibility invariants so every downstream route, feed, or agent consumer enforces the exact same rule automatically.
- **Why It Produces Good Software**:
  - Eliminates subtle drift bugs (forgotten draft checks, inconsistent field names, stringly-typed enum typos) and removes noisy defensive checks from inner code.
- **Where It Is Used**:
  - **In production ecosystems**: Alexis King's *"Parse, don't validate"*, Stripe versioned API schemas, Rust `serde` newtypes, Astro content collections.
  - **Open-source reference implementations**:
    - **mlescaille-site** ([mlescaille/mlescaille-site](https://github.com/mlescaille/mlescaille-site)): [`src/content.config.ts`](https://github.com/mlescaille/mlescaille-site/blob/main/src/content.config.ts) (single Zod schema + `isPublished` invariant enforced across every page, RSS feed, sitemap, and `/llms.txt`).
    - **Tanis** ([mlescaille/tanis](https://github.com/mlescaille/tanis)): [`apps/edge-api/src/index.ts`](https://github.com/mlescaille/tanis/blob/main/apps/edge-api/src/index.ts) (`QueryBodySchema`, `ChaosBodySchema` via Zod) + [`ontology.ts`](https://github.com/mlescaille/tanis/blob/main/apps/edge-api/src/ontology.ts) canonical IRI/class allowlists.
- **When to Use It**: Public APIs, content/CMS pipelines, event ingestion, configuration loaders, multi-surface static/dynamic sites.
- **When to Skip It**: High-throughput raw byte proxies or streaming passthroughs that intentionally avoid deserializing payloads.

---

## Pattern Recognition Mapping Table (Quick Lookup)

When inspecting an architecture, use this table to spot patterns fast:

| Codebase Signal | Likely Pattern | Verify In |
| :--- | :--- | :--- |
| Isolated shards/DOs + compact bitset/index cache + client WASM (`oxigraph`, `duckdb`, `sql.js`) | **#1 Prune at Edge, Query in WASM** | Router pruning, summary sync, client WASM loader |
| Separate registry/config actor + cached KV/CDN read path + direct shard RPCs | **#2 Control Plane vs. Data Plane** | Coordinator vs. hot read/write handlers |
| Closed schema/SHACL + invariant pass + bounded retry loop + quarantine bucket | **#3 Symbolic Gate + Bounded Repair** | Validator layers, retry bound, quarantine path |
| Signed tokens + external proxy/gateway + Cedar/OPA + Merkle/append-only log | **#4 Externalized Policy Checkpoint** | Issuer, gateway interceptor, policy rules, log verifier |
| `Promise.allSettled` + per-shard timeouts + `partial: true` / `unavailable` fields | **#5 Honest Partial Failure** | Scatter-gather loop & error/timeout responses |
| Pure math/domain files + thin I/O handlers + zero-key replay adapter or oracle | **#6 Functional Core + Replay Seam** | Core module imports (zero I/O) & test fixtures |
| Edge Zod/Pydantic/SHACL parsing + single schema module reused everywhere | **#7 Parse, Don't Validate** | Entry handlers & shared schema/invariant module |

---

## Growing This Pattern Library

Whenever you extract taste from a new codebase or build a system that reveals a reusable high-leverage pattern, append a new entry using this card format:
1. **Pattern Name** & **Core Tension** (`X` even over `Y`)
2. **How It Works** (3 to 5 concrete mechanics)
3. **Why It Produces Good Software** (measurable engineering payoff)
4. **Where It Is Used** (production ecosystems + concrete repo paths/symbols)
5. **When to Use It** & **When to Skip It**
6. **Known Traps & Hard-Won Fixes**
