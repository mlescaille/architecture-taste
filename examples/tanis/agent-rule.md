# Architecture Taste Contract: Tanis

> Full rationale, patterns, and evidence live in [`ARCHITECTURE_TASTE.md`](./ARCHITECTURE_TASTE.md). Read it before designing new features, actors, or refactors.

## Core Trade-Offs (Even-Overs)
- **Sovereign cell isolation + edge Bloom pruning** even over **centralized graph DBs**: keep regional quads strictly inside `RegionCellDO` with 6 KB hashed Bloom summaries in `ROUTING_KV`.
- **Client-side WASM querying over a frozen slice** even over **custom backend filter endpoints**: keep the edge API narrow and run ad-hoc SPARQL 1.1 in `apps/web/src/oxigraph-client.ts`.
- **Native Workers APIs + raw synchronous SQLite** even over **frameworks, ORMs, and SDKs**: `apps/edge-api` keeps only `zod` as a runtime dependency.
- **Honest partial visibility** even over **all-or-nothing failures**: use bounded `Promise.allSettled` and always return `telemetry.partial` + `telemetry.cellsUnavailable`.
- **Deterministic symbolic guards + zero-key fallbacks** even over **trusting LLM output**: validate writes via `validateQuadsBatch()` (HTTP 422) and parse LLM plans via Zod with `deterministicPlan()` fallback.

## Hard Boundaries & Abstraction Bar
- Pure modules (`bloom.ts`, `ontology.ts`, `types.ts`) must never import Cloudflare runtime or I/O APIs.
- Never interleave `await` between related SQLite writes inside a Durable Object.
- Keep `DirectoryDO` off the fast read path; coalesce burst `ROUTING_KV` writes behind a Durable Object Alarm (`1100 ms`).
- Wait for 3 concrete call sites or a pure-vs-I/O seam before extracting helpers; avoid `Service`/`Repository`/`Manager` layers and barrel re-exports.
- Test pure cores directly in Vitest without mock frameworks, and verify cross-cell recall against `tools/kg-sim/verify_local.py`.

## Anti-Taste (Do NOT Write)
- Do not route normal reads or writes through `DirectoryDO`.
- Do not add a backend SPARQL endpoint for exploratory queries that belong in client Oxigraph WASM.
- Do not index `Transfer` or `Alert` IRIs into the 48,000-bit Bloom filter (only `BLOOM_INDEXED_PREFIXES`).
- Do not install Express/Hono, ORMs, Redux/Zustand, or vendor LLM SDKs.
- Do not silently hide timed-out or quarantined cells during scatter-gather.

## Exemplars vs. Quarantine
- **Imitate**: `apps/edge-api/src/bloom.ts`, `apps/edge-api/src/ontology.ts`, `apps/edge-api/src/directory-do.ts`, `apps/web/src/oxigraph-client.ts`, `apps/edge-api/src/copilot.ts`
- **Do NOT imitate / grow**: `apps/web/src/App.tsx` (728 LOC monolith; extract focused components like `SparqlConsole.tsx` instead), `tools/demo-video/` (separate video project)
