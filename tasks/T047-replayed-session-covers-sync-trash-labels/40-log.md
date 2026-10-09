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
