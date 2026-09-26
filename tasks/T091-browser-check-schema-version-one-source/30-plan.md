# T091 plan: the browser check reads the schema version back

## For the lead: one vetoable default, no open fork

```yaml
chosen:  read it back — worker.js reports schemaVersion() before and
         after migrate(); check.mjs compares them with migrate()'s own
         answer; no number anywhere in check/
veto:
  export:  wasm exports latestSchemaVersion(); needs keepclone-core to
           re-export LATEST_VERSION (a facade change for a check) and,
           beside migrate(), compares one constant with itself
  stamp:   a build step writes the number into check.mjs; a build that
           edits a tracked file, and a new toolbox row
  test:    cargo test parses check.mjs's constant; keeps the copy, ties
           a Rust test to a JavaScript file's text
why:     the check is a developer's proof that the shipped wasm migrates
         a fresh origin store to the latest schema. Only reading the
         file proves that; every option with a number proves the number.
```

## Analysis

```yaml
core/crates/keepclone-storage/src/migrations.rs:
  170  LATEST_VERSION = MIGRATIONS.len()            # 8 at 5c8360cf
  186  current_version: PRAGMA user_version from the file
  195  apply(): runs pending steps, returns Ok(LATEST_VERSION) — the
       constant, whatever the file reached
core/bindings/wasm/src/lib.rs:
  164  Storage.migrate()        -> that constant
  169  Storage.schemaVersion()  -> the file's user_version (exported,
                                   unused by the check)
core/bindings/wasm/check/worker.js:
  84-99 runStorage(): openStorage, vfsName, migrate -> report.migratedTo,
        counter, write cost, checkpoint, close. Both modes run it.
core/bindings/wasm/check/index.html: full worker, then a fresh storage
        worker on the same OPFS file; posts {page, first, second}
core/bindings/wasm/check/check.mjs:
  30-31 comment + const SCHEMA_VERSION = 7
  163   migratedToLatest: first/second.migratedTo === SCHEMA_VERSION
docs naming the pinned number:
  core/doc/architecture/bindings.md:99-100 "migratedTo: 5, the storage
        crate's LATEST_VERSION, pinned in check.mjs"; the block also
        lacks logEmptied, which judge() has had since the checkpoint
        timing landed
  doc/toolbox.md:411-438 "that migration reached its version" — true
        in words, reworded only if the claim sharpens
  core/doc/architecture/storage.md:339-343 "migrated to LATEST_VERSION"
        — stays true; not edited
  core/doc/slices/bindings-wasm/bindings-wasm.md:26 "migrated" — stays
```

So today's field never reads the file: it compares the build's constant
with the check's copy. Once the copy is gone and the file is read back,
nothing in `check/` can drift from `migrations.rs`, and the field
catches a wasm build whose migration does not persist on OPFS, which
it cannot catch now.

**Binding surface.** No export is added, so the bare-name collision
trap in `bindings.md` (a `flutter_rust_bridge` property, bound to
`api.rs`, not wasm-bindgen) does not arise either way.

## Implementation Strategy

1. `worker.js`'s `runStorage` reports the file's version as read before
   `migrate()` and after it, beside `migratedTo`. Field names are the
   executor's; keep them `schemaVersion…` so one concept keeps its
   binding name.
2. `check.mjs` drops `SCHEMA_VERSION` and its comment; `judge()`'s
   `migratedToLatest` holds the claims below and no literal.
3. `bindings.md`'s verdict block says what the field proves, names no
   number, and gains the `logEmptied` line it is missing.
   `doc/toolbox.md`'s check row: reword "that migration reached its
   version" only if it no longer says what the field proves (the
   version the build knows, read back from the file, surviving the
   reload). The command does not change.

What `migratedToLatest` has to prove (claims, not the code):

- the first worker found an empty store (version 0 before migrating) —
  so the check is about a fresh origin, not a leftover profile;
- after `migrate()`, the file itself reads the version `migrate()`
  answered, in each worker;
- the second, fresh worker found the file already at that version
  before its own `migrate()` — the migration persisted on OPFS;
- both workers' `migrate()` answered the same, positive integer (a
  missing field or `undefined === undefined` must not pass).

Shapes rejected on the way: the three in the veto list above; and
comparing `migratedTo` with `schemaVersion()` after migrate only —
true on a store that was already migrated by a stale build, so the
fresh-store and persisted-before claims are what give it teeth.

## Files to Modify

```yaml
core/bindings/wasm/check/worker.js:  report the file's version around migrate()
core/bindings/wasm/check/check.mjs:  drop SCHEMA_VERSION; migratedToLatest from the report
core/doc/architecture/bindings.md:   verdict block (99-100), logEmptied line
doc/toolbox.md:                      check row, only if the wording no longer holds
```

## Task Checklist

1. Baseline before any edit: wasm build, then both browsers; record
   that `migratedToLatest` is false with `migratedTo: 8` and every
   other field true (anything else is a different failure: stop and
   report it).
2. Worker reports the file's version before and after `migrate()`.
3. `judge()` rewritten to the four claims; `SCHEMA_VERSION` and its
   comment gone.
4. Show the field can fail, by hand, and say so in `50-result.md`: e.g.
   point the check at a profile or store that is not fresh, or break
   one claim temporarily in the worker — the field goes false and the
   check exits 1. Revert.
5. Docs: `bindings.md` verdict block; toolbox row if needed.
6. Done gate; the YAML of both runs (versions 0 -> 8, 8 -> 8) in
   `50-result.md`.

## Boundaries

- **No Rust change.** Nothing under `core/crates/` or
  `core/bindings/wasm/src/`: `migrate()` keeps returning the constant,
  the facade re-exports nothing new, `lib.rs` gains no export. If the
  claims above cannot be proven with `migrate()` and `schemaVersion()`
  as they are, stop and bring it back — that is the "export" veto
  option and the lead's call.
- **No storage change, no migration**: `migrations.rs` and
  `storage.rs`'s `LATEST_VERSION == 8` test are not touched.
- **No Flutter binding change**: `core/bindings/flutter/`,
  `mobile/packages/keepclone_core/` untouched.
- **`check.mjs`'s header source is `F117`'s**: `NGINX_CONF`,
  `headersFromNginxConf`, the header comment (lines 2-5, 28, 59-68)
  and `bindings.md`'s "parsed from `frontend/nginx.conf`" paragraph
  stay as they are; `F117` turns them into COOP/COEP constants after
  this lands. Keep the edit away from line 28 so its rebase is clean.
- **The verdict keeps its field names**: `migratedToLatest` stays one
  field (`F117`'s gate and `bindings.md` read it by name); no new
  verdict field. The report may gain fields; the timings stay
  "checked they were taken", no bounds added.
- **`index.html` unchanged**: the two-worker order already gives the
  fresh-then-reloaded pair.
- **`storage.md`, the slice page**: their wording stays true; not
  edited.

## Definition of done

```sh
# baseline and after; the wasm build is the toolbox row, run from core/
cd core && wasm-pack build bindings/wasm --release --target web
node core/bindings/wasm/check/check.mjs --browser firefox    # exit 0; migratedToLatest true
node core/bindings/wasm/check/check.mjs --browser chromium   # exit 0; migratedToLatest true
grep -nE "SCHEMA_VERSION|(migratedTo|schemaVersion)[A-Za-z.]* *[!=]== *[1-9]" core/bindings/wasm/check/check.mjs core/bindings/wasm/check/worker.js   # nothing
grep -n "migratedTo: 5\|pinned in check.mjs" core/doc/architecture/bindings.md   # nothing
git diff --stat -- core/crates core/bindings/wasm/src core/bindings/flutter   # empty
```

No Rust changes, so `cargo fmt --check`, `cargo clippy --all-targets
-- -D warnings` and `cargo test` are not moved by this task; run them
only if a Rust file changed after all (which a boundary forbids).

**What the executor needs**

- **Cargo target**: the wasm build reuses the main checkout's target,
  `{keepclone}/keepclone/core/target` (it already holds
  `wasm32-unknown-unknown/`); a cold target recompiles SQLite's C
  through clang. `pkg/` is written into the executor's own checkout,
  which is what `check.mjs` serves.
- **Browsers**: both present on this machine — system Firefox 153.0.4
  (`/usr/bin/firefox`) and Playwright's Chromium 1243 under
  `~/.cache/ms-playwright/` (headless shell, found by default); Node
  22.14. No Playwright install, no flag, no network. `wasm-pack` and a
  wasm-capable `clang` are on the `PATH`.

## Risks

- **A stale OPFS store makes the first worker's "before" non-zero.**
  The profile is a fresh `mkdtemp` per run, so it should not; if a
  browser keeps OPFS outside the profile, the fresh-store claim fails
  on the second run. What shows it: run the check twice in a row; the
  second must still pass.
- **`schemaVersion()` before `migrate()` on an empty file** could throw
  in the wasm backend where natively it answers 0. What shows it: the
  worker's `steps` stops at the new read and `bothWorkersFinished` is
  false. Then it is a finding for the storage crate, not a fix here.
- **`F117` rebases over the same file.** Its hunks are the header
  lines; this task's are 30-31 and 163. What shows it: a conflict in
  `F117`'s rebase; the constant's removal and the header constants do
  not overlap.
