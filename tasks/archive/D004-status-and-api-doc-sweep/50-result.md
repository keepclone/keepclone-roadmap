# Commit

```
doc: correct the status and API docs against the code

prototype.md's checklist had drifted in both directions, frontend's
README described a tree that no longer exists, backend's endpoint table
listed the key endpoints at a path T009 moved and omitted three
implemented ones, and the root README still named two closed gaps as
open.
```

# Summary

Four documents describe the state of the system, and all four had fallen
behind it. Every claim in this change was checked against the source before
it was written; what was found is in `40-log.md`, file and line by file and
line.

The corrections were not all in one direction. `doc/prototype.md` was
pessimistic about four features that shipped and optimistic about one that
did not, which is the reading that matters: a checklist nobody trusts in
either direction is worth no more than no checklist.

# Changes

## `doc/prototype.md`

Moved into **Working today**, each verified against the code that
implements it:

- Applying pulled changes. `SyncEngine._applyAll` / `_applyOrHold` write
  remote records into local state through `RecordGateway`. The doc called
  sync "effectively one-directional today".
- Fork detection. The doc predicted last-write-wins with the algorithm
  unwritten; ADR-0027 shipped instead, and concurrent edits keep both
  sides, the second as a copy (`ForkOutcome`, `NoteCopyNotice`).
- Trash, with the retention window the account chooses — 7, 14 or 30 days
  (`ClientSettings.defaultTrashWindow`).
- The theme toggle, listed as "system theme already works; no manual
  override yet". `settings_screen.dart:44` picks one and
  `DevicePreferences.watchThemeMode` persists it.
- End-to-end encryption, which sat as a `[x]` inside the "Planned, not
  built yet" list.

Corrected in place:

- **Checkboxes are not built.** They were claimed as working rich text.
  `add_to_note_sheet.dart` names F008 and reports them as unavailable; the
  editor's markup is bold, italic, underline and two heading levels
  (`text_markup.dart`).
- The backend paragraph said the server satisfies "`push()` and `pull()`".
  `SyncTransport` has six methods; the two purges and fetch-by-id are
  named now.
- Sorting and the settings screen were both missing, and are separate: the
  settings screen holds theme, trash window and snapshot cadence, while
  sorting lives on the notes list.
- Two more shipped features the checklist never listed: the passphrase and
  the recovery kit (F002), and the sync status the app now surfaces —
  last sync, failures, records needing attention (F001).

Rewritten:

- **Scope.** Sharing (F032, v5) and Google Keep import (all of v3) were
  listed as explicitly out of scope while being designed and scheduled.
  Only collaborative editing has nothing behind it.
- **Business model and "Backend (built)".** Both framed end-to-end
  encryption as something a hosted offering would first have to add. It
  ships, on, for every account.

Left as unbuilt, each confirmed still unbuilt: live delivery (the poll is
still 5 seconds), search (`search_screen.dart` is a shell), drag-to-reorder
(a `rank` column and `rank_between.dart` exist, no UI reorders), note
colours (`note_colour_sheet.dart` says so itself), version history, sharing
and key rotation, iOS.

## `frontend/README.md`

Replaced the layer-first `core/ data/ domain/ presentation/` tree with the
feature-first one that exists — `auth/ core/ database/ notes/ settings/
sync/`, each feature holding `data/ domain/ presentation/` — and pointed at
ADR-0022 for why a feature wires itself. `tool/` now names
`argon2_benchmark.dart` beside the golden-path check.

## `backend/README.md`

- The three key endpoints move from `/account/keys` to `/auth/keys`, where
  `AccountKeyController` has mapped them since T009.
- Three implemented endpoints added: `POST /sync/records:fetch`,
  `DELETE /sync/records/{recordId}`, `POST /sync/snapshots:purge`.
- Two `Returns` cells were stale rather than short: `push` carries
  `rejected` and omits its `seq` range on a pure replay (ADR-0028), and
  `/server/info` carries `api_version` and `min_api_version` (ADR-0029).
- The authentication sentence said only `/sync/*` needs a token. Three
  calls are anonymous and everything else needs one, `/auth/devices`,
  `/auth/keys` and `/account/key-material` included.
- Added the `Keepclone-Api-Version` header and the 426 it produces, which
  the README did not mention at all — someone driving this API from `curl`
  after reading only this file got a 426 with nothing to explain it.
- The smoke-test paragraph listed roughly half of what the tool checks.

## `README.md`

Added to the task during execution at the user's request: Removed the
status paragraphs in favor of a more concise README.md. We later might
add a feautures list which currently sits in doc/prototype.md.

# Tests

No source changed, so these confirm that the code these documents now
describe is the code that runs.

| Command | Result |
| --- | --- |
| `fvm flutter analyze` | No issues found |
| `fvm flutter test` | 808 passed |
| `./gradlew test` | BUILD SUCCESSFUL |
| `python3 tool/smoke_test.py` | 60/60 checks passed |

The smoke test is the direct check on the endpoint table: it drives
`/auth/keys`, `/sync/records:fetch`, `DELETE /sync/records/{id}` and
`/sync/snapshots:purge` at exactly the paths the table now lists, and its
last group prints the `/server/info` body the table now names.

# Documentation

The four documents are the change. Two adjacent ones were read as the
reference to check them against and needed nothing:
`backend/doc/architecture.md` already had the correct endpoint table and
the version-negotiation section, and `frontend/doc/architecture.md` already
had the feature-first tree. Both are unchanged, and the READMEs now agree
with them and point at them rather than restating them.

No ADR is affected: nothing here decides anything, it only describes what
was already decided and built.

# Follow-up

- **`GET /auth/keys` is exercised only as a 401.** `tool/smoke_test.py`
  mints and revokes keys and checks that listing them anonymously is
  refused, but never lists them with a valid token. `backend/CLAUDE.md`
  asks for a smoke-test check per endpoint; this is the one endpoint in the
  table without one. A test gap, not a doc gap, and the reason the
  smoke-test paragraph in `backend/README.md` stops short of claiming the
  tool covers the whole table.
