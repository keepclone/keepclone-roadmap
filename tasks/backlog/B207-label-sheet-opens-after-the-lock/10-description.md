# Do not open the label sheet over a note that has just locked

# Abstract

When a note locks ("this note cannot be edited") just after the person
tapped a label chip, the label sheet still opens, on top of the
sentence that explains the lock, and a tap in it changes nothing the
person can see. The window is one call to the app's core wide and the
core refuses the label change, so it is rare and loses nothing: a fix
for after v2.1, since it blocks no v2.1 task either.

# Context

Found in `B139`'s review, 2026-10-07 (its `40-log.md`, the lead's
review line: the reviewer's signal); `B139`'s `30-plan.md` listed it
as a Risk and its `50-result.md` Follow-up says it still holds. Read
at main `327f6ab2`.

Terms: the *lock* is the editor's `unreadable` state — a read the core
refused, a write it would not store, or the core not answering. When
it lands, `B139` closes every popup open over the editor, then says
the lock's sentence once.

```yaml
mobile/lib/notes/editor/note_editor_screen.dart:
  293-305  _followTheLock: on the lock, _closePopupsOverTheLock, then
           _sayItCannotBeRead - once, when the lock lands
  315-323  _closePopupsOverTheLock: pops the popup routes above the
           editor's; a popup not yet pushed is not there to pop
  503-526  _openLabels: checks unreadable before the read only, then
           awaits openLabelSheet
mobile/lib/notes/labels/open_label_sheet.dart:
  19-35    openLabelSheet: awaits actions.read() (LabelsCarried), checks
           context.mounted only, then showLabelSheet
```

So the order is: tap a chip (or the more sheet's `Labels`), the
`LabelsCarried` read goes out, the lock lands and closes nothing (the
sheet is not up yet) and says its sentence, then the read answers and
the sheet opens over the sentence. The sheet writes over
`widget.core`, past the session's lock (`editor.md`, "The label sheet
writes over the screen's client, not the session's").

The reviewer showed it: the label read held in the fake core, the lock
landed, the sheet opened over the lock's message, and a tap wrote
`addLabel`, which the core refused with nothing said.

## The same shape, found while filing

```yaml
note_editor_screen.dart:
  868-896  _trash: unreadable checked before the trashWindow read
           (:878); after it, only !mounted || gone (:883), then the
           "Delete note?" question opens; a yes then stops on
           !_editable (:889) and nothing is said
```

Read, not run. The more sheet's own stamp read is `B159`'s: its plan
skips the sheet when a lock lands during that read, from any cause.

## Neighbours

- `B159` (in progress): the More menu after its own read; shares
  `note_editor_screen.dart` and `editor.md`'s lock paragraph.
- `B202`: a read in flight when the lock lands must not unlock the
  editor; the editor's own read, not a popup's.
- The note list's label sheet (`notes_list_screen.dart:571`) has no
  lock and is not affected.

## Google Keep

Keep's label picker reads locally and has no locked state to open
over; the reference is the editor's own rule since `B142` and `B139`:
what follows the lock does not contradict it.

# Open questions

- Is the "Delete note?" question opened after its `trashWindow` read
  (above) in scope? Proposed default: yes, since it is the same
  window, the same fix and the same file.
- Does every lock cause make the core refuse the sheet's label write?
  The reviewer saw a refusal; a lock from "a write the core would not
  store" may leave label writes possible. Either way the sheet should
  not open, but the answer says whether anything is written behind
  the lock's back.

# Goal

A popup the editor opens after a read of its own does not open when
the lock landed during that read; the lock's sentence stays visible
with nothing over it, and nothing is sent for the popup.

# Acceptance Criteria

- A widget test: the fake core holds the `LabelsCarried` read, the
  lock lands, then the read answers: no label sheet is open, the lock's
  sentence is hit-testable, and no label write is sent. Red at the
  base.
- If the Delete question is in scope: the same test shape for the
  `trashWindow` read and "Delete note?". Red at the base.
- A label sheet opened on an unlocked note still opens and writes, as
  today (the existing tests stay green).
- `mobile/doc/architecture/editor.md`'s lock paragraph says what
  happens to a popup whose read is out when the lock lands.
- `cd mobile && fvm flutter analyze` is clean and `fvm flutter test`
  is green.

# Evidence

- `B139`'s `30-plan.md`, Risks: "A label sheet opened in the moment
  between its own read (`LabelsCarried`) and a lock landing opens after
  the pop and stays."
- `B139`'s `40-log.md`, review round 1, the reviewer's signal: "a label
  sheet whose read is held while the lock lands opens over the lock and
  a tap writes addLabel; the window is one round trip".
- The lines above, read at `327f6ab2`; not seen on a device.
