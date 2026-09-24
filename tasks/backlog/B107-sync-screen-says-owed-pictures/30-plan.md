# Plan: B107

Prepared at `2b14a55`. Every design fork is closed with a default, and
each default is listed below as open to veto. The status message gains
a field, so the bindings are regenerated and this task **runs alone** in
the runs-alone slot: phase 1 is the core and the regeneration, phase 2
the shell. One task, not a core task and a shell task: the regenerated
`Status` constructor takes the new field as a required argument, so
phase 1 already has to touch `mobile/test/sync/status_fixture.dart` to
keep the mobile gate green, and phase 2 is one words file, one widget
and their tests.

## Open to veto

| # | Choice | Default | Rejected, and why |
|---|---|---|---|
| V1 | Count or bool | A **count**, `u32`, revising ADR-0032 r2026-09-16's "a bool and not a count". Its reason was a status republished once per picture; the core compares the status once per command (`restate`), and a transfer pass is one command, so the count moves once per attach and once per pass | A bool (`owes_pictures`) keeps the ADR as it is, but the line cannot say "1 picture" or "3 pictures" and reads "Pictures added here have not reached the server yet." for one picture too |
| V2 | Field name | `attachments_owed` (`attachmentsOwed` in Dart). It pairs with `attachments_not_on_device`, and `Owed` is `Delivery::Owed`'s word for the same state of one picture | `pictures_waiting`, `pending_uploads`: a second name for a concept that already has one |
| V3 | What is counted | Pending blobs, not marked too large, and with no delete owed for them: a query of the blob table alone. A picture removed from its note before it went up has a delete owed (`write_note_removing_blob`, `queue_deletes_of_note`), so it drops out; a too-large one is `F135`'s | Pending ∩ what the notes name (the old client's `pendingUploadCount`): exact, but it decodes every note, and the status is read after every writing command, so a device offline with one owed picture would decode every note per keystroke. `F135`'s list avoids that only because a refused picture is rare |
| V4 | Per-note entries ("N pictures in M notes") | **A count only.** Keep's sync state names no picture, the tile already marks which note, and an owed picture needs no action from the user | Entries like `notes_with_pictures_too_large`: they cost the note decode V3 rejects, and name notes the user has nothing to do with |
| V5 | Where it is said | Its own line in the summary, under the rows sentence, as `picturesNotOnDevice` is for the download side. Not a card: the set-aside section is what does not move without the user, and an owed picture moves on its own | One card with two sections beside `F135`'s: puts a self-resolving state among the things the user has to act on |
| V6 | The words | The table below. "added here" for pictures, beside the rows sentence's "made here". A full account says "waiting for room", the screen's own word ("notes are waiting for room"), not the tile's "waiting for space" | Folding pictures into the rows sentence ("3 changes and 1 picture..."): the rows sentence stays true on its own, and two numbers in one sentence read worse at a glance |
| V7 | Headline and indicator | **Unchanged.** ADR-0032 r2026-09-16: the badge counts edits and the icon settles over a picture that has not gone up. Healthy and idle with a picture owed is only the moment before the next pass: an upload that fails makes the attempt fail (`B100` for a refused one), and a full account is `Broken` | "N pictures waiting to be sent" in the headline: a second ADR change, and it moves the app bar's tooltip |
| V8 | `has_undelivered_work`, `owes_uploads` | Untouched. They answer "may this device be closed" and keep their meaning | Deriving the bool from the new count: a behaviour change nobody asked for here |

### The words

`owed` is `attachmentsOwed`, `queued` is `queued`. Offline changes
nothing below: the headline already says offline, and "has not reached
the server yet" is true offline.

| queued | owed | account | rows line | pictures line |
|---|---|---|---|---|
| 0 | 0 | any | Nothing is waiting to go out. | — |
| N | 0 | any | (unchanged) N changes made here have not reached the server yet. | — |
| 0 | 1 | ok | — | 1 picture added here has not reached the server yet. |
| 0 | N | ok | — | N pictures added here have not reached the server yet. |
| M | N | ok | (unchanged) | N pictures added here have not reached the server yet. |
| any | 1 | full | as above | 1 picture added here is waiting for room. |
| any | N | full | as above | N pictures added here are waiting for room. |

A picture refused as too large is in neither line. It stays in `F135`'s
card, and with nothing else outstanding the rows line still reads
"Nothing is waiting to go out." (unchanged since `F135`).

## Analysis

- `Status` (`core/crates/keepclone-core/src/application/messages.rs`
  ~1118) has `has_undelivered_work` and `attachments_not_on_device`,
  and nothing counting owed pictures. It is built in `status_over`
  (`application/status.rs`), which already reads the engine once per
  call for `attachments_not_on_device`.
- `StatusChanged` is raised by `restate` (`application/sync.rs` ~351)
  when the `(schedule, status)` pair differs from the last one stated.
  A new field on `Status` therefore raises it when the count moves, with
  no event code changed.
- The sync crate: `blobs::pending` (`keepclone-sync/src/blobs.rs` ~242)
  is the upload queue (pending, not too large); `blob_deletes` holds the
  deletes this device owes. `upload_owed` (`transfer.rs` ~225) sends a
  pending row only while a note names it, and sends nothing while the
  account is full, so an owed picture on a full account stays counted.
  `SyncEngine::owes_uploads` (`engine.rs` ~797) is `!pending.is_empty()`.
- The shell: `outboundImpact` (`mobile/lib/sync/sync_words.dart`)
  switches on `queued`; `_Summary` (`mobile/lib/sync/sync_screen.dart`)
  draws it, then the inbound sentence, then `picturesNotOnDevice`.
  `aStatus` (`mobile/test/sync/status_fixture.dart`) builds every
  test's `Status`.
- The old client never said owed pictures on its sync screen; its sign-
  out dialog added `pendingUploadCount` into its "change(s)" count
  (`frontend/lib/auth/presentation/account_screen.dart`).

## Implementation Strategy

Phase 1, core (runs alone):

1. The sync crate answers how many pictures are owed: pending, not
   marked too large, no delete owed (V3). One read of the blob tables,
   no note decode. The engine exposes it next to `owes_uploads`; the
   account next to `attachments_not_on_device`.
2. `Status.attachments_owed: u32`, filled in `status_over` with the
   existing saturating `count`. It is off every axis: `health_of`,
   `severity_of`, `loudness_of`, `remedy_of` and `queued` do not read
   it.
3. Regenerate the Flutter binding; add `attachmentsOwed` (default 0) to
   `aStatus`. Nothing in `mobile/lib` changes in this phase.

Phase 2, shell:

4. `sync_words.dart`: the rows line says "Nothing is waiting to go
   out." only when `queued` and `attachmentsOwed` are both 0, and says
   nothing when only pictures are owed; a new words function gives the
   pictures line from the table, or null at 0.
5. `_Summary` draws the pictures line right after the rows line.

Rejected on the way: per-note entries (V4), a card (V5), a headline
change (V7), a probe-then-decode count (V3).

## Files to Modify

```yaml
core/crates/keepclone-sync/src/blobs.rs:        the owed count query
core/crates/keepclone-sync/src/engine.rs:       expose it beside owes_uploads
core/crates/keepclone-core/src/account/attachments.rs:
                                                 expose it beside
                                                 attachments_not_on_device
core/crates/keepclone-core/src/application/messages.rs:
                                                 Status.attachments_owed,
                                                 with its doc comment
core/crates/keepclone-core/src/application/status.rs:  fill it
core/crates/keepclone-core/tests/application_sync.rs:  the status tests
core/crates/keepclone-sync/tests/attachments.rs:  the count's own tests, if
                                                  the executor pins it there
core/bindings/flutter/src/frb_generated.rs:     regenerated, never by hand
mobile/packages/keepclone_core/lib/src/rust/:   regenerated, never by hand
mobile/test/sync/status_fixture.dart:           attachmentsOwed = 0
mobile/lib/sync/sync_words.dart:                rows line, pictures line
mobile/lib/sync/sync_screen.dart:               draw the pictures line
mobile/test/sync/sync_words_test.dart:          the words table
mobile/test/sync/sync_screen_test.dart:         the screen
doc/adr/0032-what-the-app-says-about-sync.md:   revision entry, revised:
core/doc/architecture/application-api.md:       "The status": counts, prose
core/doc/architecture/sync.md:                  the engine's read list
core/doc/architecture/attachments.md:           "Where the too_large mark
                                                 surfaces": owed is counted
mobile/doc/architecture/sync.md:                the pictures line
```

## Task Checklist

Each load-bearing test is seen red before the code that turns it green.
The core tests cannot compile before the field exists: add the field
filled with `0` first, see them fail, then fill it.

1. Core tests, red: a picture attached here counts 1; a transfer pass
   that uploads it brings the count to 0; a picture refused as too large
   counts 0 and is in `notes_with_pictures_too_large`; a picture removed
   from its note before it went up counts 0; two pictures attached count
   2 and one pass sending both moves the count once; attaching raises
   `StatusChanged`, and health, loudness, severity, remedy and `queued`
   read as before the attach; on a full account the count stays after a
   transfer pass.
2. The count in the sync crate, the engine, the account; the field in
   `status_over`. Green.
3. Regenerate the binding (`doc/toolbox.md`'s row); `aStatus` gets the
   parameter. Mobile gate green with no `lib/` change.
4. ADR-0032: a revision entry dated the day it lands, naming `B107`,
   saying the count replaces "a bool and not a count" for this field and
   why (one comparison per command), and that the rest of that revision
   stands; add the date to `revised:`. `cairn adr check` clean.
5. Core docs: `application-api.md` "The status" (the `counts:` line and
   a paragraph: what is counted, what is left out, that it moves no
   axis); `core/doc/architecture/sync.md` engine reads; the
   `attachments.md` sentence.
6. Shell tests, red: `sync_words_test.dart` for every row of the words
   table; `sync_screen_test.dart`: with `queued` 0 and one picture owed
   the screen shows the pictures line and not "Nothing is waiting to go
   out."; on a full account it shows the room wording; the headline is
   the same string with and without a picture owed.
7. `sync_words.dart`, `sync_screen.dart`. Green.
8. `mobile/doc/architecture/sync.md`: the line, and why it is not a
   card and not the headline.
9. The done gate.

## Boundaries

- `health_of`, `severity_of`, `loudness_of`, `remedy_of`, `rungs` and
  `queued`: not changed and not fed the count (ADR-0032).
- `sentenceFor`, `_healthySentence` and `SyncStatusAction`: unchanged;
  the headline and the tooltip do not mention pictures (V7).
- `has_undelivered_work`, `SyncEngine::owes_uploads`,
  `Account::status`'s `undelivered`: unchanged (V8).
- `blobs::pending`, `upload_owed` and the transfer order: unchanged;
  this task reads, it does not change what is sent.
- `SetAsideSection`, `set_aside_card.dart`, `notes_with_pictures_too_
  large` and `picturesTooLargeFor`: unchanged (`F135`).
- `picturesNotOnDevice`, `inboundImpact`, `notesWaitingForRoom`,
  `accountFullExplanation`: unchanged.
- No new `CoreEvent`, `Command`, `Reply` or `Failure` variant; no wire
  change, so `live_sync` and `live_attachments` are not in the gate.
- No note decode in the status path for this count (V3).
- Generated files only through the generator. `frontend/` is read-only.
- `delivery_mark.dart`'s tile words stay as they are.

## Definition of done

```sh
export CARGO_TARGET_DIR=<the slot's target, as the lead assigns it>
cd core && cargo fmt --check                              # clean
cd core && cargo clippy --all-targets -- -D warnings      # clean
cd core && cargo test                                     # all green
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate \
  && git -C ../../.. status --porcelain core/bindings/flutter \
       mobile/packages | grep -v '^??' | wc -l   # same as after the first run
cd mobile && fvm dart format .                            # nothing changed
cd mobile && fvm flutter analyze                          # no issues
cd mobile && fvm flutter test                             # all green
cairn adr check                                           # clean
cairn arch check                                          # clean
grep -c "pub attachments_owed: u32" core/crates/keepclone-core/src/application/messages.rs  # 1
grep -n "attachments_owed" core/crates/keepclone-core/tests/application_sync.rs  # the new tests
grep -n "attachments_owed" core/doc/architecture/application-api.md             # counts line + prose
grep -n "B107" doc/adr/0032-what-the-app-says-about-sync.md                     # the revision
grep -n "added here" mobile/lib/sync/sync_words.dart                            # the pictures line
grep -rn "attachmentsOwed" mobile/lib/sync/widgets                              # nothing (V7)
git diff --stat 2b14a55 -- core/crates/keepclone-core/src/application/sync.rs frontend  # empty
```

## Risks

- **`B100` lands first** and edits `application-api.md`'s "The status"
  and `status.rs`'s neighbourhood. A text conflict there is expected;
  rebase onto main before phase 1 and keep both.
- **Re-attaching identical bytes after removing them, offline**: the
  address is named again while its delete is still owed, so V3's count
  leaves it out until the next online pass settles the delete (a no-op
  on an address the account never stored) and uploads it. Offline the
  line undercounts by that picture; the tile still marks it. Accepted
  as the price of V3; if the maintainer wants it exact, V3's rejected
  shape is the fix.
- **A picture another device removed, before this device's free runs**:
  pending, not named, no delete owed, so counted until the transfer
  step of that same pass frees it. Only a pass that stops between the
  pull and the transfer shows it.
- Regeneration moves more than `Status` and the fixture, or analyze
  flags `lib/` after phase 1: stop and report; do not patch `lib/`.
- A stale shared target hides a red run: touch `messages.rs` before the
  red test run.
