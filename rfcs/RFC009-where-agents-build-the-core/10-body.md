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

Options the reviews named and this RFC does not take: a target per
worktree with a shared compiler cache (not installed; it saves
compiling third-party crates, not disk); and a stronger touch
(`cargo clean -p` on the workspace crates before each build), which
is the forgotten touch again.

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

### cost (agent) 2026-10-09

Measured on 2026-10-09: `df -h /` 913 GB, 25 GB free, 98 percent;
`agent2/core/target` 90 GB (`debug/deps` 66 GB, `debug/incremental`
17 GB), `keepclone/core/target` 85 GB (63 GB, 16 GB), `agent1` 2.4 GB,
`agent3` 1.7 GB (not built). Not verified: "about 20 GB and twenty
minutes" for one cold build; no build was run, and the store records
only "over 10 minutes" for one debug build (`B117`'s log). This session
ran two core builds at once. `sccache` is not installed.

1. To build.
   - A: T076's executor writes docs and runs its host checks C1-C4. The
     lead, once: `cargo clean` in `agent2` (frees about 90 GB), then two
     cold builds, `agent2` and `agent3`, about 40 GB and 20 minutes each,
     which can run at once after the clean. Maintainer time: this
     answer only.
   - B: the same docs, then a cold build per executor and per reviewer
     (two per task), about 20 GB each; two at once need 40 GB, so
     `agent2` has to be cleaned under B as well.
   - C: Rust in every crate, an `[env]` entry, proof on the pinned
     toolchain, and T076 re-prepared: one more preparation round and
     one more maintainer read before any of it lands.
2. To carry.
   - A: one rule, "build in the checkout that owns the target", and for
     the lead a list of slots and when to clean one. A slot's target
     regrows, about 70 GB over the weeks `agent2`'s took, so the
     cleaning rule is a recurring cost the RFC does not count.
   - B: a disk budget per agent, read before each launch.
   - C: a line in every crate, and a new crate silently missing it is
     the old bug back for that crate.
3. To fail. No user, data or reputation is at stake: nothing has
   shipped and this is a build on one machine. The failure is a test
   verdict on code not in the tree: a review that passes untested code
   onto main, or a run that fails on another checkout's code and costs
   an agent's session (`F125` hit it three times). Today it is likely:
   one forgotten touch. Under A and B it cannot happen by cargo's rules
   unless a target is lent again; under C, not if the `[env]` entry
   sets the variable, and after every forgotten export if it does not.
   Reverting any option costs one rebuild at most; a cleaned target
   holds no data.
4. A takes the cheaper risk, not only the cheaper build: it removes the
   failure instead of guarding it, and its residual risk (a lead lends
   a target again) is one line in the lead's notes. Its real price is
   waiting: at most two core-building agents at once. That equals what
   this session ran, so nothing waits today; a third waits for a slot,
   or costs about 20 GB and a cold build to add one. B never waits on a
   slot but makes every executor and reviewer wait through a cold
   build. C never waits on disk, but builds in one target queue behind
   cargo's lock on it, and each switch between two checkouts rebuilds
   every workspace crate. Unlisted and not cheaper today: a target per
   worktree with `CARGO_INCREMENTAL=0` (drops the 16-17 GB incremental
   cache per target) and a shared `sccache` (saves recompiling
   third-party crates, whose paths are the same in every checkout; not
   the workspace crates; adds a cache on disk and a tool to install). It
   shortens B's wait but does not solve B's disk.
5. One task waits: T076; no task depends on it. A week of waiting
   costs every core executor and reviewer that week one more forgotten
   touch to risk, and keeps the maintainer's target lent.

Verdict: accept, option A. Condition: the lead's notes set the size at
which a slot's target is cleaned, so the 90 GB does not come back.
