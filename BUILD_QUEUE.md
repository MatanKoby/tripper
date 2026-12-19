# Build Queue

Reference spec: [`spec/`](spec/README.md)
Agent work tracking: `CLAIMS.md` (managed by coding agents)
Completed history: [`specflow/history/BUILD_QUEUE_DONE.md`](specflow/history/BUILD_QUEUE_DONE.md) — one-paragraph summaries of shipped batches.

## How this works

- This file lists only **un-done batches**, in full. Completed batches collapse to summaries
  in `specflow/history/BUILD_QUEUE_DONE.md` (git log + `specflow/history/CLAIMS_DONE.md` hold the implementation history).
- Dependencies are listed where they exist — the agent decides execution order.
- Agents claim and track completion in `CLAIMS.md`. **No Owner / Started / Status ever goes in
  this file** — that's execution state, and it lives in `CLAIMS.md` only.
- Batches are designed so two agents can work different batches at once without file conflicts.
- See `specflow/procedures/claim-batch.md` before claiming.

---

## Un-done batches

> **Milestone M2 (shipped).** The per-domain data model + backend fan-out to all three domains, the
> raw-JSON-per-container FE, and the **feedback / refine loop** are all done (`roadmap.md`,
> `schema.md`, `flows.md`, `agents.md`, `ui.md`; history in `specflow/history/BUILD_QUEUE_DONE.md`).
> The next milestone (the **orchestration agent**, an interactive, multi-turn planner,
> `roadmap.md`) is not yet broken into batches; the one open upstream gate is the hotel agent's
> `refine_sync` + stable `Pick.id`, which unblocks *hotel* refine only. The one open batch below is
> test hygiene, not milestone work.

Tags: `[MANUAL]` = the user executes it (agents skip). `[NOT READY]` = blocked, do not claim.

---

### Batch 19 — Hermetic place resolution in the non-e2e suites

- **Why.** The flight agent's `resolve_location()` (`agents/flight-finder/src/flight_finder/core.py`)
  asks the keyless Travelpayouts autocomplete API first and uses its built-in `_FALLBACK_CITIES`
  table only when that API is unreachable. So any non-e2e test that passes a city name (tripper's
  flight-adapter tests send "Tel Aviv" / "New York") calls a live third-party service whenever the
  network is up, against the agent contract's **offline tests** (`agents.md`, Integration contract,
  item 8). Only `test_unknown_place_is_badrequest` pins the host today, and `flight-agent.yml`
  works around the rest with a job-wide `TRAVELPAYOUTS_AUTOCOMPLETE_HOST` (Batch 18, *Surfaced*).
- **Agent** (`agents/flight-finder/tests/conftest.py`): an autouse fixture points
  `core.AUTOCOMPLETE_HOST` at a closed port and gives each test an empty `core._resolve_cache`.
  Tests marked `e2e` are left alone. The pinned test drops its now-redundant monkeypatch.
- **Tripper** (`tests/conftest.py`): the same fixture, a no-op when `flight_finder` is not
  installed, so it covers every tripper test that reaches the agent, not only the adapter module.
- **CI**: drop the `TRAVELPAYOUTS_AUTOCOMPLETE_HOST` env block from `flight-agent.yml`. Hermeticity
  then lives in the suites, so no workflow needs the variable.
- **Done** = both suites pass with network access, and the live autocomplete host is never
  contacted during a non-e2e run.
- Files: `agents/flight-finder/tests/conftest.py`, `agents/flight-finder/tests/test_contract.py`,
  `tests/conftest.py`, `.github/workflows/flight-agent.yml`.
