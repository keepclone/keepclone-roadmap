# T091 result

## Commit

On `chore/T091-browser-check-schema-version-one-source`, 84607642
(base 5c8360cf):

```text
chore(core): let the browser check read the schema version from the file

check.mjs held its own copy of the storage crate's latest version and
compared it with migrate()'s answer, which is that same constant
whatever the file reached. The copy fell behind the migrations twice
and said 7 against 8, so the check failed a correct migration, and it
never read the file at all.

The worker now reports the file's schemaVersion() before and after
migrate(); migratedToLatest holds when a fresh store read 0, reached
migrate()'s answer, and a reloaded worker found it already there. No
schema number is left in the check to drift.

Closes T091
```

## Summary

The browser check holds no schema version. `migratedToLatest` is judged
from the OPFS file's own `user_version`, read with the existing
`schemaVersion()` export around `migrate()` in both workers. The field
now catches a stale profile and a migration that does not persist on
OPFS, and no migration step can leave it behind.

## Changes

```yaml
core/bindings/wasm/check/worker.js:
  runStorage reports schemaVersionBefore (new step 'schema version')
  and schemaVersionAfter around migrate(); migratedTo unchanged
core/bindings/wasm/check/check.mjs:
  SCHEMA_VERSION and its comment gone; migratedToLatest(first, second)
  requires: migratedTo a positive integer; first worker 0 before and
  migratedTo after; second worker at migratedTo before, migrate() the
  same answer, and after. Header lines (NGINX_CONF,
  headersFromNginxConf) untouched; verdict field names unchanged
core/doc/architecture/bindings.md:
  verdict block says what migratedToLatest proves, no number; gains the
  missing logEmptied line; a paragraph on why the check holds no
  version; the worker-steps sentence names the version read. The nginx
  paragraph untouched
doc/toolbox.md:
  check row's sentence on the migration says what the field proves
```

## Tests

Done gate, at the tip:

```yaml
wasm build: cd core && wasm-pack build bindings/wasm --release --target web   # ok (at base; no Rust changed after)
firefox:  exit 0, every field true
chromium: exit 0, every field true
grep SCHEMA_VERSION|pinned compare in check/: nothing
grep "migratedTo: 5|pinned in check.mjs" bindings.md: nothing
git diff --stat core/crates core/bindings/wasm/src core/bindings/flutter: empty
```

Both browsers, the storage part of each report and the verdict (the
tip run and the final re-run after the hand-made failure agree):

```yaml
firefox:   # Mozilla Firefox 153.0.4
  first:  {mode: full,    schemaVersionBefore: 0, migratedTo: 8, schemaVersionAfter: 8}
  second: {mode: storage, schemaVersionBefore: 8, migratedTo: 8, schemaVersionAfter: 8}
  verdict:
    pageIsolated: true
    workerIsolated: true
    bothWorkersFinished: true
    onOpfsVfs: true
    migratedToLatest: true
    rowSurvivedWorkerReload: true
    everyVectorFilePassed: true
    unlockTimed: true
    writeTimed: true
    logEmptied: true
  passed: true
chromium:  # Chrome for Testing 153.0.8010.12
  first:  {mode: full,    schemaVersionBefore: 0, migratedTo: 8, schemaVersionAfter: 8}
  second: {mode: storage, schemaVersionBefore: 8, migratedTo: 8, schemaVersionAfter: 8}
  verdict: every field true, as firefox
  passed: true
```

At the base (5c8360cf), both browsers: `migratedTo: 8` in both
workers, `migratedToLatest: false` (7 against 8), every other field
true, exit 1.

### The field failing, by hand

A store that is not fresh: one line added temporarily to `worker.js`
before the first read, `if (mode === 'full') storage.migrate();`, so
the first worker opens a store already at 8. Firefox:

```yaml
first:  {schemaVersionBefore: 8, migratedTo: 8, schemaVersionAfter: 8}
second: {schemaVersionBefore: 8, migratedTo: 8, schemaVersionAfter: 8}
verdict: migratedToLatest: false, every other field true
passed: false   # exit 1
```

Reverted; the final runs above are after the revert.

## Documentation

`bindings.md` and the toolbox row updated as above. `storage.md`
("migrated to LATEST_VERSION") and the bindings-wasm slice page stay
true and were not edited.

## Findings to file

None.

## Follow-up

None. F117's rebase over `check.mjs` meets a two-line offset before
its header hunks, no conflict.
