# Log: B174

## Execution, 2026-10-07

Under the v2.1 lead: branch cut from d666ebff (main's tip), commit
permission passed on by the lead, no roady status command run.

Assumptions under "Definition of done":

- `_undoTheTrash` is the only Undo of the editor's trash — held. The
  other `restore()` calls in `mobile/lib/notes/editor/` are the locked
  editor's snackbar Restore (`_restoreHere`) and the more sheet's
  Restore (`_leave(restoring: true)`); neither follows the notice.
- The `_Note` fake's `refusesRestore` is what the notice tests use —
  held. The fake also has `closeTheAccount()`, which answers every
  command but `Note` and `CloseNote` with `NoAccount` as the phase gate
  does; the `NoAccount` test uses it rather than `refusesRestore`, so
  the Restore is refused by the same rule the core applies.

The core's refusals of a `Restore`, re-read at d666ebff (line numbers
moved from the plan's 688e613c):

- `application/session.rs:194-224` `out_of_phase`: `NoAccount` in
  `Phase::NoAccount`, `AccountNotOpen` in `Phase::Enrolled`.
- `application.rs:184` → `write_and_follow` → `write` 379-381:
  `write_meta(TrashedAt, None)`; `writes_into_the_note` (680-692) does
  not list `Restore`, so no `NoteInTrash`.
- `application/notes.rs:37-44, 174-193`: `NoSuchNote`/`RecordDeleted`
  → `NoSuchNote`; else `refusal()`.
- `account/notes.rs:681-688, 1220-1237` `apply_to_note`: `NoSuchNote`
  from `stored_note`, engine and document errors (`Storage`, `Record`,
  `OutOfBounds`) → `Internal` through `refusal()` (application.rs
  784-799).
- `AccountError::SignedOut` is raised only from a 401 (`keys.rs:276`)
  and a pass outcome; `AccountError::AccountFull` only by the transfer.
  Neither on this path. The preparer's list holds.

The plan said one `switch` in `_undoTheTrash`; it went in there, after
the `NoSuchNote` branch, rather than in a helper beside it, to keep to
the one function other editor tasks are not touching.

`mobile/test/auth/no_secret_is_rendered_test.dart:420` still expects
"That note could not be restored. Try again.": that is the trash
screen's own sentence (`trash_actions.dart`, built from `done:
'restored'`), not this one, and the Boundaries keep the list's
sentences as they are.

Lead, review round 1: exit accept, 0 findings, no RFC; the reviewer read the core restore path and ran three mutations. Noticed: the doc comment says Restore never meets SignedOut yet the arm lists it (the veto row allows it).
Lead: rebased onto main b01bcaf4 (clean, no overlapping hunks): tip 1e4679be; mobile gate re-run by the lead: format 0 changed, analyze clean, fvm flutter test +1805 passed.
