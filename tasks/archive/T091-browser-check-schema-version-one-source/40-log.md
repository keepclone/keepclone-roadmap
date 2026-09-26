# T091 log

## Base and branch

- base 5c8360cf (`main` at start); branch
  `chore/T091-browser-check-schema-version-one-source`; tip 84607642,
  one commit.
- wasm build with the main checkout's shared target
  (`CARGO_TARGET_DIR=.../keepclone/core/target`) after touching the
  `.rs` sources; ~56 s. No rebuild after the edits: only JavaScript
  under `check/` changed, and `pkg/` is what the check serves.

## Decision (source: the lead)

The plan's default stands, confirmed by the lead and open to the
maintainer's veto: `worker.js` reports `schemaVersion()` before and
after `migrate()`; `check.mjs` drops `SCHEMA_VERSION` and proves
`migratedToLatest` from the file's own answers in both workers; no Rust
change, no new export.

## Baseline at 5c8360cf (before any edit)

Both browsers exit 1 on exactly the expected field; every other field
true:

```yaml
firefox:   # Mozilla Firefox 153.0.4
  first.migratedTo: 8
  second.migratedTo: 8
  verdict: {pageIsolated: true, workerIsolated: true,
            bothWorkersFinished: true, onOpfsVfs: true,
            migratedToLatest: false, rowSurvivedWorkerReload: true,
            everyVectorFilePassed: true, unlockTimed: true,
            writeTimed: true, logEmptied: true}
  passed: false
chromium:  # Chrome for Testing 153.0.8010.12
  first.migratedTo: 8
  second.migratedTo: 8
  verdict: same as firefox, migratedToLatest: false
  passed: false
grep SCHEMA_VERSION|... in check/:
  check.mjs:31  const SCHEMA_VERSION = 7;
  check.mjs:163 migratedToLatest: first.migratedTo === SCHEMA_VERSION && ...
grep "migratedTo: 5|pinned in check.mjs" bindings.md: lines 99, 100
git diff --stat core/crates core/bindings/wasm/src core/bindings/flutter: empty
```

## Risks the plan named

- `schemaVersion()` on an empty OPFS file answered 0 in both browsers,
  as natively; the new `schema version` step never stopped a worker.
- The check ran four times per browser in a row (baseline, tip,
  hand-made failure in Firefox, final); the first worker's before read
  0 on every non-sabotaged run, so OPFS is kept in the throwaway
  profile.

## Deviations

- Removing lines 30-31 of `check.mjs` shifts F117's header lines
  (59-68) up by two; the hunks do not touch them, so F117's rebase
  meets no conflict, only an offset.
- `bindings.md`'s worker paragraph (the "init, openStorage on OPFS,
  migrate…" sentence) names the version read too, beside the verdict
  block the plan named; it described the worker's steps and would
  otherwise have gone stale.
- The toolbox row was reworded: "that migration reached its version"
  no longer said what the field proves (file read back, empty to the
  build's version, found by a fresh worker).

Review (85f85ca4): accept, no defects. The lead rebased onto b76b8adb
(F150; bindings.md merged textually), tip 84607642.
