# Log: T047

## Preparation, 2026-10-09 (main 464892b1)

- The filed abstract said a test "has nothing to replay and the fake
  throws". Only `FakeCoreClient.replaying()` throws, and only
  `test/core/golden_path_test.dart` uses it. Every screen test answers
  with hand-built values instead, so the gap is values nobody checks,
  not a throw. The description now says that.
- `F112` V12 already found that a real screen cannot drive the file in
  its fixed order. That is why the plan adds a lookup of one recorded
  reply (V6) rather than asking a screen test to replay a whole walk.
- A second device's command written as a step would carry picture
  bytes or the joining secret, and would shift the shell's command ids
  that `Origin::Local` events name. Hence arrangements in Rust (V3).

## Execution, 2026-10-09 (branch `test/T047-record-the-other-walks`, cut from main f3c63e77; tip b58f7085)

The lead started the task and took over the status commands, the
store's commits and `roady task review`; it gave permission to commit in
the repository.

Assumptions:

- Held: `fixtures/golden-path.json` was read by `golden_path.rs` and
  `golden_path.dart` only, and named in `mobile/doc/slices/core/core.md`,
  `doc/toolbox.md`, `core/doc/architecture/bindings.md` and the doc
  comments (`git grep golden-path`). `bindings.md` also quotes an
  analyzer output naming `golden_path.dart:127`; that is a recorded run,
  left as it was.
- Held: `FakeCoreClient.replaying` was called from
  `test/core/golden_path_test.dart` only.
- Held, with a different shape: `tests/session.rs` joins a second device
  with `server.mint_api_key()` and the recovery code decoded from the
  first device's `KEYRING_ENTRY`; `golden_path.rs` does the same over a
  `Session`. `two_devices.rs` builds `Account`s, not `Session`s, so it
  was not reused.
- Held: `MarksOn` is on main (B043).

What the replay showed, and where the plan moved:

- The second device's edit was refused `ViewOutOfDate { held: 1 }` when
  sent with view 0 after the title: a note reopened answers view 1. The
  arrangement reads the note first and edits in the view it answers.
- V9 needed more than a toggle and a `MarksOn`: after `closeView` the
  note is closed, and reopened it is view 1, so the walk opens it, reads
  it (as the editor does), toggles bold, asks `MarksOn` and closes it:
  steps 11-15. Steps 1-10 are unchanged (`git diff f3c63e77 -M` shows
  only `about` lines removed).
- No clock move was needed for another device's edit to go out: a close
  makes the edit due, and the next pass sends it (Risk 1 did not occur).
- The second device opens at the first arrangement, not before step 1:
  a walk with no arrangement opens none.
- A pass's step carries the events of every call driven to its end,
  `passFinished` last: the replay drains `take_call` after every step,
  as a binding does.
- A hole no step has bound yet used to panic and lose every earlier
  mismatch; `fill` now answers the hole's name and the walk stops there
  with what went wrong before it reported. That is what made writing a
  walk from the replay's output work.
- Added beside the plan: `#[serde(deny_unknown_fields)]` on a walk and a
  step, so a misspelt `before` fails; `no_step_carries_bytes`;
  `no_step_name_stands_twice_in_a_walk`.

Rebased onto main 2654b76c (T046) at the lead's request with no
conflict, `doc/toolbox.md` included; new tip 497a0510. Every check
rerun clean: core 1757 passed, mobile 2077 passed.

Finding (not fixed, outside the Boundaries): the core answers an empty
body line as `spans: []`; `lineSaying('')` and `noteSaying('')` in
`note_fixture.dart` build it as one empty span. Seen in the trash walk's
`trashedNote`.

- 2026-10-09 lead: review round 1 at 497a0510, exit accept with 2 small findings and 3 nits, no RFC; the reviewer ran every probe itself and wrote nothing in the store (its findings are in the lead's brief for round 2). The lead sends it back for one round: the two findings (the no-secret and no-bytes tests look at command and reply but not at events; the replaying fake sends a pass's events before the reply while the real binding sends them after) are small, in files the task touches and inside its Boundaries, so they are fixed in the task.

## Review round 1 (answered at tip 75323eef, amended into the one commit)

- No-secret and no-bytes looked only at command and reply. Both now go
  through `Step::values`: command, reply, `events` and `eventsAfterReply`
  (the holes test too). A planted `"bytes": [1], "secret": "s"` failed
  both tests, once in a trash `events` entry and once in a pictures
  `eventsAfterReply` entry. Both plants were removed.
- The fake sent a pass's events before its reply. The binding sends
  what `serve` raised before the reply and what each arrival raised
  after it (`actor.rs` Dispatch and Arrived). So a step now records the
  two apart: the replay keeps `dispatch`'s events in `events` and the
  drained calls' events in `eventsAfterReply`. The four pass steps
  (sync 2 and 6, pictures 2 and 4) split as one `statusChanged` before
  the reply and the rest after it. The fake raises `eventsAfterReply`
  on a `Timer.run` after the reply completes. A first version used the
  reply future's `then`, and its order test also passed against the old
  order: a broadcast stream hands over one event per microtask,
  interleaved with the caller resuming. With the timer, the test fails
  against the old order (`Expected [statusChanged]`, actual all five).
- Nits: pictures step 3's `what` now says the device lacks the bytes
  while the account holds them (hence `delivered`). The checklist walk
  gained step 13, `marksOnPlainText`: `marksOn` over the first row,
  answered all false. The screen test answers `MarksOn` with it instead
  of the typing walk's bold word. The result now says the typing diff
  rewords the `about` lines.
- Rerun: core 1757 passed, mobile 2078 passed, the rest clean.

Rebased onto main 295fee67 (D014, T050) after review round 2, no
conflict; new tip b2bd3f89. Every check rerun clean: core 1758 passed,
mobile 2078 passed.

- 2026-10-09 lead: review round 2 at 75323eef, exit accept, 0 findings, no RFC; the reviewer ran every probe itself, including the binding's event order (one statusChanged before the reply, the rest after, actor.rs:405-428). Then rebased by the executor onto 295fee67 with no conflict and every suite rerun; no new review. Reviewed in slot agent3 detached at the tip. Accepted at b2bd3f89.
