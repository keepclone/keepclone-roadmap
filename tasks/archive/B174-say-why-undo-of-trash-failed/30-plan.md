# Plan: B174 — tell the person why undoing a trash failed

## Open to veto

| Question | Default | Why | Alternative |
| --- | --- | --- | --- |
| Which refusals get the signed-out sentence | `NoAccount`, `AccountNotOpen` (and `SignedOut`, harmless) | The core answers these, never `SignedOut`, once the account has closed under the device (below); the editor's lock already groups the three (`say_why_disabled.dart:134`) | Only `SignedOut`, as filed: never fires |
| The words | The list's: "This device is no longer signed in to the account." | The notice lands over the list or the sync screen; one screen saying two things for one refusal reads as two apps | The lock's own sentence: it names "this note cannot be edited", which is not what failed |
| `AccountFull` | No arm | A `Restore` is a local write; `AccountFull` comes only from the transfer's 507. An arm would be untestable against a faithful fake | An arm for parity with the list's batch sentences |
| Any other refusal (`Internal`) | "That note could not be restored. It is still in the trash." | The Undo is gone once pressed, so "Try again" names nothing to press; the note is in the trash, where Restore is | "… Try again from the trash." |
| No answer (`CoreUnavailable`) | Unchanged | Its "Try again" wording is shared with six other places: `T063`'s | Change it here too |

## Analysis (at 688e613c)

```yaml
mobile/lib/notes/editor/note_editor_screen.dart:
  907-928  _undoTheTrash: NoSuchNote -> sayItWasDeletedForever; any other
           CoreRefused -> 'That note could not be restored. Try again.'
           (921); a throw -> _coreIsGone
  454-461  _pickerRefused: the same signed-out words, as a precedent
mobile/lib/notes/list/notes_list_screen.dart:941  _signedOut, the words
```

The refusals a `Restore` can meet, read in the core:

```yaml
core/crates/keepclone-core/src/application/session.rs:
  194-222  out_of_phase: NoAccount once the phase is NoAccount (this
           device signed out, or the server's drop moved it there:
           512, left_by_the_servers_drop 613); AccountNotOpen while
           Enrolled
core/crates/keepclone-core/src/application.rs:
  379-381  Restore -> write_meta(TrashedAt, None); not gated by
           refused_in_the_trash (680-692)
core/crates/keepclone-core/src/application/notes.rs:
  37-44, 174-192  write_meta -> done -> refused: NoSuchNote (or
           RecordDeleted) -> NoSuchNote{note_id}; anything else via
           refusal()
core/crates/keepclone-core/src/account/notes.rs:
  656-671, 1199-1216  set_note_meta -> apply_to_note: stored_note
           (NoSuchNote), engine read and write (Storage, Record) ->
           Internal. No server is reached
application.rs:784-799 refusal(): SignedOut and AccountFull come only
  from AccountError::SignedOut / AccountFull, which only server calls
  raise (keys.rs:276, the pass, the transfer)
```

So: `NoSuchNote`, `NoAccount`, `AccountNotOpen`, `Internal`. Never
`SignedOut` or `AccountFull`; `editor.md`'s lock section already says
the editor's commands meet `NoAccount`, "never `SignedOut`". The case
is reachable: the notice's Undo is built from the messenger and the
core alone, so it outlives the list when the server's drop swaps the
root to the connect screen.

## Implementation strategy

One `switch` on the refusal in `_undoTheTrash`: `NoSuchNote` as today;
the three account refusals -> the list's signed-out words; the rest ->
the generic sentence. Mobile only: the core already says why.

## Files to modify

```yaml
mobile/lib/notes/editor/note_editor_screen.dart: _undoTheTrash
mobile/test/notes/editor/note_editor_screen_test.dart: the group "the
  screen beneath says the trash, and offers Undo" (~1291)
mobile/doc/architecture/editor.md: the Delete section's Undo table
```

## Task checklist

1. Red first: `refusesRestore = NoAccount`, trash from the editor,
   press Undo.
2. The switch.
3. The existing test "Undo the core refuses otherwise says the note
   could not be restored" (~1338) takes the new generic words.
4. Doc table; toolbox rows.

Claims the tests must prove (the fake refuses only what the core
refuses a `Restore` with):

- Undo refused `NoAccount` says "This device is no longer signed in
  to the account." Red at the base.
- Undo refused `AccountNotOpen` says the same.
- Undo refused `Internal` says "That note could not be restored. It is
  still in the trash." and no "Try again".
- Undo refused `NoSuchNote` still says "This note was deleted forever."

## Boundaries

- Do not change the list's sentences or share them in a new module:
  `T063` writes the repeated sentences once.
- Do not change the throw arm's `_coreIsGone`.
- Do not change `_trash`, `_sayMovedToTrash` or the notice's lifetime.
- No core or message change; mobile only.
- Shared files: `note_editor_screen.dart` (also `B139`, `B140`, `B153`,
  `B154`, `B159`, `B175` — a different function), the editor test file,
  `editor.md`'s Delete section (`B154`, `B175` add lines there).

## Definition of done

```sh
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn arch check
```

No device step: a drop by the server inside the notice's 4 seconds is
not something a device check can time (`T101` met the same limit).

Assumptions to check before the first edit:

- `_undoTheTrash` is the only Undo of the editor's trash.
- The `_Note` fake's `refusesRestore` is what the notice tests use.

## Risks

- Noticed, not this task's: the list's own refusal sentences check
  `SignedOut` and `AccountFull`, which no local write answers; the list
  is unmounted once the phase leaves Open, so it rarely matters.
