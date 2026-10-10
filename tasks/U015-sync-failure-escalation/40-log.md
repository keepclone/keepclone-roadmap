# Log

- 2026-10-09 lead: the preparer reported two signals: "the code contradicts a written rule today" (ADR-0032 §2's week-long ladder never reaches a push the server keeps refusing) and "hard to undo" (edits sit on one phone for good under a calm icon). RFC013, blocks U015. Point 3 dropped, no decision.
- 2026-10-10 preparer: RFC013 answered by the maintainer: option a, as rewritten before acceptance (a full phone named with its own fix; "report it to whoever runs your server", its details from F154's log; "Last successful sync" and "Last tried"; the core says which headline applies; the instant has one name). Title, abstract, goal and criteria re-scoped from "decide" to "record the answer and build it"; the open questions moved into Context as Decided; components gain mobile; impact 4→7, ease 5→4, ICE 196, consistency 7→5 (ADR-0032 §2's promise is false in the code today). U015 names F154 and does not depend on it: the sentence names no log and is true without one. Status stays backlog: preparing it is task-prepare's step.
- 2026-10-10 preparer: 30-plan.md rewritten for the build: the decision plan's options and old-client tables now live in RFC013's body; its V1-V6 are answered or carried into the RFC. New defaults V1-V7 for the lead to read.

## Execution (executor under the lead, branch fix/U015-sync-failure-escalation from b47e736e)

The lead's brief took over: the status commands (`roady task start`, `roady task review`), the store commit, and the commit in keepclone (permission given for this task).

Assumptions about the tree, checked at b47e736e (main moved from 6f0ea8a6; none of the commits since touch the status, the endings or the sync words this plan names):

- is_stale and is_stuck are computed in status.rs alone: held (grep over `keepclone-core/src`; messages.rs only declares them).
- the endings are written only in the five places: held (`last_ending`/`last_transfer_ending` assigned in `SyncState::record_refusal`, `record_transfer_refusal`, `record_transfer`, `Application::record_pass` and `record_ended`).
- nothing on disk records when a sync last completed: held. `AccountStatus::last_completed_pass` exists but is an engine field in memory (`engine.rs`), set only by a sync pass.
- has_undelivered_work is true while a picture refused with an unread status is owed: held. `owes_uploads` reads `blobs::pending` (state pending, not too large), and a rejected upload stays pending.
- the shell derives no loudness: held (no `Loudness` read outside `mobile/lib/sync`, one doc comment in `core_sync.dart`).
- no Dart outside mobile/lib/sync switches on Remedy: held (only test fixtures name `Remedy` values).

Plan facts corrected:

- "a flush does not pull" is false. The exit flush pulls unless it pulled recently (`pass.rs` `first_step`, `ExitFlush`). So `last_pull_failed` is set from a flush too when its pull drains; a flush that ends without draining leaves it as it was, because the core cannot tell "skipped the pull" from "pull failed" without a third state.
- whether a pass's pull drained is not visible to the application. The engine's `PassMoved` (what the last pass moved, cleared as a pass starts) gains `drained`, set where the pull writes `last_pull_at`. One field in `keepclone-sync/src/status.rs` and `pass.rs`, and its restatement in `keepclone-core/src/account.rs`; no wire, server or schema change.
- `at_risk` is set only when the remedy is `SyncNow` (the status only tries again), not "when the remedy is not FreeDeviceStorage": a broken status whose remedy is Report, UpdateTheApp or FreeSpace says its remedy sentence, so naming an at-risk headline there would be a headline no surface shows, and it would hide the inbound line under the rule "atRisk is not Inbound".
- a full disk cannot be made in a host test through the application: the engine's connection is private, `PRAGMA max_page_count` is per connection, and the storage-fault trigger raises SQLITE_CONSTRAINT, not SQLITE_FULL. So the full disk is proved in two pieces: a real SQLITE_FULL from a filled in-memory database through the core's `StorageError` conversion (unit test in `storage.rs`), and the derivation over a recorded full-disk ending (unit tests in `application/sync.rs` and `status.rs`). The "another fault on this phone" half runs through the real boundary (storage-fault trigger) in a host test.
- files the plan did not list, edited because the change needed them: `keepclone-sync/src/status.rs` and `pass.rs` (`PassMoved::drained`), `keepclone-core/src/account.rs` (its restatement), `keepclone-core/src/application.rs` (re-export of `AtRisk`), `core/bindings/flutter/src/third_party/.../messages.rs` (the `AtRisk` stub, which the guard there requires), `core/bindings/flutter/src/api.rs` (its exhaustive match over `StorageError` folds `DeviceFull` into `Database` on opening; no new kind crosses), `core/doc/architecture/sync.md` (`PassMoved`), `mobile/doc/slices/core/core.md` (the list of millis fields).
- the sync screen's two schedule readers became one: `_NextPass` read the schedule once a second for the countdown, and "Last tried" needs the same answer, so `_ScheduleReader` reads it once a second and hands it to both lines. Two timers asking the core the same question each second was the alternative.
- `inboundImpact` keeps a guard on a healthy status beside the plan's two conditions: an exit flush that skipped its pull leaves `last_pull_failed` as it was, so a healthy status can carry it.
- mutation check: with the ladder counted from `last_pull_at` again, the three ladder host tests fail (push refused, push working again, picture refused) and the rest pass; reverted.
- the bindings were regenerated four times: runs 1 and 2 equal by md5 over the generated files; the `api.rs` edit then changed one doc comment in `api.dart`, and runs 3 and 4 are equal. The "randomly pick one" check printed nothing.
- frames drawn at the tip 38768846 by a throwaway widget test (kept beside the frames, never committed) into `artifacts-38768846/`, ignored by this directory's new `.gitignore`.
- RFC013's `becomes_artifact` now names ADR-0032 (plan step 6), left uncommitted in the store for the lead.
