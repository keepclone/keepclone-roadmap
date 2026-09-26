# U016 plan: pin and record that keystrokes after the purging step are lost and said

Prepared at `84607642` (main, F150 landed), reading F151's `30-plan.md`
(D2, D11, the held harness) while F151 executes. **Before execution,
re-read this plan against F151's landed sha**: where F151 put the
refresh, its tombstone test and its harness, F151's code wins; every
line number below is `84607642`'s.

## Decisions

```yaml
option:  A, the maintainer's (2026-09-26): no rescue. A keystroke that
         reaches the core after the step that applied its note's
         tombstone is refused, kept in no note, and said by the shell's
         existing clause "What you typed last could not be kept."
adr:     ADR-0013 gets a Revisions entry, a `revised:` date and one
         alternative; r4's claim text is not edited. r4 is a
         preference (owner: user), and the maintainer's answer to
         option A is the authority for this entry and no other change
code:    no src change but one doc comment; one core test; four pages
waits:   F151 (the window) and B119 (the close and its sentence, done)
```

### D1 The test sits beside F151's tombstone-in-the-step test (default)

In the file F151 put that test in (its plan names it under "refresh in
the step"); `tests/application_rows.rs`'s purged-note section, beside
`an_editor_open_on_a_note_purged_elsewhere_is_told_it_moved_then_refused`,
if F151 put it nowhere else. It reuses `an_open_note_purged_elsewhere`
(`application_rows.rs:284`) or F151's own arrangement. Alternative: a
file of its own (one test does not earn one).

### D2 The pages name the window as a step and a round trip, no figure

"One round trip over the bridge", "a character or none at typing
speed"; no milliseconds (the phone figure is the design note's open
item). Alternative: a host measurement (F151's, not this task's).

## Analysis

- **The copy.** `apply_tombstone` (`keepclone-sync/src/apply.rs`, the
  tombstone arm) calls `fork::deleted_elsewhere` in the page's
  transaction: a note owing an edit and not in this device's trash is
  copied from the stored row (`NoticeCause::DeletedElsewhere`, one
  `sync_notices` row). The row holds every edit the core answered:
  `Account::edit_note` writes it before answering
  (`account/notes.rs:388-412`).
- **The drop.** `refresh_open_note` (`account/notes.rs:501-532`)
  removes the session of a note that no longer reads and marks it
  changed. At `84607642` it runs after the whole pass
  (`Account::refresh_after`, `account.rs:321-332`); F151 D2 runs it at
  the end of every step, so in the page's step, with no await between
  the tombstone's apply and the drop.
- **What follows.** `Note`/`Edit` answer `NoteNotOpen`
  (`notes.rs:407, 434, 588`), `OpenNote` answers `NoSuchNote`
  (`stored_note`, `notes.rs:645-651`); `application_rows.rs:337` pins
  it after a whole pass. The shell (`open_note_editor.dart`, B119) goes
  `gone` on the `NoSuchNote`, sets `refusedAnAct` on a refused act other
  than a caret move, and the screen says "This note was deleted
  forever. What you typed last could not be kept."
  (`widgets/say_why_disabled.dart:92-96`). That sentence is true of A
  and does not change.
- **The window after F151** (F151 D11): what reaches the core after the
  page's step — keystrokes the shell sent between that step and the
  `NoSuchNote` that closes the editor (`NoteChanged` → `Note` →
  `NoteNotOpen` → `OpenNote` → `NoSuchNote`), each one bridge round
  trip. An `Edit` dispatched while the page is out is served and lands
  in the row the tombstone copies (F151 Analysis, "New interleavings").
- **The wrong doc comment.** `take_changed_open_notes`
  (`account/notes.rs:564-568`): "A note the pass deleted is in here and
  then answers [`AccountError::NoSuchNote`] to a read". A read or an
  edit answers `NoteNotOpen`; only the reopen answers `NoSuchNote`
  (B119's finding). F151 may rewrite "the pass" to "the step": fix what
  it leaves.
- **Pages that say "behind the pass"**: `mobile/doc/architecture/editor.md:626`
  ("A read, a keystroke or a caret queued behind the pass") and `:668`
  ("What was typed behind the pass is in neither note."). The core's
  `application-api.md:1896-1901` (the purged note's paragraph) and
  `sync.md:765-813` (the tombstone trap) state the refusals and the
  copy but not the boundary. `mobile/doc/architecture/sync.md` states
  no window (nothing to change).

## Implementation Strategy

Pin the boundary in the core where F151 put it, then say it where it
binds: the two core pages, the editor page, ADR-0013. The shell is not
touched: its clause already describes A.

Rejected: a shell test (the shell cannot see the step; B119's fakes pin
what it does with both refusals); a rescue into the copy (B) or a
refusal naming the copy (C), the maintainer having chosen A; B and C
appear only as the ADR's reasoning.

## Files to Modify

```yaml
core/crates/keepclone-core/tests/<D1's file>: the test
core/crates/keepclone-core/src/account/notes.rs: take_changed_open_notes'
  doc comment (a read or an edit NoteNotOpen, the reopen NoSuchNote)
core/doc/architecture/application-api.md: the purged note's paragraph
  (at 84607642 "A pass that changed no open note raises no
  NoteChanged"): the boundary is the page's step; what reaches the core
  after it is refused and kept in no note, at most what one round trip
  over the bridge holds; the shell's "What you typed last could not be
  kept." is the truthful sentence; the test named
core/doc/architecture/sync.md: the tombstone trap, one paragraph: the
  copy holds what the core took before the page's step and nothing
  after it, by ADR-0013's revision
mobile/doc/architecture/editor.md: :626 and :668 restated to the step
  and the round trip; the clause's reason (said, not kept; Keep keeps
  nothing)
doc/adr/0013-deletion-via-tombstone-and-purge.md: the entry below,
  `revised:` gains its date, `alternatives:` gains one
```

## Task Checklist

1. Read F151's `50-result.md` and code: the refresh runs in the page's
   step with no await between the tombstone's apply and the session
   drop; where its harness and tombstone test live. If either is not
   so, stop and bring it back: A was chosen on that window.
2. The test (claims below), red first by a mutation (for instance the
   refresh no longer dropping a note that does not read, or running
   only at the pass's end), the mutation's failure quoted in `40-log.md`.
3. The doc comment.
4. The three pages (Files to Modify).
5. The ADR-0013 entry and alternative, as drafted below unless the
   maintainer's reading at the gate changed them; `cairn adr check`.
6. The gates; `50-result.md`.

### What the test has to prove (claims, not recipes)

Name: `a_keystroke_after_the_step_that_purges_its_note_is_kept_nowhere`
(the executor may sharpen it; the gate greps the name it lands with).

```yaml
arrange: a note open through the application (OpenNote), text the core
  took and no pass sealed, the note trashed and deleted forever on the
  other device; a SyncPass whose page carrying the tombstone is out
  and held (F151's harness: the call taken, not answered)
before_the_step: an Edit dispatched while that page is held answers
  Edited, and the copy's text holds it with the earlier text
the_step: answering the page raises NoteChanged { Remote } for the note
after_the_step: an Edit dispatched after the page's step answers
  NoteNotOpen; the reopen answers NoSuchNote
kept_nowhere: the copy's text does not hold the after-step text; the
  device reads no note under the purged id; after a further pass the
  server holds no live row for it (the tombstone alone), and no note
  on either device holds that text
once: one DeletedElsewhere notice for the note over the pass, the
  after-step Edit and a further pass; one copy (the note count grows
  by one)
```

### The ADR-0013 entry (draft; the maintainer reads it at the gate)

```markdown
- **<landing date>** — **What the copy keeps is what the core took**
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

`revised:` gains the landing date. r4's claim, r5, the other
alternatives and `binds:` are unchanged: the entry bounds what r4's
"re-created" reaches and argues nothing r4 does not. ADR-0027 and
ADR-0028 (which depend on ADR-0013) are read and unchanged: ADR-0027 r5
is about a concurrent edit, and a purge is none; ADR-0028 gates rows.
No other record's reasoning moves (00-RULES, "Never change a record in
isolation").

## Boundaries

```yaml
no_vocabulary: application/messages.rs, the bindings and
  mobile/packages untouched: no Failure field, no event, no reply
no_rescue: nothing reaches the copy after the step; no alias from the
  purged id; fork.rs (deleted_elsewhere, keep_as_copy) and apply.rs
  (apply_tombstone) untouched: the copy's shape is the 2026-09-24 entry
f151_step: F151's step, refresh and harness are read, not changed; a
  gap there goes back to F151's owner
src: in keepclone-core/src only take_changed_open_notes' doc comment;
  keepclone-sync/src untouched
shell: mobile/lib untouched; the sentence and its clause
  (say_why_disabled.dart), refusedAnAct, gone and _closeOnceGone stay
  as B119 left them. If F151 made the sentence untrue, it comes back to
  the maintainer rather than being reworded here
b153_b161_b134: the gone close's unawaited leave() (already in B153's
  description, "A way out the table misses"), the view log left after
  the drop (B161) and the copy from the sync screen (B134) are theirs
adr: ADR-0013 only, and only the entry, its date and the alternative;
  r4's text unchanged; no status sentence, no history of the window
  (no "before", no "now"); ADR-0027 not edited
design_note: 2026-09-26-sync-off-the-command-path.md not edited (dated)
```

## Definition of done

Baseline each line before the first edit; `<base>` is the commit the
branch starts from.

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test                                   # green
cd core && cargo test -p keepclone-core a_keystroke_after_the_step_that_purges_its_note   # 1 passed
git diff --stat <base> -- core/crates/keepclone-sync/src core/crates/keepclone-core/src/application core/bindings mobile/lib mobile/packages   # empty
git diff --stat <base> -- core/crates/keepclone-core/src   # account/notes.rs alone, comment lines only
grep -nF 'NoSuchNote`] to a read' core/crates/keepclone-core/src/account/notes.rs   # nothing
grep -n "queued behind the pass\|typed behind the pass" mobile/doc/architecture/editor.md   # nothing
grep -n "could not be kept" core/doc/architecture/application-api.md   # the purged note's paragraph
grep -n "What the copy keeps is what the core took" doc/adr/0013-deletion-via-tombstone-and-purge.md   # the entry
grep -n "continue in the copy" doc/adr/0013-deletion-via-tombstone-and-purge.md   # the alternative
cairn adr check                                          # clean
cairn adr graph ADR-0013                                 # edges as at <base>
cairn context mobile/lib/notes/editor/open_note_editor.dart   # the gone trap names the page's step
```

No Flutter gate: nothing under `mobile/` changes but one page.

## Risks

```yaml
f151_left_a_wider_window: the refresh stays after the pass, or an await
  sits between the page's apply and the drop; A's "one round trip" is
  then false. Shown by: step 1, or before_the_step failing
harness_one_envelope: the page's arrival and its step are one envelope,
  so nothing is dispatched between them; after_the_step is then
  "dispatched once the page's arrival returned", the same boundary
nothing_written_is_vacuous: a write under a forgotten id may be
  refused or recreate a row; kept_nowhere must fail under step 2's
  mutation, or it proves nothing
adr_0013_concurrent: D030 (backlog) edits ADR-0013's notes-only
  sentence; whichever lands second rebases, entries in date order
f151_rewrites_u016: F151's acceptance criteria update this task's
  window section; re-read 10-description.md with step 1
```
