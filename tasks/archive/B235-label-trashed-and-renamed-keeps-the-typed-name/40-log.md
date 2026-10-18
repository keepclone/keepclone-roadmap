- 2026-10-18 lead: prepared under a lead. The preparer's signal, in its words: "V1 applies option a to three races RFC016 did not name ... This is a small call about product direction"; the plan also revises ADR-0018 and ADR-0040. Filed as RFC024 (maintainer required), which blocks B235; the task stays in backlog with the plan as written for RFC024's option a.
- 2026-10-18 lead: RFC024 accepted by the maintainer, option a. Set ready with the plan as written for a; the ADR-0018 and ADR-0040 revisions are drafted in the task on that answer. Executor starts in agent2 from 488d77c4.

## Execution (agent2, branch `fix/B235-label-trashed-and-renamed-keeps-the-typed-name` from `488d77c4`)

Under the lead: the lead's brief took over the status changes (no `roady task start` / `review` was run; the meta already read `in-progress`), and the commit (permission given for this repository and the store).

### Assumptions (Definition of done), checked before the first edit

```yaml
Write::RemovesAName at labels.rs :103 and :364, KeepsEveryName at :112, :122, :365:
  held (grep)
write_records_removing_a_name callers:
  held — labels.rs :293 and :367; keystrokes.rs :462 and :513;
  account_records.rs :381 and :426; peer.rs :342. Also a test helper of
  that name in account_records.rs :374, renamed with it
records::replay callers (rebuild_on_cut, account_records.rs :152); Labels::replay only through it and the document tests:
  held
Rebuild built only in map_record.rs, read outside the document tests only by records.rs:
  held
create_label tells a restore from a new label by Labels::create's answer against the minted id:
  held (Labels::create answers the trashed label's id, else the minted one)
assert_told_where_it_lost copes with a list neither device wrote:
  held — it asserts "told" for every device whose own write differs from the list
```

### The starting value on a record cut before (checklist step 2)

`fork_at` cannot: on every arrangement whose record had been cut, the first run of the new document tests answered

```text
called `Result::unwrap()` on an `Err` value: Refused("Unknown Error (Not implemented: fork_at on shallow docs)")
```

7 of the new label tests failed that way. The starting value can still be read: `LoroDoc::fork()` (a whole-record copy, which keeps the shallow root) then `checkout(frontiers)` at the shared version. Loro's own consistency check checks a shallow document out at its root, and `checkout` refuses only a version before the root. With that, `a_rebuild_answers_what_this_device_held_where_it_last_agreed` passes for a record never cut, one cut with the shared version at its root, and one cut with the shared version above its root. So V1 stands and the plan was followed; the stop condition ("cannot be found") did not arise. The trap is written down in `core/doc/architecture/document.md`, "A rebuild needs the value this device started from, not two values".

### Plan corrections

- V6, the enum: after the change every caller of `edit_labels` cuts (rename, trash, restore), so `Write::Merges` would have no user and fails `clippy -D warnings` (dead code). The enum is removed instead and `edit_labels` became `cut_labels`, which always cuts. The one-name intent of V6 holds: the engine method is `write_records_cutting` and both parameters are `cutting`.
- Also reworded, not in Files to Modify: `seal.rs`'s module doc, `rebuild.rs`'s module doc two doc comments in `store.rs` and a comment in `keepclone-storage/src/migrations.rs`, which gave "removed a name" as the only reason for a cut.

### Evidence runs

Seven mutations, each run and reverted; their outputs are quoted per criterion in 50-result.md. The race file ran 20 times on the finished tree, 20 of 20 clean. `cargo test --no-fail-fast`: base 2002 passed / 0 failed / 63 ignored, tip 2013 / 0 / 63. Branch tip: `6f19ee8b85a86e82bbbbf80b2eaad22f8ebaa302`. The optional `live_*` run was not made.

### Moved expectations

None. The two tests in `application_sync.rs` (`a_pass_that_pulls_a_label_trash_says_so_after_the_notes_and_the_views`, `a_flush_that_pulls_a_label_trash_says_so_and_the_next_pass_does_not`) pass unchanged with the trash now cutting, as does every other existing test (counts in 50-result.md).

### Lead: fold in the security.md finding

The lead asked to fold the "Noticed" line in before review. `doc/security.md` now says a rename made without the purge reaches the server in that device's own cut, or in a delta only when an exit flush sends it before any pull (`sync.md`, "A write that cuts its record's history"). Committed as `42f6836f`; `cairn adr check` and `cairn arch check`: no findings. New tip: `42f6836fff4dd3039397ee334edf3fdb2d4c66f5`.

## Review round 1 (reviewer, agent2 detached at `42f6836f`)

Exit: **back**, two findings, one signal.

```yaml
gates at 42f6836f:
  cargo fmt --check:                         clean
  cargo clippy --all-targets -- -D warnings: clean
  cargo test --no-fail-fast:                 2013 passed, 0 failed, 63 ignored
  application_label_race:                    39 runs, 6 of 6 each
  cairn adr check / cairn arch check:        no findings
mutations (whole suite each, reverted, git diff empty after):
  merge rule off (replay writes own whole):  red only in the 4 merge tests
    (race file: rename-against-trash; document: rename/trash both ways,
    trash+restore vs trash, restore vs rename)
  trash as a delta:                          red only in the rename-trash race
    and the create-cuts test
  restore as a delta:                        red only in the restore-vs-rename race
  start value read at the tip:               red only in rebuild tests (8)
  own: start value read at the record root:  red only in D1, the restore-survives
    test and the rename-trash race
application_sync.rs :2242 and :2329:         pass unchanged; they now pin the
  pull of a trash that arrives as a cut (a rebuild with nothing to replay),
  which is what a pass-pushed trash now is
```

Criteria: 2, 3, 4, 5 and 7 shown. 1 and 6 partly (finding 1).

**Finding 1. An exit flush still lets the peer numbers decide the
rename-against-trash race.** An exit flush after a recent pull may not
seal a checkpoint, so it sends the trash (or the rename) as a delta
(`core/doc/architecture/sync.md` :1604-1606). The other device then
merges that delta in the map's whole-entry merge, not in a rebuild. On a
phone this is the ordinary path: trash a label, leave the app before the
cadence. Probe (in `application_label_race.rs`, reverted): T039's race
with `lifecycle(Background)` + `lifecycle(Foreground)` on one device
right after its write, then `settle()`:

```text
trash flushed:  syncs_first laptop, peer 1/2  -> trashed "errands"
                syncs_first laptop, peer 2/1  -> active  "chores"
                phone first, both peer orders -> trashed "chores"
rename flushed: laptop first, both peer orders -> trashed "chores"
                phone first,  peer 1/2  -> trashed "errands"
                phone first,  peer 2/1  -> active  "chores"
server rows after the flush: [checkpoint, delta]
```

Half the cases give T039's old outcomes. The criterion's goal ("whichever
syncs first ... whatever the peer numbers") and these sentences are then
false of the code: ADR-0018 "The labels record" ("the device that syncs
later rebuilds on the other's cut", r6 "depends neither on the sync
order nor on a peer number"), ADR-0040 r14 ("in either sync order"),
`account-records.md` :165-176 ("never as two deltas"), `history.md`
:107-110, `application-api.md` :2534-2535. Fix the path (for example: a
flush that does not pull leaves a cut-owing labels record queued, or
pulls first when one is owed), test it in this file, and keep
`doc/security.md`'s rename sentence true of whichever is chosen.

**Finding 2. Two races of the plan's rule table have no test in one
sync order.** "rename+trash here, rename there" (table row 4) has no test
at any level; "trash+restore vs trash" is tested only with the
trash+restore on the rebuilding device (document crate). The lead asked
for each race pinned in both orders. Probe (same file, reverted), four
cases each: rename+trash vs rename ends trashed in all four, named by the
device that synced later ("tasks" when the laptop synced first,
"chores" otherwise); trash+restore vs trash ends trashed "errands" in
all four. The code is right; nothing pins it.

**Signal.** The plan's Risk "a device that sealed its own cut before
pulling another's loses its change" now also loses a trash or a restore,
not only a rename (`50-result.md`, Follow-up). It is data loss that the
fake server cannot reach, and no task is filed for it; the lead decides
whether it is filed. Not probed.

Judged and found right:

- Loro read: `values_at` forks the whole record and checks out at the
  shared version; D1 covers never cut, cut with the shared version at
  the root, above the root, and a key written since (None). The root
  mutation turns it red. Cost: one fork per rebuild that replays a key;
  none when nothing is replayed.
- V6 departure: removing `Write` is right; one variant would be dead
  code. Every doc names one kind, "a write that cuts", with two reasons
  (`engine.rs`, `sync.md` :1570-1582, ADR-0040, `history.md`); no
  leftover of the old names (grep over doc/, core/).
- ADR wording: r6 as `kind: preference, owner: user` is what
  `schema.yml` and `00-RULES.md` require for a maintainer's call; its
  claim states the rule, not who prefers it, and r7 gives the reason.
  "the maintainer's preference" appears only in `50-result.md`. No status
  sentence, no "used to"; the README row matches `built_note`.
- `doc/security.md` :218-224 is true of the code: a rename reaches the
  server in its own cut, or in a delta from an exit flush that did not
  pull.

Noticed: two added lines over 80 characters,
`keepclone-document/src/account/labels.rs:343` and
`core/doc/architecture/document.md:2247`; `seal.rs` :5-6 wraps short.

- 2026-10-18 lead: the reviewer's signal (a device that sealed its own cut before pulling another's loses its rename, trash or restore) is filed as B239, v2.1; no RFC, the plan's Risk already said to file it.
- 2026-10-18 lead: round 1 finding 1 (an exit flush that has not pulled sends a cutting write as a delta, so the race falls back to the peer numbers): the lead decides that a record due to cut is held out of the exit flush until a pass that may seal it; the lead's decision, open to veto, logged for round 2.

## Review round 1, answered (executor, tip `e104ed8bd5ca9e90b5addb358a1f2a05abcba426`)

**Finding 1, done as the lead decided.** `Sealer::seal` leaves a record owing a cut unsealed while no checkpoint may be written, the same hold a record owing its put-back already had. Both `Checkpoints::Forbidden` paths are exit flushes (`pass.rs`: the flush after a recent pull, and a flush whose own pull stopped short), so nothing else changes. The record stays `cut_due` and due; the next pass that pulls seals it as the cut. Rows the record had queued before are not touched. No existing test or written rule required the old delta: the whole suite passes unchanged (2016 / 0 / 63). Pinned by `a_rename_and_a_trash_each_flushed_on_leaving_end_trashed_as_typed`; its mutation (the flush seals the delta, as before) turns it red in the first case with "errands" in the trash. Docs made true: ADR-0018 "The labels record" and its revision, ADR-0040 r14, "Every record is a document" and its revision, `account-records.md`, `history.md`, `application-api.md`, `sync.md` (the cut section, the summary line, the exit flush paragraph), `seal.rs`'s docs, and `security.md`'s rename sentence (the flush no longer sends the rename as a delta). ADR-0018 r6 (the maintainer's claim) is left as worded: it is now true.

**Finding 2, done.** `a_rename_then_a_trash_against_a_rename_ends_trashed_as_typed_last` and `a_trash_then_a_restore_against_a_trash_ends_trashed`, four cases each, match the reviewer's probe.

**Signal:** named in 50-result.md as `B239`. **Nits:** both long lines wrapped, `seal.rs` rewrapped.

Gates at `e104ed8b`: fmt and clippy clean, `cargo test --no-fail-fast` 2016 passed / 0 failed / 63 ignored, the race file 20 of 20 (9 tests each), the wasm build, the awk lines empty, `cairn arch check` and `cairn adr check` no findings.

## Review round 2 (reviewer, agent2 detached at `e104ed8b`)

Exit: **back**, one finding (two doc passages). The code and tests close
round 1's findings.

```yaml
cargo test --no-fail-fast:   2016 passed, 0 failed, 63 ignored
cairn adr check:             no findings
round-1 probe, rerun (lifecycle Background + Foreground right after the
  write, then settle; both directions, all four cases):
    trash flushed:   trashed "chores" in 4 of 4; server rows stay [checkpoint]
    rename flushed:  trashed "chores" in 4 of 4; server rows stay [checkpoint]
mutations (whole suite each, reverted, git diff empty after):
  seal.rs: drop `record.cut_due ||` (the flush sends the delta again):
    red only in a_rename_and_a_trash_each_flushed_on_leaving_end_trashed_as_typed
  merged: a trashed entry here takes the cut's name:
    red only in a_rename_then_a_trash_against_a_rename_ends_trashed_as_typed_last
    and the document crate's rename-then-trash-survives test
  merged: an entry left as it started is written whole:
    red only in a_trash_then_a_restore_against_a_trash_ends_trashed and the
    document crate's V4 test
```

Finding 1 sentences, read at `e104ed8b`: ADR-0018 :303-310 and its
revision, ADR-0040 r14, its "An exit flush sends no cutting write as a
delta" paragraph and revision, `account-records.md` :165-171,
`history.md` :115-120, `application-api.md` :2534-2538, `sync.md` :55,
:349-354 and :1607-1614, `security.md` :220-223, and ADR-0018 r6: each
true of the code now.

What the hold delays: a trash, restore, rename, purge or device rename
made just before leaving the app reaches the server at the next pass that
pulls, not on leaving. My probe of a purge confirms it: after the flush
the server still holds one checkpoint and the other device still lists
"errands". The edit is not lost: the write and its `cut_due` mark are
stored in one transaction. ADR-0021 makes the push on leaving best-effort,
and says the foreground loop is what delivers. No ADR or written rule
promises the edit leaves on the flush, apart from the two pages below.

**Finding 1 (round 2). Two pages still say the exit flush seals every
owed edit.**
- `doc/architecture/sync-loop.md` :88-100: "The exit flush seals
  everything owed, due or not", then "seal every owed edit as a delta and
  push, without pulling" and, for a pull that does not complete, "seal
  every owed edit as a delta and keep it queued". Both are false for a
  record owing a cut, which the flush now seals as nothing. The page is
  the index's entry for the exit flush (`doc/architecture.md` :45) and was
  not touched.
- `doc/architecture/history.md` :75: "the exit flush seals every owed
  edit whatever its schedule and sends it". The exception appears only
  40 lines later, at :115.

Shown by: `grep -n "exit flush" doc/architecture/sync-loop.md
doc/architecture/history.md` and a reading of `seal.rs` :318-321.

Noticed: ADR-0040 :336 and ADR-0018 :428 are over 80 characters.
- 2026-10-18 lead: round 2 at e104ed8b, exit back, 1 doc finding (sync-loop.md and history.md still said the flush seals every owed edit), reviewer ran its own probes. The lead made both passages true in d6b164b8 (docs only; cairn arch check and cairn adr check clean); goes to the reviewer for round 3.

## Review round 3 (reviewer, agent2 detached at `d6b164b8`)

Exit: **back**, one finding: one line of `sync-loop.md`.

```yaml
read:  git diff e104ed8b d6b164b8 (sync-loop.md :88-104, history.md :75-77)
cairn adr check: no findings
```

True of the code now:

- `history.md` :75-77. The flush seals every owed edit except a record
  owing a cut while the flush has not pulled, which waits. This agrees
  with :116-121 and with `seal.rs` :318-321.
- `sync-loop.md`: the bold sentence at :88-90, the no-pull arm and the
  failed-pull arm. In both arms `Checkpoints::Forbidden` holds the record
  back. Nothing else on either page contradicts them.

**Finding 1 (round 3).** `sync-loop.md` :102-103, the `never:` row: "and
never a cutting write as a delta". Unscoped, this is false. A flush past
the 60-day window pulls first, so checkpoints are allowed. There a
record owing a cut whose row is frozen is sealed as a delta:
`seal.rs` :473-476, `kind_for` answers `Delta` when `self.frozen(...)`.
`seal.rs` :329-332 says the same: "the edit was sealed as a delta while a
row of the record was frozen". The fix is to scope the line as the
`history.md` heading it points to is scoped: "and never a cutting write
as a delta while it has not pulled".

Noticed: the bold sentence lists one exception. A record owing its
put-back is held back too (`seal.rs` :318-319), but the page did not
list that before this task either.
- 2026-10-18 lead: round 3 at d6b164b8, exit back, 1 finding (one doc line overclaimed: a flush that pulls first still seals a frozen cut-owing record as a delta). The lead amended the doc commit with "while it has not pulled": tip 035c912d; goes to the reviewer for round 4.

## Review round 4 (reviewer, agent2 detached at `035c912d`)

Exit: **accept**.

`git diff e104ed8b 035c912d -- doc/architecture/sync-loop.md`, the
`never:` arm at :102-104: "never a cutting write as a delta while it has
not pulled". This is true of `seal.rs` :318-321: under
`Checkpoints::Forbidden` a record owing a cut seals as nothing. It no
longer claims anything about a flush that pulled first, where a frozen
record is still sealed as a delta (:473-476). Nothing else on the page
contradicts it. The other flush sentence, :61-62, is about a record
refused as deleted. `history.md` :75-77 is unchanged from round 3 and
still true.
- 2026-10-18 lead: round 4 at 035c912d, exit accept, 0 findings. Rebased without conflict onto 08e5928e in agent2: tip a6823cc3; core suites, wasm build and cairn checks rerun by the lead there.
- 2026-10-18 lead: rebased again without conflict onto 0901209e (B195, backend only): tip f435e901; cargo fmt, clippy, cargo test --no-fail-fast (2034 passed, 0 failed, 63 ignored), the wasm build (at a6823cc3) and cairn adr check rerun by the lead in agent2.
