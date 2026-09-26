# Decide whether keystrokes queued behind the pass that purges their note are rescued into the copy

# Abstract

A person types in a note while a sync pass runs, and that pass brings
in its deletion for good from another device. The core keeps a copy
of what it had taken before the pass (`B088`), but what was typed while
the pass ran waited behind it, reached a note no longer open, and was
refused. Those characters are in neither note. `B119` says so in one
sentence and keeps nothing. This task decides whether that is the
answer, or whether they go into the copy, and decides it against the
window `F151` leaves: one round trip over the bridge, not a pass.

# Context

Found during `B119`'s preparation, 2026-09-24/25; `B119`'s result
lists it as "rescue_of_queued_keystrokes". Re-read 2026-09-26 against
the design note `doc/design-notes/2026-09-26-sync-off-the-command-path.md`,
whose `still_open` asks "whether U016's rescue into the copy follows
once its window is one round trip".

## The window today, at ebeff18

```yaml
core/crates/keepclone-core/src/application.rs:
  146-152 dispatch: Command::SyncPass => self.pass().await
  276-301 pass(&mut self): holds &mut self across
    self.account.sync_pass().await, then reproject, changed_notes,
    raise_notices, restate
core/crates/keepclone-sync/src/apply.rs:216-225 apply_tombstone calls
  fork.rs:108 deleted_elsewhere in the page's transaction: a note owing
  an edit (due_at or outbox rows) and not in this device's trash is
  copied from the stored row, which holds every keystroke the core
  took (account/notes.rs:375 edit_note writes the note each time);
  fork.rs:172-211 keep_as_copy mints the copy's id and a sync_notices
  row { copy_id, note_id, cause }
core/crates/keepclone-core/src/account/notes.rs:488-521
  refresh_open_note: the purged note's session is dropped (after the
  whole pass, from refresh_after)
mobile/lib/core/bridge_core_client.dart: one command at a time (B130),
  so every keystroke sent after SyncPass was dispatched waits in Dart
mobile/lib/notes/editor/open_note_editor.dart:
  623-649 _sendEdit / _actRefused: a refused act sets refusedAnAct
  1042-1068 _afterRefusal / _endsWhenGone: NoteNotOpen -> reopen ->
    NoSuchNote -> gone
mobile/lib/notes/editor/note_editor_screen.dart:257-271 _closeOnceGone:
  "This note was deleted forever. What you typed last could not be
  kept." (the clause when refusedAnAct)
```

The window is the whole pass, not only its pull: anything sent after
`SyncPass` was *dispatched* waits. On a reconnecting link that is
seconds, bounded only by `B144`'s phase limits.

## The window after F151

`F151` parks the record pass at the network and moves the open-note
refresh into the page's step. Keystrokes typed during the pull's wait
are served before the page lands, so they are in the row the copy is
taken from. What is left is what reaches the core **after the page's
step**: keystrokes drawn between that step and the editor going
`gone` — the `NoteChanged` event, then `Note` → `NoteNotOpen`,
`OpenNote` → `NoSuchNote`, each one bridge round trip (milliseconds
on the host; the phone figure is the design note's open measurement).
At typing speed that is no character or one.

## When it can happen at all

```yaml
keep_only_deletes_forever_from_the_trash: known (Keep, and this app)
this_device_trash_first: >-
  ADR-0013 r5: a note in this device's trash gets no copy, and a
  trashed note's editor is locked (NoteInTrash). So a trash that
  reaches this device before the purge leaves no window: nothing
  typed after it is accepted, and nothing is copied
the_window_needs: >-
  the trash and the delete forever made elsewhere and both pulled in
  one pass, while the person types here. Realistically: this device
  offline while typing, then reconnecting after the other device has
  trashed and deleted the note for good
owed_nothing: >-
  a note that owed no edit gets no copy (ADR-0013 r4 keeps an owed
  edit); after F151 that is a note first typed in during the
  milliseconds after the step
```

## Google Keep, the yardstick

```yaml
known:
  - a note is deleted forever only from the trash (or by the trash's
    own timer); a trashed note opens read-only ("Can't edit in Trash",
    with Restore) - from Keep's Android client, not re-checked on a
    device this session
  - Keep makes no copy of anything when a note is deleted; it has no
    conflict copy for a deletion at all
believed, not verified:
  - an editor open on a note deleted forever elsewhere closes, or its
    note leaves the list, at Keep's next sync; what was typed in the
    gap is gone without a word
unverified: B119's result records the same; the docs claim nothing
```

So Keep loses at least what this app loses here, and says less.

## What ADR-0013 says

r4 (preference, the user's): "Neither silently discarding a returning
device's edits nor silently undoing a delete is acceptable, so an edit
for a purged note is re-created as a note of its own and the user is
told." Its 2026-09-24 revision (`B088`) names "the text of a note held
open" as what the copy keeps and settles the copy's shape: the note's
state and none of its history, a new id, ranked first, pictures
resealed. `B119` keeps the letter of r4 — the loss is said, not
silent — but the characters are still gone. ADR-0027 r5 ("losing one
side of a concurrent edit silently is not acceptable") is about a fork
and is not engaged: a purge is not a concurrent edit.

## The options, for the maintainer

```text
SD  A: no rescue (today's B119 clause), after F151

 field    editor + client       actor                Session / engine              server
  | 'a'     |                     |                     |                              |
  +-------->| Edit a ------------>| dispatch ---------->| merge 'a' into X (1 tx)      |
  |         |<-- Edited ----------|                     | pull parked ---- GET page -->|
  | 'b'     | Edit b ------------>| dispatch ---------->| merge 'b' into X (1 tx)      |
  |         |<-- Edited ----------|<-- Arrived(page) -----------------------<-- page --|
  |         |                     | page step (1 tx) -->| tombstone X; X owes 'ab':    |
  |         |                     |                     |   copy Y = X's state; forget |
  |         |                     |                     |   X; X's session dropped     |
  |         |<-- NoteChanged X, NoticeRaised Y ---------|                              |
  | 'c'     | Edit c ------------>| dispatch ---------->| X not open                   |
  +-------->|<-- NoteNotOpen -----|                     |                              |
  |         | OpenNote X -------->|-------------------->| no such note                 |
  |         |<-- NoSuchNote ------|  gone: the editor takes nothing more               |
  | closes: "This note was deleted forever. What you typed last could not be kept."    |
  | list's banner -> review: Y holds 'ab'; 'c' is in neither note                      |
```

```text
SD  B: rescue into the copy, after F151

  ... as A up to the page step, which also opens a session on Y and
      moves X's view log to it (the text is the same at the step)
  | 'c'     | Edit c (names X) -->| dispatch ---------->| X purged -> Y: merge 'c'     |
  |         |<-- Edited + NoteReplaced { X -> Y } ------|   into Y (1 tx), due now     |
  |         | re-points: noteId = Y; says "deleted forever on another device; you are  |
  |         |   now typing in a copy"; the screen stays open                           |
  | 'd' --->| Edit d (names Y) -->|-------------------->| merge 'd' into Y             |
```

```text
SD  C: refuse earlier, name the copy, after F151

  ... as A up to the page step; the core remembers X -> Y until CloseNote X
  | 'c'     | Edit c ------------>| dispatch ---------->| X purged                     |
  +-------->|<-- NoSuchNote { X, kept_as: Y } ---------|                              |
  |         | gone at the first refusal (one round trip, not three); closes and       |
  |         | opens Y's editor: "deleted forever on another device; kept here as a    |
  |         | new note. What you typed last could not be kept." The person retypes 'c'|
```

| | What the person sees | Cost | When |
| --- | --- | --- | --- |
| **A** no rescue | The editor closes on the list: "This note was deleted forever. What you typed last could not be kept." The banner leads to the review, where the copy holds everything but the last character or so. | Core: none but a test. Shell: none. Docs: the boundary in the core's sync page, the application API page and the editor page; an ADR-0013 revision bounding r4 to what the core took. | After F151: before it the window is a pass and the loss can be a sentence; F151 makes it one round trip. |
| **B** rescue into the copy | The editor stays open; the words continue in the kept copy; nothing is lost. Undo stops at the purge (the copy has no history). A note that owed nothing has no copy, so there the keystroke is still refused (two behaviours), or a copy is made for one character, which undoes a delete forever. | Core: a session on Y opened in the page's step, X's view log moved to it, X aliased to Y until `CloseNote`; a new event or reply variant (`NoteReplaced`), bindings regenerated. Shell: the editor's `noteId` becomes mutable (pictures, labels, gone, the discard of a new note all key on it); B119's close becomes a re-point, and an unhandled variant would meet B142's lock with a false sentence. Docs: ADR-0013's 2026-09-24 revision widened ("and what is typed into it afterwards"). | After F151 only: the step it hangs on is F151's. |
| **C** refuse earlier, name the copy | The editor closes one round trip sooner and opens the copy in its place, with the sentence; the person retypes the character or so that was lost. | Core: purged ids remembered per session; `Failure::NoSuchNote` gains `kept_as: Option<String>`, answered to `Note`/`Edit`/`OpenNote` of a purged open note; bindings regenerated. Shell: `_endsWhenGone` reads the copy and the screen routes to its editor; the copy is opened past its review. Docs: application API page, editor page; ADR-0013 as A. | Either; but before F151 it shortens a pass-long window by two round trips, which is nothing. |

## Recommendation: A, closed once F151 has landed

- **From the person's side the loss after F151 is a character or none**,
  typed in the milliseconds between the page's step and the editor
  closing, in a sequence that needs the note trashed and deleted
  forever elsewhere and both pulled in one pass while they type here.
  The sentence names it, and everything before it is in the copy.
- **B pays a second path into the copy for that character**: a view log
  moved across a note change, an alias every note-id command resolves,
  a mutable editor id, and a message change — and it still refuses in
  the owed-nothing case, or undoes a delete forever over one keystroke,
  which r4's second half forbids.
- **C's gain is two bridge round trips and a shortcut past the review**
  the copy notice already leads to; the review is where keep-both or
  keep-one is decided, so skipping it costs something of its own.
- **Keep** makes no copy at all and, as far as is known, says nothing.
  A already does more than the yardstick; this is not an anomaly Keep
  avoids.
- **It waits for F151.** Before it the window is a whole pass and the
  loss can be a sentence; closing U016 on today's window would record a
  loss nobody has agreed to. F151's own acceptance criteria update this
  description with the window it leaves; U016 closes on that.

## Open questions (for the maintainer)

- Is A accepted: a character or so, typed after the page's step, lost
  and said, with r4 bounded to "what the core took"?
- If not A: B or C; and for B, does a note that owed nothing gain a
  copy because of a keystroke that arrived after its tombstone?

# Goal

A recorded decision on what happens to keystrokes that reach the core
after the page that purges their note, and — for A — the boundary
written where it binds and pinned by a test; for B or C, an
implementation task.

# Acceptance Criteria

- The decision is made with the maintainer and written where it
  binds: an ADR-0013 revision, since every option changes or bounds
  what r4 promises, and the core's sync architecture page.
- If it is a rescue (B or C), an implementation task (B) is filed and
  this one closes naming it.
- If A: a core test, over F151's held harness, shows an `Edit`
  dispatched while the pull carrying the tombstone is parked is in the
  copy's text, and one dispatched after the page's step is refused
  `NoteNotOpen`, is in no note, and makes no second copy or notice.
- `B119`'s sentence, if it stays, is true of what the decision keeps,
  and the editor page's paragraph states the window F151 leaves rather
  than "behind the pass".

# Evidence

- Source: `B119`'s preparation, 2026-09-24/25 (its
  `10-description.md`, "The keystrokes after the pull", and its
  `50-result.md`, Findings to file)
- `doc/design-notes/2026-09-26-sync-off-the-command-path.md`
  (`purged_note`, `still_open`)
- `F151` (the refresh in the page's step; "U016 re-read"), `F150`
- `core/crates/keepclone-core/src/application.rs:146-152, 276-301`,
  `account/notes.rs:375, 488-521, 556`,
  `core/crates/keepclone-sync/src/fork.rs:108, 172-211`,
  `apply.rs:216-225` (at ebeff18)
- `mobile/lib/notes/editor/open_note_editor.dart:623-649, 1042-1068`,
  `note_editor_screen.dart:257-271`,
  `mobile/lib/core/bridge_core_client.dart`
- `core/crates/keepclone-core/tests/application_rows.rs:337` and
  `mobile/test/notes/editor/note_purged_elsewhere_test.dart`: the
  sequence and the clause, as pinned today
- `ADR-0013` r4, r5 and its 2026-09-24 revision; `ADR-0027` r5
- `B117`, `T055`: the same lock, from the cost side; `B142`, `B153`:
  the editor's other failures
