# Result — B133

## Commit

```text
fix(editor): stop re-reading a note the core will not read, and say why

A refused read of the editor's own note took the path a refused edit
takes and asked for the note again at once. Internal, NoAccount and
AccountNotOpen then spun the core and the isolate for as long as the
screen was open, with the field silently refusing input; a caret hold
refused while the read answered looped through the draw the same way.

A refused read now locks the editor in place, and the screen says why
(before the first draw: "could not be opened" with Try again). A
refused hold asks for a read only where a read cures it. A refused act
still asks its one read.

Closes B133
```

Branch `fix/B133-bound-every-refused-reconcile`, one commit `4c15ab2`
on `26eabe0`.

## Summary

Classification by **which ask** was refused, as the plan's defaults 1-9
set it:

```yaml
act (edit, undo, mark, picture, meta write): unchanged — _afterRefusal,
  one read whatever the failure
read (open, the reconcile's OpenNote/Note, refresh): _readRefused —
  NoSuchNote(this) closes (B119); NoteNotOpen reopens unless the read
  was the reopening reconcile's or open()'s own; anything else locks
hold (HoldCaret): _holdRefused — NoSuchNote(this) closes; NoteNotOpen
  reopens; ViewOutOfDate asks a read; anything else asks nothing
```

The lock is `readRefusal` (a kept `Failure`) beside `trashed` and
`gone`: `acceptsEdits` false, `_reconcileWhenReady` gated, fields put
back with no region, logged once at warning by case, every meta write
through the session (`_changed`) refused with it. Only `_show` clears
it. The more sheet's Delete and Labels say the lock's sentence instead
of acting; before the first draw a greyed control says nothing. No Timer, delay or counter; `ReconcileReason` keeps four
values; `leave()`/`_closeSession` untouched.

Where to look: `_readRefused`, `_cannotRead`, `_holdRefused`,
`_endsWhenGone` (the NoSuchNote arm lifted out of `_afterRefusal`,
unchanged in effect) in `open_note_editor.dart`; `_followTheLock` and
`_sayWhyLocked` in `note_editor_screen.dart`.

## Changes

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  readRefusal / unreadable; acceptsEdits reads it; the reconcile gate;
  open(), _reconcileNow and refresh() classify through _readRefused;
  _holdCaret's refusals go to _holdRefused (non-refusals still trouble);
  _show clears the lock; _changed writes nothing while locked
mobile/lib/notes/editor/note_editor_screen.dart:
  _couldNotOpen also on a refused first read; _followTheLock says the
  sentence once when the lock lands after the first draw (focus off,
  strip closed); the note's tap and _onDisabledTap say it while locked
  after the first draw; _trash and _openLabels say it instead of acting
mobile/lib/notes/editor/widgets/say_why_disabled.dart:
  sayItCannotBeRead — the account's sentence for NoAccount,
  AccountNotOpen, SignedOut; the generic one otherwise; B119's clause
  (now a shared constant, same text) when an act was refused
mobile/test/notes/editor/open_note_editor_test.dart:
  group "a read no second read cures ends the asking", tests (a)-(i)
  and the composing region dropped at the lock; _Core gains
  refusesEveryRead / refusesEveryHold, capped at 20
mobile/test/notes/editor/note_editor_screen_test.dart:
  group "a note the core no longer reads locks in place and says why",
  s1-s4 (s3 with a Pin tap that says nothing), a tap on the note, focus
  and strip, the more sheet's Delete and Labels, a colour picked under
  the lock; _Note gains capped read refusals and refusesTheNextEdit
mobile/doc/architecture/editor.md:
  new section "A read no second read cures locks the editor" with a
  trap binding both editor files; the Command.start paragraph rewritten
  to be true; the gone section's "the one refusal" became "a refusal"
mobile/doc/slices/editor/editor.md:
  the trash/purge sentence gains the unreadable note
```

## Tests

```yaml
fvm dart format .:   "Formatted 215 files (0 changed)"
fvm flutter analyze: "No issues found!"
fvm flutter test:    "+1524: All tests passed!" (baseline 1505 + 19 new: 10 editor, 9 screen)
cairn arch check:    "10 findings (unused)" — identical to the baseline
git diff --stat 26eabe0 -- core mobile/packages frontend mobile/lib/sync mobile/lib/auth mobile/lib/main.dart: empty
grep Timer|Duration open_note_editor.dart: nothing
grep the two sentences in say_why_disabled.dart: 120 and 119
grep "^  [a-zA-Z]*,$" open_note_editor.dart: automatic, refused, remote, notOpen
```

Every new test was seen red under the mutation the plan names or the
review's; the red lines are in `40-log.md`. B119's tests (the "gone" group,
`note_purged_elsewhere_test.dart`, unchanged in git) and F140's (the
trash groups) pass unedited; the only edits to the two existing test
files are the fakes' new knobs.

**Optional phone check** (not run; no device step was expected): with
a note open, revoke this device from another client, then type a
character — expect "This device is no longer signed in, so this note
cannot be edited. What you typed last could not be kept." once, the
app responsive, back to the connect screen.

## Documentation

Updated as listed. Left alone: the trash section's "before the first
read" row (still true — a refused first read now draws the same
"could not be opened"), `_trouble`'s doc (its after-draw case is a
finding, below).

## Deviations from the plan

- `reopened` is read off the reconcile's reason (`notOpen`) rather
  than "a reopen that answered": a reopen itself refused `NoteNotOpen`
  would otherwise still loop. open() passes true, refresh() false.
- Mutation (c) turns red on one extra read, not on the cap: the
  reconcile's own classification ends it. Still a count.

## Follow-up — findings to file

- **after_draw_trouble_drawn_nowhere**: a non-refusal failure after the
  first draw (the core gone, a reply of the wrong kind) still lands in
  `_trouble` and is drawn nowhere; the fields stay editable and silent.
  Untouched per the boundary.
- **editor_over_connect_screen (B069 option c)**: after the server's
  drop the locked editor stays over the connect screen until back.
- **label_sheet_open_across_the_lock**: the label sheet, open when the
  lock lands, still writes over the screen's client; only the session's
  meta writes (`_changed`) read the lock.
- **delete_before_first_read_is_silent** (pre-existing, same at the
  base): Delete in the live more sheet before the first read asks its
  question and then does nothing and says nothing (`_trash` returns on
  `!acceptsEdits`).
- **refused_new_note_kept_on_back** (same at the base): a new note whose
  first read is refused is kept rather than discarded on back.
- **hold_curable_arms_trust_the_core**: a hold refused `ViewOutOfDate`
  for the view a read just handed over, or `NoteNotOpen` right after a
  reopen that answered, would still loop through the draw. Both are
  core defects no probe showed; the plan counts them curable.
- **refresh_not_gated_by_the_lock**: `_styled` calls `refresh()` even
  when `_operation` sent nothing; while locked that is one refused read
  per call, bounded, and reachable only if a mark control were shown on
  a locked note (the strip is closed by the lock).
