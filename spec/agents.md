# Agents (vendoring & integration)

## Layout

One installable Python package per domain. An agent lives in one of two places:

- **Vendored**: a public repo owned upstream, pinned as a **git submodule under `vendor/agents/`**
  and read-only to tripper (see Read-only rule and Submodule-bump gate).
  - **accommodations** — `hotel-finder-agent`: <https://github.com/MatanKoby/hotel-finder-agent>
    (vendored at `vendor/agents/hotel-finder-agent`, M1).
  - **activities** — `travel-agent`: <https://github.com/hadar-grimberg/travel-agent>
    (vendored at `vendor/agents/travel-agent`; import `travel_agent`, sync entry
    `travel_agent.ActivitiesAgent().handle`).
- **In-tree**: first-party source kept in this repo under **`agents/<name>/`** and edited in place
  by ordinary batches (see In-tree agents).
  - **flights** — `flight-finder` at `agents/flight-finder` (import `flight_finder`, sync entry
    `flight_finder.run`). Merged in, history and all, from
    <https://github.com/rosenn88/flight-finder-agent>; this repo is now its source of truth.
- Tripper reaches each agent only through its adapter (`architecture.md` under Agent contract +
  adapters). Agents expose a clean API; tripper does not wrap any CLI.

## Integration contract

Every agent, vendored or in-tree, must meet the following. The reference implementation is
`hotel-finder-agent`; new agents mirror it. Tripper never patches a vendored submodule (see
Read-only rule), so for those all of this lives in the agent's own repo.

1. **Installable package.** A `pyproject.toml` (runtime deps declared) with a `src/<package>/`
   layout; `pip install -e .` from a clean venv succeeds and makes it importable. Tripper installs
   each agent this way into the Cloud Function at deploy, from a local-path entry in
   `requirements.txt` (`architecture.md`). A flat pile of scripts is not installable.
2. **One or more synchronous, machine-facing entry points.** Each a single callable, dict/JSON in
   and dict/JSON out; no HTTP, CLI, or subprocess on the call path (an async core provides a sync
   wrapper). Stable import path + name — tripper pins a ref and imports exactly it. A **search**
   entry point is required (reference: `hotel_finder.search_sync`). An agent that supports the
   wanted/unwanted **feedback loop** also exports a **refine** entry point: it takes the prior
   request + candidates + the user's wanted/unwanted marks and returns the *same* response shape,
   biasing toward wanted and away from unwanted (reference target: `hotel_finder.refine_sync`; the
   hotel agent's refine is upstream WIP, `roadmap.md`). Tripper drives the loop through the adapter
   and the refine flow in `flows.md`.
3. **Stable request/response schema.** Input fields and output structure documented and versioned;
   Pydantic v2 models exported from the package preferred (hotel: `HotelSearchRequest` /
   `HotelSearchResponse`), a JSON schema is the minimum. The adapter maps tripper's contract
   (`schema.md`) to and from this. Each response item carries a **stable id**, unique within a
   request, so the consumer can mark it and echo it back for refine; tripper uses it as the
   `suggested` doc id (`schema.md`). Hotel: `Pick` promotes the record's `id` + `source`.
4. **Config by injection.** LLM endpoint / keys / providers / tokens read from env vars or an
   injectable settings object; no hardcoded secrets, no reading a private `.env`. Tripper holds the
   credentials and passes them (`architecture.md` under Deployment & secrets). Reference:
   `hotel_finder.config.Settings`.
5. **Keyless / offline default.** With no secrets set, the entry point still imports and returns a
   valid (mock) response, for CI and local runs. Hotel: `mock` provider + `heuristic` scorer.
6. **Import-safe.** `import <package>` triggers no key checks, network calls, or servers; those
   happen when the entry point runs.
7. **Deps in package metadata**, not only a loose `requirements.txt`, so the editable install pulls
   them.
8. **Offline tests**, with any live test marked so `pytest -m "not e2e"` excludes it — these are
   what the Submodule-bump gate (vendored) and the in-tree agent check (in-tree) run.

**Done** = from a clean env with no secrets set, `pip install -e .` then
`python -c "from <package> import <entry>; print(<entry>({<minimal input>}))"` imports and returns a
structured result.

## Driving the agents (M2)

How each adapter drives its agent for a search and a refine run (`flows.md`):

- **Hotel** (`hotel_finder.search_sync`, refine `refine_sync`): a dedicated search and refine entry
  point. Refine is upstream WIP (bump gate); until it lands, hotel refine stays deferred.
- **Flights** (`flight_finder.run(req, settings)`): a pure function — one request in, one result
  out, no state. Search and refine are both a `run(...)`; refine re-runs with an **adjusted request**
  (tighter budget, shifted dates) built from the Firestore feedback marks. There is no dedicated
  refine entry point and none is needed.
- **Activities** (`travel_agent.ActivitiesAgent().handle`): natively a multi-turn conversation with
  an **in-process** session (a LangGraph `MemorySaver` the public API won't let us replace), so we
  **drive it statelessly** and the tripper function is **never kept alive** for it:
  - *Search run:* inside the one invocation, `handle(start)` then `handle(feedback, ...)` with
    `approve` / `finish` to reach `completed`, map the result, **discard the instance.** No
    `session_id` is persisted; nothing survives the run.
  - *Refine run:* a fresh invocation, a new instance, **never a resume.** The user's wanted/unwanted
    marks (read off `suggested`, `flows.md`) are folded into a **new `start` request** — `interests`
    gains/drops categories, `notes` carries liked/disliked names — then driven to completion again
    and appended as the next round. The "state" lives in Firestore, not the agent.
  - Cleaner upstream: a single stateless `plan(trip, selections)` entry point (dropping the LangGraph
    stack) would remove the intra-run loop and shrink the deploy image. Tracked as agent-repo
    feedback, not a tripper dependency.

So flights and activities need **no dedicated refine entry point** — refine is just search with the
feedback folded into the request, statelessly. Only the hotel refine waits on upstream.

## In-tree agents

An in-tree agent is first-party code, but it is still a **separate package behind its adapter**,
not part of `tripper/`. It keeps its own `pyproject.toml`, tests, and lint config, meets the
Integration contract above, and tripper imports only its public entry point and exported models.
What differs from a vendored agent:

- **Edited in place.** No read-only rule and no pointer to bump. A change that crosses the seam
  (the agent's contract plus its adapter) lands in **one** batch, both sides together, instead of an
  upstream change followed by a bump.
- **Checked on every change**, not gated on a bump. A CI job runs whenever the agent's tree, its
  adapter, or tripper's contract or config changes. It runs the same three checks as the
  Submodule-bump gate: compile-check, the agent's non-e2e tests, and tripper's adapter/contract tests
  for it. A red job blocks the change; there is no pointer to roll back.
- **Installed from its path**: `./agents/<name>` in `requirements.txt` for the deploy, and
  `pip install -e agents/<name>` for local dev.

## Read-only rule

`vendor/agents/**` is owned upstream and **never edited by tripper**. Interface gaps are fixed
either in tripper's adapter or upstream in the agent repo, never by an inline edit to the
submodule. Enforced by a `.claude/settings.json` deny rule plus a `PreToolUse` hook
(`scripts/vendor_agents_guard.sh`) that blocks edits and git-mutations inside these paths. In-tree
agents under `agents/` are outside this rule (see In-tree agents).

## Submodule-bump gate

Applies to vendored agents only. Tripper may advance a submodule pointer
(`git submodule update --remote`), but before committing the bump it must:

1. Compile-check the submodule (`python -m compileall`).
2. Run the submodule's non-e2e tests (no live LLM round-trip).
3. Run tripper's adapter/contract tests for that agent.

On any failure, roll the pointer back and report; do not commit. On green, commit the bump on its
own. This is also a CI job on any submodule-pointer change.
