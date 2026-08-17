# Execution Log

## 2026-08-13 — agent — context read, execution started

Read `00-meta.yml`, `10-description.md`, `20-prompt.md`, `30-plan.md`,
`schema.yml`, `instructions.md`, the root and frontend `CLAUDE.md`, and the
code the plan names: `NoteRepository`, `NoteService`, `NoteRecordHandler`,
`AppDatabase`, `AppDrawer`, `LabelsScreen`, `DevicePreferences`,
`SettingsService`/`ClientSettings`, `NotesListScreen`/`NoteCard`,
`NoteEditorScreen`, `EditorBottomBar`, `NoteActionsSheet`, `EditorSession`,
`RecordGateway`, `SnapshotQueue.withdraw`, `SyncEngine._purgeFinishedRecords`,
the test harness and the live-backend purge test.

**Dependencies verified.** `B004` and `F007` are both `done`; `watchTrash()`
and `restore()` exist and have no reader, and the drawer's Trash tile is the
disabled placeholder the description names. The plan is accurate; no
correction needed before starting.

Status `ready` → `in-progress`.

Next: the purge-request table, then the repository and service, then the
screen, then the editor's trash mode, then the docs and the tests.

## 2026-08-13 — agent — the purge request, bottom up

`NotePurgeRequests` written with `recordId` as its primary key, as the plan
names it, and registered in `@DriftDatabase`. **Nothing was added to
`clearAccountData`**: it already iterates `allTables` and restores only the
device-scoped key/value rows, so registering the table is the whole of
"cleared with account data". The plan's checklist item is satisfied; there
was no second edit to make.

Two departures from the letter of the plan, both about where a line falls:

1. **The union is in `NoteService.trashedPastWindow`, not in the
   repository.** The plan says "union it into
   `NoteRepository.trashedPastWindow()`'s answer", but that method is the
   service's; the repository's is `trashedBefore(cutoff)`, which
   `notesDueUnder` also reads. Unioning down there would have put requested
   notes into the settings screen's "shortening the window makes N notes
   due" count — where they do not belong, since they are due already and
   the sentence is about what shortening costs. So `trashedBefore` stays
   purely about time, the repository gained `purgeRequests()`, and the two
   reasons meet in the service. That is the answer the plan asked for,
   reached one layer up.

2. **A `Set` union rather than a concatenation.** A note both expired and
   requested is one note and one `DELETE`; a list would have had the purge
   pass ask twice.

`watchTrash()` excludes requested notes with `isNotInQuery` rather than
filtering in Dart. Checked drift 2.31's `GenerationContext.writeResultSet`
first: a subquery written into the same context adds its table to
`watchedTables`, so the stream re-runs when either table changes and the
card leaves the trash on the write. A Dart-side filter would have needed a
second stream and something to combine them, and this repo has no rxdart.

## 2026-08-13 — agent — the tap on a trashed note, and how it is heard

The plan's first risk, recorded as it asked. **Selection was kept.**

A `GestureDetector` around the editor loses the arena to AppFlowy's own tap
recognisers, so its `onTap` never fires; `AbsorbPointer` wins the tap but
takes scrolling and selection with it, which would leave a long trashed note
unreadable. The third option is a `Listener`, which never enters the arena
at all: the editor behaves exactly as it would, and the notice still fires.
`_TapNotice` compares the pointer-up position against the pointer-down one
against `kTouchSlop`, so a scroll is not announced as a tap.

It wraps the whole editor, which means the title — in the editor's `header`
— is covered by the same listener rather than by a second `onTap` on the
`TextField`. One mechanism for "tapping the title or the body", as the
acceptance criterion pairs them.

**The notice's Restore does not pop the editor**, while the more sheet's
does. Not an oversight: they are different intents. Choosing Restore from
the sheet is "put this back", and the trash is where the user was working;
tapping the body is "I want to edit this", and the editor becoming editable
under them is exactly what they asked for. The editor takes that from the
row it watches, which is what `trashedAt` on `Note` bought.

## 2026-08-13 — agent — one addition beyond the letter of the plan

**Deleting a single note forever is confirmed**, from the card and from the
editor alike. The acceptance criteria only require a confirmation on *empty
trash*. Added anyway because Keep confirms it, because the label trash next
door already asks the same question in the same shape
(`LabelsScreen._confirmPurge`), and because it is the one action in this app
that destroys something on every device with no undo. `confirmDeleteForever`
and `confirmEmptyTrash` live together in `trash/widgets/trash_confirmations.dart`
so the two surfaces cannot drift apart.

Flagged here rather than assumed: if a reviewer wants the single-note purge
unconfirmed, it is one call site each and the tests name it.

## 2026-08-13 — agent — a hang, and what caused it

`trash_screen_test.dart` hung with no timeout, no stack and no failing test:
the runner simply sat there. The line was
`await harness.noteService.watchNotes(archived: false).first` inside a
`testWidgets` body.

A widget test runs under `fake_async`. Futures that complete on microtasks
resolve on their own — which is why every `await service.createNote()` in
this suite works — but a stream's first emission needs the clock advanced,
only `tester.pump(duration)` advances it, and only the test body calls
`pump`. The body was blocked on the await, so nothing could break the cycle.

The rule is one line: **in a widget test, await drift futures, never drift
streams.** The assertion now reads the row through `getNote`. Written up in
`frontend/doc/architecture.md`'s "things that bit us", beside the
`subscription.cancel()` entry it is the mirror of — `tearDownHarness`'s
comment was already describing the same fact from the teardown side.

Two smaller test corrections on the way: `find.byTooltip` matches the
`Tooltip`, so a disabled bar button is reached with `find.ancestor(...,
matching: find.byType(IconButton))`, not `find.descendant`; and read-only-ness
is asserted through the title field's `readOnly`, the way the existing
read-only tests do it, rather than through a button's `onPressed`.

## 2026-08-14 — agent — validation

`fvm dart run build_runner build`, then `fvm flutter analyze` clean, then
`fvm flutter test`: **800 passed**, up from 772 — 28 new (13 trash screen,
7 editor trash mode, 7 note service, 1 live backend).

The live-backend case was run against a real server rather than skipped:
`docker compose` was already up, and
`fvm flutter test test/integration/live_backend_sync_test.dart
--dart-define=KEEPCLONE_SERVER_URL=http://localhost:8080` ran all 11 tests
with none skipped, including "a note deleted forever is dropped by the other
device" — both devices on the shipped seven-day window, so nothing in it is
due and the purge happens only because the user asked.

`fvm dart format` reports one file still unformatted:
`test/notes/editor_bottom_bar_test.dart`. It is byte-identical to `HEAD` and
this task never touched it — pre-existing drift, left alone rather than
folded into this diff.

Status `in-progress` → `review`.

## 2026-08-14 — agent — rebased onto main, and what that turned up

`main` had moved two commits ahead: `542ed83` (`F006`, discard an empty new
note) and `f718219` (`B011`, make a stuck widget test fail instead of hang).
Rebased `feat/F011` onto it.

**One conflict, in `frontend/doc/architecture.md`, resolved in main's
favour.** Both commits added a "things that bit us" entry about the same
fake-clock deadlock — `B011` because it set out to, this task because it
walked into it. Main's is strictly better: it names `readWatched`,
`closeAnyOpenEditor` and the 30-second timeout. Mine also said "there is no
timeout and no stack: the run simply sits there until it is killed", which
`B011` has since made false. Dropped in full.

**Every Dart file merged cleanly**, and `F006`'s changes compose with this
one rather than colliding:

- `NoteEditorScreen` gained `justCreated`, defaulting false. `TrashScreen`
  pushes the editor without it, which is right: a note reached from the trash
  was not created for that screen and must not be discarded when it closes.
- `endSession` gained `discardIfEmpty`, which the trash never asks for.
- The two features meet in a pleasant way rather than a hard one: an empty
  note discarded on back-out is *trashed*, so `F006`'s discarded notes now
  have a screen to be seen and restored on.

### The rebase revealed a defect in `B011`, and this task fixed it

`test/flutter_test_config.dart` calls
`TestWidgetsFlutterBinding.ensureInitialized()` for **every file in the
suite**, and that binding installs an `HttpOverrides` whose client answers
400 to everything. That was previously a widget-test-only fact — the one
already recorded under "a few things that bit us" — and it now reaches plain
VM tests, `live_backend_sync_test.dart` among them.

Nothing failed. `_backendIsUp` read the 400 as "no backend" and **all eleven
integration tests skipped themselves**, on a machine with a healthy backend
answering 200 on the same URL a second earlier. Verified by probe:
`HttpOverrides.current` is `_MockHttpOverrides` inside that suite, a real
`GET /actuator/health` returns 400, and the same call returns 200 after
`HttpOverrides.global = null`.

Fixed here, in the one file that means to reach a real server, with the
reasoning in a comment and in `frontend/doc/architecture.md` beside the
existing entry. It is fixed on this branch rather than filed because this
task's own acceptance evidence depended on it: "a note deleted forever is
dropped by the other device" was passing against a live backend before the
rebase and would silently have stopped running after it.

### And a second one, reported rather than fixed

**`readWatched(tester, stream)` does not work.** It is what
`architecture.md` now tells the next person to use instead of
`await stream.first`, and this task was its first caller. It times out at
30 seconds.

Probed down to the smallest case, with no harness and no widget tree:

- `tester.runAsync(() => db.select(db.notes).get())` — returns. A future.
- `tester.runAsync(() => db.select(db.notes).watch().first)` — hangs, for a
  bare `AppDatabase(NativeDatabase.memory())` built in the test body.

So `runAsync` is not enough for a drift *stream*: the emission goes through
`StreamQueryStore`, whose `Timer.run` callbacks are scheduled on the fake
clock that `runAsync` steps outside of rather than turns — the same timer
`tearDownHarness` already elapses by hand. Stepping outside the clock does
not help something that is waiting for it.

What does work is pumping: a drift stream delivers to a listener during
`pumpAndSettle`, which is how every widget test in this file sees the trash
change. A helper that listened and pumped until the first event would deliver
where this one does not.

Not fixed here: `readWatched` belongs to `B011`, which is itself in `review`,
and nothing depends on it — no test on `main` calls it, and this task's
assertions read futures and the widget tree. The restore assertion reads
`getNote(...).trashedAt`, with a comment saying why it is not read off
`watchNotes`.

### Validation after the rebase

`fvm dart run build_runner build`, `fvm flutter analyze` clean, `fvm flutter
test`: **808 passed, none skipped** — the integration tests among them, since
the `HttpOverrides` fix lets the default `localhost:8080` be reached again.
Two files fail `dart format` and both are byte-identical to `main`
(`notes_list_screen.dart`, `editor_bottom_bar_test.dart`); left alone.
