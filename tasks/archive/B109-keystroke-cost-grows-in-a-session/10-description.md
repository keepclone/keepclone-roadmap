# Stop a keystroke costing more the longer its note stays open

# Abstract

In one open note, each keystroke costs about 2 µs more for every
keystroke typed before it in the same session: 1.1–1.4 ms at the start
and 4.1–4.7 ms after 1,600 (B087's one-note setup, release). The
measurement of 2026-09-24 (`40-log.md`) named the cause: after every
writing command the status counts the pictures not on this device, and
that count decodes every note row. The open note's row keeps every
change since its last compaction, so its decode gets dearer with every
keystroke. The fix reads the open note from the engine's kept copy
instead of decoding its row.

# Context

## The measurement

Build 6016cf2, release, eight arms, a stage split at three levels
(`40-log.md` has every table). What settled it:

```yaml
where the slope is:
  restate -> status_over -> Account::attachments_not_on_device
    -> SyncEngine::attachments_not_on_device -> blobs::not_on_device
    -> blobs::addresses_notes_name: LoroDocument::from_local on every
       note row, on every writing command
  the open note's row: decode 240 -> 3044 µs over 1,600 keystrokes
    (fresh), 210 -> 4966 µs (shallow start), while its bytes grew 7%.
    Loro's decode costs per change held, not per byte.
slope, µs per keystroke:
  facade Edit                      1.7-2.2
  Command::Status alone            1.73
  attachments_not_on_device alone  1.6-2.1
  Account::edit_note               0.1-0.25  (the store's whole-snapshot
                                   export: 5-8% of the slope)
flat: SQLite read and write, the Note read, HoldCaret, the session op,
  export_delta, the kept copy's import, Account::status
ruled out: the -wal (a pass does not reset it), session state and
  T043's anchors (a reopen does not reset it; no HoldCaret grows the
  same), the row's bytes
```

The plan of the first preparation expected the store (`merge_edit`'s
snapshot export) and would have journalled the keystroke (V2). That is
dropped: it would leave the decode that carries the slope in place.

## What the count feeds

`Status.attachments_not_on_device` is the sync screen's one line "N
pictures are not on this device yet." (`mobile/lib/sync/sync_words.dart`
`picturesNotOnDevice`). F135's card is `notes_with_pictures_too_large`,
a different field: it decodes notes only when a probe of the blob table
finds a refused row, so it is not on the keystroke path.

## Why the blob tables alone cannot answer it

B107's preparer found owed pictures derivable from the blob table,
which holds for them: a pending row is this device's own seal. "Not on
this device" is not: a note pulled from another device names addresses
this device has never seen, and a pull writes no `blobs` row. The
addresses a note names live only in the note's document, so the count
needs either a decoded note or a new index of what each note names.

## Production limits this task leaves standing

**A constant that grows with the account, about 4.5 ms a keystroke at
20 notes.** Every keystroke decodes every other note twice: once for
the notes list's reprojection and once for this same count. With the
one note alone a keystroke costs 1.2–1.4 ms; with 20 others, 5.6–6.7
ms; without the list open, 3.3 ms. It is linear in the notes on the
device, so hundreds of notes cost tens of milliseconds a keystroke.
The reprojection half is `T027`'s (give a projection an index); the
status half is `T040`'s (what `restate()` costs per writing command).
B109 removes what grows within a session, not what grows with the
account.

**The store's snapshot export still grows a little.** Each keystroke
writes the open note's whole snapshot back, and a snapshot of a grown
history costs more to encode: about 0.13 µs a keystroke in release on
the one-note setup (914 to 1132 µs over 1,600 keystrokes, 1.24x), with
no ceiling until the note is closed and compacted. Recorded, not
fixed; the plan's boundaries leave the store's import and export as
they are.

**A note reopened without compaction keeps its growth.** Closing and
reopening a note inside the compaction horizon reads the grown
history again (arm C: 0.8 µs a keystroke, the Note read 205 to
412 µs). Its own task.

**The pass stalls the core for 21–35 ms**, and the first keystroke
after it takes 11–18 ms, every 5 s while a note is open (arm B, H6).
That is felt lag of a different kind, with its own measurement; it is
filed as its own task rather than folded here (`30-plan.md`, V4).

## Related tasks

- `T027`, `T040` (backlog): the constant above.
- `T043` (backlog): unreleased caret anchors. Measured flat
  (HoldCaret 3–4 µs; arm F grows as A does); not this cause.
- `T053` (backlog): bytes a typed character adds. Size, not time.
- `B107`, `B112` (backlog): the same `blobs.rs`; neither touches the
  count.

# Goal

A keystroke costs about the same at the end of a long session as at
its start, on a device holding one note. What the account's size adds
per keystroke is recorded here and left to `T027` and `T040`.

# Acceptance Criteria

- The measurement is kept as an ignored test,
  `core/crates/keepclone-core/tests/keystroke_over_a_session.rs`, with
  a row in `doc/toolbox.md`; its numbers after the fix are in
  `40-log.md` beside the ones before.
- The status's count of pictures not on this device does not decode
  the open note's stored row while the engine's kept copy still
  describes it.
- The count answers what it answered before in every case the existing
  tests cover, and in a note held open across a keystroke, a pass and
  a transfer (a test).
- A test in the ordinary `cargo test` run fails if, on the one-note
  setup (arm A0), the picture count's cost after the 1,600th keystroke
  is more than twice the first's (the count carried about nine tenths
  of the slope; the edit's own ratio is printed beside it); it is seen
  red against e511e93, the main it branched from.
- No message changes: `application/messages.rs` and the bindings are
  untouched.
- `core/doc/architecture/application-api.md`, at the status, says what
  a keystroke costs over a session and carries a `trap:` block binding
  the status and the blob reads: a per-command derivation must not
  decode the open note's row.
- `T043` gets the measured figure and stays open; H6 is its own task.
- The core gate in `CLAUDE.md` is clean.

# Evidence

- `40-log.md`, "2026-09-24 — measurement"
- `B087`'s `40-log.md`; the maintainer's walk of build 044e912
- `core/crates/keepclone-sync/src/blobs.rs` (`not_on_device`,
  `addresses_notes_name`), `engine.rs` (`attachments_not_on_device`,
  `KeptDocuments`, `merge_edit`)
- `core/crates/keepclone-core/src/application/status.rs`
  (`status_over`), `application/sync.rs` (`restate`)
- `core/doc/architecture/sync.md`, "An open record's document is kept
  decoded between keystrokes"
