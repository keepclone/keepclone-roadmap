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

A2 starts A from what is already built. The maintainer builds no core
in `keepclone`, so its target moves to `agent3` instead of a new one
being built there. `keepclone` cannot be a slot itself: it holds
`main`, the lead merges there, and a slot is switched to every agent's
commit. Moving a target is safe once and only once: cargo marks a
workspace file as built when the file is older than the last build,
and `agent3`'s files are older than every build in the moved target.
So the lead touches `agent3`'s `.rs` files once after the move and
builds once; after that, git's switches give the changed files a new
modification time and cargo's own tracking holds. One build is about
19 GB: the newest copy of each file in `agent2`'s `debug/deps`, measured
on 2026-10-09.

The cleaning size is part of the answer under A and A2, and still
open. cargo never deletes an output it built: a `Cargo.lock` update, a
toolchain bump or a feature change writes about 20 GB of new files
beside the old ones, which is how both targets reached 85-90 GB. The
size is the point at which the lead runs `cargo clean` in a slot before
starting a core agent there. Two rules are on the table:

- 50 GB per slot: one current build, its incremental cache and one
  older build. It fires at once on both moved targets, so A2 then costs
  two cold builds (about 20 minutes each, at the same time) and frees
  about 135 GB.
- Clean the larger slot when free disk falls under 25 GB, one build's
  worth, so no build runs out of disk partway. It fires at the next
  lock update or toolchain bump; the other slot stays near 90 GB.

The maintainer's earlier line of 10 GB free is too low as a trigger: a
toolchain bump writes about 20 GB into a slot in one build.

Options the reviews named and this RFC does not take: a target per
worktree with a shared compiler cache (not installed; it saves
compiling third-party crates, not disk); and a stronger touch
(`cargo clean -p` on the workspace crates before each build), which
is the forgotten touch again.

If A or A2 is chosen, T076 lands as docs (a trap in `doc/toolbox.md` and a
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

### engineering (agent) 2026-10-09

This review judges A2 against A and names a cleaning rule; the review
above it, from before A2 existed, stands for B and C. Read-only checks
on 2026-10-09, no build run:

```yaml
disk: 913 GB, 27 GB free, 97 percent (df -h /)
keepclone/core/target: 83 GB (debug/deps 63, debug/incremental 14);
  last written 09:28 today, while B164, a core change in a worktree
  under keepclone/.claude/worktrees with no target of its own, runs
agent2/core/target: 90 GB (debug/deps 66, debug/incremental 17)
agent3/core/target: exists, 1.7 GB, made 2026-10-08 22:47 by
  rust-analyzer's check (flycheck2), never a cargo build
rust-analyzer: one editor has all four checkouts open; flycheck0-3
  last ran 07:24 today in agent1, agent2, agent3 and keepclone
one build: newest file per name in debug/deps, 19.0 GB in agent2,
  15.7 GB in keepclone (test binaries of deleted tests included)
agent3 vs keepclone: agent3 at f9a6ec26, same core/Cargo.lock and
  rust-toolchain.toml as main; newest .rs in agent3 2026-10-09 00:12,
  older than keepclone's newest build (09:28), so the moved builds'
  hashes match agent3 and cargo would take them as fresh
lock or toolchain changes: 8 commits 09-16 to 09-26, none since
non-.rs build inputs: none; the only include_str! reads .rs files,
  the crypto vectors are read at run time from env!("CARGO_MANIFEST_DIR")
```

Three things in A2's text are wrong or missing:

- `mv keepclone/core/target agent3/core/target` does not do what it
  says: `agent3/core/target` exists, so `mv` puts keepclone's target
  inside it, as `agent3/core/target/target`, where cargo never looks.
  The 83 GB would stay on disk unread and agent3 would build cold. The
  lead removes agent3's own target (1.7 GB) first.
- "keepclone holds no target" will not stay true. The maintainer's
  editor runs rust-analyzer's check in keepclone and recreates
  `keepclone/core/target` with check output, about 2 GB as in agent1
  (2.4 GB). Small, and harmless: nobody borrows it.
- keepclone's target is lent now (written 09:28 today, B164 running).
  The move waits until no running agent has it in `CARGO_TARGET_DIR`;
  moving it under a running build fails that build or makes it write
  a fresh target in keepclone.

And one sign A2 should not rely on: under A2 a forgotten touch is
silent. The crypto tests read their vectors from the path compiled in,
`keepclone/core/crates/keepclone-crypto/vectors`, which still exists,
so they pass on keepclone's files instead of panicking.

1. Slices, records, contracts.
   - A2: the same as A. No slice, no code, no wire or schema contract.
     T076 lands as words: a trap in `doc/toolbox.md` binding
     `core/.cargo/config.toml` and a line in `core/CLAUDE.md`.
     `ADR-0010` is untouched. The move, the touch and the cleaning rule
     are lead steps and belong in the lead's notes, outside the
     repository.
   - A: the same, without the move.
   - B and C: as answered in the review above; A2 changes nothing
     for them.
2. Not relevant to A2 or any option: this decides where a build lands
   on one machine, not a product rule, so P001's core and shell split
   does not apply.
3. A2 holds its complexity in one scope, as A does: one rule in the
   repository ("build in the checkout that owns the target") and a
   one-time sequence in the lead's notes (remove agent3's target, move
   keepclone's, touch, build once). It adds no dependency, no file and
   no Rust; "slot" stays a word of the lead's notes. The cleaning rule
   below keeps the same shape: it reads and cleans only the slot about
   to be used, never another scope.
4. No product test can fail on A2: it changes no code. T076's host
   checks C1-C3 cover the rule. The one step A2 adds that can go wrong,
   the touch, has no test, and its usual sign is gone (see above). The
   host check for it: the first build in agent3 after the move lists
   every workspace crate as `Compiling`; one that finishes without
   compiling `keepclone-core` used keepclone's code. Under the cleaning
   rule below the clean comes first, so the touch and this check are
   not needed at all.
5. To document, in the repository: why a target belongs to one
   checkout (cargo matches workspace files by relative path and
   modification time) and why git's switches keep that true. In the
   lead's notes: the move sequence and the cleaning rule with its
   reason. Going back: lending a target again is a paragraph and a
   note; the move cannot be undone, but it loses only build time.

Cleaning rule. Recommended: before the lead starts a core agent in a
slot, if that slot's `core/target` is over 50 GB, the lead runs
`cargo clean` in that slot. Why:

- It touches one scope. The slot about to be used is idle, so the clean
  never runs under another agent's build. "Clean the larger slot" can
  pick the slot an agent is building in, and the rule then needs a
  second branch for that.
- It bounds the disk without reading the rest of the machine: two slots
  at most 50 GB plus one build's 20 GB each, 140 GB, against 200 GB the
  two slots and the free space hold today.
- The free-disk rule at 25 GB does not keep its own promise. A check
  before each start lets free disk fall to about 5 GB after one lock or
  toolchain build, under the maintainer's 10 GB line, and two slots
  that both start at 27 GB need 40 GB: the second build runs out of
  disk partway.
- What it costs A2: it fires at once on both moved targets. A2 then
  gives up its warm start, and costs two cold builds, like A. A2 still
  beats A: keepclone's 83 GB is freed instead of kept, and the clean
  makes the mandatory touch moot. Any per-slot size that bounds the disk
  fires now as well: with 200 GB for two slots and a 10 GB floor, a
  slot can be at most about 75 GB before its build, and both targets
  are over 80.

Verdict: accept, option A2, with agent3's own target removed before
the move, the move after the last lent use, and the 50 GB per-slot
cleaning rule.

### cost (agent) 2026-10-09

This review judges A2 against A and names a cleaning rule; the review
above it, from before A2 existed, stands for B and C. It uses the
measurements in the engineering review of the same date (27 GB free,
keepclone 83 GB, agent2 90 GB, agent3 1.7 GB of rust-analyzer output,
one build about 19 GB), and adds:

```yaml
growth: agent2's target 90 GB since 2026-09-16, keepclone's 83 GB
  since 2026-09-22: about 4-5 GB a day each, while lent
keepclone's newest builds: 09:28 today, written by a lent agent (B164,
  a core change, still running), so they hold that branch's code
cold build: about 20 minutes, not verified; no build was run, and the
  store records only "over 10 minutes" (B117's log)
other disk users: mobile/build dirs 0.05-2 GB each
```

1. To build.
   - A2: T076's docs, as under A. The lead, once: wait until no agent
     has keepclone's target lent, remove agent3's own target (1.7 GB;
     otherwise `mv` nests keepclone's target inside it), move
     keepclone's, touch agent3's `.rs` files, build once (warm, minutes,
     not a cold build). Then the cleaning rule below runs once on agent2:
     one clean and one cold build. Maintainer time: this answer; their
     editor rebuilds a check-only target in keepclone, about 2 GB.
   - A: one clean of agent2 and two cold builds (agent2, agent3).
     keepclone keeps its 83 GB, unread by any agent, until the
     maintainer cleans it.
   - B and C: as answered above.
2. To carry. A2: the same as A afterwards. One rule in the repository;
   in the lead's notes the list of slots and the cleaning rule, which
   costs one `df` before each start. The move is done once and then
   forgotten.
3. To fail. As above: no user, data or reputation is at stake; the
   failure is a test verdict on code not in the tree. A2 adds one
   chance of it, once: a forgotten touch after the move. Its cost is
   high for a one-time step: agent3's tests would run against B164's
   branch code, the last thing built into keepclone's target, for every
   crate a later switch does not change; and it is silent, because
   keepclone's checkout still exists, so the crypto tests find their
   vectors at the compiled-in path instead of panicking. Mitigation is
   cheap: the first build after the move must list every workspace
   crate as `Compiling`. Revert: one clean of agent3.
4. A2 takes the cheaper build and, with that one check, an equal risk.
   Against A it saves one cold build and frees keepclone's 83 GB
   instead of leaving it on disk; its one extra risk is a one-time step
   with a check that costs nothing. Without the check, A's risk is the
   lower one.
5. One task waits: T076. A week of waiting is costlier than the RFC
   says: the lending goes on (B164 is building in keepclone's target
   now), and at 4-5 GB a day per lent target the 27 GB free reach the
   maintainer's 10 GB line in two to four days, whatever the answer.

Cleaning rule. Recommended: before the lead starts a core agent in a
slot, if free disk is under 50 GB, the lead runs `cargo clean` in the
larger slot no agent is building in. 50 GB is the maintainer's 10 GB
floor plus a full rebuild of about 20 GB in each of the two slots, so
two lock or toolchain builds started at once still end above the floor.
Why this and not the two proposed:

- 25 GB free costs a run that fails partway. Both slots can start at
  27 GB free and need 40 GB between them; one build alone already ends
  near 5 GB, under the maintainer's line.
- 50 GB per slot costs two cold builds now and, at the growth above,
  one per slot every six to seven days. It also throws away A2's warm
  start, the reason to pick A2 over A.
- 50 GB free fires now once, on agent2 (90 GB, the larger, which A
  cleans anyway): one cold build, agent3 stays warm, and about 97 GB
  are free afterwards. At the growth above it fires again in about five
  days and cleans one slot: about one cold build a week instead of two.
  It cleans build caches first when anything else fills the disk, which
  are the cheapest files on it to lose.

Verdict: accept, option A2, with the move after the last lent use,
agent3's own target removed first, the `Compiling` check after the
touch, and the 50 GB free-disk cleaning rule.
