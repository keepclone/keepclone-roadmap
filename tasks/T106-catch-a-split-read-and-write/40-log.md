- 2026-10-18 lead: prepared under a lead; ready. The preparer's signal (AddLabel's purge check and Trash's keep-the-first-stamp check read apart from their write and are not documented as deliberate) is not an RFC: nothing can land between the two today, as the plan shows. Fold-in for the executor: a doc comment on each saying why the split is safe, in code the task's tests already touch.

## Execution, 2026-10-18

Executed under a lead, in the agent3 worktree, branch
`test/T106-catch-a-split-read-and-write` cut from main at `488d77c4`
(the plan was prepared against `28dcc0ac`). Branch tip: `d43b7063`.

### Assumptions (plan, Definition of done)

```yaml
Storage::transaction is the only way keepclone-sync begins a transaction:
  held. A grep for transaction(), transaction_with_behavior and BEGIN
  over core/crates finds Storage::transaction, clear_account_data and
  the migration step only; note_index's savepoints nest inside a
  transaction already begun
each of the seven methods begins one transaction on its accepted path:
  held. All eight new tests were green on the first run
Device is Account<FakeServer, ManualClock>:
  held (two_devices.rs:48)
a_note_behind_the_horizon is how a test gets a copy:
  held (two_devices.rs:446). At the account, pass() on the device behind
  and Account::fork_notices give the copy's id; no Application needed
account/notes.rs's test module has an_account and a_note_trashed_eight_days_ago:
  held; the module starts at 1471 at 488d77c4
no binding file names note_rows_decoded or an Account method:
  held. A grep of core/bindings and mobile/lib for note_rows_decoded and
  transactions_begun finds nothing
B176 edits keepclone-storage/src/lib.rs:
  it landed before 488d77c4 (Storage::remove); no conflict
```

### What a reader could not get from the diff

- The base run (488d77c4, `cargo test --no-fail-fast`): 2002 passed, 0
  failed, 63 ignored, over 112 test binaries.
- The mutations were run against `-p keepclone-core --test
  application_checked` (and `--lib` for the two trash walks), each alone
  and reverted with `git restore`. Under each, every pre-existing
  `beside_the_page` test stayed green: that is the gap the task names,
  shown on this tree.
- The unplaced-run mutation reads the run in a `checked_write` before
  the move's on every move, ranked or not, so it turns both move tests
  red, not only the unplaced one.
- One sweep mutation run did not count: the Edit was refused (file
  changed since read, after a `git restore`), so the run tested the
  clean tree and was green. Re-applied after a Read; that run is the one
  recorded.
- `core/doc/slices/storage/storage.md` listed `Storage`'s functions
  without `remove`, `clear_account_data` and `checkpoint`; added with
  `transactions_begun`, since the line was being edited anyway.
- Fold-in (lead): `Account::set_note_label` and
  `Application::trash` now say why reading apart is safe. For Trash the
  argument is twofold (nothing lands in between; one that did would be a
  second concurrent stamp, which the register already merges). For
  AddLabel it rests only on "nothing lands inside a command": the comment
  says a change that lets the command wait has to move both into one
  `checked_write`.

## Review, 2026-10-18

Reviewer, fresh context, in agent3 detached at tip `d43b7063` (base
`488d77c4`). Exit: **back, and signal**.

### Criteria

```yaml
- criterion: MoveNote's probe and unplaced run, M11 red, restored green
  shown: yes
  by: >-
    M11 run here: both move tests red (left 2, right 1), the other 14
    green. My own unplaced-only split (neighbours read in one
    checked_write, the run read and ranked in a second, ranked moves
    untouched): only a_move_beside_a_note_nobody_placed red; the ranked
    test and both beside_the_page move tests green
- criterion: the other six mutated the same way, each red
  shown: yes
  by: >-
    M-purge (state checked in one, purge in a second): only
    a_purge_of_a_trashed_label red, both beside_the_page purge tests
    green. M-sweep (due notes picked in one, tombstones in a second):
    only a_sweep_that_deletes_a_due_note red (--lib, 46 of 47 green,
    a_note_past_its_seven_days_is_swept green). Delete, keep-copy,
    keep-note, empty not re-run; the executor's table covers them
- criterion: no seam a shell reaches; messages.rs and binding unchanged
  shown: yes
  by: >-
    git diff --stat 488d77c4 d43b7063: 8 files, none is messages.rs,
    checked.rs or under core/bindings. transactions_begun is named in
    storage lib.rs, engine.rs, account.rs, account/notes.rs and
    tests/application_checked.rs only
- criterion: the core's docs say why beside_the_page cannot see a
    split, and which test does
  shown: partly
  by: finding 1
- criterion: clippy and cargo test clean
  shown: yes
  by: >-
    at the tip: fmt clean, clippy clean, cargo test --no-fail-fast 112
    binaries ok, 0 FAILED; cairn arch check no findings
```

Boundaries and V1-V6 kept: the existing ten tests and `beside_the_page`
are unchanged (the diff touches the header, the imports and an appended
section); the counter is a field and getters; no refusal path counted.

### Findings

1. **The trap says each command's test sees a split; for MoveNote it
   sees two of its three writing paths.**
   `core/doc/architecture/application-api.md:3282-3290` ("Each of the
   seven commands has a test that drives its writing path"). Probe:
   `move_note` (`account/notes.rs:866`) split only where `previous` is
   ranked and the neighbours do not ascend (the `move_after` /
   `spread_tie` path: neighbours read in one `checked_write`, the move
   in a second). `cargo test -p keepclone-core --test
   application_checked`: 16 passed. `cargo test --no-fail-fast`: 112
   binaries ok, 0 FAILED. That path reads every note's rank
   (`manual_order`), the read most exposed to a page landing between.
   Either a third move test (a drop under a twin, or onto neighbours a
   pass reordered) or a trap that says the count holds only the paths
   a test drives, naming this one.
   Two smaller corrections in the same paragraph (3293-3296):
   - "or the engine's kept copy" is not a gap: every read of the kept
     copy goes through a row read in a transaction
     (`keepclone-sync/src/engine.rs:1434-1436`, `1231`). The open
     note's session is the one memory read (`Account::note_meta`,
     `account/notes.rs:385-387`).
   - Missing: a write that goes only into open notes' sessions begins
     no transaction either, so a check in a `checked_write` followed by
     a session-only write counts one.

### Signal

AddLabel's purge check (`account/notes.rs:792-808`) reads in one
transaction and writes in another, and its new doc comment argues the
guarantee from "the owner runs a command to its end before it applies a
page", which ADR-0038 r8 and "Every guarantee stands on one
transaction" (358-363: "A command that reads before it writes ...
reads in the transaction that writes") rule out as an argument. The
break is in the base code, not made by T106, and has no effect today;
the lead decides whether it becomes a task (one `checked_write` around
the check and the write) or an ADR revision.

### On the executor's two open points

- AddLabel: a written rule broken, so the signal above. Trash is not:
  its second argument (a concurrent stamp the register merges) stands
  without command order.
- The trap's memory claim: true for an open note's session; see
  finding 1 for what is wrong or missing beside it.

All probe edits reverted with `git restore`; agent3 left clean at
`d43b7063`.

- 2026-10-18 lead: the reviewer's signal (AddLabel's purge check argues from command order, which ADR-0038 r8 forbids) is a rule the ADR answers, filed as T119, milestone none; no RFC.

## Review round 1

Commit `be80bd89` on the branch, over `d43b7063`.

```yaml
finding 1, the tie path untested:
  changed: >-
    a_move_between_twins_begins_one_transaction in
    application_checked.rs: two notes carrying rank "n", the moved note
    dropped between them, so the move takes move_after and spread_tie
  mutation: >-
    the reviewer's split. move_note's first checked_write runs the probe
    and rank_of on both neighbours; where previous is ranked and the
    neighbours do not ascend it returns previous's rank, and a second
    checked_write runs move_after with it. The other two paths still
    run whole in the first
  output: >-
    test a_move_between_twins_begins_one_transaction ... FAILED
    (left: 2, right: 1); test result: FAILED. 16 passed; 1 failed.
    Both other move tests and both beside_the_page move tests green.
    Reverted with git restore; 17 passed
finding 1, the trap's last paragraph:
  changed: >-
    "the engine's kept copy" dropped as a gap; added that a write going
    only into open notes' sessions begins no transaction. The paragraph
    before it now names MoveNote's three paths and says a path no test
    drives is not seen. The test file's header says "each path that
    writes"
lead decision, AddLabel:
  changed: >-
    set_note_label's doc no longer argues from command order: it says
    the check reads apart from the write, that ADR-0038 r8 asks for one
    transaction, and that T119 does it. Trash's comment unchanged
```

The second commit names T106 in its body without a keyword, so the
branch carries one `Closes T106` footer (`d43b7063`).

One Edit was refused again (the file not read in this context) while
the test command in the same batch ran; that green run was discarded
and repeated after a Read and a `git diff --stat`.

## Review, round 2, 2026-10-18

Reviewer, at tip `be80bd89` (base `488d77c4`). Exit: **accept**.

```yaml
finding 1, re-run:
  probe: >-
    my tie-path split at be80bd89 (move_note: probe and both neighbours'
    ranks in one checked_write; where previous is ranked and the
    neighbours do not ascend, the move in a second). git diff --stat
    showed the edit before the run
  output: >-
    test a_move_between_twins_begins_one_transaction ... FAILED
    (left: 2, right: 1); test result: FAILED. 16 passed; 1 failed.
    Reverted; 17 passed
  closed: yes
the trap paragraph (application-api.md:3282-3302):
  read: >-
    names MoveNote's three paths, says a path no test drives is not
    seen, drops the kept copy, adds the session-only write. True;
    KeepCopyContent and KeepNote have one writing path each
    (account/copies.rs:91-153), so "each writing path" holds
set_note_label's comment (account/notes.rs:792-797):
  read: cites ADR-0038 r8 and T119; no longer argues from command order
gates at be80bd89:
  cargo fmt --check: clean
  cargo clippy --all-targets -- -D warnings: clean
  cargo test -p keepclone-core --test application_checked: 17 passed
wasm build: >-
  not needed again: round 2 changes a doc comment, a test file and a
  doc page; no code the wasm32 build compiles
```

Noticed: T119's Context still says T106's comment "names the fix, not
this task's id"; since be80bd89 it names T119.
- 2026-10-18 lead: review round 1 at d43b7063, exit back, 1 finding and 1 signal (T119, no RFC); round 2 at be80bd89, exit accept, 0 findings; the reviewer ran its own probes both rounds. Rebased without conflict onto 90cdd41f: tip 79e74218; cargo fmt, clippy, cargo test --no-fail-fast (2011 passed, 0 failed, 63 ignored) and cairn arch check rerun by the lead in agent3.
