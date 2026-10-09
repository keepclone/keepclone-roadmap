# Log

- 2026-10-09 lead: the preparer recommended deprecating T034 (every filed criterion met by an existing test) and named one gap: no single test at the facade has an open note with typed text not yet due when a fork arrives and checks both "note moved" and "copy kept with the text". Lead's decision: keep T034 as that one test (V2 to V5), since the gap is real and the work is one test file. Readied; core slot, after T033 and T031.

## Execution (executor, core slot)

Plan assumptions, checked on the branch cut from `ce56ee9c`:

- held: `application_view.rs` has `a_window_a_fork_will_reset`,
  `runs_past_the_horizon`, `pulled` and `Window::edit`; `sync_as`
  answers every call until its own `PassFinished` and never moves the
  clock.
- held: `owes_an_edit` (still `fork.rs:154`) is `due_at.is_some()` or
  outbox rows, so a `due_at` still ahead counts.
- held: `refetched` (still `pass.rs:429`) calls `seal_open_records`
  after the pull and refetch.
- held: the horizon copy is pushed in the pass that made it. The new
  test shows it: the shell runs no second pass, and the other device
  still pulls the copy.
- held: no other task edits `application_view.rs`.

The test passed on the unchanged tree, so V5 did not apply. The plan's
V1 (deprecate) was overruled by the lead before execution; V2 to V5 were
followed as written.

- 2026-10-09 lead: executor tip 26e11664, one commit over ce56ee9c (main); no signal. Reviewed at 26e11664 in agent3, detached at the tip (agent2 holds T031; the branch ref stays).

- 2026-10-09 lead, review round 1: exit accept, 0 blocking findings, 2 nits (in the result under Noticed), no RFC; the reviewer ran every probe itself in agent3. Tip 26e11664, one commit over ce56ee9c (main); accepted.
