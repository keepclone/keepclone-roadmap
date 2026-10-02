# Keep a core build from using another checkout's compiled code

# Abstract

Several checkouts of this repository build the Rust core into one shared
build directory, and a build in one has picked up code compiled in
another. A test run can then pass or fail on code that is not in the
tree being tested, which is why plans today name a build directory by
hand or touch sources to force a rebuild.

# Context

- `F125`'s `50-result.md`, Tests: "The shared target served another
  checkout's artifacts more than once"; the numbers were taken only
  after touching every `.rs` file.
- Ready plans now name a target by hand, for example
  `CARGO_TARGET_DIR={keepclone}/agent2/core/target` in
  earlier plans and `.../keepclone/core/target` in `B092`'s plan, and
  some touch the edited sources first to force a rebuild.
- The lead's note: "a task 'give each checkout its own target or key
  artifacts by path' is worth filing if it keeps biting".

Where the shared target is configured was not checked (an environment
variable, or a cargo config outside the repository). The fix may be a
line in `doc/toolbox.md` and `core/CLAUDE.md` rather than code.

# Goal

A core build and test run in one checkout only uses what that checkout
compiled.

# Acceptance Criteria

- Each checkout builds into its own target (or artifacts are keyed so
  that one checkout cannot use another's), and the documented core
  commands say how.
- Plans no longer need to name a target or touch sources to get a
  correct build.

# Evidence

- `F125`'s `50-result.md` and `40-log.md`
- `B092`'s `30-plan.md`, Definition of done
