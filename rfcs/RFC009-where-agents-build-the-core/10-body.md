# Where does an agent build the core, so no build picks up another checkout's compiled code?

# Background

What a developer sees. A core test run in one checkout passes or
fails on code that is not in that tree, because the build reused
binaries another checkout compiled into the same build directory. The
sign is a panic naming a removed worktree path. T076 was filed to
keep a core build from using another checkout's compiled code.

Where the sharing comes from. Nothing in the repository shares a
build directory: each checkout's `core/target` is its own. The
sharing is the lead's practice, written in the lead's own working
notes, not in the repository: a lead gives an executor or reviewer a
fresh worktree and lends it one of two built targets through
`CARGO_TARGET_DIR`, `agent2/core/target` and the maintainer's own
`keepclone/core/target`, because a cold build is about 20 GB and
twenty minutes. cargo tracks source changes by modification time, so
an agent touches every `.rs` file before each build to force the
rebuild. A forgotten touch is the bug.

The disk. At the time of writing the disk is at 98 percent with 25 GB
free. The two lent targets hold 90 GB and 85 GB, most of it old
builds (one holds 67 builds of the core crate). The maintainer asked
this session to keep both targets' caches unless free space falls
under about 10 GB.

Why it is an RFC. The answer changes how every core task's executor
and reviewer builds, and it decides what happens to the maintainer's
own checkout's target and to the machine's disk. T076's plan is
written for option A and is held until the answer.

# Discussion

The criterion that decides it: whether a build can ever read another
checkout's binaries. Under A it cannot, because cargo's own tracking
is enough when one checkout owns one target; the price is a slot per
concurrent core build (two today, agent2 and agent3, once agent2's
target is cleaned to make room). Under B it cannot either, at a disk
cost the machine does not have. Under C it can, unless every crate
carries the trick, and a reader has to know the trick.

What A changes in practice: an executor or reviewer that builds the
core gets a slot checkout switched to its commit instead of a fresh
worktree plus a lent target; preparers, filers and mobile-only work
stay as they are. The maintainer's checkout's target is theirs to
keep or clean. Cleaning `agent2`'s target (about 70 GB of old builds)
frees room for `agent3`'s.

If A is chosen, T076 lands as docs (a trap in `doc/toolbox.md` and a
line in `core/CLAUDE.md`) and the lead's working notes change; if B,
T076's doc says each checkout builds its own and the task needs a disk
budget; if C, T076 becomes core code and is re-planned.

# Reviews

### engineering (agent) 2026-10-09

Checked at `47b4f5ec`: no file in the repository sets a target
directory. `core/.cargo/config.toml` holds only the wasm rustflags and
an `[env]` CFLAGS line; `CARGO_TARGET_DIR`, `target-dir` and
`RUSTC_WRAPPER` appear nowhere in `core/`, `doc/toolbox.md` or
`.githooks/pre-commit`; there is no root `.cargo/` and no
`~/.cargo/config.toml`. What cargo does, from its fingerprinting, not
from a run (no build was allowed): a workspace crate's artifact name
hashes its path relative to the workspace root, the same in every
checkout; its freshness is the unit's fingerprint hash (compiler,
profile, features, target, flags, its dependencies' fingerprints, the
values of the environment variables rustc recorded as read) plus a
modification-time check over every file in its dep-info, whose paths
are stored relative to the package. Contents are not hashed on stable.
So a `.rs` file at the same relative path in another checkout, older
than the last build into that target, is taken as built: the RFC's
claim holds. `F125`'s vector tests reading the other checkout's path
show cargo does not rebuild on `CARGO_MANIFEST_DIR`, a variable it sets
itself.

1. Slices, records, contracts.
   - A: no slice, no code, no wire or schema contract. Words in
     `doc/toolbox.md` (a trap binding `core/.cargo/config.toml`) and a
     line in `core/CLAUDE.md`; no ADR, `ADR-0010` untouched (no pin
     moves). The lead's notes, outside the repository, change.
   - B: same docs; if the debug profile is cut, `core/Cargo.toml`'s
     profile changes for every developer. A cut that is not a repository
     change exists and the RFC does not name it: `CARGO_INCREMENTAL=0`
     in an agent's environment drops `debug/incremental` (16-17 GB of
     each lent target today), which a one-shot agent build never reuses.
   - C: a line in every crate of every core slice (crypto, storage,
     document, sync, core, the bindings, playground), plus, to keep it
     from being one more thing to forget, an `[env]` entry in
     `core/.cargo/config.toml` that sets the variable to the checkout
     (`{ value = ".", relative = true }`). Without that entry an agent
     has to export the variable, which is the forgotten touch again.
     A read in each library crate is enough: tests, examples and
     dependents rebuild through their dependencies' fingerprints. It
     would work on cargo's documented rules, but needs C1-style proof on
     the pinned toolchain that `[env]` values are tracked.
2. Not relevant to any option: this is where a build lands on one
   machine, not a product rule, so P001's core/shell split does not
   apply.
3. A holds its complexity in one scope: one paragraph and the lead's
   notes, no dependency, no large file, no Rust. It adds one term,
   "slot", for a checkout that owns a built target; the repository's
   doc should say "the checkout that owns the target" and leave "slot"
   to the lead's notes, so the repository gets no second name. C is the
   opposite: one line rippling through every crate for a reason no
   crate has.
4. No product test can fail on A, because A changes no code. T076's
   claims C1-C3 are host checks in scratch worktrees with a scratch
   target, no device; they fail if the trap or the switch behaves other
   than the doc says. Nothing fails later if a lead goes back to
   lending targets; the plan rejects a guard for that, which is
   acceptable while one lead's notes are the only place it happens.
5. Under A the trap says why a borrowed target lies (the two facts
   above, and the `CARGO_MANIFEST_DIR` panic as the sign) and that a
   checkout switched by git rebuilds what changed, because git writes
   the changed files now. Going back is a revert of a paragraph and the
   lead's notes; a cleaned target costs one rebuild, not data, so the
   `hard-to-undo` signal is about time, not a permanent break. Two things
   A must also write down, in the lead's notes:
   - a slot's target regrows: every `Cargo.lock` or profile change
     leaves a new set of artifacts (`agent2` holds 56 distinct
     `keepclone_core` builds), which is how both targets reached
     85-90 GB; the notes need a size at which the lead cleans a slot;
   - an executor in a slot commits on a branch it creates there
     (`git switch -c`) and leaves the slot clean for the next agent;
     `--detach` alone is the reviewer's case.

Verdict: accept, option A, with the two notes in answer 5.
