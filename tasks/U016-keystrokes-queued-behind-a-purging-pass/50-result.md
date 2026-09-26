# U016 result

Branch `doc/U016-keystrokes-queued-behind-a-purging-pass`, base
`38031365`, tip `1977983f` (one commit, `Closes U016`).

## Commit

```text
doc(sync): say a keystroke after its note's purge is kept nowhere

A keystroke that reaches the core after the step that applied its
note's tombstone is refused and is in neither the purged note nor the
copy. The editor already said so; nothing pinned where the line falls
or recorded that no rescue follows, and ADR-0013's copy entry read as
keeping every keystroke of a note held open.

A core test over the held pass pins both sides of the page's step; the
application, sync and editor pages state the boundary; ADR-0013 bounds
r4 to what the core took, with the rescue as a rejected alternative.
take_changed_open_notes said a read answers NoSuchNote: a read or an
edit answers NoteNotOpen, and only the reopen NoSuchNote.

Closes U016
```

## Summary

Option A (the maintainer's, 2026-09-26), pinned and recorded. The page
carrying a tombstone is where what is kept ends: every edit the core
answered before its step — those served while the page was out
included — is in the `DeletedElsewhere` copy; an edit after the step is
refused `NoteNotOpen`, the reopen `NoSuchNote`, and it is in no note on
either device. No code path changed; one doc comment in `src`.

## Changes

```yaml
core/crates/keepclone-core/tests/application_record.rs:
  a_keystroke_after_the_step_that_purges_its_note_is_kept_nowhere, beside
  F151's tombstone-in-the-step test (D1), over F151's arrangement, with
  a sibling of a_pass_holding (a_pass_holding_each: a command at call 0,
  the page out, and at call 1, after its step). Claims:
    page: the pass's first request is the pull, and its step raises
      NoteChanged { Remote } for the note
    before the step: Edit answers Edited; the copy holds it
    after the step: Edit -> NoteNotOpen; OpenNote -> NoSuchNote
    kept nowhere: the copy lacks the after-step text; after a further
      pass the server holds one row for the id, a tombstone; this device
      holds the copy and nothing else; no note on either device holds the
      after-step text
    once: one NoticeRaised over the pass and the next, DeletedElsewhere,
      naming the note
core/crates/keepclone-core/src/account/notes.rs:
  take_changed_open_notes' doc comment: a read or an edit answers
  NoteNotOpen, opening again NoSuchNote (comment lines only)
core/doc/architecture/application-api.md:
  the purged-note paragraph names the step, and a new paragraph "The
  page's step is where what is kept ends": the copy holds what the core
  took, after the step refused and kept nowhere, one round trip over the
  bridge, the shell's sentence is the true one, the test named
core/doc/architecture/sync.md:
  the tombstone trap gains "The copy holds what the core took before the
  page's step, and nothing after it"
mobile/doc/architecture/editor.md:
  "a character or none", and the clause's reason: said, not kept (no
  rescue, ADR-0013), Keep makes no copy at all
doc/adr/0013-deletion-via-tombstone-and-purge.md:
  the Revisions entry below, revised: gains 2026-09-26, one alternative
```

## The ADR-0013 entry, as written (for the maintainer to read at accept)

```markdown
- **2026-09-26** — **What the copy keeps is what the core took**
  (task `U016`). The 2026-09-24 entry keeps the text of a note held
  open; the copy is read from the stored document in the step that
  applies the tombstone, and that document holds every edit the core
  answered before the step, each written before its answer. The step
  closes the note's session, so a keystroke that reaches the core after
  it finds no open note and is refused: it is in neither the purged
  note nor the copy, and the editor closes saying so ("What you typed
  last could not be kept."). r4 holds by its telling: nothing is
  discarded silently, and what comes back is what the core took.

  **The loss is what one round trip holds.** It is what the shell sent
  between the step and the refusal that closes the editor — at typing
  speed a character or none — and only where the trash and the delete
  forever were made elsewhere and reach this device in one pass while
  someone types here: a note trashed here first is read-only (r5).
  Google Keep makes no copy of a deleted note at all.

  **No rescue.** Carrying later keystrokes into the copy needs a second
  way into it: the purged id resolved to the copy by every command, an
  editor moved onto another note, its undo cut at the purge. For a note
  that owed nothing when its tombstone came it would make a copy out of
  one keystroke, which undoes a delete forever. Refusing at once and
  opening the copy in the editor's place loses the same characters,
  sooner, and skips the review where keeping both or one is decided.
```

```yaml
# alternatives:, appended
- name: Keystrokes that reach the core after the tombstone continue in the copy
  rejected_because: >-
    It needs the purged id resolved to the copy by every command and an
    editor moved onto another note, for what one round trip holds; and
    for a note that owed nothing when the tombstone came it makes a
    copy out of a keystroke, which undoes a delete forever.
```

r4's claim, r5, the other alternatives and `binds:` unchanged. ADR-0027
and ADR-0028 read and unchanged (ADR-0027 r5 is about a concurrent edit;
ADR-0028 gates rows).

## Tests

```yaml
cargo fmt --check: clean (base and tip)
cargo clippy --all-targets -D warnings: clean (base and tip)
cargo test --no-fail-fast: base 1383 / 0 failed / 53 ignored
                           tip  1384 / 0 failed / 53 ignored
cargo test -p keepclone-core a_keystroke_after_the_step_that_purges_its_note: 1 passed
red first: refresh_open_note keeping the session of a note that no
  longer reads -> the after-step Edit answers Edited and the reopen Done;
  with that check skipped, the device holds a note under the purged id
  beside the copy (40-log quotes both)
diff --stat over keepclone-sync/src, keepclone-core/src/application,
  core/bindings, mobile/lib, mobile/packages: empty
diff --stat keepclone-core/src: account/notes.rs, comment lines only
greps: 'NoSuchNote`] to a read' none; "queued/typed behind the pass" in
  editor.md none; "could not be kept" in application-api.md :1970 (the
  purged note's paragraph); the entry :450 and the alternative :66
cairn adr check: no findings
cairn adr graph ADR-0013: edges as at the base
cairn context open_note_editor.dart: "A note gone from the account
  closes the editor" names the page's step
no Flutter gate: nothing under mobile/ changed but one page
```

## Documentation

Updated as listed. Left alone: the design note (dated), ADR-0027,
`mobile/doc/architecture/sync.md` (states no window), F151's own
sentences in editor.md (already on the step and the round trip).

## Findings to file

```yaml
application_rows_test_comment:
  core/crates/keepclone-core/tests/application_rows.rs:331-335, the doc
  comment of an_editor_open_on_a_note_purged_elsewhere_is_told_it_moved_
  then_refused, says "a read or a keystroke queued behind the pass is
  refused as not open"; after F151 it is what reaches the core after the
  page's step. Not in U016's Files to Modify; a wording fix
```

## Follow-up

None beyond the finding. B153, B161 and B134 stay theirs.
