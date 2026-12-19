# Claims

Execution-state ledger, managed by coding agents. Records who is working on what and the recent
completion log. The user does not normally edit this. Procedures:
`specflow/procedures/claim-batch.md` and `specflow/procedures/finish-batch.md`.

Entry format:

```
### Batch N — <short title>
- Owner: <agent>
- Started: YYYY-MM-DD HH:MM        (UTC)
- Finished: YYYY-MM-DD HH:MM       (only in Completed)
- Commit: <short SHA>              (only in Completed)
- Handoff note: ...                (only when a mid-batch handoff occurred)
```

## In progress

<!-- One entry per actively claimed batch. -->

### Batch 19 — Hermetic place resolution in the non-e2e suites
- Owner: claude
- Started: 2026-12-19 12:29

## Completed

### Batch 18 — Merge the flight agent in-tree (`agents/flight-finder`)
- Owner: claude
- Started: 2026-12-19 12:13
- Finished: 2026-12-19 12:19
- Commit: 0d5dc83

**What shipped.** The flight agent is no longer a vendored submodule. It is first-party source in
this repo at `agents/flight-finder/`, with its history (`spec/agents.md` under *Layout* and *In-tree
agents*). Hotel and activities stay vendored, read-only, and bump-gated, untouched.

- **Merge (`08cd785`).** A subtree merge of `rosenn88/flight-finder-agent` `main` @`97502f9`, the
  exact commit the submodule pinned (also GitHub's `main`). The agent's five commits are the merge's
  second parent; the imported tree is byte-identical to `97502f9`'s. `git blame` follows the move
  (all 497 lines of `service.py` attribute to the agent's own commit). A path-limited
  `git log -- agents/flight-finder` stops at the merge because the old commits touched root-level
  paths, so the pre-merge log is `git log 08cd785^2`; the commit message and the agent README say
  so.
- **Submodule dropped.** The `vendor/agents/flight-finder-agent` gitlink and its `.gitmodules`
  entry are gone. **`requirements.txt`** installs `./agents/flight-finder`. The flight adapter, its
  tests, `main.py` and `DEPLOY.md` name the in-tree home and drop the read-only/submodule wording.
- **The agent stays its own package**: own `pyproject.toml`, tests, and lint config. Its new
  minimal `[tool.ruff]` (syntax errors + undefined names, `py310`) is what ruff applies under
  `agents/flight-finder`, so the root `ruff check .` stays clean. Under tripper's rules it would
  raise 124 findings, mostly `Optional[...]` style and long lines. Its README, package docstring and
  test conftest say it lives in tripper.
- **In-tree agent check** (`.github/workflows/flight-agent.yml`, new). On a change to the agent,
  its adapter, or tripper's contract/config/conftest it compile-checks the agent, runs its non-e2e
  suite, runs tripper's flight-adapter/contract/config tests, and lints. It installs the Firebase
  CLI so the emulator-backed `fan_out` → `run_search` → `suggested/*` flight round trip **runs**
  rather than skips. `backend.yml` skips redeploys for agent-test-only changes and edits to the new
  workflow.
- **`firebase.json`** ignores `*.pem`, `*.key`, and `**/agents/*/.env`. The agent's docs have
  developers keep a `.env` and a Nebius service-account `*.pem` in its folder, which now sits inside
  the functions source root. firebase-tools' own `readdirRecursive`, run over a copy with dummy
  files planted, showed a workstation deploy would have uploaded both. The root `.env`, which
  carries the deploy's env vars, is still uploaded.

**Verification.** A fresh venv with `-e '.[dev,functions]' -e agents/flight-finder` resolves
`flight_finder` to the in-tree source. `compileall` clean; the agent's suite 24 passed (also when
run from the repo root); tripper's suite **84 passed, 2 skipped** against a self-started Firestore
emulator, including `test_fan_out_and_search_populate_flights`. The 2 skips are the hotel and
activities adapter modules, whose submodule repos are outside this session's GitHub access. `ruff
check .` clean; both workflow files parse. A deploy-style, non-editable `pip install -r` of the
requirements (vendored lines left out) builds the agent wheel from the in-tree path, and
`FlightAdapter.run` on it returned 10 TLV→BCN offers.

**Surfaced, not changed.** (1) The agent's "offline" tests are network-*tolerant*, not hermetic:
city names hit the keyless Travelpayouts autocomplete API first and fall back to a built-in city
table only when it is unreachable. The new CI job points `TRAVELPAYOUTS_AUTOCOMPLETE_HOST` at a
closed port so it never depends on that live API. The existing `submodule-gate` job, which runs
`-k "adapter or contract"` and so also the flight adapter tests, still reaches it. (2) The
standalone `rosenn88/flight-finder-agent` repo is left as it was; this repo is now the agent's
source of truth (`spec/agents.md`). (3) Moving the agent onto tripper's full ruff rule set is a
style-only follow-up. (4) A pre-existing `ruff format` nit in `flight_adapter.py`'s `_to_result`
comprehension, untouched.

### Batch 17 — Structured destination (city + country) in the trip form
- Owner: claude
- Started: 2026-08-18 12:23
- Finished: 2026-08-18 12:26
- Commit: f3e2d61

**What shipped.** The trip form collects the destination as a city plus an ISO-3166-1 alpha-2
country code, so `place.city` reaches the flight adapter.

- **Why.** A live search returned zero flights with the warning `couldn't match destination
  'Barcelona, Spain' to any city or airport`. `buildTripInput.ts` hardcoded
  `place = { text: destination }` from a single free-text field, so `place.city` was never set and
  `_destination()` (`tripper/agents/flight_adapter.py`) fell back to the raw phrase. The shipped
  presets seeded that exact shape and the placeholder ("e.g. Paris, France") taught it. Splitting on
  the comma was rejected as a guess, so the data is collected structurally at the source.
- **`web/src/countries.ts`** (new) — the 249 alpha-2 codes from the public-domain `iso3166.tab`
  shipped with the tz database. Only codes are stored; `Intl.DisplayNames` renders the names, so the
  module stays small and localizes itself.
- **`web/src/buildTripInput.ts`** — `FormState.destination` becomes `destinationCity` +
  `destinationCountry`; `place` is `{ city, country_code }` when a country is chosen and keeps the
  `{ text }` form otherwise, so `Place._require_locator` holds either way. Validates the code
  against `COUNTRY_CODES`.
- **`web/src/TripForm.tsx`** — a city input plus a country select replace the single field.
- **`web/src/presets.ts`** — the three presets re-expressed as city + code.
- **Backend unchanged**: `_destination()` already prefers `place.city`. Two tests pin that a
  structured place yields the bare city, and that city wins over free text.

**Verification.** `tsc --noEmit` and `vite build` clean; `ruff` clean; `pytest` 114 passed.

**Not fixed here (different causes, same session).** The Nebius endpoint is **down**: every path
(`/`, `/api/tags`, `/v1/models`, `/api/version`) returns 404 while TLS connects fine, so the hotel
agent degrades to the heuristic scorer and the activities agent errors with `NotFoundError`. That is
infrastructure, not config: the deploy now delivers `NEBIUS_ENDPOINT_ID` correctly, which is
precisely why activities began attempting a call instead of silently mocking. Accommodations is
otherwise healthy on `liteapi` (50 candidates, 15 shortlisted, 5 suggestions).

**Follow-up worth a batch.** A dead LLM *degrades* the hotel agent but *kills* the activities agent.
With the terminal-only reap from Batch 16, an errored domain is a dead end until the trip is
resubmitted, so making the activities adapter degrade like the hotel one would be a real robustness
win.

### Batch 16 — Sweeper recovery redesign + free-tier cost guardrails
- Owner: claude
- Started: 2026-08-18 06:04
- Finished: 2026-08-18 06:12
- Commit: a73c4e1

**What shipped.** The scheduled sweeper is gone, and every function now declares a resource
ceiling (`spec/flows.md` under *Sweeper*, `spec/architecture.md` under *Cost stance*).

- **`main.py`** — `sweep_stuck_jobs` and its Cloud Scheduler job are deleted; `sweep()` runs at the
  head of `orchestrate` via `_sweep_safely`, ahead of `Settings()` so a config error cannot also
  block recovery, and swallowing its own failures so the backstop never takes down the fan-out.
  All three `on_document_created` triggers declare `region`, `memory` (256 MB, what they already
  measured at), `timeout_sec`, and `max_instances` (2 / 6 / 6); none sets `min_instances`. Search
  and refine move to the 540s event-triggered maximum, since the previous **default 60s timeout was
  shorter than the 2 to 3 minute Nebius cold start** the spec budgets for. Logging drops to
  `WARNING`.
- **`tripper/sweeper.py`** — the reap is terminal. A run found `running` past its lease goes
  straight to `error` instead of being re-queued to `pending`. The old re-queue could never recover
  anything: every trigger is an `onCreate`, the doc already exists, and `FirestoreOptions`
  (firebase-functions 0.6.0) exposes no `retry`, so a re-queued doc parked at `pending` forever and
  never aged into the error path either (`attempts` only increments on claim). `SweepReport.requeued`
  and the `max_attempts` plumbing are gone; a terminal refinement still resets its parent domain to
  `idle`.
- **`.firebaserc`** — the default project was `tripper`, which does not exist. The real id is
  `tripper-af0fc`. CI was unaffected (it always passes `--project`), but a bare workstation
  `firebase deploy` targeted nothing.
- **`DEPLOY.md`** — a *Keeping the deploy free* section: verifying the Firestore database is
  `(default)` with `freeTier: true`, the warning that `firebase deploy --only firestore`
  auto-creates a missing database in the `nam5` multi-region with no location choice, and the
  Artifact Registry cleanup policy. Cloud Scheduler is dropped from the required APIs and
  `roles/cloudscheduler.admin` from the deploy SA's roles.

**Why (measured, not guessed).** A billing report showed the project's only real charge was
Firestore reads on a *named* database (`dev-firestore`), which gets no free tier: 12,586 billed
reads against only **691 documents actually read**, because Firestore bills a minimum of one read
per query even when it matches nothing, and the sweeper fired two collection-group queries every
5 minutes against an idle app. Compute was fully free-tier covered (₪0.18 of CPU list cost, entirely
credited). The named database has since been deleted and `(default)` recreated regional in
`us-central1` with `freeTier: true`.

**Verification.** `ruff check` clean; `pytest` 112 passed, including 13 emulator-backed sweeper
tests rewritten for terminal-only reap.

**Manual prereqs (user).** Re-link a billing account (Cloud Functions Gen2 requires Blaze;
`billingEnabled` was `False` at the time of writing), then `firebase deploy --only firestore` and
`--only functions`, and set the Artifact Registry cleanup policy once.

**Deferred.** Firestore TTL on `suggested` / `refinements` (needs an `expiresAt` at write time, so a
`spec/schema.md` change; storage is at 0 GiB of 1 GiB free). A per-domain **retry control** in the
FE: with terminal-only reap an `error` domain is a dead end until the trip is resubmitted, since
Refine is `idle`-gated (`spec/ui.md`).

### Batch 13 — Feedback / refine loop (all domains)
- Owner: claude
- Started: 2026-07-18 12:23
- Finished: 2026-07-18 13:49
- Commit: 1f478a9

**What shipped.** The wanted/unwanted feedback + refine loop across all domains (`spec/flows.md`,
`spec/agents.md`, `spec/schema.md`, `spec/ui.md`), closing milestone **M2**. A create on a
`refinements/{id}` doc fires a **refine run** that re-runs the domain's agent with the user's
feedback folded in and appends the next round of `suggested`.

- **`tripper/agents/base.py`** — the refine seam: `PriorCandidate` (a prior candidate + its
  `feedback` mark + `lens`/`round`, read off `suggested`), `RefineNotSupported`, an
  `Agent.supports_refine` flag (default `False`), and a default `Agent.refine(trip, prior)` that
  raises the guard. So a domain with no refine path fails cleanly rather than crashing.
- **`flight_adapter.py` / `activities_adapter.py`** — `supports_refine = True` + `refine()`.
  Flights folds the marks into the **fare budget** (disliked prices cap it below the cheapest
  disliked, liked prices floor it) and re-runs `run` (`_run` shared with search). Activities does a
  **fresh stateless run** whose `interests` gains liked categories / drops disliked ones (mapped to
  `InterestGroup`) and whose `notes` name the liked/disliked activities (`_drive` shared with
  search). **Hotel stays guarded** (inherits the default `refine`) until upstream `refine_sync`
  ships (`spec/roadmap.md`).
- **`tripper/orchestrator.py`** — `run_refine`: claim the **refinement** doc (lifecycle field
  `status`, vs the domain's `agentStatus`), read the current feedback off `suggested`, set the
  domain `running` **with a fresh lease** and heartbeat **both** the refinement and the domain doc
  (so the domains-sweep leaves a refine-busy domain alone), call `adapter.refine`, append the round,
  dismiss the disliked prior candidates, then settle the domain → `idle` (round N+1) + the
  refinement → `done`. On any failure it errors the refinement and **resets the domain to `idle`**
  so a dead refine never strands it as "thinking". Helpers: `_load_prior_candidates`
  (reconstructs the neutral `ResultItem` out of each stored doc, dropping run/sort extras),
  `_next_round`, `_mark_domain_running`, `_fail_refine_safely`.
- **`tripper/jobs.py`** — `write_refine_result`: append the round, dismiss the disliked, drive the
  domain idle, mark the refinement done. Refine candidate doc ids are **round-qualified**
  (`{agentId}::r{round}`) so an appended round never clobbers a prior one — necessary because both
  the flight and activities agents reuse ids across runs (surfaced below).
- **`tripper/sweeper.py`** — generalized to reap **two** collection groups: `domains` (on
  `agentStatus`, as before) and `refinements` (on `status`), via `_sweep_group`. A terminally-failed
  refinement also resets its still-`running` parent domain to `idle` (one transaction). `SweepReport`
  gained `__add__` to sum the two group tallies. The `refinements` composite index already existed
  (Batch 11).
- **`main.py`** — a third create trigger, `refine` on
  `users/{userId}/trips/{tripId}/domains/{domain}/refinements/{refineId}` → `run_refine`.
- **Frontend** (`useJob.ts`, `DomainSection.tsx`, `types.ts`, `App.tsx`) — per-domain `selected` +
  `refinements` listeners added to the existing trip/domain/suggested ones; three write actions:
  `setFeedback` (patch **only** `feedback`, toggles off on re-click), `refine` (create a `pending`
  refinements doc), `select`/`deselect` (write/remove a `selected` doc — single-select overwrites a
  fixed `choice` slot, multi keys by suggestion id; the snapshot copies only the neutral
  `ResultItem`). `DomainSection` renders, in the idle state, per-candidate Like/Dislike + Select
  controls, a per-section **Refine** button (only reachable when the domain is idle), a selected
  slot, and a refine-failed banner; **dismissed candidates are filtered out**; the raw-JSON dump is
  kept alongside (M2 first pass). New `types.ts`: `RefinementStatus`, `Feedback`, `SelectedDoc`,
  `RefinementDoc`.

**No changes to `firestore.rules` / `firestore.indexes.json`** — Batch 11 already added the
feedback-only `suggested` update rule, the `accessOk()`-gated `refinements` create, client-owned
`selected` CRUD, and the `refinements` sweep index. The 30 rules unit tests still pass, confirming
the FE writes exactly what the rules permit.

**Verification.** `ruff check` clean; `pytest` **112 passed** (was 91) against the Firestore emulator
+ all three mock agents: +6 orchestrator `run_refine` (append/round-qualify/dismiss, feedback read,
hotel-guard errors + domain reset, duplicate-delivery skip, unknown-domain error, two-round
increment), +5 flight refine (budget fold cap/floor/noop + a tighter-budget re-run), +5 activities
refine (interests/notes fold + drop-all + noop + a completed refined run), +5 sweeper refinements
(requeue, terminal-error-resets-domain, idle-domain-untouched, live-lease-skip, mixed domain+refine
pass), +1 hotel refine guard, and **+1 full emulator-backed end-to-end refine** with the real
activities agent (search → dislike the culture picks → refine → round 2 appended under `::r2` ids,
culture dismissed and absent from round 2, refinement `done`, domain `idle` at round 2). Frontend:
`tsc --noEmit` + `vite build` clean. A true browser end-to-end (Google popup + live Firestore) is
the documented manual step and was not run.

**Decisions surfaced (not freelanced into a spec edit).** (1) **Round-qualified `suggested` doc
ids** (`::r{round}` for refine rounds; round 1 keeps the plain agent id): `spec/schema.md` says the
`suggestionId` *is* the agent's stable item id, but both new agents reuse ids across runs, so an
appended round must not clobber the prior one; feedback still round-trips because the refine reads
the actual stored doc ids. Worth a one-line schema note. (2) **Refine sets the domain `running` with
a refreshed lease + a second heartbeat on the domain doc**, so the domains-sweep never reaps a
refine-busy domain; on failure the domain is reset to `idle`. (3) **The sweeper resets a still-
running parent domain to `idle`** when it terminally-errors a refinement — beyond the literal
`flows.md` sweeper text, to avoid a stranded "thinking" domain. (4) **Single-select uses a fixed
`choice` doc id** (multi keys by suggestion id) — one realization of `schema.md`'s "one doc for
accommodations now; the shape already supports many". None conflict with the specs; all realize
documented intent. Note the pre-existing limitation (Batch 5): a sweeper **re-queue** to `pending`
resets state but does not re-fire the run (`onCreate` fires on create only) — unchanged here.

### Batch 14 — Frontend: per-domain read model, raw-JSON render & form
- Owner: claude
- Started: 2026-07-18 11:56
- Finished: 2026-07-18 12:16
- Commit: d73ee13

**What shipped.** The frontend now reads the M2 **per-domain** Firestore model and renders each
domain independently (`spec/flows.md`, `spec/schema.md`, `spec/ui.md`), replacing the M1 single-doc
`results` render.

- **`web/src/useJob.ts`** — the single trip-doc listener is replaced by a trip listener **plus**,
  for each of the three domains, a `domains/{domain}` state-doc listener and a `suggested/*`
  collection listener (all torn down together on resubmit/unmount). New `JobState` exposes
  `{ submitting, tripId, trip, domains, submitError }` where `domains` is a per-domain
  `{ doc, suggested }` record; suggestions are sorted by `round` then `rank`. The client listens to
  all three domains and never enumerates agents (an inactive one just stays empty).
- **`web/src/DomainSection.tsx`** (new, replaces `Accommodation.tsx`) — generic section driven by
  its own `domains/{domain}.agentStatus`: before fan-out / `pending` / `running` → "thinking /
  warming up"; `idle` → the domain's `suggested` docs dumped as **raw JSON** (`<pre>`); `error` →
  the message; plus trip-level `status: "error"` (fan-out failure) and `submitError` banners. A
  styled per-domain renderer is deferred (`spec/roadmap.md`).
- **`web/src/App.tsx`** — center column maps `DOMAIN_SECTIONS` (Flights / Accommodation /
  Activities) to a `DomainSection` each; section ids are the `Domain` values so the left-nav
  anchors match.
- **Form** (`TripForm.tsx`, `buildTripInput.ts`, `types.ts`) — adds the flights + activities
  `TripInput` fields: `origin`, `flight_budget_usd`, `activities_budget_usd`, `interests` (the 8
  `InterestGroup`s), `travel_style` (`TravelStyle`), with new "Flights (optional)" and "Activities
  (optional)" fieldsets. `types.ts` gains the read-model types (`Domain`, `DomainAgentStatus`,
  `ResultItem`, `Price`, `SuggestedDoc`, `DomainDoc`, updated `TripDoc`) and the `InterestGroup` /
  `TravelStyle` / `Domain` enum arrays; the M1 hotel read types (`Pick`/`HotelPayload`/
  `TripSuggestions`/lens labels) are dropped. Empty optionals are omitted so the adapters apply
  their defaults. All three `presets.ts` quick-fills now populate the new fields.

**Deferred (Batch 13):** feedback (like/dislike), the per-section Refine button, and selection
controls. `SuggestedDoc.feedback` is typed but never written yet.

**Verification.** `tsc --noEmit` and `vite build` both clean; the dev server transforms the full
module graph (App → DomainSection/TripForm/useJob) without error. A true end-to-end submit
(create trip → fan-out → per-domain `suggested` render) needs the Firebase emulator + backend
triggers running and was **not** exercised here.
