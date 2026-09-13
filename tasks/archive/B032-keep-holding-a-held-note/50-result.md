# Result: B032

## Commit

```text
fix(notes): keep holding a held note, so an older version never wins

A held version is released when the editor closes or at the next launch,
and nothing that pulls waits for either. A version arriving in between
was applied, because the note was no longer open; the release then wrote
the older held version over it and kept the newer one as the "copy", so
the user's text was gone from the device. A version held just before a
release's transaction was deleted by it for the same reason.

A note already holding a version now holds the next one too, deciding
and holding in one transaction, and a release reads what is held inside
its own.

Closes B032
```

## Summary

Two gaps, one rule. `holdIfEditing` asked only whether an editor was open,
so a version arriving after the editor closed but before its release ran
was applied under the hold. That happens at launch, because the release is
unawaited, and in `endSession`, which removes the note from `_openNotes`
first. `_release` was handed a version its caller had read, so a newer one
held in between was written over and then deleted.

Now:

```yaml
holdIfEditing:
  holds_when: a version is already held for the note (read from the table),
              or the note is open and owes a snapshot (as before)
  atomicity: the decision and the upsert are one Transactor.run
  _heldNotes: added inside that transaction, before the commit
_release:
  takes: a note id
  reads: the held version, first thing inside its transaction
  no_row: nothing is written, copied or announced
  order_inside: unchanged (snapshot → withdraw → copy → write held → release)
callers: endSession and releaseHeldVersions pass ids
unchanged: app.dart, sync code, schema, isHolding / isFrozen, the no-hold path
```

Where to look: `note_service.dart` `holdIfEditing` / `_mustWait` /
`_release`, and the new tests at the end of the group
`a version arriving under a live editor`.

## Changes

```yaml
frontend/lib/notes/domain/note_service.dart:
  holdIfEditing decides (new _mustWait) and holds in one transaction;
  _release(String noteId) reads inside its transaction and does nothing
  without a row; endSession and releaseHeldVersions pass ids; doc comments
  of those, and of _heldNotes, say why
frontend/lib/notes/data/held_note_version_repository.dart:
  hold's doc comment: a later version can arrive after the session too, and
  the caller wraps it in its transaction. No behaviour change
frontend/lib/notes/domain/note_record_handler.dart: heldInstead doc comment
frontend/lib/sync/domain/record_handler.dart: heldInstead doc sentence only
frontend/test/support/test_services.dart:
  optional `transactor` and `heldVersions`; unset, today's wiring
frontend/test/notes/editor_session_test.dart:
  two seams in the file (_InterleavingTransactor, _InterruptedHeldVersions),
  helpers aNoteHoldingAVersion and relaunch, aSettledNote takes `on:`, and
  six tests
doc/adr/0030-versions-arriving-under-a-live-editor.md: the §2 sentence
frontend/doc/architecture/editor.md:
  fourth table row and its paragraph, endSession and launch paragraphs,
  "second row", and the trap "A hold outlives its session, so whether a
  note is open does not decide whether a version applies"
doc/architecture/sync-loop.md: the live-editor paragraph
frontend/doc/architecture/outbox-gate.md: what frozen-by-owning-domain is today
frontend/doc/architecture/settings-and-bootstrap.md: the one non-overwrite case
```

## Tests

```yaml
new, group 'a version arriving under a live editor':
  - still waits after a relaunch, while the note holds one
  - is kept by the launch release when sync pulls it first
  - keeps what the local text forked off when it replaces a held one
  - is kept by a launch release that had already decided to run
  - is kept by a closing editor that had already decided to release
  - is never left held on a note whose release has committed
before the fix: all six failed; the seven existing tests in the group passed
risk checks, on the fixed tree with one guarantee broken at a time:
  _release reading before its transaction: exactly the two "already decided" tests fail
  holdIfEditing without its transaction: exactly the "release has committed" test fails
existing, unedited: the group's seven tests and sync_engine_test.dart stay green
fvm flutter analyze: No issues found
fvm flutter test: All tests passed (2313; baseline 2307)
cairn arch check: no findings
cairn adr check: no findings
grep "_release(HeldNoteVersion": nothing
grep -c "holds the next one too" ADR-0030: 1
cairn context note_service.dart: lists "A hold outlives its session…"
git diff --stat app.dart sync_engine record_gateway database: empty
by reading: editor.md and sync-loop.md say a note already holding a version
  holds the next one; neither says a hold happens only under an open editor
  with an unassembled edit
not run: the by-hand stack checks, which the plan does not name
```

## Documentation

- ADR-0030 §2 gains the one sentence. It has no Revisions entry and no
  `revised` date, as decided in preparation. The dated revision entries in
  ADR-0024 and ADR-0027 that quote the old condition are history, so they
  are unchanged. The ADR has no reverse edges.
- `editor.md` carries the rule, both release paragraphs and the trap.
  `sync-loop.md`, `outbox-gate.md` and `settings-and-bootstrap.md` say the
  same where they describe when a version is held. The last two were not
  in the plan's list, so they were added to it and logged.
- Left alone: `persistence.md` calls `held_note_versions` "versions waiting
  for an editor to close". That was already loose before this task,
  because the launch release existed, and it does not say when a version
  is held.

## Follow-up

- **The accepted consequence stands.** A note whose release throws goes on
  holding every arriving version, and its outbox stays frozen until a
  later release, as the description says.
- **Unverified, found while reading `forget`: a purged note may come back
  through its hold.** `NoteRepository.forget` deletes the note, its labels,
  attachments and purge request, but not its `held_note_versions` row.
  Reading suggests that a tombstone for a note holding a version leaves the
  row behind, and the next release would `_writeWholeNote` the note back,
  with a copy beside it. This predates the task and has not been
  reproduced. It is a candidate bug for task-create.
