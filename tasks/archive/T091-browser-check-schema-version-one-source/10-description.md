# Keep the browser check's schema version from falling behind the migrations

# Abstract

The browser check (`core/bindings/wasm/check/check.mjs`) passes its
`migratedToLatest` field only when both workers' `migrate()` answers
its own constant `SCHEMA_VERSION`, a hand-kept copy of
keepclone-storage's `LATEST_VERSION`. The copy has fallen behind twice
(`B143`'s 0006, `B158`'s 0008), and at main (5c8360cf) it says 7 while
the storage is at 8, so the check reports a correct migration as not
at latest. Make the check hold no schema number at all: it proves the
file the shipped wasm migrated carries the version that build says is
latest, read back from the file.

# Context

## At 5c8360cf

```yaml
core/crates/keepclone-storage/src/migrations.rs:
  161 "0008: a note a rejoin owes a verdict on"   # B158, landed
  170 pub const LATEST_VERSION: u32 = MIGRATIONS.len() as u32;  # 8
  211 apply() -> Ok(LATEST_VERSION)   # the constant, not the file
core/bindings/wasm/check/check.mjs:
  30-31 "// keepclone-storage's LATEST_VERSION: a migration step moves
         both." / const SCHEMA_VERSION = 7;
  163 migratedToLatest: first.migratedTo === SCHEMA_VERSION && ...
core/bindings/wasm/check/worker.js:88 report.migratedTo = storage.migrate()
core/bindings/wasm/src/lib.rs:
  164 Storage::migrate  -> the core's answer
  169 Storage::schemaVersion -> PRAGMA user_version, read from the file
core/doc/architecture/bindings.md:99 "migratedTo: 5 ... pinned in check.mjs"
history of the constant:
  610dc761 introduced it; be482b78 -> 5 (0005); 6b1e8dda (B143, 0006)
  did not move it; 8592bf05 (T027, 0007) -> 7; 5c8360cf (B158, 0008)
  left it at 7 by its boundaries
```

**The check never reads the file's version.** `migrate()` returns the
constant `LATEST_VERSION` whatever the file ended at, so today's field
proves only that the build's constant equals the copy — which is
exactly what drifts, and not what the check is for. The wasm binding
already exports `schemaVersion()`, `PRAGMA user_version` on the OPFS
file, and nothing in the check calls it.

The check needs a browser and a wasm build, so it is not in `cd core
&& cargo test`; a migration task that does not name it in its done gate
never runs it. `F117`'s gate runs it (`--browser firefox`) and records
`migratedToLatest: false` "while T091 is open", so version 1 should
close with this landed: v2.0, before `F117` (which depends on it).

## Shapes weighed (in preparation)

- **Read it back, no constant** (chosen, vetoable): the worker reports
  the file's `schemaVersion()` before and after `migrate()`; the check
  requires the file to carry what `migrate()` answered, in both
  workers, starting from an empty store. No binding change.
- **Export the latest version**: a `latestSchemaVersion()` beside
  `openStorage`. Needs the facade to re-export `LATEST_VERSION` (a core
  change for a check), and compared with `migrate()` it is the same
  constant twice unless the file is read back anyway.
- **Stamp it at build time**: a step writing the number into
  `check.mjs`; a build that edits a tracked file, and one more command.
- **A comparing test**: `cargo test` parses `check.mjs` and asserts the
  constant; keeps the copy and ties a Rust test to a JavaScript file's
  text.

# Goal

A migration that raises the schema version cannot leave the browser
check expecting the old one, and `migratedToLatest` proves what its
name says: the store the shipped wasm migrated, on OPFS, is at the
version that build knows.

# Acceptance Criteria

- `check.mjs` and `worker.js` hold no schema version number;
  `migratedToLatest` is true only when, in the first worker, the file
  read 0 before migrating and reads `migrate()`'s answer after, and in
  the second worker the file already read that same version before
  its own `migrate()`.
- `node core/bindings/wasm/check/check.mjs --browser firefox` and
  `--browser chromium` pass every field at main with `B158`'s 0008,
  the YAML showing version 8 in both workers.
- `core/doc/architecture/bindings.md`'s verdict block and
  `doc/toolbox.md`'s check row describe what the field now proves,
  with no pinned number.
- No file under `core/crates/` or `core/bindings/wasm/src/` changes.

# Evidence

- `git log -G "SCHEMA_VERSION = " -- core/bindings/wasm/check/check.mjs`:
  610dc761, be482b78, 8592bf05 (T027's "it still said 5 after step
  0006"); `git log -S "0006: a pulled row"` names 6b1e8dda (`B143`).
- At 5c8360cf: `check.mjs:31` (7), `migrations.rs:161` (0008),
  `migrations.rs:211` (`Ok(LATEST_VERSION)`),
  `keepclone-storage/tests/storage.rs:489` (`LATEST_VERSION == 8`).
- `B158`'s `50-result.md` (check.mjs left to this task); `F117`'s
  `30-plan.md`, Boundaries ("`check.mjs`'s `SCHEMA_VERSION` is
  `T091`'s") and its done gate.
