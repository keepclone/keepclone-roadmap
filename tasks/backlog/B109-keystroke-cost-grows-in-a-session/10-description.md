# Stop a keystroke costing more the longer its note stays open

# Abstract

In one open note, each keystroke costs about 2.9 µs more for every
keystroke typed before it in the same session. It is 1.3 ms at the
start and about 6 ms after 1,600 keystrokes. The growth is linear, so
a long session gets slower and slower. The cause is not known.

# Context

## The measurement

`B087`'s review measured it with a scratch test (release build, not
kept): a 200-line note open, 5 rounds of 400 one-character
keystrokes, a fresh view read before each keystroke, and only the
`Edit` timed. Two runs with `B087`'s trash check and two without,
interleaved.

```yaml
keystroke, round 0..4, with the check:     1.40 2.56 3.72 4.87 6.15 ms
                                           1.27 2.26 3.35 4.43 5.62 ms
keystroke, round 0..4, without the check:  1.21 2.34 3.51 5.04 5.71 ms
                                           1.28 2.44 3.59 4.76 6.19 ms
```

The check was in the noise. The growth was the same in both arms. The
maintainer's walk of build 044e912 on the phone showed the same
slowdown over a long session.

## What the phone rules out

On the phone a sync pass runs every five seconds while a note is open.
So a cost that a pass resets cannot grow over 1,600 keystrokes there.
The pass empties SQLite's write-ahead log and seals the open note. It
does not compact the open note (`compact.rs`), so the history the note
holds keeps growing until the note is closed.

## Candidates for the cause

What one keystroke does today (`30-plan.md` has the full path):

- The store: `merge_edit` imports the keystroke into the engine's copy
  of the note, then writes the **whole** document back to
  `sync_records.document` (`to_local`, a full Loro snapshot). No
  per-keystroke log row exists. The row keeps every change since the
  note's last compaction. On a document already cut once (a pulled
  checkpoint, or a compacted note), Loro's snapshot export and its
  text diff both go back over the history since the cut.
- The row's bytes: the row is read once more by the store, again by
  `reproject` (`records_of_type`) and again by `restate`
  (`records_owing`). All three read the `document` column.
- The note's length: each keystroke reads the whole body several
  times. The body grows by one character a keystroke.
- Session state: the undo stack has no cap (Loro's default), and there
  is the text-change sink. The view log is capped at 64 entries.
- Caret anchors (`T043`): one is kept per keystroke until the note
  closes. They sit in a `BTreeMap`, and a keystroke never walks it, so
  they cost memory rather than time. Held carets are still one arm of
  the measurement.

## Related tasks

- `T043` (backlog): unreleased caret anchors. It is one candidate. It
  has no measurement.
- `T040` (backlog): what `restate()` and the reprojection cost for
  each command at 1,000 and 10,000 notes. That is a fixed cost for
  each command. It does not grow within a session.
- `T053` (backlog): how many bytes a typed character adds to the
  stored note (2.67 typed in sequence). It is about size, not time.
- `T072` (backlog) and `T068`: what reading the checklist and its
  newline keys costs. That cost grows with the note's length, not
  with the session.

None of them covers a per-keystroke time that grows with the session.

# Goal

A keystroke costs about the same at the end of a long session as at
its start. If part of the growth cannot be removed, the task records
why and how large it is.

# Acceptance Criteria

- A measurement test like `B087`'s is kept (ignored by default, with a
  row in `doc/toolbox.md`), so the growth can be measured again. It
  separates the candidates above, and it covers a note that starts out
  cut (shallow) as well as a fresh one.
- The cause is named, with the figure for each part.
- A fix is made if the cause allows it, and the measurement shows the
  per-keystroke cost no longer grows with the session, or grows less,
  with the figures.
- A test in the ordinary `cargo test` run fails if the 1,600th
  keystroke of a session costs more than twice the first.
- If the cause is `T043`'s anchors, `T043` is updated or closed by
  this task, and the result says which.
- No message changes: `application/messages.rs` and the bindings are
  untouched.
- The architecture page for the cause, under `core/doc/architecture/`,
  says what a keystroke costs over a session. It gets a `trap:` block
  if the cause is something a reader could write again.
- The core gate in `CLAUDE.md` is clean.

# Evidence

- `B087`'s `40-log.md`, "Measurement (scratch test, release, not
  kept)"
- The maintainer's walk of build 044e912 on the phone
- `core/crates/keepclone-sync/src/engine.rs` (`merge_edit`, the kept
  copy) and `core/crates/keepclone-sync/src/records.rs` (`to_local`)
- `core/crates/keepclone-sync/src/compact.rs`: an open note is never
  compacted
- `core/crates/keepclone-core/src/application.rs` (`write_and_follow`)
  and `application/editor.rs`
- `T043`, `T040`, `T053`, `T072` (backlog); `T024`, `T068` (archive)
