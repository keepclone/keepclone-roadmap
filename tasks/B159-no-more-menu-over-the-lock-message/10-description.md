# Do not open the More menu over the locked editor's message

# Abstract

Tapping More in the editor first reads the note, to show when it was
last edited. If the app's core does not answer, the editor locks and
says the note cannot be edited, and then the More menu opens anyway on
top of that message. The person is offered actions just after being told
none will work, and the explanation is hidden.

# Context

Found in `B142`'s review (finding D3, "more_sheet_over_the_lock" in
its `50-result.md`), 2026-09-26, and left for filing.

## The path, at 2ad2b39b

```yaml
mobile/lib/notes/editor/widgets/editor_bottom_bar.dart:
  157       More: onPressed: finishing ? null : _openMoreSheet
            (not greyed by the lock)
  218-224   _openMoreSheet: heading = _heading(await readStamps(), now());
            then showModalBottomSheet if still mounted - whatever the
            read did to the editor
mobile/lib/notes/editor/note_editor_screen.dart:
  790-793   _readStamps: await _editor.readAgain() ?? _editor.note -
            null from a lock falls back on the drawn note
  799-803   _trash: unreadable -> the lock's sentence again
mobile/lib/notes/editor/open_note_editor.dart:
  1626-1638 readAgain: CoreRefused -> null; any other throw ->
            _inTrouble (the lock, and its sentence), then null
  244-249   unreadable: _readRefusal != null || _trouble != null
mobile/lib/notes/editor/widgets/say_why_disabled.dart:
  104-125   sayItCannotBeRead: a SnackBar; refusal null ->
            "The app could not reach its own core, so this note
            cannot be edited."
```

So the order is: tap More, the stamp read fails, the editor locks and
the snackbar says why, then the modal sheet rises over it offering
Delete, Labels and the rest. Delete then says the same sentence again,
so nothing wrong is done; what is wrong is that the person is shown a
menu at the moment they were told the note cannot be edited, and the
sentence is hidden behind it.

Only a non-refusal failure of the stamp read itself hits this. A
refusal answers null without locking (`readAgain`'s `CoreRefused`
arm), and a note already locked before the tap is the second decision
(below).

## Google Keep

Keep's More menu opens on a local read that does not fail; there is no
counterpart state. (Not recorded in this repository; the decision does
not rest on it.) The reference is the editor's own rule since
`B142`: a lock is said, and what follows it does not contradict it.

## Decided (defaults, open to veto in `30-plan.md`, 2026-10-07)

- When the stamp read locks the editor, the sheet does not open; the
  lock's sentence stands alone.
- Once the editor is locked after its first draw, More is greyed like
  the editing controls, and a tap on it says the lock's sentence. Before
  the first draw More is `B140`'s and unchanged here.

Re-read at 688e613c: the path above is unchanged
(`editor_bottom_bar.dart:157, 218-223`, `note_editor_screen.dart:826-829`,
`open_note_editor.dart:1921-1933`).

## Milestone

v2.1: nothing is lost or wrongly done (every entry on the sheet
answers the lock's sentence), the core stopping after the draw is
rare, and its recovery (`B047`) is v2.1 too. The old client had no
core to stop, so no version-1 behaviour is missing.

## Neighbours

`B153` (the ways out with the core stopped) and `B140` (Delete before
the first read) touch the same sheet's entries; neither covers its
opening.

# Goal

A More tap whose own read locks the editor leaves the lock's sentence
visible and offers nothing the lock has just ruled out.

# Acceptance Criteria

- A widget test: after the first draw, the fake core answers the
  stamp read with `CoreUnavailable`; tapping More leaves no bottom
  sheet open and the lock's sentence on screen. It fails at the base.
- A stamp read refused by the core (`CoreRefused`) still opens the
  sheet on the drawn note's stamp, as today. Tested.
- On an editor already locked after its first draw, More is greyed and
  a tap on it says the lock's sentence, with no read sent. Tested.
- `mobile/doc/architecture/editor.md`'s lock section says what More
  does on a locked editor.
- `cd mobile && fvm flutter analyze` is clean and `fvm flutter test`
  is green.

# Evidence

- `B142`'s `50-result.md`, Findings: "more_sheet_over_the_lock (review
  D3, for the lead to file): the more sheet's own stamp read can open
  the sheet over the lock's sentence."
- The lines above, read at 2ad2b39b; not seen on a device.
