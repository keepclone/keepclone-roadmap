# Decide whether keystrokes queued behind the pass that purges their note are rescued into the copy

# Abstract

A person types in a note while a sync pass runs, and that pass brings
in its deletion for good from another device. The core keeps a copy
of what it had taken before the pass (`B088`), but what was typed while
the pass ran waited behind it, reached a note no longer open, and was
refused. Those characters are in neither note. `B119` says so in one
sentence and keeps nothing. This task decides whether that is the
answer, or whether they go into the copy.

# Context

Found during `B119`'s preparation, 2026-09-24/25; `B119`'s result
lists it as "rescue_of_queued_keystrokes".

## The window, at f39b230

```yaml
core/crates/keepclone-core/src/application.rs:
  146-152 dispatch(&mut self, ...): Command::SyncPass => return
    self.pass().await
  276-301 pass(&mut self): holds &mut self across
    self.account.sync_pass().await, then reproject, changed_notes,
    raise_notices, restate
core (B088): the copy is taken inside the pull, in keepclone-sync
  fork::deleted_elsewhere, from the stored document; every keystroke
  the core took before the pass began is in it (edit_note writes the
  note each time, account/notes.rs ~374)
core/crates/keepclone-core/src/account/notes.rs refresh_open_note
  (~464-491): the purged note's session is dropped
the queued Edit: reaches the core after the refresh, answered
  NoteNotOpen; the editor's notOpen reconcile sends OpenNote, answered
  NoSuchNote, and B119 closes the editor
```

The window is the whole pass, not only its pull: anything sent after
`SyncPass` was *dispatched* waits. A note this device owed nothing on
before the pass gets no copy and no notice at all (`ADR-0013` r4 keeps
an *owed* edit), so there the queued keystrokes are the only text at
stake.

## What ADR-0013 says

r4: "Neither silently discarding a returning device's edits nor
silently undoing a delete is acceptable, so an edit for a purged note
is re-created as a note of its own and the user is told." Its
2026-09-24 revision (`B088`) names "the text of a note held open" as
what the copy keeps, and settles **the copy's shape**: the note's
state and none of its history, a checkpoint of its own under a new id,
ranked first, pictures resealed.

`B119` keeps the letter of r4 — the loss is said, not silent — but the
characters are still gone.

## Options

```yaml
a_accept: the sentence is the answer; the window is one pass long and
  rare. Nothing changes. Cost: typed text lost, said.
b_rescue_in_core: an Edit refused because its note was purged in the
  pass it waited behind is applied to the copy (or to a new copy when
  none was made). The core knows the copy id (the notice carries it)
  and the edit's view names the purged note's view log, which the
  refresh dropped; the offsets would need rebasing onto the copy's
  document. Cost: a second path into the copy, offsets across a note
  change.
c_rescue_in_shell: the editor keeps its refused tail (it knows what it
  sent since the last answer) and, on NoSuchNote with a copy, writes
  the field's text into the copy. Cost: the editor reaching the copy,
  which B119 kept it from.
d_shorten_the_window: let a pass not hold the session for its whole
  run (T055, B117 touch the same lock), so fewer keystrokes queue.
  Cost: a larger change, and the window shrinks without closing.
```

## Open questions

- Is a one-pass window of typing, said but lost, acceptable under r4?
- If a rescue: which option, and does a note that owed nothing gain a
  copy because of keystrokes that arrived during the pass?

# Goal

A recorded decision on what happens to keystrokes queued behind the
pass that purges their note, and a task for its implementation if it
is not (a).

# Acceptance Criteria

- The decision is made with the maintainer and written where it
  binds: an ADR-0013 revision if it changes what r4 promises, else the
  core's sync architecture page.
- If it is a rescue, an implementation task (B) is filed and this one
  closes naming it.
- `B119`'s sentence, if it stays, is true of what the decision keeps.

# Evidence

- Source: `B119`'s preparation, 2026-09-24/25 (its
  `10-description.md`, "The keystrokes after the pull", and its
  `50-result.md`, Findings to file).
- `core/crates/keepclone-core/src/application.rs:146-152, 276-301`
  (at f39b230)
- `core/crates/keepclone-core/src/account/notes.rs:374, 464-491`
- `ADR-0013` r4 and its 2026-09-24 revision: the copy's shape
- `B117`, `T055`: the same lock, from the cost side
