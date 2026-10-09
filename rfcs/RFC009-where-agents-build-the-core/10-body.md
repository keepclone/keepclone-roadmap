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
