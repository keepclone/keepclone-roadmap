# B170 log

Run under a lead (the maintainer away). The lead's brief took over the
status changes (no `roady task start` or `roady task review`), the
store commit, and gave permission to commit on the task branch
`fix/B170-sync-stuck-on-a-lost-call`, cut from `d7080225` in the
`agent3` slot. The plan was written at `0119513b`.

## Assumptions, checked at d7080225

```yaml
Served has two implementations:
  held. `impl Served for Session<ShellSecrets>` (actor.rs:356) and the
  tests' `impl Served for StandIn` (actor.rs:895); grep over core/
no binding or other crate matches on AccountError:
  held. Outside keepclone-core/src only that crate's own tests name it
  (account.rs, attachments.rs, account_keys.rs, live_*.rs,
  account_sync.rs)
refused() in sync.rs and kind_of in pass_log.rs end in a wildcard:
  held. `_ => Ending::Refused { .. ThisDevice }` and
  `_ => (LogLevel::Error, "other")`
lost_call() is used by Application::dispatch only:
  held. calls.rs:244 is its one caller
no new public type name:
  held. The change adds a variant and methods, no type
F150 and F151 done:
  held; both in the archive tier, and so are F152 and B162
```

## What moved since 0119513b

- Line numbers in the plan's Analysis moved (`record_cancel` is
  pass.rs:286, `lost_call` calls.rs:619, `follow_the_calls`
  actor.rs:476). Nothing they name changed shape.
- F152 parked the eight lifecycle commands (`Waiting::Lifecycle(Step)`
  in calls.rs, `parks` names them through `lifecycle::owns`). The
  plan's routing by ticket covers them: a lost ticket that is a parked
  command's is found in `self.parked` whatever its `Waiting` is, so a
  lost passphrase, kit or API key call is answered `lost_call()` as a
  device list is. A `Step` holds no account state; a typed secret in
  `Step::Setting` is dropped with the entry. A lost `Rewrapped` write
  may have been stored on the server, as a lost revocation (veto row
  7): the next `Passphrase` read shows the truth.
- No crate in the workspace sets `panic = "abort"`, and nothing in
  mobile/ passes `-Cpanic`; a `catch_unwind` in the binding does catch
  on the phone.

## During the work

- **`std::pin::pin!` in `caught` was a trap hit and undone.** The first
  version pinned the call with `pin!`; bindings.md's "The generator
  expands the whole crate" says `pin!` expands to `super let`, which the
  frb generator's `syn` cannot parse, and the binding crate's non-test
  code is what it expands. Replaced with `Box::pin` and a one-line
  reason. No codegen was run (the brief forbids it); the claim rests on
  that trap and on the `pin!` being gone.
- **The panic's message still reaches standard error.** Rust's default
  panic hook prints it, as for every panic in the process; frb's
  `setup_default_user_utils` is not called by this crate, and nothing
  here routes standard error into the person's log. The person's log is
  `CoreEvent::Logged`, which takes words from `pass_log.rs` only. Not
  changed here: a process-wide panic hook is outside the plan's files
  and boundaries. Written into the new bindings.md section.
- **sync.md is left as it is (veto row 11, re-checked after B162
  landed).** "Every request is bounded by phase" speaks of a request
  that never ends and stays true. B162's `push_unanswered` table says a
  push with no answer leaves the flag as it is; a lost push, told to the
  engine as a cancel, does exactly that. No sentence there became false
  or incomplete.
- **A drawing's ask still waiting its turn is skipped by `call_lost`**,
  as `command_arrived` keeps it waiting: no call carries its ticket yet,
  so a lost ticket naming it cannot come from a call. Not tested; it is
  the same guard `arrived` already has.
- **The binding's lost path is a sync method on `Served`** (no future):
  `call_lost` reaches no secure store and needs no await, unlike
  `arrived`, which may sign the device out.
- 2026-10-13 review round 1 at bee4b3e7: exit back, 1 finding (session.rs Session::call_lost, the link the shipped app uses, has no test: a no-op there leaves every test green; fix: one test in tests/session.rs over device.session()), 2 nits (the boxed call dropped outside the catch in actor.rs caught; one history sentence in bindings.md), no RFC; the reviewer ran its own probes (5 mutations, the generator run left the tree clean). The lead folds the nits into round 2.

## Review round 2

- Finding (Session::call_lost untested): added
  `a_lost_call_ends_its_pass_and_answers_its_parked_command_refused` in
  tests/session.rs over `device.session()` (`enrolled`, `opened`): a
  SyncPass's page and a parked Devices, both taken, both reported lost;
  the pass ends refused Internal, the list is answered refused Internal
  through `take_answers`. The reviewer's mutation (the `Held::Open` arm
  returning `Vec::new()` without the call) turns it red. The optional
  "same ticket after a sign-out raises nothing" case was left out: the
  ticket is already spent by then, so it could not fail.
- Nit 1 (drop outside the catch): `caught` now takes the call out of an
  `Option` once it resolved or panicked and drops it inside a second
  `catch_unwind`. New test
  `a_call_whose_drop_panics_still_hands_back_its_answer_or_its_loss`
  calls `caught` directly with a future that panics on drop; with the
  drop moved outside the catch it fails (the test process aborts).
  bindings.md says so in one clause and names the test.
- Nit 2: "This closes it anyway." removed from bindings.md.
- Folded into the one commit (`fee46e69`).
- 2026-10-13 review round 2 at fee46e69: exit accept, 0 findings, no RFC; the reviewer ran both mutations, the generator and the gates itself (1907 passed, 0 failed, 61 ignored).
