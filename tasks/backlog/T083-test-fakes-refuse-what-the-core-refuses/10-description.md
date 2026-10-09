# Let the test fakes refuse what the real core refuses

# Abstract

Many of the mobile tests' fake cores answer requests the real core
refuses; most read a note that no editor holds open, which is how a real
bug once hid ("Empty note discarded" was never said). Others accept a
trash or a close for any note, throw an error the real connection to the
core never throws, answer in an order the real client no longer
produces, or build a sync status the core never sends. A test over such
a fake can pass for an app that would fail on the device.

# Context

Found in `B120`'s review and execution, 2026-09-25.

## The core's rule

```yaml
core: Command::Note is refused NoteNotOpen for a note no session
  holds (application/editor.rs read_note, through absorb_unseen);
  mobile/doc/architecture/editor.md:406-411 says so and says "A fake
  that answers any read hides it, so the editor's fakes refuse a read
  once CloseNote was sent"
```

## Fakes that follow it, at f39b230

```yaml
mobile/test/notes/editor/open_note_editor_test.dart:1352-1363 _Core:
  _held set by OpenNote, cleared by CloseNote; Note when !_held ->
  NoteNotOpen (B120)
mobile/test/notes/editor/note_pictures_test.dart:91-100 _Note: the
  same (B120)
mobile/test/notes/editor/checklist_editor_test.dart _Core: refuses a
  Note read while no session holds the note (B121, d8f2e5a); none of
  that file's existing tests read after CloseNote
mobile/test/sync/status_fixture.dart aStatus: hasUndeliveredWork
  defaulted to false whatever queued and the owed pictures said, a
  status the core never answers; it now defaults to queued > 0 or a
  picture owed, as the core derives it (B138, found in its review)
```

## Fakes that do not, at f39b230

```yaml
mobile/test/notes/editor/note_editor_screen_test.dart:1129ff _Note,
  1184: Command_Note() => _read(), whatever was closed
mobile/test/support/fake_core_client.dart:18-35 FakeCoreClient:
  _alwaysDone by default, so a Note is answered Done
mobile/test/notes/list/notes_list_screen_test.dart:~70-116: no Note
  arm, so `_ => const Reply.done()` answers it and the editor pushed
  from the list never opens — its tests of the list under an editor
  run with no editor
others answering Command_Note() (grep, not each read):
  notes_list_pictures_test, notes_list_back_test,
  notes_list_new_note_test (97), note_checklist_body_test,
  note_editor_colour_test, note_editor_hashtag_test,
  sync/sync_screen_test
mobile/test/sync/copy_notice_test.dart, the copy review's world (at
  8c3fac5, :936-950): OpenNote and Note check the note exists and is
  open, but Trash and CloseNote fall to `_ => const Reply.done()`,
  answered done without checking that the note exists or that a
  session holds it (found in B145's review, 2026-09-26)
core/crates/keepclone-core/tests/application_editor.rs:208-219
  current_view: `_ => 0` folds any refusal into view 0; its comment
  "A note no session holds answers 0" reads as if the core answered a
  closed note, where it is the helper that answers 0 after a refusal
```

## A fake that answers out of order (B130, 2026-09-25)

Since `B130`, the real `BridgeCoreClient` hands the core one command
at a time. Each command is sent only once the previous one has
answered (`mobile/lib/core/bridge_core_client.dart:88-99`), so replies
come back in the order the commands were sent. The editor test's fake
can produce an order the real client never does. `_Holding.send`
(`mobile/test/notes/editor/open_note_editor_test.dart:1651-1660`, at
26eabe0) holds back the reply of every command its predicate names and
answers every other command at once. So `withholds((command) =>
command is Command_Note)` (for example `:58`, `:351`, `:460`) holds a
read while the edits sent after it are answered. `B130`'s execution
and review found this. Those tests still pass, but they exercise an
order that no longer happens. This is the same fault as the rest of
this task: a fake that answers what the client cannot. So the rule
widens: a fake refuses what the core refuses, and answers in the order
the client answers.

## A fake that throws what the bridge never throws (B142, 2026-09-26)

The pictures test's "a delete that throws" arranges a failure the real
client cannot produce. The bridge answers a command in one of three
ways besides its reply: `CoreRefused` (the core said no),
`CoreUnavailable` (the core has stopped) and `CoreAnsweredOtherwise`
(`mobile/lib/core/core_client.dart:51-110`,
`mobile/lib/core/bridge_core_client.dart:50-60`). The fake throws a
`StateError`:

```yaml
mobile/test/notes/editor/note_pictures_test.dart, at 2ad2b39b:
  104-105   _Note.removeThrows: "What a RemoveAttachment throws
            instead of answering"
  177-178   Operation_RemoveAttachment: if removeThrows is set, throw it
  1006-1030 'a delete that throws is logged as severe, with what it
            threw': removeThrows = StateError('closed')
```

The test passes because the editor's lock catches any throw, but what
it pins is the handling of an error the device never meets. Its
neighbour `attachThrows` (`:107-111`) already says it stands for
`CoreUnavailable` "as the bridge's typed calls meet it". The same rule
as the rest of this task: a fake fails the way the core and the bridge
fail. Surfaced around `B142`, which changed that test to pick the
`NotePictures` record now that the lock logs the same failure too (its
`50-result.md`).

## A status fixture the core never answers (U018's review, 2026-09-26)

`B138` made `aStatus` derive `hasUndeliveredWork` from `queued` and
the owed pictures. It still does not derive anything from
`notesWaitingForRoom`. In the core, that list is a subset of the
records the outbox holds, so a note waiting for room means `queued` is
at least 1 and the flag is set:

```yaml
core/crates/keepclone-core/src/application/status.rs:178-194 (84607642):
  notes_waiting_for_room: empty unless the account is Full; otherwise
  reported.queued_records filtered to note ids
core/crates/keepclone-core/src/account.rs:525-539: queued is the rows
  waiting to be sent, queued_records "the distinct records those rows
  belong to"; has_undelivered_work covers "a queued row"
mobile/test/sync/status_fixture.dart:13-57 aStatus: queued defaults to
  0, and hasUndeliveredWork follows queued and notesWithPicturesOwed
  only
mobile/test/sync/sync_screen_test.dart:106-121 'a full account is told
  what it costs and what is waiting': notesWaitingForRoom: ['note-1',
  'note-2'] with queued 0 and the flag clear - a status the core never
  answers
```

The test's assertions may still hold under a real status. The point
is that a screen under test can be handed a combination the device
never shows. `aStatus` either derives the missing fields (queued at
least the number of notes waiting, the flag set) or refuses the
combination. Every test that relied on the combination either states
what it tests under a real one or is filed.

## A fake that restores any note (F148's review, 2026-09-26)

`F148` gave the editor an Undo after its Trash, a `Restore` built
from the core and the note's id. The editor test's fake answers that
`Restore` for any id, not only the note it holds, so a `Restore`
that named the wrong note would pass every test but the one that
reads the id:

```yaml
mobile/test/notes/editor/note_editor_screen_test.dart, at 2f34edc0:
  1619-1629 _Note.refusesTrash / refusesRestore / deletedForever()
  1649-1652 Command_Trash(): refusesTrash, else Done - any note_id
  1653-1656 Command_Restore(): refusesRestore, else _restored() - any
            note_id
  1173-1190 'Undo sends one Restore naming the note, after its Trash':
            the one test that checks the id itself
```

The same rule as the rest of this task: the fake answers a `Trash`
or `Restore` naming a note it does not hold as the core answers one
(read in `application/`, `NoSuchNote` expected), not `Done`.

## Neighbours

`T079` (the checklist fakes' carets) and `T080` (the back test's
admission rule) are the same kind of fault — a fake misstating the
core — each on its own rule; `T080` was not widened because its
scope is one fake's filter rule. `T063` gathers the withholding fakes
into `test/support/`; if a shared "held" rule lands there, whichever of
the two goes second uses it.

# Goal

A fake core that stands in for the editor's commands refuses a read of
a note no session holds, the copy review's fake refuses a `Trash` or a
`CloseNote` the core would refuse, no fake throws an error the bridge
never throws, the status fixture builds only statuses the core
answers, and the core's own test helper says what it does with a
refusal.

# Acceptance Criteria

- Every fake listed above that answers `Command.note` refuses it
  `NoteNotOpen` unless an `OpenNote` for that note came after the last
  `CloseNote`; one that stands in for no editor at all is named in the
  result instead.
- `notes_list_screen_test.dart`'s fake answers `Note` with a note, so
  the editor its tests push opens.
- `copy_notice_test.dart`'s world answers `Trash` and `CloseNote` as
  the core does for a note that does not exist or that no session
  holds (the refusal each gets is read in `application/` first, not
  assumed), and done otherwise.
- `current_view`'s comment says the helper answers 0 on a refusal,
  and why that is what a test arranging a refusal wants.
- `open_note_editor_test.dart`'s `_Holding` answers in send order: a
  held reply also holds every reply sent after it, as the real client
  does. Each test that relied on the old order either states what it
  tests in the new order, or is removed and the log says why.
- `note_pictures_test.dart`'s "a delete that throws" arranges a
  failure the bridge produces — `CoreUnavailable`, or a `CoreRefused`
  with the failure the core gives a `RemoveAttachment` it will not
  take — instead of a `StateError`, and says which it stands for.
- `status_fixture.dart`'s `aStatus` cannot build a status with
  `notesWaitingForRoom` non-empty and `queued` below its length, or
  with the flag clear. It derives both or refuses the combination (an
  assert). `sync_screen_test.dart`'s full-account test, and any other
  test that relied on the combination, runs under a status the core
  answers.
- `note_editor_screen_test.dart`'s `_Note` answers a `Trash` or a
  `Restore` naming any note but its own as the core does (the refusal
  read in `application/` first), and `Done` only for its own.
- A test that turns red is a finding filed, not a test bent to pass.
- The mobile and core gates are clean.

# Evidence

- Source: `B120`'s review and execution, 2026-09-25.
- `mobile/doc/architecture/editor.md:406-411`
- `mobile/test/notes/editor/open_note_editor_test.dart:1352-1363`,
  `mobile/test/notes/editor/note_pictures_test.dart:91-100` (fixed)
- `mobile/test/notes/editor/note_editor_screen_test.dart:1129, 1184`,
  `mobile/test/support/fake_core_client.dart:18-35`,
  `mobile/test/notes/list/notes_list_screen_test.dart:70-116`
- `core/crates/keepclone-core/tests/application_editor.rs:208-219`
- `T079`, `T080`, `T063`: neighbours
- `B130`'s execution and review, 2026-09-25: the fake's order;
  `mobile/lib/core/bridge_core_client.dart:88-99`,
  `mobile/test/notes/editor/open_note_editor_test.dart:1625-1663`
- Widened 2026-09-26: `B121`'s `50-result.md` Findings ("T083 is
  smaller now"; the checklist fake done there), `B145`'s review (the
  copy review's `Trash` and `CloseNote`), `B138`'s review and result
  (`status_fixture.dart`'s flag, fixed there)
- Widened again 2026-09-26: the delete that throws a `StateError`
  (`mobile/test/notes/editor/note_pictures_test.dart:104-105, 177-178,
  1006-1030` at 2ad2b39b), filed by the lead after `B142`
- Widened again 2026-09-26: `U018`'s review, the status fixture's
  `notesWaitingForRoom` (`mobile/test/sync/status_fixture.dart:13-57`,
  `mobile/test/sync/sync_screen_test.dart:106-121`,
  `core/crates/keepclone-core/src/application/status.rs:178-194`, at
  84607642)
- Widened again 2026-09-26: `F148`'s `50-result.md`, "Findings to
  file", 5, the editor fake's `Restore` (and `Trash`) for any id
  (`mobile/test/notes/editor/note_editor_screen_test.dart:1649-1656`,
  at 2f34edc0)

- Noted by the lead on 2026-10-09 from T047's result: the core answers an empty body line as `spans: []`, while `lineSaying('')` and `noteSaying('')` in `mobile/test/notes/editor/note_fixture.dart` build one span with empty text. The recorded trash walk (`fixtures/golden-path/trash.json`, `trashedNote`) shows the core's shape; make the fakes match it here.
