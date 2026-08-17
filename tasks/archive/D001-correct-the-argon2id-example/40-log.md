# Execution Log

## 2026-08-02 — agent — moved ready → in-progress

Read the task files, `doc/encryption.md`, `ADR-0020:190-223`,
`frontend/lib/core/crypto/crypto_suite.dart` and
`frontend/doc/architecture.md:353-358`.

Next: survey every rendering of the parameters before editing.

## 2026-08-02 — agent — surveyed every rendering

Grepped the repo for `argon`, `65536`, `64 MiB` and `m=/t=/p=` shapes.
Result: `doc/encryption.md:74-76` was the only wrong one. Agreeing already:

- `frontend/lib/core/crypto/crypto_suite.dart:34-39` (`PassphraseCost`)
- `frontend/test/auth/keyring_vault_test.dart:228`,
  `frontend/test/core/argon2id_vector_test.dart:12-13`
- `frontend/tool/argon2_benchmark.dart:57`
- `frontend/doc/architecture.md:353-358`
- `doc/adr/0020-key-management.md:205-217`
- `doc/encryption.md:155-165` (the settled statement 80 lines below)

`doc/planning/inventory.md` (B9/D16),
`doc/planning/architecture-and-drift-review.md` (B6) and
`doc/planning/roadmap-summary.md` also carry `t: 3, p: 4`, but they carry it
as the quoted defect. **Decision: leave them.** They are the dated review
that produced this task and are the evidence `10-description.md` cites;
rewriting them would erase the finding rather than fix a spec. Their line
references into `encryption.md` now point a few lines off, which is a
property of any frozen snapshot and not worth chasing.

## 2026-08-02 — agent — edited doc/encryption.md

Four changes, all in `doc/encryption.md`:

1. Example now reads `"m": 65536, "t": 2, "p": 1`.
2. Added a sentence under the example tying `65536` KiB to the `64 MiB` the
   rest of the document says, so the two renderings read as one number.
3. Moved the `p must stay 1` paragraph from the `Suite aead-1` section to
   directly under the example, and added the consequence that matters to a
   reimplementer: a wrap written with a higher `p` cannot be opened by the
   Flutter client. The isolate/`flutter_test`/web reason alone is a
   Dart-implementation fact and does not on its own tell another language's
   client why it is bound.
4. The `Suite aead-1` section keeps its ~590 ms cost paragraph and now
   points up to the warning instead of restating it — one home for the
   rule, so the two cannot drift apart.

Also corrected "parameters can be raised later" to "the memory and
iteration cost can be raised later" in the salt paragraph: with `p` pinned,
the general claim contradicted the warning now sitting above it.

No code touched, so no test run applies; `git status` shows `doc/` only.

Next: write `50-result.md` and move to review.
