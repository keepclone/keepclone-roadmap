# Log

## Baseline, before the first edit

Cut `feat/F071-collect-orphaned-blobs` from `main` at `67fb4e6`, which is
what this worktree could reach. `fvm dart run build_runner build` wrote 676
outputs into the per-worktree `lib/_gen/`.

```text
fvm flutter analyze          No issues found! (ran in 4.8s)
fvm flutter test             01:44 +2256: All tests passed!
```

The plan's other gate lines, run against the unedited tree so their verdict
afterwards is about the change rather than about the tree:

```text
cd backend && git diff --stat HEAD -- .        empty
grep BlobCollector  blob_collector.dart        file does not exist
grep BlobCollector  sync_module.dart           nothing
grep CollectOrphanedBlobs sync_engine.dart     nothing
grep referencedBlobs record_handler.dart,
                     note_record_handler.dart  nothing
grep note_attachments frontend/lib/sync/       nothing   <- must stay nothing
grep 'built: none'   adr/0014-...md            line 7    <- must become nothing
grep 'What is not built is the reference'
                     wire-contract.md          line 176  <- must become nothing
grep 'Nothing sweeps either'
                     attachments.md            line 244  <- must become nothing
grep '^- \*\*Attachments\*\*, per ADR-0014'
                     scope-and-limits.md       line 54   <- must become nothing
```

No line's output contradicted its own expectation, so there was no
preparation defect to escalate at the gate.

## The `built: none` gate line was not anchored to the field

`grep -n "built: none"` over ADR-0014 still matches after the change, and
the line it matches is the new `## Revisions` entry saying "`built: none`
becomes `full`" — prose *about* the field, in backticks, not the field. The
check's intent is "the frontmatter no longer says this record is unbuilt",
so the line was corrected in the plan to `grep -n "^built: none"`, which is
the same question asked of the field. Rewording the revision entry to dodge
the substring was the alternative and was worse: the history is accurate as
written, and a check that a phrasing choice can flip is the thing to fix.

## Where the sweep sits in the flush, against an ambiguous diagram

The plan's Implementation Strategy puts `_collectOrphanedBlobs` between
`_deliverPendingBlobs()` and `_pushQueued(cursor)` and does not mention the
rejoin branch that sits between them in the real method. It went **after**
the rejoin block, so it does not run on the early return a non-drained
re-read takes: the rejoin pass re-creates notes from work this device never
delivered, and a reference set read ahead of it would be one the pass is
about to add to. Both of the plan's stated reasons — after the upload,
before the push — hold either way.

## Two durable rows, and what they are allowed to gate

The acceptance criteria say the sweep runs "once per app run and every 24
hours after that, and not on every five-second flush", while the risk
section says it runs "at most daily". Those disagree for an app that is
relaunched often. The criteria won, so the cadence runs off an instant the
collector holds **in memory**: the first sweep of a process always runs, and
the 24-hour interval applies within that process. The two key/value rows
therefore gate nothing and exist only so the sync screen can report a sweep
that happened before the restart. `key_value_table.dart` says so, because
the obvious reading of a durable "last swept" row is that it is the cadence.

The corollary is that a sweep records its result **even when the rails
stopped it from proposing**, with zero freed. Without that, a device that
can never satisfy rail 5 — one permanently held outbox row, which the plan's
risk section accepts — would drain the account's listing on every
five-second flush. The cost is that the screen's zero covers two different
states, so the sentence says "nothing was freed" rather than "there was
nothing to free".

## `BlobReclaim` is its own file, not part of `blob_collector.dart`

The plan has `blob_collector.dart` holding "the report it produces".
`sync_status_text.dart` renders that report and the house rule is that the
wording is testable without a widget, so importing the collector there would
drag `QuarantineRepository`, `SyncRepository`, `RecordGateway` and drift into
a file of pure functions. It is `domain/blob_reclaim.dart` instead, beside
`sync_status.dart` and `record_attention.dart`, which is where this
repository already keeps a small value type a screen reads.

## The required callback found four fakes and two fake servers

`collectOrphanedBlobs` being required — for the reason `deliverPendingBlobs`
is — turned up ten `SyncEngine` construction sites and three `BlobTransport`
fakes at compile time, which is the property working. Two fake *servers*
failed at run time instead, and are worth naming: `test/app_test.dart` and
`test/sync/sync_module_test.dart` assemble the real stack over a `MockClient`
that answered the empty-pull body to everything that was not a push, so the
new `GET /attachment/blobs` came back as a pull page and the flush failed.
Both now answer `{"blobs":[]}` on that path. A third stack test would hit the
same thing.

## Verdicts

```text
baseline   analyze clean, +2256 tests
after      analyze clean, +2307 tests (51 new), format rewrote 0 files
test_live  +15 against a stack built from this branch on :8091
```

The live run is the one that answers the plan's first risk. The proposal
built from the cursor a drained pull left behind was accepted and its blob
came back in `kept` under the grace window, rather than refused with
`account_seq_moved` — so the cursor *is* `accounts.last_seq`, as the read of
`SyncService.pull` said.
