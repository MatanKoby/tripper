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
> structural (repo layout), not milestone work.

Tags: `[MANUAL]` = the user executes it (agents skip). `[NOT READY]` = blocked, do not claim.

---

### Batch 18 — Merge the flight agent in-tree (`agents/flight-finder`)

- **Merge** `rosenn88/flight-finder-agent` (`main` @`97502f9`, the commit the submodule pins) into
  `agents/flight-finder/` as a **subtree merge that keeps its history**, so `git log` / `blame` on
  the agent still reach its original commits (`agents.md` under Layout).
- **Drop the submodule**: the `vendor/agents/flight-finder-agent` gitlink and its `.gitmodules`
  entry. Hotel and activities stay vendored, read-only, and bump-gated, untouched.
- **Rewire** to the in-tree path: `requirements.txt` installs `./agents/flight-finder`; the flight
  adapter's and its tests' docstrings / skip reason name the new home and drop the read-only wording
  (`agents.md` under In-tree agents); `DEPLOY.md` notes what the deploy installs.
- **In-tree agent check** (`agents.md` under In-tree agents): a CI workflow on changes to
  `agents/flight-finder/**`, the flight adapter, or tripper's contract/config that compile-checks the
  agent, runs its non-e2e suite, and runs tripper's flight/contract/config tests. `backend.yml`
  skips redeploys for agent-test-only changes.
- **The agent stays a separate package**: own `pyproject.toml`, tests, and lint config (a minimal
  `[tool.ruff]` so tripper's root `ruff check .` stays clean without restyling the agent); its
  docs/docstrings say it lives in tripper rather than "importable as a git submodule".
- Files: `agents/flight-finder/**` (new), `.gitmodules`, `vendor/agents/flight-finder-agent`
  (removed), `requirements.txt`, `tripper/agents/flight_adapter.py`, `tests/test_flight_adapter.py`,
  `DEPLOY.md`, `.github/workflows/flight-agent.yml` (new), `.github/workflows/backend.yml`.
