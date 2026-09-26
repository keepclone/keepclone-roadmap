# U016 plan: close on A once F151 has landed

Prepared at `ebeff18` (main), 2026-09-26. **Written for option A**, the
recommendation in `10-description.md`; it is not executable until the
maintainer has chosen A and `F151` is done. If the maintainer picks B
or C, this plan is void: U016 closes by filing that option's B task
(its shape is the description's table row) and nothing below runs.

## Decisions

```yaml
option:        A (the maintainer's to confirm): a keystroke that reaches
               the core after the page carrying its note's tombstone was
               applied is refused, said by B119's clause, and kept in no
               note
waits_for:     F151. Its result states the window it left ("U016's
               description is updated with the window this leaves");
               this plan runs on that statement
adr:           ADR-0013 r4 is a preference claim (the user's), so the
               bound is the maintainer's decision at the round, and the
               executor writes it as a revision plus an alternative;
               no rationale entry changes
no_code:       no src change in core or mobile; one core test, docs, the
               ADR, and one doc comment B119 found wrong on this path
```

## Analysis

At `ebeff18` (line references move with F151; re-read them first):

- The copy is taken in the page's transaction from the stored row
  (`keepclone-sync/src/apply.rs:216-225` -> `fork.rs:108`
  `deleted_elsewhere` -> `fork.rs:172` `keep_as_copy`), and the row
  holds every keystroke the core took (`account/notes.rs:375`
  `edit_note` writes it each time).
- The purged note's session is dropped in `refresh_open_note`
  (`account/notes.rs:488-521`); today that runs after the whole pass
  (`Account::refresh_after`, `account.rs:321`), and F151 moves it into
  the page's step.
- After the drop, `Note` and `Edit` answer `NoteNotOpen` and `OpenNote`
  answers `NoSuchNote`; `tests/application_rows.rs:337`
  (`an_editor_open_on_a_note_purged_elsewhere_is_told_it_moved_then_refused`)
  pins that sequence, and `mobile/test/notes/editor/note_purged_elsewhere_test.dart`
  pins the sentence and its clause both ways.
- `take_changed_open_notes`'s doc comment (`account/notes.rs:553-555`)
  says a purged note "answers `NoSuchNote` to a read"; it answers
  `NoteNotOpen`, and `NoSuchNote` only to the reopen (B119's finding
  `take_changed_open_notes_doc`). F151 may already have rewritten it.
- The docs that state the window as "behind the pass":
  `mobile/doc/architecture/editor.md` ("What was typed behind the pass
  is in neither note."), `core/doc/architecture/application-api.md`
  ("A pass that changed no open note raises no `NoteChanged`", the
  purged note's paragraph), `core/doc/architecture/sync.md` ("A
  tombstone forgets an owed edit unless the copy comes first").

## Implementation Strategy

Pin the boundary in the core where F151 made it, then say it in the
three pages and in ADR-0013. Nothing in the shell moves: its clause is
already true of A.

Rejected on the way: a shell test of its own (the shell cannot see
the step; B119's fakes already pin what it does with the refusals); a
measurement of the window on the host (the phone figure is the design
note's open item, not this task's; the docs say "one round trip" and
name no number).

## Files to Modify

```yaml
core/crates/keepclone-core/tests/<F151's held-harness suite>: the test
  (in the file F151 put its tombstone-in-the-step test; application_rows.rs
  if that is where it is)
core/crates/keepclone-core/src/account/notes.rs: the doc comment on
  take_changed_open_notes, if F151 left it saying NoSuchNote to a read
core/doc/architecture/sync.md: the tombstone trap's section, one
  paragraph: the copy holds what the core took before the page's step;
  a keystroke after it is refused and kept in no note, by decision
core/doc/architecture/application-api.md: the purged open note's
  paragraph: the same boundary, one sentence
mobile/doc/architecture/editor.md: "What was typed behind the pass is
  in neither note." restated to the window after F151, with the reason
  it is said rather than kept
doc/adr/0013-deletion-via-tombstone-and-purge.md: a revision entry and
  `revised:`; an alternative "keystrokes after the tombstone continue
  in the copy", rejected_because
```

## Task Checklist

1. Read F151's `50-result.md`: the window it states, where the
   open-note refresh now runs, and where its held harness lives. If the
   refresh is not in the page's step with no await before it, stop and
   bring it back: A was recommended on that window.
2. The core test (claims below), red-first by a mutation where one
   exists (for instance, re-opening the purged note's session at the
   step), and the doc comment if still wrong.
3. The three pages (Files to Modify).
4. The ADR-0013 revision, in the record's own voice: **what the copy
   keeps is what the core took**. Every keystroke the core took before
   the page carrying the tombstone was applied is in the copy; one that
   reaches it after is refused, said, and kept in no note. Why not the
   copy (the alternative's `rejected_because`): the window is one round
   trip; a rescue needs a second path into the copy, and for a note
   that owed nothing it would undo a delete forever over a keystroke,
   which r4's second half forbids. No status sentence, no board ids in
   the argument beyond the task that decided it.
5. Gates; `50-result.md`.

### What the test has to prove (claims, not recipes)

```yaml
before_the_step: an Edit dispatched while the pull carrying the note's
  tombstone is held is answered Edited, and the copy's text contains it
after_the_step:  an Edit dispatched after the page's step is refused
  NoteNotOpen, the copy's text does not contain it, and no note does
one_copy:        the after-step Edit makes no second copy and raises no
  second NoticeRaised; sync_notices holds one row for the note
the_sequence:    the reopen after it answers NoSuchNote (as
  application_rows.rs:337 pins today, now under the parked pass)
```

## Boundaries

```yaml
no_vocabulary: core/crates/keepclone-core/src/application/messages.rs
  untouched; no Failure field, no event, no bindings regeneration
fork_and_apply: keepclone-sync fork.rs (deleted_elsewhere,
  keep_as_copy) and apply.rs (apply_tombstone) untouched: the copy's
  shape is ADR-0013's 2026-09-24 revision and is not reopened
f151_step: the page's step and the refresh F151 built are read, not
  changed; a gap found there goes back to F151's owner, not fixed here
shell: mobile/lib untouched. The sentence and its clause
  (widgets/say_why_disabled.dart), refusedAnAct and the gone close
  (open_note_editor.dart, note_editor_screen.dart) stay as B119 left
  them; copy_words.dart and the review untouched
b142_b153: the lock on a non-refusal failure (B142) and the ways out
  of a stopped core (B153) are not this task's; nothing here touches
  _inTrouble, _asked or leave()
design_note: not edited (dated)
adr_0027: not edited; its r5 is about forks
```

## Definition of done

Baseline each line before the first edit.

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test -p keepclone-core                                # green, the new test among them
git diff main --stat -- core/crates/keepclone-core/src/application core/crates/keepclone-sync/src mobile/lib   # empty
grep -n "NoSuchNote.. to a read" core/crates/keepclone-core/src/account/notes.rs     # nothing
grep -n "behind the pass is in neither note" mobile/doc/architecture/editor.md      # nothing
grep -n "U016" doc/adr/0013-deletion-via-tombstone-and-purge.md                     # the revision
cd mobile && fvm flutter test test/notes/editor/note_purged_elsewhere_test.dart     # green, unedited
cairn adr check
cairn context mobile/lib/notes/editor/open_note_editor.dart                         # the gone trap's text names the window after the page's step
```

## Risks

```yaml
f151_left_a_wider_window: the refresh stays after the pass, or an await
  sits between the page's apply and the session drop; then the window
  is not one round trip and A's argument does not hold. Shown by:
  step 1's reading, or the before_the_step claim failing
harness_cannot_hold_at_the_page: F151's harness holds an await but
  cannot place a dispatch between the page's arrival and its step
  (they are one envelope). Then after_the_step is shown by dispatching
  after the step's events are raised, which is the same boundary
editor_closes_slower_than_argued: the editor reconciles on NoteChanged
  with a Note read before the refused keystroke's reopen, so gone takes
  three round trips, not one; still milliseconds. Shown by: nothing
  here; C is the answer if a device batch ever shows a lost word
```

## Interplay (read, not changed)

```yaml
B142: locks the editor on a failure that is not a refusal. Inside this
  window every answer is a refusal (NoteNotOpen, NoSuchNote), so A
  never meets the lock. B's new reply or event would: a shell that
  does not know the variant reads CoreAnsweredOtherwise and B142 locks
  with "could not reach its own core", a false sentence
B153: a stopped core blocks the ways out. The gone close
  (_closeOnceGone) calls leave() unawaited and pops regardless; if the
  core stopped between NoSuchNote and the CloseNote, leave()'s
  _closeSession throws uncaught. B153's table does not list the gone
  close; a finding, not this task's
```
