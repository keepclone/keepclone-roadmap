# B156 plan

Prepared 2026-09-27 at main `8c044ab8`. **Fully prepared; nothing held.**
The lock was the open question; it is taken as the default (veto 1),
because `B133` and `B142` already lock on the two other causes no retry
cures and the Goal already says the editor stops taking what the core
will refuse. Mobile only; no message, binding or core change.

**Starts after `B152` lands** (`depends_on`): both change
`_afterRefusal`, and `B152`'s test list pins an `Internal` keystroke
refusal as "repainted as today", which this task turns into the lock.

## Analysis

### What the core does with a write it cannot store

```yaml
core/crates/keepclone-core/src/account/notes.rs:
  390-414 edit_note: run_on_session (405) applies the operation to the
          session's document; engine.write_note (412) stores it. An Err
          from the write returns with the session already moved
  297-302 note: an open note answers its session's document
  344-348 close_note: open_notes.remove first; the engine seals the row
core/crates/keepclone-sync/src/engine.rs:
  1227-1231 merge_edit: a pending import -> DocumentError::Refused
core/crates/keepclone-core/src/application.rs:
  783-797 refusal: -> Failure::Internal for a storage fault, the B050
          refusal, a record that will not decode, and the rest
```

Meta writes (pin, archive, colour, labels, restore) are written through
the open session too (`application-api.md`, "A note in the trash takes
no write but its two ways out"), and undo and redo go through
`edit_note`: the same divergence, the same answer.

### What the shell does today

```yaml
mobile/lib/notes/editor/open_note_editor.dart (8c044ab8):
  650-665   _sendEdit: onError -> _actRefused, _afterFailure
  1070-1076 _afterFailure: CoreRefused -> _afterRefusal, else _inTrouble
  1083-1098 _afterRefusal: NoSuchNote(this) -> gone; NoteNotOpen ->
            notOpen; everything else -> refused: one read
  810-857   _reconcileNow: the read answers the session -> _show: the
            field keeps the unstored text; _refusedAnAct cleared
  1681-1706 _operation, 1756-1794 _picture (not for the three
            wrote-nothing refusals), 1811-1831 _rewind, 1838-1852
            _changed: each ends a refusal in _afterRefusal
  249       unreadable: _readRefusal != null || _trouble != null
  1141-1177 _cannotRead, _inTrouble, _lock: the two causes of the lock
mobile/lib/notes/editor/note_editor_screen.dart:
  280-291 _followTheLock, 312-318 _sayItCannotBeRead: said once when
          `unreadable` turns true, again on a tap
mobile/lib/notes/editor/widgets/say_why_disabled.dart:
  sayItCannotBeRead / _cannotBeReadSentence: signed out, could not be
  read, could not reach its own core; + "What you typed last could not
  be kept." when refusedAnAct
```

```text
SD  today: a keystroke the core cannot store

 person        shell (field "milk")                    core
  "!" ──▶ field "milk!"  Edit(v, Insert 4 "!") ───────▶ session "milk!"
                                                        write_note: Err
                ◀── Refused{Internal} ─────────────────  row "milk"
          _afterRefusal: read
          Note ─────────────────────────────────────────▶ session "milk!"
          _show: field "milk!", _refusedAnAct := false
  "?" ──▶ Edit ─────────────────────────────────────────▶ refused again
          (sticky cause) ... every keystroke the same, nothing said
  back ─▶ CloseNote ────────────────────────────────────▶ session dropped
 the note reads "milk"; "!?" is gone
```

### Every refusal an act can meet, after B133, B142, B152 and this task

An act is anything but a read and a caret hold: a keystroke's or caret
move's `Edit` (`_sendEdit`), a button's (`_operation`), a picture's
(`_picture`), `Undo`/`Redo` (`_rewind`), a meta write (`_changed`).
Reads (`_readRefused`, `B133`) and holds (`_holdRefused`) are unchanged.

| Refusal | Reached by an act when | Field shows | Said | Locks | Owner |
|---|---|---|---|---|---|
| `NoSuchNote` (this note) | purged elsewhere | screen closes | "This note was deleted forever." (+ lost clause) | closes | `B119` |
| `NoteInTrash` | a pulled trash raced the act | the note, from the read | "This note was moved to Trash." with Restore | yes, the trash lock | trash lock (existing) |
| `NoteNotOpen` | a `Start`, a close under the editor | unmoved: the burst, resent; moved: the note | moved: "This note changed while you typed. ..." with Copy | no | `B152` |
| `ViewOutOfDate`, typed text | a retired or pruned view | as above | as above | no | `B152` |
| `ViewOutOfDate`, line-indexed act | a change the tap did not see | the note, from the read | nothing | no | unchanged; `T044` |
| `OffsetOutOfRange`, `NoSuchLine`, `NoSuchGap` | the shell counted wrong | the note, from the read | nothing | no | unchanged |
| `PictureTooLarge`, `PictureTooManyPixels`, `PictureUnreadable` | a picture's attach | unchanged, nothing read | the pick's sentence | no | unchanged |
| `NoAccount`, `AccountNotOpen`, `SignedOut` | the account closed under the note | kept (the read is refused) | "This device is no longer signed in, ..." (+ lost clause) | yes, after one read | `B133` |
| a failure that is not a refusal | the core stopped, or answered otherwise | kept | "The app could not reach its own core, ..." (+ lost clause) | yes | `B142` |
| **`Internal`** | a storage fault, `B050`'s refusal, an undecodable record | **today: the session's text, read back; after: kept as it stands** | **today: nothing; after: "This note could not be saved, so it cannot be edited." (+ lost clause)** | **today no; after yes, no read** | **B156** |
| **any other** (`Offline`, `AccountFull`, `NoSuchLabel`, ... and a variant added later) | none today | kept | as `Internal` | yes | **B156**, by the default arm |

"(+ lost clause)" is "What you typed last could not be kept." when an
act other than a caret move was refused since the last draw
(`refusedAnAct`). Nothing falls between the four tasks: the default arm
is this task's.

## Implementation Strategy

### Phase 1 - a refused write locks the editor (mobile)

`_afterRefusal` decides by the failure, in one exhaustive switch:

- **a read cures it** - `NoteNotOpen`, `ViewOutOfDate`,
  `OffsetOutOfRange`, `NoSuchLine`, `NoSuchGap`, `NoteInTrash`: today's
  reconcile (and `B152`'s resend for the first two), unchanged;
- **the account's** - `NoAccount`, `AccountNotOpen`, `SignedOut`: one
  read, as today; `B133` locks on its refusal with the signed-out
  sentence (its tests pass unedited);
- **anything else**: the write lock. No read is asked: the read answers
  the session, which is the text the fields already show, so it would
  only clear `refusedAnAct` and ask a question with no new answer.

The write lock is a **third cause of the one lock**: a refusal kept
beside `readRefusal` and `trouble` (the executor names it; a public
getter for the screen), read by `unreadable`, set through `_lock()`,
cleared by `_show` alone, logged once at severe by the failure's case
(its `runtimeType`, never its message, which is the core's and may
name a record). Everything that already reads `unreadable` -
`acceptsEdits`, the reconcile gate, `_changed`'s early return,
`_takesPictures`, the screen - follows without a second gate.

**A reconcile read already in flight when the lock lands must not take
it away.** `_reconcileNow` awaits `OpenNote`/`Note`/`ResolveCaret`; a
button act (`_operation`, `_changed`, `_picture`) can be sent and
refused in that window, and today's `_show` would clear the lock and
draw the session's text as kept. Claimed and tested; the mechanism is
the executor's.

```text
SD  after phase 1

 person        shell (field "milk")                    core
  "!" ──▶ field "milk!"  Edit(v, Insert 4 "!") ───────▶ session "milk!"
                ◀── Refused{Internal} ─────────────────  row "milk"
          _afterRefusal: not a read's, not the account's
          write lock: acceptsEdits false, fields kept, no region,
          nothing read, severe once
  screen: "This note could not be saved, so it cannot be edited.
           What you typed last could not be kept."
  "?" ──▶ (read-only field; nothing sent)
  back ─▶ CloseNote; opening the note again is the retry
```

Rejected on the way:

- **Branch on `Failure_Internal` by name.** `application-api.md` says a
  shell does not branch on `Internal`; the default arm reaches the same
  refusals and a variant added later without a new arm, as `B133`'s
  read path does.
- **A failure of its own in the core** (`NotStored`). Lets the
  sentence be specific, changes nothing the person sees here, and is a
  message and bindings change while `B084` holds the slot and `B111`
  waits on it.
- **Say it and keep taking keystrokes.** Right for a transient fault (a
  later write stores the session whole), wrong for a sticky one
  (`B050`/`B157`): every keystroke after it lost behind a sentence
  already dismissed. The shell cannot tell the two apart.
- **Close and reopen the session, repaint from the row, offer Copy**
  (`B152`'s option C shape). Would cure a stale pre-reset session, but
  that cure is `B157`'s in the core; for a storage fault the next write
  fails again and needs the lock anyway; and a session reset decided by
  the shell on a refusal is a recovery rule in the shell (P001).
- **Read once, then lock.** The read answers the session, the text the
  field shows: a round trip for nothing, and it clears `refusedAnAct`,
  losing the sentence's second half.

### Phase 2 - the sentence (mobile)

`sayItCannotBeRead` learns the write lock: "This note could not be
saved, so it cannot be edited." with the lost clause where
`refusedAnAct`. The signed-out sentence still wins for the account's
refusals (not reached through this lock), and a read refusal's sentence
wins over the write lock's where both are set (they cannot both be:
the lock stops the reads). The screen's `_followTheLock` and
`_sayItCannotBeRead` say it once and again on a tap, unchanged in
shape; `_couldNotOpen` is untouched (no act is taken before the first
draw).

### Phase 3 - docs (mobile)

`mobile/doc/architecture/editor.md`:
- "A read no second read cures, or a core that does not answer, locks
  the editor": the "a refused act" row says which refusals read, which
  the account's lead to, and that any other locks with no read; a
  paragraph for the third cause (the session keeps what the core would
  not store, so a read would show it as kept; no read; severe once; the
  in-flight read does not clear it); the screen paragraph gains the
  sentence. The heading may widen to name the refused write; its
  anchor is linked from `mobile/doc/slices/editor/editor.md:53-54`,
  which follows.
- "No keystroke waits for the core": the `refused` row stays true for
  the refusals that still read; a clause that a write the core would
  not store locks instead, if `B152` has not already rewritten it.

`mobile/doc/slices/editor/editor.md`: the lock sentence names the third
cause.

## Files to Modify

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  _afterRefusal's switch; the third cause (field, getter, docs of
  unreadable/acceptsEdits/refusedAnAct/_lock); the in-flight read guard
  in _reconcileNow; the setter logged once at severe
mobile/lib/notes/editor/widgets/say_why_disabled.dart:
  the write lock's sentence
mobile/lib/notes/editor/note_editor_screen.dart:
  hands the write lock to sayItCannotBeRead; _followTheLock's doc
mobile/test/notes/editor/open_note_editor_test.dart:
  a group (name in the done gate); B152's "Internal keystroke repaints"
  claim turned into the lock
mobile/test/notes/editor/note_editor_screen_test.dart:
  a group for the sentence; its _Note fake refuses an Edit as it needs
mobile/doc/architecture/editor.md, mobile/doc/slices/editor/editor.md:
  Phase 3
```

## Task Checklist

1. Baseline at the base (main after `B152`): the done gate, recorded in
   `40-log.md`, with the base's sha.
2. Tests first, red at the base. Each claims:
   - a keystroke's `Edit` refused `Internal` locks the editor: no
     further `Edit` and no `Note` is sent, the body shows what was
     typed, `refusedAnAct` is true, the region is cleared;
   - the same in the title and in a checklist row;
   - a mark, a checklist operation, an undo, a pin and a picture's
     attach refused `Internal` lock it too, and none throws (the
     picture's refusal is still answered to the pick);
   - a caret move refused `Internal` locks without the act lost;
   - a keystroke in flight behind the refused one that the core then
     takes, or refuses too, leaves the lock as it is and sends nothing
     more;
   - a reconcile read in flight when a button act's refusal locks does
     not take the lock away, nor draw its answer;
   - a refusal the default arm reaches that is not `Internal` (e.g.
     `Offline`) locks the same;
   - `ViewOutOfDate`, `NoteNotOpen`, `OffsetOutOfRange` and `NoteInTrash`
     refusals of a keystroke still read once and do not lock; `NoAccount`
     still reads once and then locks with `readRefusal` set (`B133`'s
     test, unedited);
   - `B152`'s resend refused `Internal` locks, and nothing is sent again;
   - the screen: the sentence with the lost clause once when it locks,
     again on a tap on the note and on a greyed control; without the
     clause after a refused caret move;
   - the lock is logged once at severe, and the log line does not carry
     the refusal's message.
3. Phase 1.
4. Phase 2.
5. Show each claim red under a mutation (the switch's default arm back
   to a read; the in-flight guard removed; the sentence's write case
   dropped), recorded in `40-log.md`.
6. Phase 3.
7. The done gate.

## Boundaries

- **Nothing under `core/`, `mobile/packages/`, `mobile/lib/core/`,
  `mobile/lib/sync/`, `frontend/`.** No message, binding or core-doc
  change: `Internal` stays the core's answer, and `B084` holds the
  message slot. `sync.md`'s "A local edit's import never waits" stays as
  it is.
- **No arm names `Failure_Internal`** in `open_note_editor.dart`: the
  lock is the default arm of an exhaustive switch.
- **The read-cured arms, the account's arms and `_endsWhenGone`
  (`B119`) are unchanged in outcome.** `B152`'s resend path is not
  touched beyond what a lock on its resend needs.
- **`_readRefused`, `_holdRefused`, `_holdInTrouble`, `_inTrouble` and
  `_cannotRead` keep their behaviour**; `_lock()` stays the one place
  the lock's effects are applied.
- **`ReconcileReason` keeps its four values.** The write lock is not a
  reconcile.
- **The fields are not written under the lock** (`B142`'s call): what
  they show stays selectable; no Copy action, no clipboard.
- **The ways out (`leave`, `trashIt`, `deleteForever`) are untouched**
  (`B153`); `refresh()` after a locking act in `_styled` stays (`B142`'s
  finding `styled_reads_after_a_locking_act`).
- **The `#` picker's `_label` and `_pickerRefused`**
  (`note_editor_screen.dart`) are not touched: `B084` is in that code;
  an `AddLabel` refused `Internal` locks through `_changed` and the
  picker still says its own sentence after it, as a picture's pick does
  under `B142`.
- **The public names `unreadable`, `readRefusal`, `trouble`,
  `refusedAnAct` stay** (the screen and the tests read them).
- No `Timer`, delay or count.

## Definition of done

```sh
cd mobile && fvm dart format .        # Formatted N files (0 changed)
cd mobile && fvm flutter analyze      # No issues found!
cd mobile && fvm flutter test         # All tests passed (base + the new groups)
cairn arch check                      # the same findings as the baseline
git diff --stat <base> -- core/ mobile/packages/ mobile/lib/core/ \
  mobile/lib/sync/ frontend/          # empty
grep -n "Failure_Internal" mobile/lib/notes/editor/open_note_editor.dart
                                      # nothing
grep -n "could not be saved, so it cannot be edited" \
  mobile/lib/notes/editor/widgets/say_why_disabled.dart   # one line
grep -n "group('a write the core will not store locks the editor" \
  mobile/test/notes/editor/open_note_editor_test.dart     # one line
grep -n "group('a note the core could not save locks in place" \
  mobile/test/notes/editor/note_editor_screen_test.dart   # one line
grep -n "one read, whatever the failure" \
  mobile/doc/architecture/editor.md   # nothing
```

`<base>` is the sha recorded in step 1. Every claim in step 2 seen red
at the base or under its mutation, with the output in `40-log.md`.

**No device step.** A write the core refuses needs a full disk or a
fork reset whose refresh failed under a live editor; neither can be
staged on demand on the emulator, and the fake core throws what the
bridge's typed calls throw. Optional by hand: ordinary typing, a mark,
a pin and an undo in a note on the emulator lock nothing.

**No cargo target**: nothing in the core changes.

## Open to veto (defaults taken)

| # | Default | Why | Alternative |
|---|---|---|---|
| 1 | A refused write locks the editor in place | One lock for every cause no retry cures (`B133`, `B142`); a sticky cause refuses every later keystroke too; the Goal already says it | A sentence and go on taking keystrokes (a transient fault would then store all; a sticky one loses all, silently after the first sentence) |
| 2 | The lock is the default arm: anything not read-cured and not the account's | `application-api.md` says a shell does not branch on `Internal`; a variant added later locks, as `B133` does for reads | Branch on `Internal` alone; others read as today |
| 3 | No core failure of its own; no message change | Nothing the person sees changes; `B084` holds the slot, `B111` waits | A `NotStored` failure after `B084`, a core half |
| 4 | No read before the lock | The read answers the session, which is what the field shows; it would clear `refusedAnAct` | Read once, then lock (the `B133` shape) |
| 5 | The account's refusals keep today's read-then-lock | Same outcome one read later; `B133`'s tests stay unedited | Lock on them at the act, one read fewer |
| 6 | Fields kept, selectable, no Copy action | `B142`'s call (the lead's, round 1); the text is still in the field, unlike `B152`'s moved case | A Copy action carrying the body and title |
| 7 | Sentence: "This note could not be saved, so it cannot be edited." + "What you typed last could not be kept." | Mirrors the lock's other sentences; "saved" is the word a person knows | "... could not be kept, ..." or "stored" |
| 8 | Meta writes, undo and pictures lock as keystrokes do | They share `_afterRefusal` and the session diverges the same way | Keystrokes only |
| 9 | Logged once at severe, by the failure's case | `Internal` is a defect, as `B142`'s trouble is; the message may name a record | Warning, as `B133`'s read lock |
| 10 | Depends on `B152`, and turns its `Internal` claim into the lock | Same switch; its plan hands this arm here | Land first and let `B152` rebase |
| 11 | Stays in v2.1 | Rare; the storage-fault path widens the reach but not to a common one | v2.0 |

## Held for the maintainer

Nothing. The fork the description left open (lock or say) is veto 1.

## Risks

- **A transient fault locks a note a later write would have saved.**
  After a full disk frees, the session would store what it holds on the
  next write; the lock gives that up and the text is lost at close
  unless copied. Accepted (veto 1); what would show it: a report of a
  lock with free space and nothing wrong under it.
- **An `Internal` that wrote nothing** (a labels read failing before
  `AddLabel`, `absorb_unseen` failing) locks and says "could not be
  saved" for an act the session never took. True in effect (the act is
  not stored); the lost clause is then over-cautious.
- **The in-flight read** is the one place the lock can be cleared by a
  successful read; the claim pins it. A `refresh()` after a locking act
  does not call `_show` and so does not clear it.
- **`B152`'s moved-case sentence and this lock's** can follow each
  other: a burst repainted away with its Copy offer, then the next act
  refused `Internal`. The lock's sentence replaces the snack bar (every
  sentence calls `removeCurrentSnackBar`), and with it the only Copy of
  that burst. Two rare failures in one gap; recorded, not handled.
- **A merge with `B152` and `B084`** in the same file: textual.
