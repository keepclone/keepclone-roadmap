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

The check was in the noise. The growth was the same in both arms.

## Candidates for the cause

Not examined yet:

- The document write: `T024` stopped writing the whole document on
  every operation. Something in the write may still grow with the
  session (Loro's pending changes, or what is exported per write).
- The undo history of the open session.
- The editor's view log. It is bounded at 64 unseen changes
  (`application/view_log.rs`, `KEPT`), so it is an unlikely cause.
- Caret anchors: every caret move mints one, and none is released
  until the note closes (`T043`). The scratch test may not have held
  carets; the phone does on every keystroke, so the real cost may be
  higher.
- The fresh view read before each keystroke, if its cost grows.

## Related tasks

- `T043` (backlog): unreleased caret anchors, one per keystroke. It is
  one possible cause, not the same finding: it has no measurement.
- `T040` (backlog): what `restate()` costs per writing command. It
  measures a fixed cost per command at 1,000 and 10,000 notes, not a
  cost that grows within a session.
- `T053` (backlog): what a typed character adds to the stored note in
  bytes. It is about storage size, not time.

None of them covers a per-keystroke time that grows with the session.

# Goal

A keystroke costs about the same at the end of a long session as at
its start, or the task records why part of the growth is fixed and
how large it is.

# Acceptance Criteria

- A measurement test like `B087`'s is kept (ignored by default, with a
  row in `doc/toolbox.md`), so the growth can be measured again.
- The cause is named, with the figure for each part.
- A fix is made if the cause allows it, and the measurement shows the
  per-keystroke cost no longer grows with the session, or grows less,
  with the figures.
- If the cause is `T043`'s anchors, `T043` is updated or closed by
  this task, and the report says which.
- `core/doc/architecture/` (the editor or document page) says what a
  keystroke costs over a session.
- The core gate in `CLAUDE.md` is clean.

# Evidence

- `B087`'s `40-log.md`, "Measurement (scratch test, release, not
  kept)"
- `core/crates/keepclone-core/src/application/editor.rs`
- `core/crates/keepclone-core/src/application/view_log.rs`
- `T043`, `T040`, `T053` (backlog); `T024` (archive)
