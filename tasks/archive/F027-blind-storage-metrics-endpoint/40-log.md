# Log

## Baseline, before the first edit

Every mechanical line of the done gate, run on `feat/F027-...` cut from
`main` at `987da1e`, before anything was touched.

```text
cd backend && ./gradlew test --rerun-tasks   BUILD SUCCESSFUL in 57s
cairn arch check                             no findings

grep import ...sync\.      in account/       nothing (exit 1)
grep import ...attachment\. in account/       nothing (exit 1)
grep ^interface SnapshotStorage|^interface BlobStorage
                            AccountStorage.kt no such file (exit 2)

grep octet_length|length(content_json)
                            main/kotlin/      nothing (exit 1)
grep sum(size_bytes)        BlobsRepository   nothing (exit 1)
grep sum(content_bytes)     SnapshotsRepository nothing (exit 1)

grep /account/storage       smoke_test.py     nothing (exit 1)
grep storage_by_record_id   smoke_test.py     nothing (exit 1)

git status --porcelain V1__init.sql V2__attachment_blobs.sql
                                              nothing (clean)
```

The first `./gradlew test` answered `UP-TO-DATE` on every task and ran no
test at all, which is a baseline that says nothing. `--rerun-tasks` is what
made it a real one; the same flag is used for the closing run so the two are
comparable.

Every line whose expectation is "nothing" was already nothing, so the gate
proves the change and not the tree. The three lines expecting a *presence*
are the ones this task has to move.

## A gate line caught its own documentation

`grep -rn "octet_length\|length(content_json)" backend/src/main/kotlin/`
went red on a KDoc sentence, not on a statement. The comment explained why
`SnapshotsRepository` sums `content_bytes` instead — the correct reasoning,
written with the word the check forbids.

The line was not softened to exclude comments. Its worth is exactly its
crudeness: "no statement in Kotlin names this" is a property the next reader
checks by eye, and a check that skipped comments would be one more thing to
know about before trusting it. The KDoc was reworded to say the same thing
without the token, and now points at `V3__snapshot_content_bytes.sql` as the
one place the measurement is written.

Worth knowing before writing prose near this rule: the same applies to
`length(content_json)`, and the pattern reads the whole file.

## Two documents the plan did not name, and one of them was wrong

The plan's file list is accurate for code. Two documents outside it
described what changed:

- `doc/architecture/wire-contract.md` opens the log's section with the
  column list and the words "Six columns". `content_bytes` makes that seven.
  Left alone it would have been a confidently wrong doc about the one table
  this project is careful about — corrected, with a bullet saying the column
  is generated rather than sent, so it is not a seventh thing a client tells
  the server.
- `backend/doc/architecture/slices.md` says every cross-slice call goes
  through "a narrow published class", which the inverted ports make
  incomplete. One paragraph added, pointing at the ADR revision.

Neither is scope: both describe the thing this task changed, and the rule is
that the description moves with the behaviour.

## What was not decided here

Nothing. Every fork the work reached had already been settled in
preparation — where the total lives, how the bytes are counted, which call
carries the per-record figures — and the three of them held up against the
code without amendment. The plan needed no correction.
