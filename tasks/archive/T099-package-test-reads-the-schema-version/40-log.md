# T099 log

## Decision

Option (a), the plan's default, confirmed by the lead: the storage case
reads `schemaVersion()` through the binding; no schema number in
`test/`, no Rust, no codegen.

## Deviation: the host library's target

The plan's Definition of done builds in the main checkout's
`core/target`; the lead moved it to agent2's target, since another
agent is on the main checkout's. Built from this worktree's `core/`
(base 0607bb0f) after touching every `.rs` under `core/crates` and
`core/bindings`, so the library is this tree's:

```sh
cd core && CARGO_TARGET_DIR={keepclone}/agent2/core/target cargo build -p keepclone-flutter
cd mobile/packages/keepclone_core && KEEPCLONE_CORE_LIB={keepclone}/agent2/core/target/debug/libkeepclone_flutter.so fvm flutter test
```

## Baseline at 0607bb0f: red, as the task says

`+18 -1: Some tests failed.` The failure is at the first comparison
(`migrate()` against the copy, line 237), not the reopen read the plan
expected; same drift, 5 against 8:

```text
storage a meta row survives closing and reopening the file [E]
  Expected: a int that:
    equals <5>
  Actual: <8>
  Which: are not equal
  test/crypto_vectors_test.dart 237:38           main.<fn>.<fn>
```

## Hand-made failure

`await storage.migrate();` inserted before the first `schemaVersion()`
read turned the case red at the fresh-0 claim, then was reverted:

```text
  Expected: a int that:
    equals <0>
  Actual: <8>
  test/crypto_vectors_test.dart 235:44           main.<fn>.<fn>
00:06 +18 -1: Some tests failed.
```

## Doc comment

The file's description (the former lines 9-16) now sits on `main()`;
analyze accepts it clean, so no `library;` directive was needed.

## Tip

Branch `test/T099-package-storage-test-reads-the-schema-version`,
commit 38c6db51 on 0607bb0f: `+19: All tests passed!`, analyze clean,
format 0 changed.

Review (38c6db51): accept, no defects; four mutations run, the fresh-0 and the reopen reads red under them.
