# Execution Log

## 2026-08-14 — agent — read the code before touching a word

Swept every claim the three documents make against the source, since the
whole task is "what does the code actually do". Findings, grouped by the
document they land in.

**`backend/README.md`**

- `AccountKeyController.kt:24` maps `/auth/keys`, not `/account/keys`. The
  table is the last place in the repository still saying `/account`;
  `backend/doc/architecture.md:252` already has it right.
- Three endpoints are implemented and absent from the table:
  `POST /sync/records:fetch`, `DELETE /sync/records/{recordId}`,
  `POST /sync/snapshots:purge` (`SyncController.kt:60,70,76`).
- Two `Returns` cells are stale rather than merely incomplete:
  `PushResponse` carries `rejected` (ADR-0028), and `ServerInfoResponse`
  carries `api_version` and `min_api_version` (ADR-0029).
- The sentence under the table says only `/sync/*` needs a bearer token.
  `SecurityConfig.kt` permits exactly `GET /server/info`,
  `POST /accounts`, `POST /auth/enrol` and the health actuator; everything
  else, including `/auth/devices`, `/auth/keys` and `/account/key-material`,
  is authenticated. The claim as written is false for four of them.
- `ApiVersionFilter` requires `Keepclone-Api-Version` on every call outside
  those two exempt prefixes and answers **426** below the floor. Nothing in
  this README mentions it, and someone driving the API from `curl` after
  reading only this file gets a 426 with no explanation for it.

**`frontend/README.md`**

- The layout block is the pre-ADR-0022 layer-first tree. `lib/` holds
  `auth/ core/ database/ notes/ settings/ sync/`, each feature with
  `data/ domain/ presentation/` inside, plus `main.dart`, `app.dart` and
  `account_bootstrap.dart` at the root. It also misses `bin/` and names
  `tool/` as holding only the golden-path check, though
  `tool/argon2_benchmark.dart` sits beside it.

**`doc/prototype.md`**

Checked each checkbox against the code and against the roadmap task that
owns the feature:

- Applying pulled changes — **built**. `SyncEngine._applyAll` /
  `_applyOrHold`, routed per kind through `RecordGateway`.
- Conflict resolution — **built**, and not as the last-write-wins the doc
  predicts: forks are detected and both sides kept (`ForkOutcome`,
  `NoteCopyNotice.editedInTwoPlaces`, ADR-0027).
- Trash — **built** (F007, F011 done), with a retention window the account
  chooses: 7, 14 or 30 days, defaulting to Keep's 7
  (`ClientSettings.defaultTrashWindow`).
- Dark mode toggle — **built** (F025 done). `settings_screen.dart:74`
  picks a `ThemeMode`, `DevicePreferences.watchThemeMode` persists it.
- End-to-end encryption — **shipped**, and sat as a `[x]` inside the
  "Planned, not built yet" list.
- Checkboxes — **not built**, and claimed as working today.
  `add_to_note_sheet.dart:6` names F008 (backlog) and the sheet reports
  them as unavailable. The editor's markup is bold, italic, underline and
  two heading levels (`text_markup.dart`).
- Background colours — **not built**; `note_colour_sheet.dart` is an
  explicit placeholder for F014.
- Search — **not built**; `search_screen.dart` is a shell.
- Drag-to-reorder — **not built**. `notes_table.dart:20` reserves a `rank`
  column and `core/util/rank_between.dart` exists, but no UI reorders and
  `NoteSortOrder` has no manual entry (F026, backlog).
- Live delivery — **not built**; `SyncScheduler`'s interval is still
  5 seconds and `app.dart` takes the default.
- Scope section: sharing (F032, v5) and Google Keep import (F016-F020,
  U004, the whole of v3) are both listed as explicitly out of scope, and
  both are designed and on the roadmap. Only collaborative editing has
  nothing behind it.
- Business model and "Backend (built)" sections both describe end-to-end
  encryption as a thing a hosted offering would need, which shipped.

Next: refine `30-plan.md` to what was actually found, then edit the three
documents.

## 2026-08-14 — agent — plan refined, documents rewritten

Refined `30-plan.md` from the legacy checklist into the item list above.
Two items grew beyond the prompt: the backend README's auth sentence and
the missing API version header. Both are wrong as written rather than
merely absent, and both sit inside "correct each against the code".

Three findings landed differently than the first pass suggested:

- **`bin/` stays undocumented.** It holds two personal shell shortcuts —
  `emulator` hardcodes one AVD name under `~/Android/Sdk`, `generate`
  wraps `build_runner`. Listing them under "Project layout" would document
  one machine's setup as the project's shape. `tool/argon2_benchmark.dart`
  is real and was added.
- **Sort order is not in Settings.** The settings screen has exactly three
  rows: theme, trash window, version-snapshot cadence
  (`settings_screen.dart:42-65`). Sorting lives on the notes list
  (`sort_order_sheet.dart`), so the checklist names them separately.
- **`SyncTransport` is no longer two methods.** prototype.md described the
  backend as satisfying "`push()` and `pull()`"; the interface is push,
  pull, reopen, fetchRecords, purgeRecord and purgeSnapshots
  (`sync_transport.dart:172-205`). Corrected while in that paragraph.

Held the boundary at the three named documents in two places:

- The root `README.md` says trash, manual ordering and version history
  "exist in the data model without any UI on top of them". Trash has had a
  UI since F011. The sentence is stale, the file is not one of the three
  this task names, and it is recorded as follow-up rather than edited here.
- `backend/doc/architecture.md` and `frontend/doc/architecture.md` were
  read to check the READMEs against them. Both were already correct, and
  both are unchanged — the READMEs were brought in line with them.

Next: run the suites, then write `50-result.md`.

## 2026-08-14 — agent — validated

- `fvm flutter analyze`: no issues.
- `fvm flutter test`: 808 pass.
- `./gradlew test`: BUILD SUCCESSFUL.
- `python3 tool/smoke_test.py` against the running stack: 60/60.

No source changed, so these only confirm that the code these documents now
describe is the code that runs. The smoke test is the direct check on the
endpoint table: it drives `/auth/keys`, `/sync/records:fetch`,
`DELETE /sync/records/{id}` and `/sync/snapshots:purge` at exactly the
paths the table now lists, and its group 11 prints
`{'registration_open', 'api_version', 'min_api_version', 'service'}` —
the `/server/info` body the table now names.

One gap surfaced while checking that: **`GET /auth/keys` is exercised only
as a 401.** No smoke-test check lists keys with a valid token, though
`backend/CLAUDE.md` asks for a check per endpoint. A test gap rather than
a doc one, so it is follow-up, and it is why the smoke-test paragraph
stops short of claiming the tool covers every endpoint in the table.

## 2026-08-14 — agent — two shipped features the checklist never had

Re-reading the finished checklist against the `done` tasks in v1 turned up
two features that were built and never listed at all, rather than listed
wrongly: the passphrase and recovery kit (F002) and the sync status the
app surfaces (F001). Added both — "matches what is built" fails on an
omission the same way it fails on a wrong box.

The kit is copy-to-clipboard and re-showable from any signed-in device,
not printable (`recovery_kit_dialog.dart:115`); the first wording said
printable and was corrected before it landed.

Status moved to `review`.

## 2026-08-14 — agent — root README pulled into scope by the user

The user asked for `README.md` to be fixed as part of this task, so it is
now the fourth document rather than follow-up. Task definition updated
accordingly: a fourth acceptance criterion, the context and evidence for
it, `updated`, and `ai_confidence` set for the first time (4 — the
criteria are settled and verified, the depth of the sweep inside that file
was mine to judge).

Swept it the same way as the other three, which turned up a **second**
closed gap rather than the one already recorded:

- **U001 is done too.** The paragraph says "a remote edit landing on a note
  open in the editor is currently lost". ADR-0030 settled it — a version
  arriving under a session with a scheduled edit is held, and at session
  end becomes the note with the on-screen text as the conflict copy — and
  it is built: `NoteService._release`, `HeldNoteVersionRepository`, ADR
  header reads "Accepted, revised, built".
- **Trash**, as already recorded (F007, F011).

Both were also cited by task id in the closing sentence, so `U001` and
`F007`/`F011` came out of that list.

Checked what was left rather than assuming it: `F021` (search a shell),
`F026` (manual ordering), `F028` (version history), `F031` (biometric
lock), `F032`/`F033` (sharing, key rotation) are all still `backlog`, and
the biometric sentence is exactly right — `auth_service.dart:83` sends a
device whose keyring is gone back to the login gate rather than syncing on.
Added `F008` to the gap list: checkboxes are the most visible unbuilt
feature and the README never mentioned them.

Replaced the two closed gaps with what actually shipped in their place —
forks keep both sides (ADR-0027), a version arriving under a live editor
is held (ADR-0030), and the trash window is the user's to choose. That is
the honest trade: the paragraph got shorter on gaps and gained a paragraph
on the guarantee those gaps closing produced.

Left alone: the Status section's first two paragraphs read as layers, each
written when its subject was the frontier ("now signs in ... and pushes",
then "sync now works in both directions"). Redundant, not false, so
correcting it is editing for style inside a task about truth.

Re-ran nothing — no source changed since the last validation, and this
edit touches one Markdown file.
