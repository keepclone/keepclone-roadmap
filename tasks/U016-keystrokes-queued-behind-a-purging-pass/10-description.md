# Pin and record that keystrokes reaching the core after their note's purge are lost and said, not rescued

# Abstract

A person types in a note while a sync pass runs, and that pass brings
in its deletion for good from another device. The core keeps a copy
of what it had taken (`B088`), but a keystroke that reaches the core
after the step that applied the tombstone finds no open note, is
refused, and is in neither note. `B119` says so in one sentence and
keeps nothing. The maintainer decided on 2026-09-26 that this stays
the answer (option A, no rescue) once `F151` has shrunk the window to
one round trip over the bridge. This task pins that boundary in a core
test, states it in the docs, and records it in ADR-0013 as a bound on
r4: what the copy keeps is what the core took.

# Context

Found during `B119`'s preparation, 2026-09-24/25 (its result's
"rescue_of_queued_keystrokes"); the design note
`doc/design-notes/2026-09-26-sync-off-the-command-path.md` left open
"whether U016's rescue into the copy follows once its window is one
round trip".

## The window

`F151` parked the record pass at the network: `SyncPass` answers
`Accepted`, every other command is served while a page or a push is
out, and each step ends in the open notes' refresh, with no command
served between the step's transaction and it
(`application/record.rs`). Keystrokes typed while the pull is out
are served, merged into the note's row, and are in the row the copy
is taken from. What is left is what reaches the core **after the
page's step**: keystrokes the shell sent between that step and the
editor going `gone` — `NoteChanged`, then `Note` → `NoteNotOpen`,
`OpenNote` → `NoSuchNote`, each one bridge round trip. At typing
speed that is a character or none.

`F151`'s `a_tombstone_drops_the_session_in_the_step_of_its_page`
(`core/crates/keepclone-core/tests/application_record.rs`) holds the
page carrying the tombstone with `a_pass_holding` and pins the second
half of the boundary: a `Note` read after the page's step answers
`NoteNotOpen`, `NoteChanged { Remote }` precedes the `PassFinished`,
and the copy holds what was typed before the pass. The first half —
an `Edit` dispatched *while* the page is held landing in the copy —
is this task's, over the same harness.

## When it can happen at all

```yaml
this_device_trash_first: >-
  ADR-0013 r5: a note in this device's trash gets no copy and its
  editor is locked (NoteInTrash); a trash that reaches this device
  first leaves no window
the_window_needs: >-
  the trash and the delete forever made elsewhere and both pulled in
  one pass while the person types here: realistically, this device
  offline while typing, reconnecting after the other device trashed
  and deleted the note for good
owed_nothing: >-
  a note that owed no edit at the tombstone gets no copy (r4 keeps an
  owed edit); after F151 that is a note first typed in after the step
```

## Google Keep, the yardstick

```yaml
known:
  - a note is deleted forever only from the trash (or its timer); a
    trashed note opens read-only ("Can't edit in Trash", with Restore)
  - Keep makes no copy of anything when a note is deleted
believed, not verified:
  - an editor open on a note deleted forever elsewhere closes, or its
    note leaves the list, at Keep's next sync; what was typed in the
    gap is gone without a word
```

So Keep loses at least what this app loses here, and says less.

## What ADR-0013 says

r4 (preference, the user's): "Neither silently discarding a returning
device's edits nor silently undoing a delete is acceptable, so an edit
for a purged note is re-created as a note of its own and the user is
told." Its 2026-09-24 revision (`B088`) names "the text of a note held
open" as what the copy keeps. `B119` keeps the letter of r4 (the loss
is said), but the characters are gone; this task bounds r4 in a
revision the maintainer authorised with the choice of A. ADR-0027 r5
is about a concurrent edit and is not engaged.

## The decision (options as put to the maintainer)

```text
SD  A: no rescue, after F151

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

| | What the person sees | Cost |
| --- | --- | --- |
| **A** no rescue | The editor closes on the list with B119's sentence; the banner leads to the review, where the copy holds everything but the last character or so. | One core test, docs, an ADR-0013 revision bounding r4 to what the core took. |
| **B** rescue into the copy | The editor stays open; the words continue in the copy; undo stops at the purge. A note that owed nothing still refuses, or gets a copy for one keystroke, which undoes a delete forever. | A session on the copy opened in the page's step, the purged id aliased, a `NoteReplaced` event and bindings, a mutable editor `noteId`; ADR-0013 widened. |
| **C** refuse earlier, name the copy | The editor closes a round trip or two sooner and opens the copy in its place; the person retypes the character or so. | `NoSuchNote` gains `kept_as`; the editor routes to the copy past its review; bindings regenerated. |

**Maintainer's answer, 2026-09-26: A**, after F151, with an ADR-0013
revision limiting r4 to "what the copy keeps is what the core took".
Why A: after F151 the loss is a character or none, in a sequence that
needs two acts elsewhere pulled in one pass while typing here, and it
is said; B pays a second path into the copy for that character and
still refuses (or undoes a delete forever) in the owed-nothing case; C
saves two round trips and skips the review; Keep makes no copy at all.

# Goal

The boundary A draws — the copy holds what the core took before the
page's step, a keystroke after it is refused, kept in no note and said
— pinned by a core test over F151's parked pass and written where it
binds: ADR-0013, the core's application API and sync pages, and the
mobile editor page.

# Acceptance Criteria

- A core test over F151's held harness shows: an `Edit` dispatched
  while the page carrying the tombstone is held answers `Edited` and
  is in the copy's text; one dispatched after the page's step answers
  `NoteNotOpen`, is in no note on either device, and nothing is stored
  under the purged id; the reopen answers `NoSuchNote`; one
  `DeletedElsewhere` notice and one copy.
- ADR-0013 carries a Revisions entry bounding r4 to what the core took,
  with the reasoning (one round trip, Keep, B and C weighed) and an
  alternative for the rescue; r4's claim text is unchanged;
  `cairn adr check` is clean.
- `core/doc/architecture/application-api.md` and `sync.md` state the
  boundary at the page's step; `mobile/doc/architecture/editor.md`
  states the window F151 leaves rather than "behind the pass", and
  that "What you typed last could not be kept." is the truthful
  sentence.
- `take_changed_open_notes`'s doc comment says a read or an edit
  answers `NoteNotOpen` and the reopen `NoSuchNote`.
- No message, bindings or shell code changes; B119's sentence stands.

# Evidence

- `B119`'s preparation and `50-result.md` (Findings to file)
- `F151`'s `30-plan.md` D2, D11 (the refresh in the page's step; the
  window), its held harness; `F150`'s `application_transfer.rs`
  harness it extends
- `core/crates/keepclone-core/src/account/notes.rs:388-412, 501-532,
  564-568`, `account.rs:321-332`, `keepclone-sync/src/apply.rs`
  (the tombstone arm), `fork.rs` (`deleted_elsewhere`) at 84607642
- `mobile/lib/notes/editor/open_note_editor.dart` (`gone`,
  `refusedAnAct`), `note_editor_screen.dart` (`_closeOnceGone`),
  `widgets/say_why_disabled.dart:92-96`
- `core/crates/keepclone-core/tests/application_rows.rs:284-360` and
  `mobile/test/notes/editor/note_purged_elsewhere_test.dart`: the
  sequence and the clause as pinned today
- `ADR-0013` r4, r5 and its 2026-09-24 revision; `ADR-0027` r5
- `B153` (the gone close's unawaited `leave()`, already in its
  description), `B161` (the view log after the drop), `B134`
