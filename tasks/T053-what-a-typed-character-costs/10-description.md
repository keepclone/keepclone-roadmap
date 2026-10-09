# Find out what a typed character really costs the account

# Abstract

A character typed in a row adds 2.67 bytes to the stored note, and one
typed at scattered places adds 9.23, where about one byte was expected.
A note's stored form is sent to the server whole from time to time, so a
note edited over a long time carries the history of how it was typed,
not only what it says. Nobody knows yet whether that is the fixed cost
of the note format or something that can be reduced.

# Context

## Where the two numbers come from

`T024` took them, in commit `be482b78` (2026-09-21, "stop making every
keystroke wait for the disk"), with the measurement it added:

```yaml
test:    core/crates/keepclone-sync/tests/editor_write_cost.rs
         what_a_typed_character_adds_to_the_stored_note (:390-405),
         typed_characters (:422-452); ignored, run by its row in
         doc/toolbox.md
what:    200 characters drawn from the 95 printable ASCII ones, one
         write each, stamped at seven a second, into a 200-byte note
measured: the length of export_local(), the stored form, before and
          after
result:  in sequence at one caret  537 B -> 1,072 B  2.67 B/character
         scattered at random carets 537 B -> 2,384 B  9.23 B/character
```

The figures are in `T024`'s result and log only. No page in the
repository carries them.

## What is stored, and what is sent whole

```yaml
on the device:  export_local() - Loro's full snapshot: the note's
                current state and every change it holds. Rewritten on
                every keystroke.
on the wire:    a delta every five seconds while typing - the changes
                since the last push - padded to 512 bytes (ADR-0041)
the whole note: a checkpoint, export_checkpoint_at(now - 90 days): the
                state plus every change younger than ninety days (the
                horizon). For a note whose history is all younger, that
                is the whole full snapshot.
when:           the policy TailAsLargeAsCheckpoint - a checkpoint once
                the deltas pushed since the last one weigh as much as
                it (engine.rs:95-107)
on the server:  the three newest checkpoints of each note, plus the
                deltas after the newest one (ADR-0040, Retention)
compaction:     after a checkpoint is stored, an idle note's stored
                form drops history older than the horizon - never
                younger (compact.rs, sync.md "A note keeps history back
                to the horizon")
carets:         a held caret (HoldCaret) is not part of the document's
                bytes
```

So for ninety days nothing removes a note's history: not the checkpoint,
not the compaction. The ADR-0039 gate (D9: a checkpoint at most four
times the text) was measured on a checkpoint with no history
(`state-size.md`); the checkpoint sync sends was not measured.

## What a limit means for a person

The server refuses one row over 1,048,576 characters
(`SNAPSHOT_CONTENT_MAX_LENGTH`, answer `content_too_large`). The device
then holds that row for good, so the note stops reaching other devices.
ADR-0039 says "a note grown large is copied"; that is not built.

An account's total is unlimited by default (ADR-0035). A deployment can
set one; the backend's configuration shows 1 GB as its example. A full
account refuses new rows per note (`account_full`); the app reads the
account's storage once a minute and on Sync now (`F144`), and `B189`
makes it send at once after freeing room. A checkpoint that frees as
much as it adds is still stored.

## Neighbours

- `T085` (ready): the time a keystroke's save takes as history grows.
  This task gives it the size of the stored form after realistic typing.
- `U017` (blocked by `B118`): a long-edited note opens slowly, because
  opening decodes every change. This task gives it the size and change
  count of a note typed into for ninety days.

This task is about bytes. Time is `T085`'s and `U017`'s.

# Goal

It is known what a typed character costs a person's account, what that
cost is made of, and whether a compaction or a different cut policy is
worth a task.

# Acceptance Criteria

- For typing in sequence, scattered, a word at a time at scattered
  places, and typed then deleted, the cost of one character is known in
  four places: the stored form, the note's state alone, the checkpoint
  sync sends, and the padded deltas.
- On the same notes, the share of the stored form that is history (what
  a cut at the newest change would remove) is known, and how much of
  that is per-change overhead rather than the operations.
- For one day, one month and ninety days of the default typing profile,
  it is known what one note holds on the server, what was uploaded, and
  after how many typed characters a note's checkpoint reaches the
  server's row limit.
- The findings and their verdict against the follow-up bars are written
  in `core/doc/architecture/sync.md`; a follow-up the bars call for is
  filed.
- `cd core && cargo test` stays clean, and the measurement runs with the
  command `doc/toolbox.md` gives for it.

# Evidence

- `T024`'s `40-log.md` and `50-result.md` Follow-up - the source of the
  numbers; the maintainer asked for this
- `core/crates/keepclone-sync/tests/editor_write_cost.rs:390-452`
- `doc/adr/0039-a-note-is-a-crdt-document-of-our-own/state-size.md` -
  checkpoint without history 1.36x the text, full snapshot 3.10x
- `ADR-0040` (checkpoints, retention, horizon), `ADR-0041` (padding),
  `ADR-0035` (account limit)
