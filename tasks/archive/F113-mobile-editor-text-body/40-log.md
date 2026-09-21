# Log

## Baseline, at `be400e5`

Every line of the executor's gate was run before the first edit, and
every one answered what the plan said it would.

```text
cd mobile && fvm flutter analyze                     No issues found!
cd mobile && fvm flutter test                        +21: All tests passed!
cd mobile && fvm dart format --output=none --set-exit-if-changed .   clean
cairn arch check 2>&1 | grep "mobile/" | wc -l       0
grep -rn "^import 'package:keepclone_core" mobile/lib | wc -l            1
grep -rn "^import 'package:keepclone_core" mobile/test mobile/tool | wc -l  0
grep -rln "revealSecret\|secretFromText" mobile/lib | wc -l              1
grep -n "appflowy\|flutter_bloc\|drift" mobile/pubspec.yaml | wc -l      0
grep -rn "\.text = " mobile/lib/notes | wc -l                            0
grep -rn "package:keepclone/notes" mobile/lib/core mobile/test/core | wc -l  0
```

Branch cut from `be400e5878568489e0c56e714d4a49817ab499a9` as
`feat/F113-mobile-editor-text-body`.

## `package:test` is not a dependency of this tree

`mobile/CLAUDE.md` says unit tests use `package:test` and widget tests
`package:flutter_test`, but `mobile/pubspec.yaml` carries only
`flutter_test`, and `pubspec.yaml` is one of the files this unit may not
touch. The input layer's tests were written against `package:test`
first and would not resolve.

They import `package:flutter_test/flutter_test.dart` instead, which
re-exports the same `test`/`group`, and which is what every test already
in this tree imports. No dependency was added.

## A repaint was being read as a keystroke, and it ate a test's refusal

Found by two failing tests rather than by reading the code, and worth
writing down because the shape recurs wherever a `ChangeNotifier` and a
`TextEditingController` are the same object.

`NoteBodyController.showRuns` repaints the marks by calling
`notifyListeners()`. The listener that maps a reported value to
operations was guarded only while a *value* was being written, so a
repaint reached it as though the platform had reported something. On a
freshly built controller the selection is `-1`, and the first repaint
therefore looked like the caret moving from nowhere to somewhere: the
editor sent a `CaretMoved` nobody made, which ends the typing undo step
— and, in the test that refuses the next edit, consumed the refusal
before the keystroke under test could meet it.

The guard now covers anything the shell does to the controller, not only
a write, and an empty delta with `baseOffset < 0` is not a caret move.
The two symptoms — a spurious `CaretMoved` and a refusal landing on the
wrong command — had one cause.

## Proving each permanent failure can fail

Each of the seven claims was checked by breaking the production line it
guards, watching the test go red, and restoring. The mutation was
applied to `mobile/lib/notes/editor/open_note_editor.dart` in every
case. Nine mutations for seven failures: the composition claim and the
anchor claim each have two halves that can break independently.

One mutation had to be rewritten. `if (anchorId == null || true)` for the
caret claim did not compile, so the test failed at load rather than at
its assertion, which proves nothing. It was replaced with the defect the
plan's D3 option D actually describes — the shell keeping the field's own
offset across a remote edit — which fails on the assertion.

```text
=== 1 the field and the core disagree and never reconverge
    mutation: _afterRefusal sets no reconcile for anything but NoteNotOpen
    test: the field ends up showing what Command.note answers
  Expected: ''
  Actual: 'x'
  Which: is not the empty string
  test/notes/editor/open_note_editor_test.dart 25:31

=== 2 an edit refused while the field already shows it
    mutation: _show updates _shown but never calls body.writeValue
    test: the refused character is taken off the field
  Expected: 'milk'
  Actual: 'milk!'
  Which: is too long with unexpected trailing characters:
  !
  test/notes/editor/open_note_editor_test.dart 41:31

=== 3 a late answer rewinds the field over newer keystrokes
    mutation: the generation guard compares against generation - 1
    test: a late answer does not rewind the field over newer keystrokes
  Expected: 'abc'
  Actual: an empty string
  Which: is missing all expected characters:
  abc
  test/notes/editor/open_note_editor_test.dart 71:31

=== 4 a session that cannot be reopened after NoteNotOpen
    mutation: every refusal becomes ReconcileReason.refused
    test: a session that is not open is reopened rather than wedging
  Expected: <2>
  Actual: <1>
  Which: is not equal
  test/notes/editor/open_note_editor_test.dart 91:23

=== 5a a composition destroyed by a remote edit
    mutation: _reconcileWhenReady no longer asks whether the body is composing
    test: a remote edit changes no value while composing is open
  Expected: 'abc'
  Actual: 'xyzabc'
  Which: differs at offset 0:
    abc
    xyzabc
    ^
  test/notes/editor/open_note_editor_test.dart 120:31

=== 5b the held reconcile is never applied once the region collapses
    mutation: an empty delta no longer calls _reconcileWhenReady
    test: the held reconcile is applied once the region collapses
  Expected: 'xyzabc'
  Actual: 'abc'
  Which: differs at offset 0:
    xyzabc
    abc
    ^
  test/notes/editor/open_note_editor_test.dart 144:31

=== 6a the caret slides under somebody else's insertion
    mutation: _show ignores the resolved caret and keeps the field's offset
    test: the caret lands where ResolveCaret says, not where it was
  Expected: <12>
  Actual: <8>
  Which: is not equal
  test/notes/editor/open_note_editor_test.dart 164:45

=== 6b no anchor is held before a remote edit can land
    mutation: _holdCaret returns without sending
    test: an anchor is held after every one of them
  Expected: <2>
  Actual: <0>
  Which: is not equal
  test/notes/editor/open_note_editor_test.dart 208:34

=== 7 a leaked session
    mutation: leave() sends CloseNote only when it is discarding
    test: leaving the screen closes the session
  Expected: <1>
  Actual: <0>
  Which: is not equal
  test/notes/editor/open_note_editor_test.dart 174:71
```

After restoring every mutation: `fvm flutter analyze` clean,
`fvm flutter test` green.

## One shared file took a line the plan did not name

`mobile/lib/main.dart`'s probe entry is `V8`, and the plan lists it. What
the plan did not name is its consequence: `cairn arch check` then reports
`app → editor` as an undeclared edge, because `may_depend_on` is written
on the slice that does the reaching. So `mobile/doc/slices/app/meta.yml`
gained one `may_depend_on` entry, with the screen as the port.

Any sibling unit whose probe entry pushes a screen will need the same
edit to the same file, so it is a rebase point the plan's "five branches
meet at rebase" paragraph does not list.

## Why the mark controls carry no on-state

The plan's screen sketch has `B I U` beside `H1 H2 Aa`, and the
frontend draws an active fill on all of them. Here the headings do and
the marks do not.

A line's heading is on the `Note` the core hands over, so it can be
drawn exactly. Whether a mark is on cannot be: over a range it is
derivable from the runs, but under a caret it is the **session's pending
toggle**, which is the session's and never crosses the bridge — there is
no command for `mark_is_on` on `core_editor.dart`, and adding one is a
change in `F110`'s files. A control that is right over a selection and
guessing under a caret is worse than one that is quiet, and deriving it
in Dart would be exactly the rule `ADR-0038` r4 keeps out of the shell.

Written up on `mobile/doc/architecture/editor.md`, where a reader who
expects the fill will look.

## Where the work ended

The Dart gate. The six composing, autocorrect, emoji, remote-edit,
second-keyboard and CJK checks need a physical handset and an APK built
from a checkout that has a core build; neither is in this worktree, and
no Rust was compiled here. They are listed unanswered in `50-result.md`
for the maintainer.

---

# After the review

The review verdict was BLOCK: three reproduced defects in
`open_note_editor.dart`, four pieces of behaviour a mutation left green,
and three smaller corrections. Everything below is that pass. The suite
went from 138 tests to 168.

## The three blockers, and the one thing they had in common

All three are the same shape — **state read at a gate, and acted on
after awaits that can change it** — which is why they are written up
together on `mobile/doc/architecture/editor.md` rather than as three
unrelated bugs.

### A remote edit was dropped, and one more keystroke hid it

`_reconcileNow` put its re-trigger *after* the try/finally. Every branch
that gives up early — the generation moved, the screen went — returns
from inside the try, so the trailing `_reconcileWhenReady()` was reached
only on the one path that had nothing left to do. With `_reconciling`
still true at every earlier trigger, nothing else could restart it
either.

The interleaving that shows it: a remote edit arrives, the note read is
withheld, one keystroke lands, its edit answers, the read is released —
the answer is discarded because the generation moved, the reconcile is
re-armed, and it is never run again. The field keeps the old text and
`pendingReconcile` stays `remote` for good.

The suite missed it because a *second* keystroke unwedges it, and "a
late answer does not rewind the field" ends in exactly the wedged state
while asserting only that nothing was rewound. That test now asserts the
end state as well.

### Trashing a note leaked its session

`_leaving` set `_closed = true` and only then awaited the trash. The
screen pops, disposes, and calls `leave()` — which saw `_closed` and
returned without sending anything. `CloseNote` was never sent.

Nothing else closes a session: the core's `trash` and `delete_forever`
do not, and `application-api.md` says there is no reaper, so the note,
its undo stack and its carets stay for the life of the process. Every
exit now goes through one `_closeSession`, and it runs *before* the flag
the pop's own `leave` reads. A second flag, `_left`, is what keeps the
discard from happening twice.

### A value was written into an open composing region

`_reconcileWhenReady` asked `body.isComposing` before two bridge round
trips, and `_show` wrote after them without asking again. A region
opening over text that does not change is invisible to every other
guard: the delta is empty, so no generation moves. The question is now
asked again immediately before the write.

## The fourth instance of that shape

Asked for by the reviewer, and found: **`open()` and `refresh()` both
write into the controller after their awaits with no check that the
screen is still there.** `open()` awaits `openNote` and then `note`
before calling `_show`; `refresh()` awaits `note` before `showRuns`.
Between those the route can pop and dispose — and `showRuns` notifies a
disposed `ChangeNotifier`, which throws, where doing nothing is the
right answer. Both now return early on `_disposed || _closed`.

The three the reviewer offered as candidates were checked and are not
instances:

```yaml
the title field:   its write is inside _show, so the composing re-check
                   added for blocker 3 already covers it — that check
                   asks both fields
the refusal path:  _afterRefusal sets a reason and calls
                   _reconcileWhenReady, which re-reads every gate it
                   needs; it writes nothing itself
NoteNotOpen:       the reopen is inside _reconcileNow, before the same
                   awaits and behind the same re-checks as any other
                   reason
```

## Where a value alone is ambiguous, the caret settles it

Two of the smaller items turned out to be one finding. A reported value
does not say which of two identical characters was typed (`aaa` ->
`aaaa` reads as an insertion at 3 whichever `a` was made), and it does
not say whether a one-character removal was a backspace or a forward
delete — both leave the caret at the delta's start.

Both are answerable, and neither needs a key event:

```yaml
which character:  the collapsed caret in the NEW value. The insertion
                  started at caret - inserted.length when rebuilding
                  from there gives the reported text exactly; otherwise
                  the spanning diff stands. The same from the caret
                  forward for a deletion
which removal:    the collapsed caret in the OLD value, which
                  _shownSelection already holds. A range after it is a
                  forward delete, a range before it a backspace; an
                  unknown earlier caret reads as a backspace, which is
                  what a soft keyboard sends
```

So item 10 did **not** have to be left. `Operation.deleteForward` is
sent when the deleted range was after the caret, and the plan's note
that only a backspace takes back an automatic marker edit is what makes
the distinction worth drawing rather than collapsing.

## `bodyOperations` takes a line's start

`int baseScalars = 0`, added to every `at`, `end` and `caret` it emits.
The reviewer is right that F114's per-line field could not otherwise
place its operations in the body's offsets without a second conversion
beside the first — which is exactly the two-mappings-that-disagree
failure the pure layer exists to prevent. The default keeps this unit's
behaviour unchanged.

## Proving the new tests can fail

Ten mutations, each on the production line its test guards, each red on
an assertion rather than at load.

```text
=== B1 the re-trigger moved back below the try/finally
--- a remote edit lands after ONE keystroke, and nothing is owed
  Expected: 'xyzabcd'
  Actual: 'abcd'
  Which: differs at offset 0:
    xyzabcd
    abcd
    ^
  test/notes/editor/open_note_editor_test.dart 238:33

=== B2 _leaving sets _closed instead of closing the session
--- trashing the note closes it, and the pop does not close it again
  Expected: <1>
  Actual: <0>
  Which: is not equal
  test/notes/editor/open_note_editor_test.dart 280:30

=== B3 the composing re-check after the awaits removed
--- a region opening while the note is being read holds the write
  Expected: 'ab'
  Actual: 'xyzab'
  Which: differs at offset 0:
    ab
    xyzab
    ^
  test/notes/editor/open_note_editor_test.dart 353:31

=== 4 the operations of one value sent reversed
--- a correction is the delete and then the insert
  Expected: [Operation.deleteText(at: 1, end: 3), Operation.insertText(at: 1, text: he)]
  Actual: [Operation.insertText(at: 1, text: he), Operation.deleteText(at: 1, end: 3)]
  Which: at [<0>] is <Operation.insertText(at: 1, text: he)>
  which does not equal <Operation.deleteText(at: 1, end: 3)>
  test/notes/editor/open_note_editor_test.dart 376:27

=== 5 caretCollapsedAtStart drops the `== delta.start`
--- a caret nowhere near the change is a range delete
  Expected: <Operation.deleteText(at: 3, end: 4)>
  Actual: <Operation.backspace(caret: 4)>
  Which: is not equal
  test/notes/editor/open_note_editor_test.dart 438:9

=== 6 HoldCaret sends raw UTF-16 units
--- the caret held is counted in scalars, not in units
  Expected: <3>
  Actual: <5>
  Which: is not equal
  test/notes/editor/open_note_editor_test.dart 452:7

=== 7 a caret is resolved although no anchor ever answered
--- a remote edit arriving before the anchor does keeps the raw offset
  Expected: <8>
  Actual: <12>
  Which: is not equal
  test/notes/editor/open_note_editor_test.dart 474:47

=== 8 the caret does not settle an ambiguous delta
--- a repeated character is placed where the caret says
  Expected: <1>
  Actual: <3>
  Which: is not equal
  test/notes/editor/input/text_delta_test.dart 127:26

=== 9 baseScalars ignored
--- a line's start moves an insert into the body's offsets
  Expected: [Operation.insertText(at: 13, text: k)]
  Actual: [Operation.insertText(at: 3, text: k)]
  Which: at [<0>] is <Operation.insertText(at: 3, text: k)>
  which does not equal <Operation.insertText(at: 13, text: k)>
  test/notes/editor/input/body_operations_test.dart 149:9

=== 10 a forward delete sent as a backspace
--- the caret staying where the deletion began is a forward delete
  Expected: [Operation.deleteForward(caret: 1)]
  Actual: [Operation.backspace(caret: 2)]
  Which: at [<0>] is <Operation.backspace(caret: 2)>
  which does not equal <Operation.deleteForward(caret: 1)>
  test/notes/editor/input/body_operations_test.dart 199:9
```

## A test that failed for the right reason, and taught something else

The anchor test (item 7) failed on its first run with the caret at 12
rather than 8 — a resolved caret, although every `HoldCaret` was being
withheld. Two things were wrong, and the second was the one worth
recording.

First, withholding was switched on *after* `open()`, and `open()`'s own
`_show` holds a caret; that anchor had already answered. Second, and the
reason the diagnosis took two rounds: the edit meant to move the
withholding earlier **silently did not apply**. The patch script matched
a literal that `dart format` had since reflowed onto different lines,
and a `str.replace` that matches nothing changes nothing and reports
nothing — so two runs were spent debugging production code that was
never wrong. Every later patch in this pass asserts its anchor is
present before writing.

The behaviour itself is now pinned: with no anchor answered, the field
keeps the offset it is drawing and the caret slides, which is what the
first moments of a freshly opened note actually do. It is on the doc
page beside the anchor rule.

## The window nothing in the shell can close

Holding the reconcile (D2) has a cost the plan did not state, and it is
not that the field looks stale. Between a remote edit reaching the core
and the reconcile writing the field, the shell computes offsets against
the older text — so a character typed in that window lands shifted by
whatever the other device inserted before it: the person means
`oat Oat !milk`, the core is told `at: 4`, and the note reads
`oat !Oat milk`.

Rebasing it in Dart would need to know what the import inserted, and the
shell is handed a note rather than a diff. The window is one round trip
in the ordinary case and one composition under D2. The fix is the
core's — an edit naming the version it was computed against. Written up
as a `trap:` on the editor's page, because the next reader would
otherwise assume the anchor covers it: it does not, since an anchor says
where a caret goes after an import, not what an operation computed
before one should become.

## Rebase

`main` had moved to `be482b7` (T024, core-only, sharing no file with
this branch). `git rebase --onto be482b7 be400e5` applied with no
conflict, and the three working commits were squashed back to one. The
pre-fix tip was `1b6a2f4`; the branch is `c1af3be` on `be482b7`.

The commit body gained the caret-settles-ambiguity and
closes-the-session-once claims, and dropped the "11-17 ms" figure, which
is T024's to state now that it has landed.
