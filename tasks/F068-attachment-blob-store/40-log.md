# Log

## Baseline, before the first edit

The gate's mechanical lines, run on `main` at `ec8ffae`:

```text
cd backend && ./gradlew test    BUILD SUCCESSFUL (every task UP-TO-DATE from
                                a previous run's cache -- green at HEAD, but
                                it executed no test, so the meaningful
                                comparison is the run at the end)
cairn arch check                no findings
grep backend.sync in attachment/            directory does not exist
ls db/migration/                            V1__init.sql only
grep attachment backend/doc/slices/README.md    nothing
grep -c attachment/blobs tool/smoke_test.py     0
grep attachment_blobs doc/architecture/wire-contract.md   nothing
```

Every line the gate expects to *find* something on is empty at the start,
which is what makes each of them a real check rather than one that already
passed. Nothing in the tree contradicts its own expectation, so there is no
preparation defect to escalate.

## The plan said "a locking read" and did not say which lock

`for update` is the obvious reading and is the wrong one. It conflicts with
`for key share`, which is what Postgres takes on the parent row for *any*
insert referencing the account — so a collection would have queued every
concurrent attachment upload and every snapshot insert on that account behind
it. `for no key update` conflicts with push's own
`update accounts set last_seq = …` and with nothing else, which is exactly
and only what rail 3 needs.

That is also why `AccountSequence` reads through a native query. JPA's
`PESSIMISTIC_WRITE` can only render `for update`, so the mode cannot be
expressed any other way. The plan listed `AccountRepository.kt` under neither
`new` nor `modified`; it is modified, by one method.

## The lock was checked by removing it

`for no key update` was taken out of the query and the suite re-run. Exactly
one test failed — `a push cannot commit while a proposal holds the account` —
and the other seven collection tests still passed. That is what says the test
pins the lock rather than the feature, which matters here because the plan
names this as the thing a later reader could "simplify" with nothing failing.

The assertion is a bounded wait rather than a join: under the lock the racing
push cannot finish until the collecting transaction commits, so joining it
inside the seam would wait on a transaction that is waiting on the seam. It
can therefore false-*pass* on an absurdly slow machine and can never
false-fail.

## `config → attachment` was a registry edit the plan did not list

Any slice that raises a refusal gains an edge from `config/`, because
`ApiExceptionHandler` imports the exception type. The plan named the registry
edits it expected — `slices/README.md`, `account/meta.yml`, `account/account.md`
— and not this one. `cairn arch check` reported it as ten findings the moment
the handler compiled, which is the check doing its job; noted only so the next
new slice expects it.

## The hash algorithm is inferred, not decided

ADR-0014 says "the hash of their ciphertext" and names no algorithm. The
plan's `ciphertext_hash varchar(64)` settles it: 64 lowercase hex characters
is SHA-256, and it is the digest the rest of this repository already uses for
every opaque secret. It matters more here than for `RECORD_ID_PATTERN`,
which is a tripwire over a value the server only stores — this server
*recomputes* the digest to verify an address, so a client hashing anything
else would find every upload refused. Named in `CIPHERTEXT_HASH_ALGORITHM`
beside the pattern rather than left to the column width. No ADR was written:
this is the plan's own table made explicit, not a decision settled with the
maintainer.

## The baseline `./gradlew test` executed no test

`main` was green, and the command reported it with every task `UP-TO-DATE`
from a previous run's cache. It is a true answer to "was the tree green" and
not one to "do these tests pass now". The meaningful comparison is the run at
the end of this task, which executed 154 tests.

## smoke_test.py was written and not run

It drives a stack on `:8080`, which is machine-wide and shared by every
worktree, so bringing one up to run it would replace whatever else is running
there. It belongs to no task's done gate for that reason. The checks are in
§9c and §10 and the file parses; they have not been executed against a
running server, and `50-result.md` says so under Follow-up.
