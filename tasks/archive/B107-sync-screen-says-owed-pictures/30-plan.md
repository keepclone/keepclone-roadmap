# Plan: B107

Prepared at `e6a87a6` (second pass, after the maintainer's answer of
2026-09-24: no count; list the notes). The status message gains a
field, so the bindings are regenerated and this task **runs alone** in
the runs-alone slot: phase 1 is the core and the regeneration, phase 2
the shell. One task: the regenerated `Status` constructor takes the new
field as a required argument, so phase 1 already touches
`mobile/test/sync/status_fixture.dart`.

## Open to veto

| # | Choice | Default | Rejected, and why |
|---|---|---|---|
| V1 | Entry shape | **Note ids alone**, `notes_with_pictures_owed: Vec<String>` (`notesWithPicturesOwed`), as `notes_waiting_for_room` is. The screen says no number (the maintainer's answer), and an id list changes only when a note gains its first owed picture or loses its last, which is what keeps ADR-0032 r2026-09-16's reason intact | `{note_id, picture_count}` like `notes_with_pictures_too_large`: a number nothing draws, and an entry that changes once per picture uploaded, the per-picture republish r2026-09-16 refused |
| V2 | Derivation | **Probe, then walk**, as `notes_with_refused_attachments` does: one read of the blob table (`owes_uploads`, pending and not too large); empty, and no note decoded, when nothing is owed; otherwise one `Account::notes()` walk, which reads an open note from its session and never its row (B109's trap), keeping the ids naming an address in `undelivered_blobs().owed` | (a) A `note_id` column on `blobs`: an address belongs to any number of notes, is copied, removed and re-added by pulls, so the column goes stale; the blob tables do not know the note and cannot be made to cheaply. (b) Folding it into `blobs::not_on_device`'s walk: halves the walks while a picture is owed, but reshapes B109's code landed at `e6a87a6` and mixes a facade answer into the sync crate's count. That walk's constant is `T040`'s |
| V3 | Trashed notes | **Listed.** A trashed note's picture still goes up (`addresses_notes_name` includes the trash), so leaving it out would bring back "Nothing is waiting to go out" while it waits. "Open note" on one opens it locked, which `F139`'s `Note.trashed` already does in the editor. `F135` leaves them out because its list is what to act on; this one is what is in flight | Leave them out as `F135` does: consistent, but a picture waiting behind the trash is said nowhere |
| V4 | Placement | **Its own section**, "Pictures waiting to go out", after the summary and before "What is set aside"; drawn only while the list is non-empty. Set-aside is what does not move without the person; an owed picture moves on its own, and the section continues the summary's "waiting to go out" | A second part of `F135`'s set-aside section: puts a state that clears itself among the things the person must act on, and makes "nothing is set aside" read wrong beside it |
| V5 | Card words | Title `recordTitleFor(RecordKind.note, id)` ("Note · <id head>"), as `F135` and the held rows. Line "Not uploaded yet." (the tile's own words, so the person finds the mark they were told of), and "Not uploaded yet, waiting for room." while `accountState` is full ("room" is the screen's word; the tile's is "space"). Action "Open note", no retry | The note's title: content on a screen that shows none (`F135` V1). "Pictures owed" as the heading: the maintainer allows it, but "waiting to go out" is the summary's phrase |
| V6 | Summary line | `outboundImpact` says "Nothing is waiting to go out." only when `queued` is 0 **and** the list is empty; with `queued` 0 and a list it says nothing (null), since the section right below says it; with rows queued it is unchanged | A pictures sentence in the summary too: says the section twice |
| V7 | Headline, badge, tooltip | **Unchanged** (ADR-0032 r2026-09-16) | — |
| V8 | `has_undelivered_work`, `owes_uploads` | Untouched; `owes_uploads` is read as the probe, not changed | — |

```text
SC  sync screen, offline, nothing queued, two notes with owed pictures
┌ Sync ──────────────────────────────────────┐
│ Offline. Your changes are saved on this    │
│ device.                                    │
│ Last synced 2 minutes ago                  │
│ Nothing has come in since …                │
│ Next sync in 4s                  Sync now  │
│ ────────────────────────────────────────── │
│ Pictures waiting to go out                 │
│ ┌────────────────────────────────────────┐ │
│ │ Note · 1a2b3c4d                        │ │
│ │ Not uploaded yet.                      │ │
│ │                            Open note   │ │
│ └────────────────────────────────────────┘ │
│ ┌────────────────────────────────────────┐ │
│ │ Note · 9f8e7d6c                        │ │
│ │ Not uploaded yet.                      │ │
│ │                            Open note   │ │
│ └────────────────────────────────────────┘ │
│ What is set aside                          │
│ No record is held, …                       │
└────────────────────────────────────────────┘
```

## Analysis

- `Status` (`core/crates/keepclone-core/src/application/messages.rs`
  ~1118) is built in `status_over` (`application/status.rs`), which
  already calls `notes_with_pictures_too_large()`:
  `Account::notes_with_refused_attachments` (`account/attachments.rs`
  ~246) probes `engine.holds_refused_blobs()` and walks `self.notes()`
  only when a refused row exists. `Account::notes()`
  (`account/notes.rs` ~272) reads an open note from its session.
- `blobs` (`keepclone-sync/src/blobs.rs`, migration 0005) is keyed by
  address, with no note column. `undelivered` splits pending rows into
  `owed` and `too_large`; `SyncEngine::owes_uploads` is `pending`
  non-empty (not too large).
- The transfer sends a pending row only while a note names it, trashed
  notes included (`transfer.rs` ~156, `addresses_notes_name`), and
  nothing while the account is full. A picture removed before it went
  up has its address un-named and a delete owed, so no walk finds it.
- `restate` (`application/sync.rs` ~405) compares the whole `Status`
  by value once per command, so a new `Vec<String>` field raises
  `StatusChanged` exactly when its entries differ, with no event code
  changed.
- Shell: `_Summary` (`mobile/lib/sync/sync_screen.dart`) ends with the
  "What is set aside" heading; `SetAsideSection` is the next sliver.
  `PicturesTooLargeCard` (`widgets/set_aside_card.dart`) pushes
  `NoteEditorScreen(core:, noteId:, presence:)`; `_RowCard` is private
  to that file. `aStatus` (`mobile/test/sync/status_fixture.dart`)
  builds every test's `Status`.

## Implementation Strategy

Phase 1, core:

1. `Account::notes_with_owed_attachments() -> Vec<String>` beside
   `notes_with_refused_attachments`: the V2 probe, then the walk,
   trashed notes kept (V3), note-id order.
2. `Status.notes_with_pictures_owed`, with a doc comment (what is
   listed, trashed included, off every axis, why ids and not counts),
   filled in `status_over`. `health_of`, `severity_of`, `loudness_of`,
   `remedy_of` and `queued` do not read it.
3. Regenerate the binding; `aStatus` gains `notesWithPicturesOwed`
   (default empty). Nothing in `mobile/lib` changes in this phase.

Phase 2, shell:

4. `sync_words.dart`: `outboundImpact` per V6 (returns `String?`), and
   the V5 words as constants/functions beside `picturesTooLargeFor`.
5. A widget for the section (heading plus one card per id, "Open note"
   pushing the editor as `PicturesTooLargeCard._open` does), drawn from
   `status.notesWithPicturesOwed` on every build and never copied into
   state. The "What is set aside" heading moves out of `_Summary` so the
   section sits between them. Reuse the set-aside card's look; whether
   by making `_RowCard` shared or by a small card of its own is the
   executor's, inside `mobile/lib/sync/widgets/`.

## Files to Modify

```yaml
core/crates/keepclone-core/src/account/attachments.rs:
                                  notes_with_owed_attachments
core/crates/keepclone-core/src/application/messages.rs:
                                  Status.notes_with_pictures_owed
core/crates/keepclone-core/src/application/status.rs:  fill it
core/crates/keepclone-core/tests/application_sync.rs:  the status tests
core/bindings/flutter/src/frb_generated.rs:  regenerated, never by hand
mobile/packages/keepclone_core/lib/src/rust/: regenerated, never by hand
mobile/test/sync/status_fixture.dart:   notesWithPicturesOwed = []
mobile/lib/sync/sync_words.dart:        outboundImpact, the card words
mobile/lib/sync/sync_screen.dart:       the section's sliver, the heading
mobile/lib/sync/widgets/:               the section and its card (a new
                                        file, or beside set_aside_card)
mobile/test/sync/sync_words_test.dart:  outboundImpact, the words
mobile/test/sync/sync_screen_test.dart: the section
core/doc/architecture/application-api.md: "The status": counts line,
                                        a paragraph on the list
core/doc/architecture/attachments.md:   where owed pictures surface, one
                                        line, if it lists the surfaces
mobile/doc/architecture/sync.md:        the section, and why it is not
                                        in set-aside nor the headline
mobile/doc/slices/sync/:                only if the new widget adds an
                                        edge (it should not: sync ->
                                        editor exists since F135)
```

## Task Checklist

Each load-bearing test is seen red before the code that turns it
green. The core tests cannot compile before the field exists: add it
filled with an empty list first, see them fail, then fill it.

1. Core tests, red, through the application: a note joins the list on
   attach; a transfer pass uploading its only picture takes it out; a
   note with two owed pictures stays listed while one is still owed; a
   note holding only a picture refused as too large is not listed (and
   is in `notes_with_pictures_too_large`); removing the picture before
   it went up takes the note out; a trashed note with an owed picture
   stays listed; on a full account a transfer pass leaves the list as it
   was; attaching to a second note while a first is listed raises
   `StatusChanged` with health, loudness, severity, remedy and `queued`
   as before; with no owed picture, building the status decodes no note
   for this list (the claim; the mechanism is the executor's).
2. `notes_with_owed_attachments`, the field in `status_over`. Green.
3. Regenerate the binding (`doc/toolbox.md`'s row, and its
   `randomly pick one` row); `aStatus` gets the parameter. Mobile gate
   green with no `lib/` change.
4. Core docs: `application-api.md` "The status" (the `counts:` line and
   a paragraph: what is listed, trashed included, ids not counts and
   why, the probe, off every axis); `attachments.md` if it lists where
   a picture's delivery surfaces.
5. Shell tests, red: `sync_words_test.dart` for `outboundImpact`'s
   three cases (V6) and the two card lines; `sync_screen_test.dart`:
   with `queued` 0 and one listed note the section shows "Note · <id
   head>", "Not uploaded yet." and "Open note", and the screen does not
   show "Nothing is waiting to go out."; on a full account the card
   says "Not uploaded yet, waiting for room."; with an empty list no
   section heading shows; "Open note" pushes that note's editor; a
   status without the note drops its card; the headline is the same
   string with and without the list; no text on the screen matches a
   number followed by "picture" for this section.
6. The words, the section, the sliver order. Green.
7. `mobile/doc/architecture/sync.md`: the section, its place, and why
   it is neither in set-aside nor in the headline.
8. The done gate.

## Boundaries

- `health_of`, `severity_of`, `loudness_of`, `remedy_of`, `rungs` and
  `queued`: not changed and not fed the list (ADR-0032).
- ADR-0032: not edited. If the executor finds the list must move an
  axis or carry a count, stop and report.
- `sentenceFor`, `_healthySentence`, `SyncStatusAction`: unchanged; the
  headline and the tooltip do not mention pictures (V7).
- `has_undelivered_work`, `SyncEngine::owes_uploads`,
  `Account::status`: unchanged (V8).
- `blobs.rs`, `engine.rs`, `transfer.rs`: unchanged. No schema change,
  no new column or table (V2). `blobs::not_on_device`,
  `addresses_named_reading_kept` and `KeptDocuments` stay as B109 left
  them.
- No note row decoded for the open note in the new derivation: it goes
  through `Account::notes()` (session first), never
  `engine.record`/`stored_note` per id (the B109 trap).
- `notes_with_refused_attachments`, `NoteWithPicturesTooLarge`,
  `PicturesTooLargeCard`, `picturesTooLargeFor` and `F135`'s
  set-aside rule ("nothing is set aside" needs rows and too-large
  entries empty): unchanged in behaviour.
- `picturesNotOnDevice`, `inboundImpact`, `notesWaitingForRoom`,
  `accountFullExplanation`, `delivery_mark.dart`: unchanged.
- No new `CoreEvent`, `Command`, `Reply` or `Failure` variant; no wire
  change, so `live_sync` and `live_attachments` are not in the gate.
- Generated files only through the generator. `frontend/` is read-only.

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
cairn arch check                                          # no new finding
grep -c "pub notes_with_pictures_owed: Vec<String>" core/crates/keepclone-core/src/application/messages.rs  # 1
grep -n "notes_with_pictures_owed" core/crates/keepclone-core/tests/application_sync.rs  # the new tests
grep -n "notes_with_pictures_owed" core/doc/architecture/application-api.md             # counts line + prose
grep -rn "Pictures waiting to go out" mobile/lib/sync                   # the heading
grep -rn "notesWithPicturesOwed" mobile/lib/sync/widgets/sync_status_action.dart  # nothing (V7)
git diff --stat e6a87a6 -- doc/adr/0032-what-the-app-says-about-sync.md core/crates/keepclone-sync frontend  # empty
```

## Risks

- **A second walk while a picture is owed.** With a picture pending,
  every writing command decodes every other note once more (the open
  note comes from its session), beside `not_on_device`'s walk: about
  2 ms a keystroke with 20 notes on the B109 figures. It lasts while
  the picture waits, which offline can be long. Accepted here as
  `T040`'s constant (V2's rejected (b) is the fix if the maintainer
  wants it now); the executor reports the number if it measures one.
- **A picture another device removed, before this device's free
  runs**: pending, no longer named after the pull, so the walk drops
  its note at once. Correct; noted because the probe still answers yes
  until the free.
- **Re-attaching identical bytes after removing them, offline**: the
  address is named again while its delete is still owed, and the row is
  pending, so the note is listed. The list is right; what the next pass
  does with a delete and an upload at one address is not this task's.
- Regeneration moves more than `Status` and the fixture, or analyze
  flags `lib/` after phase 1: stop and report; do not patch `lib/`.
- A stale shared target hides a red run: touch `messages.rs` before
  the red test run.
