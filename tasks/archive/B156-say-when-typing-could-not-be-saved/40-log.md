# B156 log

## Execution, 2026-10-07

Run under the v2.1 lead, in a worktree, on branch
`fix/B156-say-when-typing-could-not-be-saved` cut at main `37bf1931`
(the base). No device this round.

### The plan's assumptions, checked at 37bf1931

```yaml
held:
  - B152 has landed. `_typedRefused` (open_note_editor.dart:736-752)
    keeps ViewOutOfDate/NoteNotOpen in the burst and sets
    `_typedRefusedOtherwise` for any other refusal; `_burstSentAgain`
    (:969-1004) repaints a burst with that flag set, and draws nothing
    on a locked editor only where a burst is kept.
  - `_afterRefusal` (:1270-1286): anything but NoSuchNote(this) wants
    one read, NoteNotOpen a reopen. No lock on any act refusal.
  - B152's tests pin the Internal claim being turned:
    open_note_editor_test.dart "a keystroke refused Internal or
    OffsetOutOfRange is repainted" and "a burst holding a keystroke
    refused otherwise is repainted".
  - `unreadable` (:288), `_lock` (:1359), `_cannotRead`, `_inTrouble`,
    the screen's `_followTheLock` (:292) and `_sayItCannotBeRead`
    (:334), and `sayItCannotBeRead` in say_why_disabled.dart are as
    the plan describes.
  - The core's AddLabel of a label purged elsewhere answers Done, not
    NoSuchLabel (account/notes.rs `set_note_label`), so the plan's "no
    act meets the default arm's other failures today" holds for it.
did not hold:
  - The plan's read-cured list missed one refusal an act meets today:
    `NoSuchNote` naming another note. B119's test "NoSuchNote naming
    another note leaves this one open" went red under the default arm.
    The Boundaries keep `_endsWhenGone`'s outcome, so it is in the
    read-cured arm (it was read before, and is read now).
```

### Baseline

The first full `fvm flutter test` was started at the base but ran
while the new tests were being written, so it compiled them:
1595 passed, and the 4 failures were the new tests — the editor test
file did not compile (`writeRefusal` undefined) and the three new
screen tests were red ("Found 0 widgets with text 'This note could not
be saved, so it cannot be edited...'"). Every other test passed at the
base. `cairn arch check` at the base: no findings.

### Decisions inside the plan

- `_afterRefusal` takes `carriedAnAct`: `_rewind` and `_changed` did
  not note a refused act before, and the lock's sentence needs the
  lost clause for a refused undo or pin. Set only on the lock's arm,
  so the account's read-then-lock (B133) says what it said before.
- The in-flight guard is on the write lock only, in `_reconcileNow`
  after its awaits. The same guard for the other two causes is B202's.

### Mutations (step 5), each run on the file it claims and reverted

```yaml
the default arm back to a read (`_readAnswers(...) ?? refused`):
  open_note_editor_test.dart: 15 red, every test of the new group but
  the read-cured one (e.g. "a keystroke refused as a fault locks ...":
  Expected: false, Actual: <true> on acceptsEdits)
the in-flight guard removed:
  "a read in flight when a button act locks the editor neither takes
  the lock away nor draws its answer" red at the check after the
  release (line 2680, unreadable Expected: true, Actual: <false>);
  nothing else red
the sentence's write case dropped:
  note_editor_screen_test.dart: the three new screen tests red (Found
  0 widgets with text "This note could not be saved, ...")
the read-cured arms locking (all but NoAccount):
  "a keystroke refused for what a read cures is read, and the editor
  edits on" red, with 34 others (B152's and B119's read paths)
the failure logged whole (`$failure`) instead of its case:
  "the lock is logged once at severe, by its case and without the
  core's message" red; nothing else
```

Lead, review round 1: exit back, 1 finding (three doc comments in open_note_editor.dart say every refusal leads to a read), no RFC; the reviewer ran its own probes and mutations. Nit from the review: the read-cures test expects acceptsEdits true after NoteInTrash, where the real core would show the trash lock.

## Review round 1

- Finding 1, fixed: the three doc comments now say a refusal leads to
  the read or the lock `_afterRefusal` picks — `addLabel` ("after the
  read or the lock its refusal leads to"), `_picture` ("go through
  [_afterRefusal], as every act's does: a read where a read cures
  them, the lock where none does"), `_changed` ("a refusal is
  answered, after the read or the lock it leads to"). The grep the
  review used now finds nothing.
- Nit, folded in: the read-cures test sets the fake's `trashedAt` for
  the `NoteInTrash` case, as the real core would have, and expects
  the trash lock there (`trashed` true, `acceptsEdits` false) and no
  write lock (`unreadable` false, `writeRefusal` null) in every case.
- Commit amended; tip 8f63a153. `fvm dart format .` 0 changed,
  `fvm flutter analyze` no issues, `fvm flutter test` "+1755: All
  tests passed!".

Lead, review round 2: exit back, 1 finding (a 106-column doc comment in open_note_editor.dart), no RFC; the reviewer ran its own probes. The lead rewrapped the comment in agent1, amended, and rebased onto main 6107205a (clean): tip abdcf19c. Mobile gate re-run by the lead on that tip, see below.
Mobile gate on abdcf19c (lead, agent1): format 0 changed, analyze no issues, fvm flutter test +1760 passed.
Lead, review round 3: exit accept, 0 findings, no RFC; the reviewer re-checked the rewrap and rebase, not the suites (the lead ran them).
