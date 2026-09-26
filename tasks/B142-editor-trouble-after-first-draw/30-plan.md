# Plan — B142

Executes after `B132` lands. Before the first edit, re-read `B132`'s
diff of `open_note_editor.dart` and `note_editor_screen.dart`; the line
numbers below are at e185e52.

## Analysis

What a failure that is not a `CoreRefused` does after the first draw,
per ask of the editor's (all in `open_note_editor.dart` unless named):

```yaml
keystroke / caret move (Edit):   566-583 -> _afterFailure 971-978:
                                 _trouble, notify. acceptsEdits (236)
                                 ignores it: edits go on, nothing said
caret hold (HoldCaret):          644-650 -> _afterFailure: the same
reconcile (OpenNote, Note,
  ResolveCaret):                 744-748: _trouble, notify
refresh (a mark's, a meta
  write's, a picture's repaint): 1519-1541: escapes to the caller
readAgain (more sheet heading):  1504-1513: escapes; editor_bottom_bar
                                 .dart:213 never opens the sheet
labelsOnFile (`#` picker):       1477-1483: escapes; the screen's
                                 _askingForLabels (327-333) stays true
_operation (checklist, marks,
  headings), _rewind (undo,
  redo), _changed (pin, archive,
  colour, labels, restore):      catch CoreRefused only: escape to the
                                 screen's unawaited calls, uncaught
picture attach / remove:         1614-1646 escapes to attach_pictures
                                 .dart:54-57 / note_pictures.dart:104-
                                 110: logged severe, the picture's
                                 sentence said, edits go on
leave's CloseNote / trash,
  trashIt, deleteForever:        _asked 392-399 catches CoreRefused
                                 only: leave() throws, the screen's
                                 _leave (199-215) never pops (a second
                                 back does); out of scope, a finding
before the first draw (open):    273-290 -> _CouldNotOpen, Try again:
                                 drawn, unchanged
```

`CoreUnavailable` after the draw is `Stopped` in practice: the actor's
thread is gone, every later command answers the same, nothing in the
shell calls `start()` again (`B047`). `CoreAnsweredOtherwise` is a
shell and core out of step: the same command answers the same way
every time. Neither is cured by asking again, which is the property
`B133`'s lock rests on.

The lock `B133` built (`editor.md`, "A read no second read cures locks
the editor"): `_readRefusal` set by `_cannotRead` (1043-1056), which
clears the owed reconcile, puts every field back with no region, logs
once, notifies; `unreadable` (230) read by `acceptsEdits`, by
`_reconcileWhenReady` (699-709) and by the screen; `_changed` (1679)
writes nothing while it is set; only `_show` (790-809) clears it. The
screen's `_followTheLock` (272-284) says it once after the draw, and
`_sayWhyLocked`, `_onDisabledTap`, the note's `Listener` (629-639),
`_trash` and `_openLabels` say it again; `_sayItCannotBeRead` (286-295)
says nothing when `readRefusal` is null.

## Implementation Strategy

One lock, two causes. A failure of the editor's own ask that is not a
refusal, after the draw, lands where a refusal no read cures lands.

```text
SD  a keystroke after the actor died (decided)

person   field     OpenNoteEditor               core (Stopped)
  | 'x' ──▶ _bodyReported ── Edit ─────────────▶
  |                         HoldCaret ─────────▶
  |                  ◀── CoreUnavailable (Edit)
  |                  act lost; trouble kept; lock:
  |                  no reconcile, fields put back,
  |                  logged once, notify
  |                  ◀── CoreUnavailable (HoldCaret): already locked
  | ◀── "The app could not reach its own core, so this note
  |      cannot be edited. What you typed last could not be kept."
  | tap ──▶ the same sentence again; back pops as it does on B133's lock
```

The decided behaviour per class:

| ask that failed (not a refusal) | today | decided |
| --- | --- | --- |
| keystroke, caret move (`Edit`) | kept, drawn nowhere | lock, say; act lost unless a caret move |
| the reconcile's reads | kept, drawn nowhere | lock, say |
| `refresh`, `readAgain`, `labelsOnFile` | escapes; more sheet and `#` picker dead | lock, say; `readAgain` null, `labelsOnFile` empty |
| `_operation`, `_rewind`, `_changed` | escapes, uncaught | lock, say, act lost; nothing escapes |
| caret hold | kept, drawn nowhere | logged once at warning; no lock, nothing said |
| picture attach / remove | picture's sentence, severe | unchanged (the next act locks) |
| leave, trashIt, deleteForever | throws; back does nothing once | unchanged here; finding |
| before the first draw | "could not be opened", Try again | unchanged |

**Defaults, each open to veto** (the alternative in one line):

1. Lock and say, for every class marked so. Alt: say once in a
   snackbar and keep taking edits — every later keystroke then goes to
   a core that is gone.
2. `B133`'s `unreadable` becomes the one lock predicate, true while a
   refusal **or** trouble holds it; `readRefusal` and `trouble` stay
   the two causes, and only `_show` clears either. Alt: a new `locked`
   getter (or a sealed lock value) replacing `unreadable` across both
   files.
3. The sentence: "The app could not reach its own core, so this note
   cannot be edited.", with `B119`'s "What you typed last could not be
   kept." when an act failed since the last draw. A refusal's sentence
   wins where both are set. Alt: `B133`'s "This note could not be
   read, so it cannot be edited." for both causes.
4. No Try again after the draw: back is the way out, reopening the note
   is the retry (and before the draw it has its Try again). Alt: a
   snackbar action that reads the note — it cures nothing while the
   actor is `Stopped`.
5. A caret hold's failure alone: logged once at warning, nothing
   locked. It carries nothing written, and a core that is gone fails
   the `Edit` sent just before it. Alt: lock on it like the rest.
6. Pictures unchanged: their own sentence already says it, per picture,
   and `B132` owns that path. Alt: route them to the lock too, and the
   picture's sentence and the lock's compete for the one snackbar.
7. The button acts are in scope: the same failure and the same silence
   the person meets, one catch each. Alt: keep this task to the three
   `_trouble` writers and file the uncaught button throws apart.
8. `_changed` under a trouble lock writes nothing and answers null;
   one whose own write fails locks and answers null. Its doc says null
   is "written, or locked meanwhile — the lock says why". Alt: rethrow,
   which brings back the uncaught throw at every unawaited caller.
9. A lock by trouble is logged once at severe, with the error (its
   `toString` names cases and the binding's message, never note text).
   Alt: warning by the error's type, as `B133` logs a refusal.

No fork without an obvious default was found; nothing here is sent to
the maintainer as undecided.

Rejected on the way:

- **A banner that stays until a read answers** (the task's first (c)).
  After the draw nothing asks for a read on a locked note, so it would
  never go; with a retry it is default 4's alternative.
- **Lock only on `CoreUnavailable`, say once on
  `CoreAnsweredOtherwise`.** Two behaviours for one silence; an out of
  step shell answers every later command of that kind the same way.
- **A timeout for a command that never answers.** Nothing fails there;
  it is the actor's liveness, `B047`/`T052`, and `B133`'s rule is no
  timer in the editor.

## Files to Modify

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  unreadable: true while readRefusal or trouble is set; doc names both
  trouble: doc in place of "drawn nowhere yet" — what sets it after the
    draw, that it locks, that _show clears it
  the lock's routine shared by both causes (_cannotRead's body: owed
    reconcile cleared, fields put back when open and not closed,
    notify), each cause logging once on its own terms
  _afterFailure: a non-refusal locks; a failed act (not a caret move)
    marks the act lost, as _actRefused does for a refusal
  _holdFailed: a non-refusal logged once at warning, nothing else
  _reconcileNow: its `on Object` arm locks
  _operation, _rewind, _changed: a non-refusal locks, marks the act
    lost, and does not escape
  refresh, readAgain, labelsOnFile: a non-refusal locks and does not
    escape (readAgain null, labelsOnFile empty)
  _changed: writes nothing while unreadable, whatever the cause
  _show: clears trouble with readRefusal
mobile/lib/notes/editor/note_editor_screen.dart:
  _sayItCannotBeRead: says the trouble sentence when there is no
    refusal; everything that reads unreadable follows unchanged
mobile/lib/notes/editor/widgets/say_why_disabled.dart:
  sayItCannotBeRead: the refusal may be absent (the core did not
    answer), which picks the core's sentence; doc says so
mobile/test/notes/editor/open_note_editor_test.dart:
  _Core: from a point on, answers commands (all, or of chosen kinds)
    with a thrown CoreUnavailable(stopped), as the bridge's typed call
    meets it; the group below
mobile/test/notes/editor/note_editor_screen_test.dart:
  _Note: the same knob; the group below
mobile/doc/architecture/editor.md:
  "A read no second read cures locks the editor": the second cause
    (heading and body), which asks lock and which do not, the sentence;
    the trap's binds unchanged
mobile/doc/slices/editor/editor.md:
  the lock sentence (line 53) names the core not answering
```

## Task Checklist

1. Rebase on `main` with `B132` landed; re-read its diff of the two
   editor files; baseline `fvm flutter test`, note the count.
2. The fakes' knob in both test files; existing tests green on it.
3. The tests below; see each "fails at base" red before the change.
4. `open_note_editor.dart`: the predicate, the shared lock routine,
   each arm of the table, `_show`, the docs of `trouble`,
   `unreadable`, `_changed`.
5. `say_why_disabled.dart` and the screen's `_sayItCannotBeRead`.
6. Docs: `editor.md` section, slice page.
7. `grep` the diff for leftovers: "drawn nowhere", a catch of
   `CoreRefused` alone in the arms the table changes.
8. Gate; `50-result.md` with the findings below carried.

### Tests (claims; the mechanism is the executor's)

```yaml
open_note_editor_test (unit, _Core):
  a keystroke whose Edit fails CoreUnavailable after the draw:  # fails at base
    acceptsEdits false, trouble is that error, refusedAnAct true, the
    field back to what the note held with no region; the next
    keystroke sends no Edit
  a caret move whose Edit fails: locks, refusedAnAct false
  a reconcile (another device's NoteChanged) whose Note read fails,
    and one answered otherwise: locks; no read is asked after it
                                                                # fails at base
  a mark, a checklist operation, an undo and a pin whose command
    fails: the returned future completes without error; locks; act
    lost                                                        # fails at base
  refresh, readAgain, labelsOnFile failing: no error; readAgain null,
    labelsOnFile empty; locks                                   # fails at base
  a HoldCaret failing CoreUnavailable while edits answer: not
    locked, trouble null, logged once at warning however many fail
  a lock by trouble logs once at severe, however many failures follow
  a lock by trouble sends nothing more: no reconcile after a remote
    NoteChanged, no SetColour from setColour
  open() failing, then open() answering: acceptsEdits true
  a picture that went on is not answered as failed because the read
    after it did not answer (only while B132's _picture still repaints)
note_editor_screen_test (widget, _Note):
  a drawn note, the core stops, a character typed: the sentence with
    "What you typed last could not be kept." once; body read-only;
    focus gone; the strip closed                                # fails at base
  a remote edit raised with the core stopped: the sentence without
    the second clause; read-only                                # fails at base
  Pin tapped with the core stopped: the sentence with the clause; no
    uncaught error reaches the test                             # fails at base
  a tap on the locked note and on a greyed pill says it again
  a hold failing alone: nothing said, the body still edits
  "a note that could not be read" and B133's lock group: unchanged,
    unedited
```

## Boundaries

- **No core change**, and `mobile/lib/core/` untouched: the seam's
  throws are what they are. No timer, no retry, no `start()` from the
  editor (`B047`'s).
- **`B133`'s lock is reused, not copied:** one predicate read by
  `acceptsEdits`, the reconcile gate, `_changed` and the screen; one
  routine that puts the fields back; one screen follower
  (`_followTheLock`); one sentence function. No second flag in
  `acceptsEdits`, no second listener. `_readRefused`, `_holdRefused`,
  `_afterRefusal` and the refusals' sentences are unchanged.
- **`U015`'s ground untouched:** nothing in `mobile/lib/sync/`, nothing
  reported to the sync status or `StatusPresence`; the lock is the
  editor's.
- **`B132`'s ground untouched:** `leave()`, `_closeSession`, `_asked`,
  `_leaving`, `_readHoldsNothing`, `_picture`'s gates and throws,
  `holdLeaveFor`, `note_pictures.dart`, `attach_pictures.dart`,
  `AppBar.bottom`.
- The screen's own sentences stay: `_label`'s `_coreIsGone` for a
  label create, `_trash`'s trash-window sentence. The label sheet over
  the screen's client is `B139`'s; Delete before the first read is
  `B140`'s.
- `mobile/test/support/fake_core_client.dart` untouched (`T063`'s); the
  knob lives in the two test files.
- `frontend/` is read, never edited. No new dependency.

## Definition of done

```sh
cd mobile && fvm dart format .      # 0 changed
cd mobile && fvm flutter analyze    # No issues found!
cd mobile && fvm flutter test       # all green, the new tests named
grep -n "drawn nowhere" mobile/lib/notes/editor/open_note_editor.dart          # nothing
grep -n "Timer\|Duration" mobile/lib/notes/editor/open_note_editor.dart         # nothing
git diff --stat <base> -- core/ mobile/packages/ mobile/lib/core/ mobile/lib/sync/ mobile/test/support/ frontend/   # empty
git diff --stat <base> -- mobile/lib/notes/editor/note_pictures.dart mobile/lib/notes/pictures/   # empty
cairn arch check                    # the baseline's findings, no new one
```

`<base>` is the `main` commit the branch starts from, `B132` in it.

**No emulator step.** A failure after the draw needs the actor's thread
to die under an open note, which nothing on a device provokes on
demand; the widget tests drive the screen through the fake core, which
throws what the bridge's typed calls throw. Say so in `50-result.md`.

## Risks

- **A stale trouble from a failed first read would lock a note that
  opened on Try again.** `_show` clears it; the existing "is read again
  by Try again, and then edits" test and the unit claim above show it.
- **One command kind answered otherwise locks an editor whose other
  commands work.** Accepted: that is a shell and a core out of step, a
  build defect, and saying it beats dropping keystrokes unsaid.
- **The lock's sentence and a picture's compete** when a pick is out as
  the core goes: after `B132` the rest of the pick is not taken and not
  said, but the picture that met the failure still says its own, last.
  A tap says the lock's again.
- **The act-lost clause is said for a pin or a mark** ("What you typed
  last"), as `B133` already says it for any act.
- **A test that relied on trouble after the draw keeping edits** would
  turn red; none was found (`grep "\.trouble"` in `mobile/test/`).

## Findings to file (not this task)

- **A core that stops blocks the first back**: `_asked` catches only
  `CoreRefused`, so `leave()` throws at `CloseNote`, `_leave` never
  pops and nothing is said; a second back pops (`_left`). The same for
  the more sheet's Delete (`trashIt`), Delete forever and Restore
  (`_leave(restoring: true)`). After `B132`, which rewrites `leave()`.
- **"The app could not reach its own core. Try again." is written six
  times** (`sync_words.dart:249` and private constants in
  `trash_actions.dart`, `notes_list_screen.dart`,
  `label_sheet_actions.dart`, `labels_screen.dart`,
  `note_editor_screen.dart`); this task adds a seventh wording of the
  same fact. For `T063`, which gathers shared sentences.
