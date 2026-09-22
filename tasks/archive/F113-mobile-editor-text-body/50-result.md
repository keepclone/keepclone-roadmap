# Result

Branch `feat/F113-mobile-editor-text-body`, one commit,
`c1af3be1f559c2083c38c82fcb69a3e391dcae6d`, onto
`be482b78d67dfb2fad1edf4441e9d967d8d34073` (T024). Nothing pushed.

The first review returned BLOCK; this is the state after that pass. The
pre-fix tip was `1b6a2f4`, and what changed since is in `40-log.md`
under "After the review".

## Commit

```
feat(editor): let a note be written, without waiting for the core

The note editor was 7.6k lines of Dart over an editor package and a
Dart session that held the rules. Here the body is one text field,
the rules are the core's, and what is left is the mapping between
two counting systems and the question of when a field may be
written to.

A durable commit per keystroke is a round trip, so a field that
awaited one would stutter and, worse, rewind when a stale answer
landed after two newer characters. The field is optimistic instead:
the operations go in order and are never awaited, and it is written
back only when the core says it moved the text, refused an edit,
took another device's, or lost the session.

Three things follow, and each is a test. A generation counts what
the fields accepted, so an answer read while somebody was typing is
discarded rather than written. A reconcile waits for a composing
region to close — asked again after its own round trips, because a
region can open over text that does not change and no generation
sees that. And the caret is held by an anchor before a remote edit
can land, so it names the character it was on rather than an offset
that has moved.

Where a value alone is ambiguous the caret settles it: which of two
identical characters was typed, and whether a removal was a
backspace or a forward delete. Both decide where the CRDT puts the
change.

Every way out of the screen closes the session first, trashing
included: nothing else closes one, and a note left open keeps its
undo stack and its carets for the life of the process.

The mapping is four pure files with no Flutter, no note and no core
client in them, and every offset it emits takes a line's start, so
the per-line fields inherit it unchanged.

Closes F113
```

## Summary

A person can write a note on this shell: type, correct, format with two
heading levels, undo, add a label by typing `#`, and see another
device's edit land in the note they still have open with the caret where
they left it. The body is one `TextField` and there is no editor package
in `mobile/pubspec.yaml`.

The three decisions the plan put to the maintainer were taken as
recommended and are what the code does:

```yaml
D1 option B:  an optimistic field, ordered fire-and-forget sends, the
              field written back only on automatic, a refusal,
              NoteChanged{Remote} or NoteNotOpen, behind a generation
              guard
D2 option B:  the reconcile is held while a composing region is open and
              runs the moment it collapses with nothing in flight
D3 option A:  an anchor after every operation and every caret move,
              fire-and-forget; the newest anchor id is the live one
```

Every row of "Open to veto" stands as written, `V1` through `V11`.

## Changes

```yaml
mobile/lib/notes/editor/input/:
  scalar_offsets.dart    units <-> scalars, and the surrogate boundary
  text_delta.dart        one reported value -> the stretch that changed
  body_operations.dart   that stretch -> Operations, converting to
                         scalars exactly once
  title_operations.dart  the same, for the title's delete and insert
  note_text.dart         Note.lines -> the body's text and its runs
  -> no Flutter, no note id, no core client. F114 reuses them
     unchanged, and passes its line's start as `baseScalars`

mobile/lib/notes/editor/:
  open_note_editor.dart      the view state: the session, the keystroke
                             path, the reconcile, the anchor, the
                             NoteNotOpen recovery, close
  note_body_controller.dart  the core's runs painted over the field's
                             text, clipped to it, and the one place a
                             value is written
  note_body_field.dart       the field over the whole body
  note_title_field.dart      the title, its `next` key, its clear
  note_editor_screen.dart    the scaffold, the scroll view, the bars
  widgets/                   the markup toolbar, the bottom bar, the
                             chips, the `#` picker and what it derives,
                             the answers a greyed control gives, the tap
                             that brings the keyboard back

shared, one change each:
  mobile/lib/main.dart             one `write a note` entry in the
                                   Phase.open probe map
  mobile/doc/slices/README.md      one row
  mobile/doc/architecture.md       one row, and the directory in
                                   "The shape today"
  mobile/doc/slices/app/meta.yml   one may_depend_on entry — the
                                   consequence of the probe entry; see
                                   40-log.md

new docs:
  mobile/doc/architecture/editor.md    the page, with five trap: blocks
  mobile/doc/slices/editor/            the slice and its page

NOT touched: mobile/pubspec.yaml, mobile/lib/core/**,
             mobile/test/support/**, core/**, frontend/**,
             mobile/packages/**
```

No new message crosses the bridge. Every operation sent is already a
variant of `Operation`, and `core_editor.dart` and `core_notes.dart`
already carry every command used.

## Tests

168 green, from 21 at the baseline.

```text
cd mobile && fvm flutter analyze                     No issues found!
cd mobile && fvm flutter test                        +168: All tests passed!
cd mobile && fvm dart format --output=none --set-exit-if-changed .   clean
cairn arch check 2>&1 | grep "mobile/" | wc -l       0
grep -rn "^import 'package:keepclone_core" mobile/lib | wc -l            1
grep -rn "^import 'package:keepclone_core" mobile/test mobile/tool | wc -l  0
grep -rln "revealSecret\|secretFromText" mobile/lib | wc -l              1
grep -n "appflowy\|flutter_bloc\|drift" mobile/pubspec.yaml | wc -l      0
grep -rn "\.text = " mobile/lib/notes | wc -l                            0
grep -rn "package:keepclone/notes" mobile/lib/core mobile/test/core | wc -l  0
```

`fvm flutter test` collects `mobile/test` only and passes with **no core
library built**, which is what a fresh checkout runs.

The seven permanent failures are each a test in
`open_note_editor_test.dart`, and each was shown to go red by breaking
the production line it guards. The review's three blockers and its
seven unpinned behaviours were pinned the same way — nineteen mutations
in all, each red on an assertion. Every one is in `40-log.md` with its
output.

The rest of the claims the plan asked the suite to carry:

```yaml
no keystroke waits:      with every reply withheld, three keystrokes
                         leave three characters on the field and three
                         Command.edits in the order they were made
teh -> the:              reaches the core as DeleteText(1,3) then
                         InsertText(1,"he"), and nothing wider
an emoji:                one scalar, two units, in both directions; no
                         diff boundary splits a pair, checked on two
                         emoji sharing a high surrogate, a flag, a ZWJ
                         family, a combining mark and a CRLF
a return:                SplitLine, never an inserted "\n"; a pasted
                         block counts the split's own scalar
a removal:               one scalar under a collapsed caret is
                         Backspace, a removed selection is DeleteText
bold:                    leaves the selection exactly where it was
the title's `next` key:  the caret lands at the END of the body
backing out:             an empty note this screen made is trashed and
                         "Empty note discarded" is said
a trashed note:          keyboard down, pin/archive/formatting greyed,
                         undo and redo gone, and a tap answers "Notes in
                         Trash cannot be edited." with a Restore
```

And what the review added:

```yaml
a held reconcile runs:   a remote edit lands after ONE keystroke and
                         nothing stays owed; a discarded answer is asked
                         for again with no further keystroke
one CloseNote, ever:     after a trash, after a delete forever, after a
                         restore-and-pop and after a plain back — and
                         never two, however the screen was left
a region is never
written over:            one that opens DURING the note read holds the
                         write, the composing range survives, and the
                         text arrives when it collapses
order:                   a correction is the delete then the insert; a
                         pasted block keeps its pieces in order
which removal:           a forward delete and a backspace are told apart
                         by where the caret was
scalars at the anchor:   HoldCaret over non-BMP text counts scalars
no anchor yet:           a remote edit before the first anchor answers
                         keeps the raw offset, and the caret slides
the caret settles it:    a repeated character, and a repeated emoji,
                         land where the caret says
a line's start:          every offset bodyOperations emits takes it
```

## Documentation

`mobile/doc/architecture/editor.md` is the editor's page. It carries the
two traps preparation found plus the three this unit's design turns on,
each as a heading stating the claim and a `trap:` block naming the code
paths, so `cairn context mobile/lib/notes/editor/open_note_editor.dart`
hands all five to the next reader:

```yaml
- A late answer may not rewind the field
- Nothing is written into the field while a composition is open
- The caret is held before somebody else's edit can land
- `TitleInsert` folds a line break and does not say so
- `Command.start` closes every editor session
```

The page also says what the markup strip can and cannot show, and why —
see Follow-up.

## By hand, by the maintainer, on a physical Android phone

**Not run. `adb devices` on this machine lists only `emulator-5554`,**
and the executor's worktree compiles no Rust, so it cannot build the
APK. The emulator and the compose stack were not touched.

The APK is built from a checkout that already has a core build, with the
`doc/toolbox.md` spellings the plan quotes; the editor is reached from
the probe's **`write a note`** action, which is now wired. Two of the six
need a second device and therefore the debug APK against `:8080`; the
other four need no server.

| # | Check | Handset | Keyboard | Verdict |
|---|---|---|---|---|
| 1 | a composing region opens, and typing through it leaves the field and the core in agreement | Samsung Galaxy S23, Android 16, release APK of a7cd678 (2026-09-22) | Microsoft SwiftKey | **partly**: no composing underline is drawn — and none can be: `NoteBodyController.buildTextSpan` ignores `withComposing`, so the framework's underline is dropped whatever the keyboard does (a defect, filed); SwiftKey's word proposals entered whole words without visible breakage. Read-back not possible: the probe cannot re-open a note until `F112` lands. Also found on the way: a database from an earlier build made `start()` answer `CoreUnavailable`, which the failure screen rendered as `Instance of 'CoreUnavailable'` (kind and message now rendered; the dead end itself filed) |
| 2 | autocorrect replacing a word produces a delete and an insert over the range the keyboard touched, and nothing wider | Samsung Galaxy S23, Android 16 | Microsoft SwiftKey | **pass** (2026-09-22): `Teh` → suggestion `The` → field `The `; Enter withdrew the keyboard's auto-space; `* ` on the next line became a bullet (an automatic edit, so the field was written back from the core) and the first line still read `The`. Read back through that write-back, not a reopen — the probe cannot reopen a note until `F112` |
| 3 | an emoji or ZWJ sequence from the keyboard's own picker round-trips, and one backspace removes one grapheme | Samsung Galaxy S23, Android 16 | Microsoft SwiftKey | **pass** (2026-09-22): several multi-person family emojis from the picker; one backspace removed the keyboard's trailing space, the next removed the whole family in one tap, every time; a family left in line 1 survived the core's write-back (the `* ` bullet on line 2) unchanged and unsplit |
| 4 | a remote edit landing mid-composition does not restart input or lose what is being composed — **and, read back afterwards, WHERE the remote text and the composed text each landed**, since an operation computed during that window carries an offset the import has moved (the trap on the editor's page) | Samsung Galaxy S23, Android 16 | Microsoft SwiftKey | **not exercisable yet** (2026-09-22): no shell timer runs a sync pass after `Open` — the timer is `F115`'s — so the phone pushes nothing and pulls nothing while a note is open, and `second_device` (run with the account's recovery code) saw an empty account. Re-run once `F115` is on main. Two things learnt on the way, filed: the helper needs a pass before it opens a view, and finding the note by title rather than id is what a by-hand run needs |
| 5 | 1–3 under Samsung's keyboard | Samsung Galaxy S23, Android 16 | Samsung Keyboard | **pass** (2026-09-22): no word proposals on this device, so a paste from the keyboard's clipboard stood in for check 1 and entered correctly; a family emoji and one backspace, and the `* ` write-back, behaved exactly as under SwiftKey |
| 6 | 1–3 under a Japanese or Chinese IME | — | — | **not run** (2026-09-22): the maintainer chose not to install a CJK IME and accepts the risk, given 1–3 and 5 passed |

Whatever these find goes on `mobile/doc/architecture/editor.md` as a
`trap:`. If 1 or 4 fails, the fix is the reconcile's wait condition in
`open_note_editor.dart` and nowhere else.

**There is no by-hand route to a read-only note.** The probe's
`write a note` action creates a note and opens the editor on it, and
nothing on a handset passes `readOnly: true` — the trash screen that
will is `F112`'s. So the trashed-note behaviour (keyboard down, greyed
controls, "Notes in Trash cannot be edited.", Restore) is covered by
widget tests only until `F112` lands, and is not one of the six above.

## Follow-up

Each a one-line task, none of them blocking.

```yaml
an edit computed during the reconcile window carries a stale offset:
  between a remote edit reaching the core and the reconcile writing the
  field, offsets are against the older text, so a character typed then
  lands shifted by what the import inserted before it. Nothing in the
  shell can rebase it — it is handed a note, not a diff — and the fix is
  the core's: an edit that names the version it was computed against.
  Bounded (one round trip, or one composition under D2) and written up
  as a trap

the marks show no on-state:
  H1/H2/Aa draw which is on, because a line's heading is on the Note.
  B/I/U do not: under a caret the answer is the session's pending
  toggle, which never crosses the bridge, and deriving it in Dart would
  put a rule in the shell. A `mark_is_on` on the editor session is a
  core change, in F110's files — a task, not a deviation to patch here

the `#` picker is a card under the body, not at the caret:
  the frontend overlays it on the caret's rect, one frame late because
  the rect still reports the pre-keystroke caret. Inline needs no
  geometry and behaves on a phone; placing it at the caret is cosmetic
  and its own task

Restore always pops the screen:
  the frontend's snackbar Restore restores and stays, because its
  editor watches the row and becomes writable. Here `readOnly` is a
  screen parameter (V4), so staying would leave a screen that still
  refuses edits. Both Restores restore and pop

an anchor per keystroke is never released:
  by design — there is no release command, and CloseNote drops them all.
  If a long session's count ever matters, dropping superseded anchors is
  the core's to do

two sentences in shared docs went stale and were left alone:
  mobile/doc/slices/README.md still opens "Two slices", and
  mobile/doc/architecture.md still lists the editor among the screens
  that "arrive a unit at a time". Both are one-line fixes that all five
  sibling branches would make identically, so they are left for whoever
  resolves the rebase

the labels behind the chips:
  tapping a chip answers "This is not built yet." — the label screen is
  F112's, and the `#` picker is what attaches a label here
```
