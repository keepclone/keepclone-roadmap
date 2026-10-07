# B183 — plan

Prepared 2026-10-07 against `main` at 32f04583 (B182 landed), under a
lead. The product questions were answered on 2026-09-29
(`10-description.md`, "Decided"); what is below closes how it is
built. Nothing blocks execution; worth the maintainer's eye: V1.

## Open to veto

| # | Default taken | Why | The alternative |
|---|---|---|---|
| V1 | **The core names the instant; the shell sends a command at it.** `Schedule` gains `next_trash_due_at` (Unix millis); the shell's clock arms it like the other three and sends a new `Command::EmptyDueTrash`, a write that empties every note past its 7 days and answers `Done`. | The maintainer's default: a due instant beside `next_status_change_at`, which the shell's one timer already honours. A command keeps the write a write: it reprojects and restates as every write does, under its own id. | Fold it into `next_status_change_at` and empty on whatever command comes next: a write hidden in reads, and its events answered under another command's id (`application.rs` warns of exactly that at `SetNoteLayout`). |
| V2 | **The instant is named in every account state and lifecycle** — not gated by `passes_run`; `None` only when no note would be emptied. | "Not on an account told to upgrade" (maintainer). The shell already arms nothing in the background (ADR-0021), so a backgrounded app empties when it comes back, at once. | Gate it like the passes: an account told to upgrade never empties. |
| V3 | **What it names**: the first millisecond at which the earliest-due trashed note — not open, not held in the quarantine — is past its 7 days, which is the millisecond the trash view stops showing it. **Already past: the instant of the read**, so the shell's fired-once guard (`sync_clock.dart`, per kind) still asks; **after an emptying that failed: no earlier than the failure plus the pass interval** (`INTERVAL_MILLIS`). | A note that falls due behind an instant already fired — pulled from a device that trashed it 8 days ago, closed after being open, released from the quarantine — would otherwise be named at an instant the guard skips. The failure floor stops a broken database from being asked in a loop. | Name the due time as is: such notes wait for the next start. |
| V4 | **Also at `Start`**, after the views and editors are dropped and before the status is restated. | The maintainer's "at start", without waiting for the shell's clock to arm; nothing is open, so nothing is left for being open. | The instant alone: the clock fires at once on start anyway; one trigger fewer. |
| V5 | **A completed pass no longer empties** (`application/record.rs` `record_ended` loses the sweep). | The check leaves the pass (maintainer). Its reason — the pull shows a restore first — is `B182`'s refused delete now. One path is simpler to read than two. | Keep the pass end too: a second trigger that hides a missed naming online and not offline. |
| V6 | **The instant is held in memory and recomputed** with one read of the trashed notes where a stamp, an open session or a hold can change: `Start`, `EmptyDueTrash`, every write command except `Edit`, `Undo` and `Redo`, `CloseNote`, and a pass step that applied or fetched rows. A recompute that moves the schedule raises `StatusChanged` as any restate does; `CloseNote` gains that restate. Never on a keystroke. | `restate()` builds the schedule after every write, keystrokes included; a walk of the notes there would charge every keystroke for it (T085, T092). The trash is read-only, so a text edit cannot change a stamp. | Recompute in every `schedule_over`: one walk of the notes per keystroke. |
| V7 | **`TrashWindow` stays and answers the constant.** The shells keep asking (trash banner, the trash confirmations). | `messages.rs`: "Asked of the core rather than compiled into a shell"; P001 r3: a rule is written once; the web shell gets it free. | The shells name 7: one command less, and the number in three places. |
| V8 | **The constant lives with the notes domain**: `account/notes.rs` (`TRASH_KEEPS_DAYS`, `trash_window_start(now)`); `keepclone-document`'s `Settings` loses every trash key, accessor and replay arm. A settings record still carrying `trash_window_days` is read past, never written. | ADR-0013: "when a note has outlived its trash is a notes rule". Nothing has shipped, so no record needs migrating. | Keep `DEFAULT_TRASH_WINDOW_DAYS` on `Settings`: a settings constant for something that is no setting. |
| V9 | **Names**: `next_trash_due_at`, `Command::EmptyDueTrash`, the shell's `DueWork.emptyTrash`. | Say what is due and what is done. | Any clearer pair. |

## Analysis

What happens at 32f04583:

```yaml
the window (core):
  keepclone-document account/settings.rs: the key, the default 7, three
    accessors, the replay arm (:164)
  keepclone-core account.rs:219-237; application/notes.rs:158-170;
  application/settings.rs:68-69 bounds, :93, :180 trash_due_under,
    :238; application.rs:207, :221, :406, :553-591, :709-717
  messages.rs:141 TrashWindow, :332, :356, :677, :1716
the emptying:
  account/notes.rs:838 sweep_trash: one checked_write; skips an open
    note and a held one; delete_record (B182's [deleted here]); :869
    trash_window_start(now, days); :882 sweep_window_days (F126)
  application/record.rs:204 record_ended: its only caller, after a
    Completed pass
the schedule:
  application/sync.rs:260 schedule_over, :294 passes_run, :402 restate
    (after every write, application.rs:263, and each pass step);
    status.rs:129 next_status_change_at
  sync_clock.dart: one timer at the earliest instant; an instant not
    later than the last fired of its kind is skipped
the shell:
  settings_screen.dart:44, :98-125 (_ShorterWindow); core_sync.dart:129,
    :151; TrashWindow read at trash_actions.dart:54,
    notes_list_screen.dart:636, note_editor_screen.dart:859
```

```text
SC  a trashed note on one device, after this task

 [trashed] --7 days up, the instant named, EmptyDueTrash or Start-->
     (skipped while open or held; named again on close / release)
 [deleted here] (B182: no document, DELETE owed, picture deletes wait)
     --a pass reaches the server--> DELETE ?applied_seq=n
         200 --> [gone]            409 --> [fetch owed] --> restored
```

```text
SD  the race the two-device criterion rides (A offline, B restores)

 A (no network)              server                 B
  | 7 days up: emptied,         |                     |
  |   DELETE owed, no request   |<-- restore, seq 45 -|
  | back: step 3 DELETE ?=40 -->| live row 45 > 40    |
  |<-- 409 record_changed ------|                     |
  | step 4: pull drops row 45   |                     |
  | step 5: fetch -> restored, with its pictures      |
```

## Implementation Strategy

1. **The constant** (V8). Remove the window from `Settings`,
   `Account`, `application/settings.rs`, the views' read and
   `TrashWindow`'s answer; `trash_window_start(now)` is the one rule
   the view and the emptying share.
2. **The vocabulary**: remove `SetTrashWindowDays`, `TrashDueUnder`
   (command and reply) and `AccountSettings.trash_window_days`; add
   `Schedule::next_trash_due_at` and `Command::EmptyDueTrash`, each
   with a doc saying what it promises. `TrashWindow`'s doc says the
   days are fixed. Regenerate.
3. **The emptying** (`account/notes.rs`): `sweep_trash` keeps its one
   transaction, its open-note and held-note skips and its
   `delete_record`, reads the constant, and loses `sweep_window_days`;
   the instant is recomputed after it (V6).
4. **The triggers**: `EmptyDueTrash` on the write half
   (`moves_the_account`); `Start` (V4); none at a pass's end (V5).
5. **The instant** (V3, V6) in `schedule_over`, not gated by
   `passes_run`.
6. **The shell**: `sync_clock.dart` arms the fourth instant and sends
   the command; `core_notes.dart` gains the call; the settings screen
   loses the row, the sheet, `_ShorterWindow` and the two calls in
   `core_sync.dart`. Every test building `AccountSettings` or
   `Schedule` follows the analyzer.
7. **Docs and ADR-0013** (Checklist 8). Rejected on the way: options
   1-3 of the 2026-09-29 decision, and the veto table's alternatives.

## Files to Modify

```yaml
keepclone-document: src/account/settings.rs (keys go); tests/
  account_records.rs (its merge tests take the cadence as their scalar)
keepclone-core src: account.rs, account/notes.rs (and its unit tests),
  application.rs, application/{notes,settings,record,sync,editor,
  messages}.rs
generated: core/bindings/flutter/src/frb_generated.rs,
  mobile/packages/keepclone_core/lib/src/rust/**
keepclone-core tests: application_trash_sweep.rs,
  application_delete_race.rs, application_account.rs, application.rs
  (the 30-day TrashWindow test), and the claims below
mobile/lib: sync/sync_clock.dart, core/core_notes.dart,
  core/core_sync.dart, settings/settings_screen.dart
mobile/test: sync/sync_clock_test.dart, settings/settings_screen_test.dart,
  every fake building AccountSettings or Schedule
docs and ADR-0013: Checklist 8
```

## Task Checklist

1. Check the assumptions below; a broken one is a log line.
2. Core, test first. The claims — each test proves one:
   - **K1 (AC1)** — `TrashWindow` answers 7; a settings record carrying
     `trash_window_days: 30` (written with `settings_set`, as no screen
     can) changes neither the trash view (a note 8 days in the trash is
     in no view) nor the emptying (it takes that note).
   - **K2 (AC2)** — the server unreachable, the clock past a note's 7
     days, `EmptyDueTrash`: the note is in no view and not held, no
     request reached the server, and a `DELETE` of it is owed (the next
     reachable pass sends one). Its pictures as `B182` leaves a Delete
     forever's: a picture another live note shows stays; one whose only
     copy is here keeps its bytes until the delete is taken.
   - **K3 (AC3)** — the same on an account told to upgrade
     (`answer_every_request_with(Some(426))`, then a pass): the schedule
     names no pass, names the trash instant, and the emptying takes the
     note.
   - **K4** — the named instant is the millisecond the view stops
     showing the note: a millisecond before it the note is shown and an
     emptying takes nothing; at it the note is in no view and an
     emptying takes it. (Replaces `a_note_exactly_at_the_window_
     stays_and_a_second_later_goes`.)
   - **K5** — a note due behind an instant already named — trashed 8
     days ago on another device and pulled now, and an open note closed
     after its time — is named at an instant later than the last one
     named, and emptied (V3). `CloseNote` of such a note raises
     `StatusChanged`.
   - **K6** — `Start` empties a note past its 7 days before any view
     opens (V4).
   - **K7 (AC5)** — an open note is left until closed; a note the
     quarantine holds a row of is left (F126's
     `a_restore_this_device_holds_in_the_quarantine_is_not_swept`,
     moved off the pass); neither is named while so.
   - **K8 (AC4), the race** — `application_delete_race.rs`: `Owed::Sweep`
     becomes the offline emptying (the phone unreachable, its instant
     fired, no request made); the laptop restores and pushes; the phone
     comes back: one `DELETE`, refused, the note on the account and
     both devices, restored, with both pictures, the one only the phone
     held included, and the same across an exit flush. **This is the
     test that proves an offline emptying racing a restore is safe**;
     it rides `B182`'s states unchanged.
   - **K9** — two devices emptying one note on their own clocks leave
     it gone with no copy (F126's `two_devices_sweeping_one_note_...`,
     moved off the pass).
   - **K10, cost** — an emptying that takes nothing decodes no note
     once indexed (F126's cost test, moved), and a keystroke reads no
     more notes than on 32f04583 (`note_rows_decoded` over an `Edit`).
   - **K11** — the naming rule's three cases (future, past, after a
     failure) in a unit test of the function that names it.
   - Every other delete-forever, sweep and purge test stays green;
     F126's tests of the window's value (`a_window_of_no_days...`,
     `a_negative_window...`, `a_window_stored_as_text...`,
     `a_window_lengthened...`, `a_window_this_device_holds...`) and of
     which passes sweep go, each named in the result.
3. Strategy 1-5; regenerate the bindings.
4. Shell, test first:
   - **S1** — the settings screen has no trash row, and a session on it
     sends no trash command; the snapshot row is unchanged.
   - **S2** — the clock arms at `nextTrashDueAt` when it is the
     earliest, sends `EmptyDueTrash` when it fires, and fires a past
     instant once (`sync_clock_test.dart`).
   - The trash banner and the confirmations still say the days
     `TrashWindow` answers (their tests stay).
5. `cd mobile && fvm dart format .`, analyze, test.
6. `fork.rs`, `rejoin.rs`, `pass.rs` are read, not changed: an
   emptying while a re-read or a fork's refetch is owed ends as
   `B182`'s states end any delete (`delete_here` names 0 for a refetch).
7. Claim: nothing outside a dated design note or an ADR's dated entry
   still names the setting, its commands or the shortening prompt.
8. Docs, in the same pass:
   - `deletion.md` (the window sentence; the "safe to change"
     paragraph; "Purging" on the device's own clock),
     `account-records.md:86`, `security.md:172` (the record leaks one
     small integer, the cadence), `prototype.md:32`.
   - `application-api.md`: the command table (:79-118), "The trash
     window" (:490-) for the constant and the triggers, the schedule
     block and "Three absolute timestamps" (four), "Settings, typed all
     the way down"; `core/doc/slices/application/application.md:46, :69`.
   - mobile: `architecture/settings.md` (its trap "The trash window
     asks the core before every write" goes with its subject),
     `notes-list.md:553, :805` and `editor.md:1017` (the trash's 7 days,
     as `TrashWindow` answers), `sync.md` (four instants; the trap
     heading "The schedule is three instants, not a period" without the
     count), `slices/sync/sync.md:15`, `slices/settings/settings.md`,
     `meta.yml`, `mobile/doc/architecture.md:19`.
   - ADR-0013: the text below, `revised:` gains the date; then
     `cairn adr check`.
9. The Definition of done's checks; the result lists V1-V9 as taken or
   changed.

**ADR text, drafted for the executor — apply it, do not re-argue
it.** Dated the day it is applied.

In the body, the paragraph "The trash period is client-side metadata
…" becomes:

> The trash period is client-side — the server never learns when a note
> is due to be purged — and it is **Keep's seven days, fixed**: no
> device can be told another figure, so no two devices can disagree
> about when a note comes due. Each device empties its own trash when a
> note's days are up, on its own clock and whether or not it can reach
> the server, and owes the server the `DELETE`. It lives with the notes
> domain rather than with sync, because *when a note has outlived its
> trash* is a notes rule, and the emptying runs on the core's clock
> rather than inside a pass.

`alternatives:` gains:

```yaml
  - name: A trash window the account chooses
    rejected_because: >-
      Devices disagree about it while it propagates, and the one behind
      deletes for good what the account still keeps; a device offline
      when another lengthens it cannot learn of it before it purges.
  - name: The setting kept, an owed delete re-checked against the window a pull brings
    rejected_because: >-
      It still loses a lengthening made while the deleting device is
      offline, and leaves a gate in the delete path for good.
  - name: Emptying only at the end of a completed pass
    rejected_because: >-
      A device without the network, or told to upgrade, never empties;
      the pull it waited for is replaced by the refused delete.
```

`## Revisions`, newest last as the file keeps them:

> **The window is a fixed seven days, and a device empties its own
> trash on its own clock** (`B183`). The 2026-08-13 entry made the
> window a setting and accepted that two devices disagree about it for
> the minutes it propagates, because a purge was garbage collection.
> The trash's sweep (`F126`) made the purge take what the account still
> kept: a device that had not pulled a lengthened window, held it in
> the quarantine, or was offline when another device lengthened it,
> deleted for good notes every other device still kept, with no copy,
> and no order of pulls closes the offline case. A window no device can
> change leaves nothing to disagree about, and it is Keep's, which has
> no such setting; this one was never chosen as a feature, only
> followed from this record's first wording. The setting, its
> shortening prompt and the disagreement the 2026-08-13 entry accepted
> are gone.
>
> **Emptying is a promise about the device, not a step of sync.** A
> note whose seven days are up leaves the device then, whether or not
> it can reach the server and whether or not a pass may run — an
> account told to upgrade runs none; its `DELETE` goes with the next
> pass that reaches the server. The sweep waited for a completed pull
> so that a restore made elsewhere was seen first; the refused delete
> (2026-10-07, `B182`) carries that now: an emptying that raced a
> restore is refused, and the note comes back. The core names the
> instant the next note is due on the schedule it hands the shell, so
> the trash empties while the app is open, and a device whose app stays
> closed empties when it is next opened
> ([ADR-0021](0021-foreground-sync-and-best-effort-delivery.md)).

## Boundaries

- **The 2026-10-07 `B182` entry and the sentence `RFC001` holds are
  not touched**; the text above says nothing of r4. ADR-0013's earlier
  Revisions entries stay as written (the 2026-08-13 one included: the
  new entry retires it). ADR-0027's 2026-08-13 entry, ADR-0014's table
  and ADR-0038's "the trash window" stay: each still holds (the cadence
  is a user-editable scalar; a note still leaves when its window
  expires; the core still exposes it).
- **B187's gate stays**: `delete_forever`'s held-row refusal (landed
  before this) is not touched; the emptying keeps its own held-note
  skip.
- **B182's states are untouched**: nothing in `keepclone-sync` changes
  (`store.rs`, `pass.rs`, `apply.rs`, `fetch.rs`, `checked.rs`). The
  emptying calls `delete_record` as the sweep does.
- **Picture deletes are B206's**: `blobs.rs`, `queue_deletes_of_note`
  and `blob_deletes.waits_on` are not touched. Emptying many notes in
  one transaction is how the sweep already met B206's case; this task
  neither widens nor fixes it.
- **The cadence, the recovery kit and the device settings** are
  untouched. **No pass rule moves but the sweep's**: `passes_run`, the
  other three instants and the exit flush keep their behaviour, and
  `B114`'s change stays as it landed.
- **No backend change**, no migration step (an old key is read past),
  no `frontend/` edit, no design note edited.

## Definition of done

The product checks the paths imply (`doc/toolbox.md`), each from the
directory it names:

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
#   twice, the md5 of every generated file compared (toolbox row)
#   and the "randomly pick one" row: keepclone-core's public surface
#   changes (Account loses two methods)
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn adr check
```

A message change: it lands alone in the message slot, after `B114`,
`B124` and `B187`, rebased onto the last of them and regenerated.
Device check, for the result's "Device check": on the emulator, the
settings screen shows no trash row and the trash banner still says 7
days. The emptying is the facade tests' to prove: on a device it needs
a week of clock.

Assumptions about the tree, to check before the first edit:

- `sweep_trash`'s one caller is `application/record.rs:213`.
- `trash_window_start` is called in `application.rs:590`,
  `application/settings.rs:190` and `account/notes.rs:845`.
- `Settings::trash_window_days` and its siblings are read only in
  `account.rs`, `account/notes.rs`, `application/notes.rs` and the
  document crate's tests.
- `restate()` runs after every write (`application.rs:263`), including
  `Edit`; `CloseNote` raises no event today (`application/editor.rs:172`).
- `sync_clock.dart`'s `_earliestOn` lists the instants in one place.
- `B114` (in progress) changes `application/record.rs`,
  `application/sync.rs` and `sync_clock.dart`; `B187` changes
  `account/notes.rs` and `messages.rs`. Both land first.

## Risks

- **A missed naming or recompute** (a path V6 does not list) leaves a
  past-due note here until the next recompute or start: invisible, the
  view already hides it, never a loss (K5). A recompute too often costs
  keystrokes (K10); a naming that loops is K11's and V3's floor's.
- **A note trashed offline and never pushed, emptied 7 days later**:
  its `DELETE` names the last row applied before the trashing; if
  another device wrote to it since, it is refused and the note comes
  back live, as the account has it — `B182`'s rule, not changed here.
