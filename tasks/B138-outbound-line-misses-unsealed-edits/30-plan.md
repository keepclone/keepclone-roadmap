# Plan — B138

## Analysis

What happens, offline, with a note open and typed into (read at
63f37ef):

```text
SD  offline, a note open, typing
shell                     core                           Status
edit_note ──────────────► record.due_at = set            queued 0
SyncPass  ──────────────► pass(): pull_to_drain ✗        undelivered
                           Unreachable, return (:112)      true
                           seal_open_records (:120) and
                           seal_owed (:121) never run
sync screen ◄──── status ─ queued 0, hasUndeliveredWork true
  outboundImpact reads queued (+ notesWithPicturesOwed)
    → "Nothing is waiting to go out."   no picture owed
    → null, no line                     a picture owed (the emulator)
```

- `core/crates/keepclone-sync/src/pass.rs:100-131` seals only after
  the pull; `engine.rs:1017-1020` `owes_edits` is any record with
  `due_at` set; `keepclone-core/src/account.rs:342-347` folds it,
  `queued` and `owes_uploads` into `has_undelivered_work`, which
  `application/status.rs:115` hands to `Status` (`messages.rs:1191`).
- `core/crates/keepclone-core/tests/application_sync.rs`
  `an_account_with_work_owed_never_says_everything_is_synced` pins
  the flag over an unsealed edit with no pass run; nothing pins it
  after a pass that could not reach the server.
- `mobile/lib/sync/sync_words.dart:59-76` `outboundImpact` returns
  `String?`; `mobile/lib/sync/sync_screen.dart:120, :136` draws it
  when non-null. `mobile/lib` reads `hasUndeliveredWork` nowhere;
  `mobile/test/sync/status_fixture.dart` already takes it.
- Closing a note only brings its due date forward (`engine.rs:674-680`);
  it seals nothing, so open or closed the edit waits for a pass.
- The flush on `Background` and `GoingAway`
  (`application/sync.rs:284-300`) seals as deltas when its pull fails
  (`pass.rs:153-161`), so once the app leaves the foreground offline
  the edits are rows and the count shows; the gap is the foreground.
- The old client (`frontend/lib/sync/presentation/sync_status_text.dart:59-64`)
  said the count of rows, and made a row 5 s after typing whatever the
  network, so offline it read "1 change made here has not reached the
  server yet."

## Implementation Strategy

Where the answer can come from:

```text
            the answer              message  pass order
(a) shell   has_undelivered_work    none     none        ← this task
(b) core    + a field for unsealed  change   none
            edits, or a note list
(c) pass    seal when the pull      none     changes: F150/F151
            fails, as exit flush             park it, B144 bounds
            does                             it; a delta per pass
                                             per open note offline
```

(a): the core already answers "something here has not reached the
account" as a bool, which ADR-0032 r2026-09-16 prefers to a count
(§7). No message change, no bindings regeneration, no runs-alone
slot, and the pass is untouched, so nothing F150/F151/B144 plan
around moves. (b) buys telling an unsealed edit from an owed picture,
which only the badge or a precise pictures-only line would need;
both are vetoed alternatives in the description. (c) adds storage
work to a failing pass and does not even cover an open note unless
step 7 runs too, which is the delta flood.

`outboundImpact` becomes total (`String`, never null):

```yaml
queued 1:                                  "1 change made here has not reached the server yet."
queued n > 1:                              "n changes made here have not reached the server yet."
queued 0, hasUndeliveredWork
  or notesWithPicturesOwed non-empty:      "Changes made here have not reached the server yet."
otherwise:                                 "Nothing is waiting to go out."
```

The pictures list is read beside the bool so the line never
depends on two fields agreeing: the core sets both, the fixture can
set one. The screen drops its null check. B107's V6 (silence when
only a picture is owed) is reversed by this; the doc says why.

## Files to Modify

```yaml
mobile/lib/sync/sync_words.dart:
  outboundImpact total, reading hasUndeliveredWork; doc comment says
  why rows are not enough (sealing waits for a pass that reached the
  server) and why a picture owed no longer silences it
mobile/lib/sync/sync_screen.dart:
  _Summary draws the line unconditionally
mobile/test/sync/sync_words_test.dart:
  the four cases above; V6's "isNull" test replaced
mobile/test/sync/sync_screen_test.dart:
  the offline-edit case and the edit-plus-picture case, through the
  fake core (_World); existing B107 cases still hold
mobile/doc/architecture/sync.md:
  the summary line's rule (the yaml under "A picture not uploaded yet
  has a section of its own", "summary:"), and a short passage on why
  the line reads has_undelivered_work
core/crates/keepclone-core/tests/application_sync.rs:
  one test: after a pass that could not reach the server, an edit in
  an open note is in no row and has_undelivered_work is true
```

## Task Checklist

1. Baseline: run the mobile gate and `cargo test -p keepclone-core
   --test application_sync` at the base; note anything already red.
2. Core test, green at the base (it pins, not fixes): a note open and
   typed into, the server unreachable, a pass → `Unreachable`; the
   status has `queued` 0 and `has_undelivered_work` true. Its doc
   comment names the sync screen's line as what reads it.
3. Shell tests, red at the base: `sync_words_test.dart` for the four
   cases; `sync_screen_test.dart` for (i) blocked, offline, queued 0,
   `hasUndeliveredWork` true, no picture: the new sentence shown,
   "Nothing is waiting to go out." absent; (ii) the same with a note
   in `notesWithPicturesOwed`: the sentence shown beside the pictures
   section.
4. `sync_words.dart` and `sync_screen.dart` per the strategy.
5. `mobile/doc/architecture/sync.md`: the summary rule and its reason.
6. The done gate.
7. On the emulator (in the result, not a gate): a debug run or APK
   per `doc/toolbox.md` "The shell on the emulator"; no core change,
   so the packed `.so` at main serves. Offline with
   `adb shell svc wifi disable` and `adb shell svc data disable`;
   create a note, type, go back to the list and open the sync screen,
   without leaving the app: going to the background flushes, which
   seals the edit into a row and shows the count instead. The new
   sentence shows. Screenshot it. Attach a picture
   offline and look again. Turning the network back on needs a
   script, since the guard refuses the word in a command line; the
   line then returns to "Nothing is waiting to go out." after a pass.

## Boundaries

- **No core source change.** `pass.rs`, `engine.rs`, `account.rs`,
  `status.rs` and `messages.rs` stay as they are: the pass order is
  B144's (executing) and F150/F151's, and a `Status` field is a
  message change this task does not make. The core change is the one
  test.
- **The badge, the glyph and the headline do not move.**
  `sync_status_action.dart` and `_healthySentence`/`sentenceFor` in
  `sync_words.dart` keep reading `queued` (ADR-0032 §1, r2026-09-16).
  The headline's own gap is a separate finding, below.
- **The pictures section is untouched.** `pictures_owed_section.dart`
  and its heading stay; only the summary line above it changes.
- **No count of notes or edits** is said for unsealed work: the core
  gives none, and ADR-0032 §7 is why.
- `frontend/` is read, never edited.

## Definition of done

```sh
cd mobile && fvm dart format .                 # no change left
cd mobile && fvm flutter analyze               # no issues
cd mobile && fvm flutter test                  # all green
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
grep -n "hasUndeliveredWork" mobile/lib/sync/sync_words.dart   # a hit
grep -n "outbound != null" mobile/lib/sync/sync_screen.dart    # nothing
git diff --stat 63f37ef -- core/crates/*/src   # empty
```

## Risks

- **A pending blob no note names** keeps `has_undelivered_work` true
  (`blobs::pending` does not ask whether a note names it) while no
  picture card is listed; the line then says changes have not reached
  the server with nothing on the screen to point at. It is true — the
  bytes are still owed and the transfer pass sends them — and it
  clears once they go up. Record it in the result if seen.
- **A row queued beside an unsealed edit** is counted as its rows
  only; the count undersays by the unsealed note but still says work
  waits. Accepted, and the same shape as the old client's debounce.
- **The status the screen reads** is fetched when it opens
  (`readStatus` in `initState`), so a stale presence is not the
  mechanism; if the emulator shows a count instead, the app went to
  the background and the flush sealed the edit, which is correct.

## Findings to file (not this task)

- Online, idle and healthy, the headline and glyph say "Everything is
  synced" while an unsealed edit waits for the next pass
  (`_healthySentence` reads `queued`), which the core test
  `an_account_with_work_owed_never_says_everything_is_synced` names as
  the thing prevented.
- Offline the badge stays empty while edits are unsealed, where the
  old client showed their count after 5 s; restoring any mark needs a
  core field for unsealed edits and an ADR-0032 revision.
