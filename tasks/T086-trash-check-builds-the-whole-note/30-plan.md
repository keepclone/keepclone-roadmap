# Plan — T086

## Analysis

Line numbers are at 26eabe0.

```yaml
the path, per Edit / Undo / Redo / SetPinned / SetArchived /
SetColour / AddLabel / RemoveLabel:
  application.rs:359-369  write(): writes_into_the_note ->
                          refused_in_the_trash, before the command
  application/notes.rs:66-86  refused_in_the_trash -> stands_in_the_trash
  application/notes.rs:88-92  stands_in_the_trash:
                              account.note(id).is_ok_and(
                                Standing::of(&note).trashed_at.is_some())
  application/notes.rs:57     trash() asks the same question
  account/notes.rs:282-287    Account::note: open -> session.note(),
                              closed -> stored_note(id)?.note()
  session.rs:82               Session::note -> Document::note
  document.rs:136-150         Document::note: title, lines, every
                              MetaKey, labels, attachments,
                              newline_keys, updated_at
  views.rs:120-127, 281-286   Standing::of; trashed_at is
                              integer(note, TrashedAt): Some only for
                              MetaValue::Integer
the one-register read that exists:
  document.rs:128             Document::meta(&self, MetaKey)
                              -> Option<MetaValue>
  loro/document.rs:292-305    LoroDocument::meta: meta_map().get(name),
                              one map lookup; Bool/I64/String mapped,
                              anything else None
  session.rs:74               Session::document(&self) -> &D
  labels.rs:243               precedent: an open note's labels read
                              through session.document()
what the Note read costs:
  B109 40-log.md             Note read 202-215 µs on the 200-line note,
                             flat over the session (host, release)
  B117                       a steady keystroke 1.2-1.6 ms
```

Which states the stamp can be in, and where each is written:

| state | written by | the register |
| --- | --- | --- |
| never trashed | nothing | absent |
| trashed here, open | `Session::write_trash_stamp` (B105, outside undo) | Integer |
| trashed here, closed | `apply_to_note` stored arm | Integer |
| restored | `remove_meta` through the same two paths | absent |
| trash pulled into the open note | a pass's merge into the session | Integer |
| restore pulled into the open note | the same | absent |

Nothing in the core writes a non-integer stamp: `trash()` writes
`MetaValue::Integer(seconds)` and restore clears it.

## Implementation Strategy

1. **`Account::note_meta(note_id, key)`** in
   `account/notes.rs`, beside `Account::note`. It returns
   `Result<Option<MetaValue>, AccountError>` and picks its source the
   way `note` does. An open note answers
   `session.document().meta(key)`. A closed one answers
   `self.stored_note(note_id)?.meta(key)`. The error set is `note`'s:
   `NoSuchNote`, or a read failure from the store. The doc comment
   says what it expects, returns and throws, and why it exists: one
   register without building the note.
2. **`stands_in_the_trash`** reads it:
   `matches!(self.account.note_meta(note_id, MetaKey::TrashedAt),
   Ok(Some(MetaValue::Integer(_))))`. A failed read still decides
   nothing (`false`). The rule "an integer is a stamp" is
   `Standing::of`'s, copied into one pattern rather than shared. The
   two places are three lines apart in meaning. Sharing the rule
   would mean changing `views.rs`'s helpers, which this task does not
   otherwise touch.
3. `refused_in_the_trash` and `trash()` are unchanged. Both call
   `stands_in_the_trash`.

Rejected on the way (see `10-description.md`): an
`Account::trashed_at`, and a `Standing` built from registers.

## Files to Modify

```yaml
core/crates/keepclone-core/src/account/notes.rs:
  new pub fn note_meta, next to note(); nothing else in the file
core/crates/keepclone-core/src/application/notes.rs:
  stands_in_the_trash reads note_meta; the Standing import goes if
  nothing else in the file uses it (delete_forever at :164 does, so it
  stays)
core/crates/keepclone-core/tests/application_editor.rs:
  one new test, beside the trash tests (:1521-1990)
```

## Task Checklist

1. Baseline on the branch point: the core gate's three lines, and the
   release measurement (Definition of done), into `40-log.md`.
2. Add `Account::note_meta`.
3. Switch `stands_in_the_trash` to it.
4. Add the agreement test (Tests).
5. Run the gate, then the measurement again. Put before/after in the
   log.
6. Run the two mutations (Veto table) and log red/green for each.

## Tests

One new test in `application_editor.rs`, named after the behaviour,
for example "a write is refused exactly when the note reads as
trashed". It claims:

- in each state of the Analysis table (never trashed, trashed open,
  trashed closed, restored, trashed again, trash pulled while open,
  restore pulled while open), an `Edit` is answered `NoteInTrash` if
  and only if `Command::Note`'s `trashed_at` for that note is `Some`.
  `Command::Note` answers only an open note (`NoteNotOpen` otherwise,
  application-api.md). For the closed states, the edit is sent while
  the note is closed, so the check reads the stored arm. The
  `trashed_at` it is compared with is read after that, once the note
  is opened.
- a closed note that is not trashed answers what it answered before
  (`NoteNotOpen`), not `NoteInTrash`

The existing trash tests (`application_editor.rs:1531-1990`,
`application.rs:1764-1845`, `application_copies.rs:199`) pass
unchanged. They already pin each command in `writes_into_the_note`.
No test is edited to make it pass.

## Veto table

| # | mutation a reviewer repeats | expected | caught by |
| --- | --- | --- | --- |
| V1 | `stands_in_the_trash` returns `false` (skip the check) | red | the new test; `an_edit_to_a_note_in_the_trash_is_refused_and_writes_nothing` and the other refusal tests |
| V2 | read another register: `MetaKey::CreatedAt` (every note holds an Integer there) | red | the new test's never-trashed and restored states; `a_restored_note_takes_the_edit_it_refused_in_the_trash` |
| V3 | read another register: `MetaKey::Archived` (a Bool, never an Integer) | red | same as V1 |
| V4 | the open arm of `note_meta` reads the stored row instead of the session | green in every test: every stamp write stores at once, so the two agree. The measurement shows it instead (a row decode per keystroke, milliseconds). The log records it as a non-veto, and the reviewer reads the open arm. | measurement, reading |
| V5 | match `Ok(Some(_))` instead of `Integer(_)` | green: no command writes a non-integer stamp | reading; the Boundaries hold the rule |

V1-V3 turn the suite red, or the task is not done. V4 and V5 are
listed so a reviewer does not take a green suite as proof of them.

## Boundaries

- **What the check decides does not change.** Same commands (the
  `writes_into_the_note` list is not touched), same refusal
  (`Failure::NoteInTrash { note_id }`), same order (before the
  command's own checks), and a failed read still decides nothing.
  `MoveNote` and `Trash` stay outside it.
- **No message change.** `application/messages.rs`, the bindings,
  `mobile/` and `frontend/` see no diff. `Note.trashed_at` (F139) is
  still built by `editor.rs:668` from `Standing::of`, untouched.
- **No `Document` trait change and no `Session` method.**
  `Document::meta` is the read. `document.rs`, `session.rs` and
  `loro/document.rs` see no diff.
- **`Standing`, `views.rs` and every whole-note reader stay as they
  are**: `Account::note`, `Account::notes`, `project`, `delete_forever`
  (`application/notes.rs:164`), `rows.rs`, `settings.rs`. Moving them
  onto registers is T027's ground or nobody's.
- **`Account::note_meta` writes nothing and opens nothing.** A closed
  note is not opened to be read. That would create a session with an
  undo stack that no screen asked for, the reason `create_note` closes
  its note.
- **The harness is run, not changed.** `keystroke_over_a_session.rs`
  is B118's file too (Seam).
- **Not here:** T027 (the index), T085 (the per-keystroke snapshot
  export), B118 (the reopen), and any doc on the trash refusal. The
  prose in `application-api.md` ("the stamp is read before the
  command's own checks … a read that fails decides nothing") stays
  true as written.

## Seam with B118

B118 (in review, commit f92ec12) touches `account/notes.rs`: it
renames `create_note`'s `open_session` to `hold_session` and makes
`open_note`'s `open_session` fallible (:292-296). It also changes
`open_session` itself (:568ff) and adds arm H and the reopen arms to
`keystroke_over_a_session.rs`. It does not touch the document traits
or `application/notes.rs`.

- **Code.** The seam is `account/notes.rs` between `note` (:282) and
  `open_note` (:290). Add `note_meta` there, above `open_note`'s doc
  comment, so the hunk sits next to B118's `open_note` hunk. It does
  not overlap it. Whichever lands second rebases by hand in a minute.
  Under B118 the open arm reads a session opened `for_editing`.
  `meta` is one map lookup on either form, and the answer is the
  same.
- **Measurement.** Take before and after on the same base. If B118
  has landed, both runs include arm H and B118's other arms, and the
  log names the base. Compare A0 and A only, which both versions of
  the harness run.

## Definition of done

`<base>` is the commit the branch is cut from.

```sh
cd core && cargo fmt --check                             # clean
cd core && cargo clippy --all-targets -- -D warnings     # clean
cd core && cargo test                                    # all green; the
                                   # new test added, no existing test edited
cd core && cargo test --release -p keepclone-core \
    --test keystroke_over_a_session -- --ignored --nocapture \
    --test-threads=1 what_a_keystroke_costs_over_a_session
                                   # ran on <base> and on the branch;
                                   # A0 and A, Edit at N=0 and 1600, in 40-log.md
grep -n -A4 "fn stands_in_the_trash" \
    core/crates/keepclone-core/src/application/notes.rs
                                   # note_meta and TrashedAt; no
                                   # .note( and no Standing::of
grep -n "pub fn note_meta" core/crates/keepclone-core/src/account/notes.rs
                                   # one line
git diff --stat <base> -- core/crates/keepclone-core/src/application/messages.rs \
    core/crates/keepclone-core/src/application/views.rs \
    core/crates/keepclone-core/src/application/editor.rs \
    core/crates/keepclone-core/src/application.rs \
    core/crates/keepclone-document core/bindings mobile frontend
                                   # empty
```

Mutations V1-V3 are red and V4-V5 green, recorded in `40-log.md`.
There is no device step. The change is inside the core, and the phone
reaches it through the same `Edit`.

## Risks

- **The saving is smaller than the Note read.** Part of B109's 200 µs
  was the test harness's own read. If the Edit does not drop, the log
  compares the check's share (time `stands_in_the_trash` before/after
  in the log's own scratch run) against the Edit's noise band (±30% on
  this shared host). It says which. The task still stands on the code:
  no whole-note build on the keystroke path.
- **A closed-note command gets slower or changes its error.**
  `note_meta`'s closed arm decodes the row as `note` did and then reads
  one key. What would show it: `an_edit_the_trash_does_not_refuse_answers_as_it_did`
  or `a_list_command_on_a_note_in_the_trash_is_refused_and_changes_nothing`
  turning red.
