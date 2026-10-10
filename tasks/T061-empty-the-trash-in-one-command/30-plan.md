# Plan — T061: empty the trash, and act on a selection, in one command

Read at main `25aa3341`. F154 (executing) adds a `CoreEvent` variant and
regenerates the bindings; this task adds `Command` and `Reply` variants
and regenerates them too, so it runs after F154 lands (V8).

## Open to veto

| # | Default taken | Rejected alternative, and why |
|---|---|---|
| V1 | **`Command::EmptyTrash` takes no ids.** It deletes every note standing in the trash when it runs: the notes the trash view shows, and any past their seven days not yet emptied by the clock. This is today's behaviour (the shell reads the ids after the question is answered) and what Keep's *Empty Trash* means. | `EmptyTrash { note_ids }`, the ids the person saw: a note pulled into the trash while the question was up would stay, unlike today and unlike Keep; and `NoSuchNote`/`NoteNotInTrash` would come back, with a rule for which to say. |
| V2 | **Empty trash is one transaction** (`checked_write`, as the clock's emptying, `Account::sweep_trash`). A fault deletes nothing and is the command's refusal. | One transaction per note, as n `DeleteForever` today: a fault part-way leaves half a trash. |
| V3 | **Empty trash follows Delete forever's rules, not the clock's**: a note the quarantine holds a row of stays and is named `NoteHasUnreadChange` (ADR-0024); a note an editor session holds open is deleted, as `DeleteForever` deletes it today. | The clock's rule, which leaves an open note alone: no screen on the phone can tap Empty trash while an editor is open, and leaving it would need a new refusal variant to say why it stayed. |
| V4 | **A batch is `Command::ActOnNotes { note_ids, action }`**, with `NoteAction` holding the seven actions the batches send: set pinned, set archived, set colour, add label, remove label, trash, restore. Delete forever is not one: nothing selects in the trash. | (a) `note_ids` on every per-note command: changes every single-note caller, the editor's included, and every golden-path walk. (b) `Batch(Vec<Command>)`: lets a shell batch a keystroke or a sync pass, and recursion across the binding. |
| V5 | **Every note in a batch is attempted, whatever the one before it answered**, each as its own write through the same path its single command takes (the trash check included). Nothing applied is undone by a later refusal. F118's V3, moved into the core. | Stop at the first refusal that does not name the note (signed out, storage): fewer wasted writes, but F118 settled "every note attempted", and the reply now names every note either way. One transaction for the whole batch: needs the account's per-note write path (`apply_to_note`, through an open session) rebuilt around one transaction. |
| V6 | **One reply for both: `Reply::ActedOnNotes { applied, refused }`**, `applied` the ids in the order sent (for Empty trash, the ids deleted), `refused` a list of `NoteRefusal { note_id, failure }`. Every id sent is in exactly one of the two. A batch that applied nothing raises no event, as a refusal does. | Two reply variants; or `Refused` when nothing applied: the shell would read the same outcome from two shapes. |
| V7 | **The single-note commands stay.** The editor, a card's Restore and Delete forever, and a drop keep sending them. | Remove them: the editor and the golden-path walks move for no behaviour. |
| V8 | **`depends_on: F154`.** Both regenerate the bindings and a change to the core's messages lands alone (`core/doc/architecture/bindings.md`); T061 starts from a main that holds F154. | No dependency, only "never at the same time" (F154's own V13): the lead asked for T061 after F154. |
| V9 | **The shell keeps what is the screen's**: which value a mixed selection pins (F118 V2), the question and its count, the undo snackbar, which notes the selection holds after a refused run, and every sentence. The view is no longer paused around a batch: one command raises one change per open view. The pause stays for a drag. | Move "pin a mixed selection" into the core (a toggle action): F118 decided it, and it is a value the shell reads off cards it already holds. |
| V10 | **D036 is not folded in**, though this task regenerates. | Fold it: another task's id in this one's commit, for one comment. |

No question here carries a signal: no stored data changes, Empty trash
deletes the same notes it deletes today, and no ADR is contradicted.

## Analysis

```yaml
core today:
  application/messages.rs:26        Command; the per-note commands at
                                    :59-87; Reply, Failure further down
                                    (NoSuchNote, NoteInTrash,
                                    NoteNotInTrash, NoteHasUnreadChange
                                    each carry note_id)
  application.rs:187-250            dispatch_now: a write goes to
                                    write_and_follow
  application.rs:264-298            write_and_follow: a Refused reply
                                    reprojects nothing; otherwise one
                                    reproject (one event per open view),
                                    NoteChanged for a written note an
                                    editor holds, trash instant marked
  application.rs:536-610            write(): the trash check
                                    (writes_into_the_note) then one arm
                                    per command
  application.rs:990-1040           writes_into_the_note,
                                    moves_the_account: lists to extend
  application/editor.rs:732         note_id_of: one note per command
  application/notes.rs:156-174      delete_forever -> DeletedForever
  application/trash.rs:63           empty_due_trash -> sweep_trash
  account/notes.rs:905-925          Account::delete_forever: stamp,
                                    quarantine, tombstone in one
                                    checked_write
  account/notes.rs:954-972          Account::sweep_trash: the walk to
                                    reuse (no cutoff, no open-note skip,
                                    quarantined named not skipped)
  fixtures/golden-path/trash.json   the trash walk; no delete step yet
shell today:
  lib/notes/list/act_on_selection.dart   actOnEach, BatchOutcome
  lib/notes/list/notes_list_screen.dart:553-724  _run (pause, actOnEach,
                                    resume, hold refused, sentence),
                                    pin, colour, label sheet run,
                                    archive and its undo, trash and its
                                    undo (Restore over outcome.applied)
  lib/notes/list/trash_actions.dart:120-190  emptyTrash: pause, n
                                    DeleteForever, resume; _worthSaying
                                    drops NoteNotInTrash; sentences
  lib/notes/labels/label_sheet_actions.dart:15,101-120  RunOverNotes,
                                    _labelEach
  lib/notes/labels/open_label_sheet.dart:27  takes the run
  lib/notes/editor/note_editor_screen.dart:605,1284  _sendEach, the
                                    editor's run for its one note
  lib/core/core_notes.dart          the typed commands
  test/support/golden_path.dart     the fixture decoder, a case per type
```

## Implementation Strategy

```text
SD  Empty trash, after F154 has landed
trash screen                       core
 question (count = view's cards)
 yes ── EmptyTrash ───────────────▶ one checked_write over every trashed
                                    note: quarantined -> refused
                                    (NoteHasUnreadChange), else tombstone
     ◀─ ActedOnNotes{applied,refused} + one ViewChanged per open view
 refused non-empty -> today's sentence
```

Core:
- `messages.rs`: `Command::EmptyTrash`, `Command::ActOnNotes { note_ids,
  action }`, `NoteAction`, `Reply::ActedOnNotes`, `NoteRefusal`. Check
  each bare name against "A type's bare name has to be unique across
  everything scanned" (`bindings.md`; `tests/root_names.rs`).
- `ActOnNotes`: for each id, the single command the action names, sent
  through `write()` so the trash check and each command's own rules
  apply unchanged. `Done` is applied; `Refused { failure }` is refused.
  The note ids written for `NoteChanged` are the applied ones.
- `EmptyTrash`: an `Account` method beside `sweep_trash`, one
  `checked_write`, answering what it deleted and what it kept. Share the
  walk with the sweep where that stays readable; the two differ in the
  cutoff, the open-note skip and whether a quarantined note is named.
- Both are writes (`moves_the_account`) and may move the trash's
  instant; a batch's label actions are not label writes
  (`moves_the_labels` stays as is).
- `write_and_follow`: an `ActedOnNotes` with nothing applied is followed
  as a refusal is (V6).
- Golden path: `trash.json` gains a second trashed note and an Empty
  trash step; the label or another walk gains one `ActOnNotes` step.
- Regenerate the binding (`doc/toolbox.md`).

Shell:
- `lib/core/core_notes.dart`: `emptyTrash()` and `actOnNotes(noteIds,
  action)`, each answering an outcome (applied, refused by id). A whole
  command refused (the reply is `Refused`) is every note refused with
  that failure; nothing answered at all still throws.
- Delete `act_on_selection.dart`, `RunOverNotes` and `_sendEach`; the
  label sheet calls `actOnNotes` on the client it is given.
- `notes_list_screen.dart`: `_run` sends one `actOnNotes`, without the
  pause; the selection and sentence rules stay as they are.
- `trash_actions.dart`: `emptyTrash` sends one `EmptyTrash`, without
  the pause; `NoteHasUnreadChange` keeps its sentence, any other refusal
  the generic one, `SignedOut` its own.
- Drop a `CoreNotes` extension no caller uses any more.

## Files to Modify

```yaml
core/crates/keepclone-core/src/application/messages.rs:   the new shapes
core/crates/keepclone-core/src/application.rs:             dispatch, lists, follow
core/crates/keepclone-core/src/application/notes.rs:       ActOnNotes
core/crates/keepclone-core/src/application/trash.rs:       EmptyTrash
core/crates/keepclone-core/src/account/notes.rs:           the emptying walk
core/crates/keepclone-core/src/application/editor.rs:      only if note_id_of has to learn the batch
core/crates/keepclone-core/tests/ (new file or application_trash_sweep.rs,
  application.rs):                                         the claims below
core/crates/keepclone-core/fixtures/golden-path/trash.json (+ one walk): the steps
core/bindings/flutter/src/frb_generated.rs,
  mobile/packages/keepclone_core/lib/src/rust/**:          regenerated
mobile/lib/core/core_notes.dart:                           two commands, outcome
mobile/lib/notes/list/act_on_selection.dart:               deleted
mobile/lib/notes/list/notes_list_screen.dart:              _run, label sheet host
mobile/lib/notes/list/trash_actions.dart:                  emptyTrash
mobile/lib/notes/labels/label_sheet_actions.dart,
  open_label_sheet.dart:                                   no run parameter
mobile/lib/notes/editor/note_editor_screen.dart:           _sendEach gone
mobile/test/support/golden_path.dart:                      decoder cases
mobile/test/notes/list/act_on_selection_test.dart:         deleted
mobile/test/** that answer per-note batch commands:        answer the batch
core/doc/architecture/application-api.md:                  vocabulary; a batch
  and its outcome; Empty trash beside "The trash keeps a note seven days"
mobile/doc/architecture/notes-list.md:                     "A batch is one
  command per note, drained once" rewritten; the trash yaml's Empty trash
  row and the refusal paragraphs
mobile/doc/architecture/labels.md:                         the sheet's SD and
  "the list supplies / the editor supplies"
mobile/doc/slices/list/list.md, slices/list/meta.yml:     act_on_selection.dart
```

## Task Checklist

1. Check that F154 is on main and the assumptions below hold.
2. Core: the shapes, `EmptyTrash`, `ActOnNotes`, the follow rule, the
   tests, the golden-path steps. Core gate green.
3. Regenerate; `fvm flutter analyze` names every place the new variants
   reach.
4. Shell: client methods, the three callers, the deletions, the tests.
5. Docs as listed; `cairn arch check`.
6. On a phone or the emulator (only there): trash a few dozen notes,
   Empty trash, and see one question then an empty trash that did not
   redraw once per note; select several notes and pin, label, archive
   and undo, trash and undo.

Claims the tests must prove (the executor picks how):

```yaml
core, EmptyTrash:
  - every note in the trash is deleted, those past their seven days
    included; a note outside the trash is untouched
  - a note the quarantine holds a row of stays in the trash and is in
    refused as NoteHasUnreadChange; the others still go
  - a fault in the emptying deletes no note
  - each deleted note's DELETE is owed to the next pass, as Delete
    forever's is
  - the views follow once: one change per open view
core, ActOnNotes:
  - a batch whose middle note is gone applies the action to the others
    and names the middle one NoSuchNote
  - a pin over live notes and a trashed one pins the live ones and names
    the trashed one NoteInTrash
  - every id sent is in exactly one of applied and refused
  - a batch of n raises one change per open view, not n
  - a note in the batch that an editor holds open hears NoteChanged
  - a batch that applied nothing raises no event
golden path:
  - the trash walk's Empty trash and the batch step replay through a
    real Session
shell:
  - Empty trash on a yes sends one EmptyTrash and nothing on a no
  - an Empty trash with a note kept over an unread change says the
    unread-change sentence; signed out says signed out
  - each batch action sends one ActOnNotes with the selected ids and
    the action's value
  - a partly refused batch leaves the selection holding the refused
    notes and says how many, as today; an undo sends one Restore or
    unarchive batch over the applied ids
  - the label sheet's tap sends one ActOnNotes over the ids it opened
    with, from the list and from the editor
  - a batch redraws the list once
```

## Boundaries

```yaml
- the single-note commands and their replies do not change (V7); the
  editor's own Delete forever, a card's Restore and Delete forever, and
  a drop keep sending them
- the clock's emptying (EmptyDueTrash, sweep_trash, the trash instant,
  Schedule::next_trash_due_at) keeps its behaviour: a note held open
  still waits there
- Delete forever's rules stand: the quarantine check (ADR-0024), the
  stamp read in the deleting transaction, the DELETE owed to the next
  pass and refused over a restore made elsewhere (ADR-0013)
- no change to api.rs; nothing on the server (ADR-0001)
- the shell's words stay: confirm_empty_trash.dart, the sentences in
  trash_actions.dart and notes_list_screen.dart; the question still
  names the view's count
- selection rules stay the shell's and unchanged: everySelectedIsPinned
  (F118 V2), changesByPerson, holdOnly, the undo snackbar
- OpenNotesView.pause/resume stay for the drag; only the batch callers
  stop pausing
- B126 (selection mode after a batch in a label's view) is not taken
- frontend/ untouched
- do not execute while another task regenerates the bindings
```

## Definition of done

```yaml
product checks (doc/toolbox.md):
  - cd core && cargo fmt --check; cargo clippy --all-targets -- -D warnings; cargo test
  - the wasm build row (messages.rs is compiled there)
  - cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
  - cd core && cargo build -p keepclone-flutter
  - cd mobile && fvm dart format .; fvm flutter analyze; fvm flutter test
  - cairn arch check
  - the emulator step (checklist 6), against a packed library
assumptions about the tree:
  - after F154, the per-note commands and write() look as in Analysis
  - actOnEach is called only from notes_list_screen.dart and
    trash_actions.dart; RunOverNotes is supplied only by the list and
    the editor
  - pause() is called only by the batch runs and the drag
  - no Command, Reply or type named EmptyTrash, ActOnNotes, NoteAction,
    ActedOnNotes or NoteRefusal exists
  - the golden-path decoder has one hand-written case per command type
```

## Risks

```yaml
- one transaction over a large trash holds the database longer than one
  note's delete; the clock's emptying already does the same. Shows as a
  pause on the emulator step with a few dozen notes
- deleting a note an editor session holds (V3) leaves that session on a
  deleted record; the phone cannot reach this, a second window could
  (B161 is the open task there). Shows as a NoSuchNote from the editor
- a test fake that still answers per-note commands for a batch passes
  while the screen sends the batch: each batch test has to assert the
  command it was sent (T083 is the broader fake task)
- no core test injects a storage fault into the clock's emptying today;
  "a fault deletes no note" may need one (tests/support/unreadable_note.rs
  breaks a note's row, which may be enough). If no fault can be driven,
  the log says so and the result names what holds the claim instead
- F154 lands late or moves application.rs: the plan's line numbers move;
  the shapes do not
```
