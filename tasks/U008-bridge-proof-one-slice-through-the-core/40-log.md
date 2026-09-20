# Log

## Baseline, before the first edit

Run on a clean tree at `main` (`ede032f`):

```text
cd core && cargo fmt --check                           clean
cd core && cargo clippy --all-targets -- -D warnings   clean
cd core && cargo test                                  487 passed, 0 failed,
                                                       20 ignored
cairn adr check                                        no findings
cairn arch check                                       10 findings (unused)
cd frontend/packages/keepclone_core &&
  flutter_rust_bridge_codegen generate                 no diff on the five
                                                       committed files
```

No line's output contradicted its own expectation, so the gate is sound
as written.

## The branch is cut from `agent1`, not from `main`

The skill says `main`. The task's own Evidence names
`doc/design-notes/2026-09-20-shell-over-the-core-the-cut-and-the-order.md`,
which exists only on `agent1` — `agent1` is `main` plus one commit, and
that commit is exactly that note and its index row. The write-up has to
argue with a note that is not on `main`, and its index row has to be
added to a file that is not on `main` either.

Taken: cut from `agent1`. The gate's `main...HEAD` lines still answer
what they were written to answer, because the extra commit touches only
`doc/design-notes/`, which both of those lines already filter out.

## roady cannot find the store from a nested worktree

`roady roadmap store` run in this worktree answers
`…/.claude/worktrees/roadmap`, which does not exist: the marker file
says `store: ../roadmap` and resolves it against the worktree root,
which here is two directories below the checkout rather than beside it.
Every `roady` call in this session is therefore made with the store
itself as the working directory, where discovery finds the board and
answers. Filed as friction.

## The generator reads the whole crate, and `std::pin::pin!` stops it

`flutter_rust_bridge_codegen generate` failed with

```text
Error: unexpected token, expected `;`
```

and no file, no line and no item. What it does is run `cargo expand
--lib` over the whole crate and `syn::parse_file` the result — not just
the module `rust_input` names. The spike had borrowed the sync engine's
test support by `#[path]`, as `keepclone-core`'s `tests/account_sync.rs`
does, and `support/mod.rs` calls `std::pin::pin!`, which expands to

```rust
let mut future = 'p: { super let mut pinned = future; … };
```

`super let` is syntax `syn` 2 does not parse, though `rustc` does. Found
by dumping the generator's own input (`--dump-all` writes
`<crate>/target/frb_dump/source/cargo_expand.rs`) and feeding it to a
throwaway `syn::parse_file`, which named line 1932.

Taken: borrow `support/fake_server.rs` alone — the file that would
actually drift if copied — and restate the twelve-line `ManualClock`
in the spike. `block_on` is not needed: the actor thread has a tokio
runtime. The plan's "copying fake_server.rs into the spike" rejection
stands; nothing is copied.

## The generated crate cannot compile before it is generated

`api.rs` has to name `crate::frb_generated::StreamSink`, and that type
only exists once the generator has written `frb_generated.rs`. The
generator in turn needs `cargo expand` to succeed. The way out is a
twelve-line stand-in `frb_generated.rs` that invokes
`flutter_rust_bridge::frb_generated_boilerplate!` and nothing else; the
first `generate` overwrites it. Worth knowing before unit 4 starts a
second binding crate from nothing.

A failed `generate` leaves a **partially written** `frb_generated.rs`
behind, so the next `cargo build` fails on the previous attempt's
leftovers rather than on the current source. Restore the stand-in
before re-running.

## The two readings are two commits, in that order

`CoreSignal` (the enum with fields) makes the generator refuse until
`freezed` is in the app's `dev_dependencies`, which is the trap on
`bindings.md` firing on schedule. The iteration measurements are taken
on the struct-with-`kind` reading first, before `build_runner` is in the
app at all, so that what `build_runner` adds is a separate number.

## The event says what moved, not who moved it

Every `NoteChanged` reaches the shell, including the one raised by the
keystroke the shell has just issued, so the editor cannot tell its own
echo from another device's edit. The slice works around it with a
counter in `NoteEditorCubit` (`_ownEditsInFlight`). That is the wrong
place for it and the write-up says so: the proposed event carries an
origin.

## The measurement's first reading was wrong, and why

Three readings of the keystroke against one note reported the last one
as the slowest by a factor of two: `edit_note` writes the whole document
on every operation, so the note the earlier readings grew is what the
later one is measured on. Each reading gets a note of its own, warmed
identically, and the harness says so in its own doc comment. The first
numbers taken (async 4483, sync 6857, in-Rust 7828 µs) are discarded.

Because the keystroke number is mostly the core's document write, an
empty-call probe was added — `ping`, `ping_blocking`, `ping_actor`,
`ping_actor_blocking` — so the bridge's own cost can be stated rather
than inferred. That is one extra `api.rs` surface the plan did not name;
it is measurement scaffolding and dies with the branch.

## Choice 5 was answered with evidence, not argued

The plan's optional step wanted a backend of its own to show the actor
thread's runtime satisfies `reqwest`'s reactor. Enrolment does not exist
in the facade, so the spike proves the same claim directly instead: a
`#[test]` builds the same `new_current_thread().enable_all()` runtime on
a thread of its own and `block_on`s a real `NativeHttp` request against a
`TcpListener` opened in the test. Green. No stack was brought up and the
machine-wide compose stack was not touched.

## The done gate's last line reads the commit, not the branch

`git diff --name-only main...HEAD | … | wc -l # 0` cannot hold on a
branch that by design carries the throwaway spike. The plan says that
block is "run on the commit prepared for `main`", so the line is run as
`git diff --name-only <commit>^ <commit>` against the returning commit
alone, where it answers 0. Every other line is run on the branch as
written.

## What is added to the plan's Files to Modify

- `frontend/spike_bridge/lib/core_bindings.dart` — the barrel that names
  the generated output once, so the interface can speak in the generated
  value classes without every file naming `src/rust/`. Mirroring those
  classes by hand was refused: it is the converter layer the typed bridge
  removes.
- `frontend/spike_bridge/lib/two_readings.dart` and
  `test/two_readings_test.dart` — the two call sites the `freezed`
  decision rests on, held to the same behaviour by a test.
- `frontend/spike_bridge/tool/measure/slice_over_bridge_test.dart` — the
  whole slice through the real library with no widgets, which is what
  actually proves the first acceptance criterion; the Linux runner only
  shows it.

The plan's `tool/measure.dart` became a test root under
`frontend/spike_bridge/tool/measure/`, driven by `fvm flutter test
tool/measure`. A Flutter app has no headless `bin/`, and
`frontend/CLAUDE.md` already says a check that needs something outside
the process belongs in a test root of its own rather than under `test/`.

## An environment fix, outside the repository

`roady task check` runs in the pre-commit hook and failed for the same
reason `roady task path` did, so no commit could be made from this
worktree at all. A symlink `…/.claude/worktrees/roadmap` → the store was
created so `../roadmap` resolves from a nested worktree. Nothing in any
checkout changed. Filed as friction.
