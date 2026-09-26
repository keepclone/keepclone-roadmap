# Keep the browser check's schema version from falling behind the migrations

# Abstract

The browser check (`core/bindings/wasm/check/check.mjs`) passes its
`migratedToLatest` field only when both workers' `migrate()` answers
its own constant `SCHEMA_VERSION`, a hand-kept copy of
keepclone-storage's `LATEST_VERSION`. `B143` added migration 0006 and
did not move the copy, so at main the check reports a correct
migration as not at latest, and nothing that runs in the ordinary
gate noticed. Make the two one number, or make a mismatch fail where
the migration is written.

# Context

## At e185e52

```yaml
core/crates/keepclone-storage/src/migrations.rs:
  110 "0006: a pulled row whose import waits on history not yet read"
  127 pub const LATEST_VERSION: u32 = MIGRATIONS.len() as u32;  # 6
core/bindings/wasm/check/check.mjs:
  30-31 "// keepclone-storage's LATEST_VERSION: a migration step moves
         both." / const SCHEMA_VERSION = 5;
  163 migratedToLatest: first.migratedTo === SCHEMA_VERSION && ...
core/bindings/wasm/check/worker.js:88 report.migratedTo = storage.migrate()
core/bindings/wasm/src/lib.rs:164 Storage::migrate -> the core's answer
history:
  be482b78 (migration 0005) moved the constant to 5
  6b1e8dda (B143, migration 0006) did not; B143's plan never named
    check.mjs
```

The comment on the constant is the only guard, and it is prose. The
check needs a browser and a wasm build, so it is not in `cd core &&
cargo test`; a migration task that does not name it in its done gate
never runs it, and the next person to run it sees a failure that is
not theirs.

`T027` (in progress) adds migration 0007 and its plan moves the
constant "6 -> 7"; at main it is 5, so that step lands the right number
by a different edit than planned. It fixes today's value, not the
next migration's.

## At d4517683, and B158's 0008 (widened 2026-09-26)

`T027` landed the constant at 7 (`check.mjs:31 const SCHEMA_VERSION =
7`), matching main's seven steps (`migrations.rs:124` is 0007). `B158`
(review, `fix/B158-forget-on-rejoin-what-the-account-deleted`) adds
step 0008 (`migrations.rs:161`, "a note a rejoin owes a verdict on")
and leaves `check.mjs:31` at 7 by its boundaries ("T091's, a
boundary", its `50-result.md`). So the drift this task names recurs
the day `B158` lands: `migratedToLatest` is false at main.

**Moved to v2.0, before `F117`.** `F117`'s done gate runs this check
(`node core/bindings/wasm/check/check.mjs --browser firefox`) and its
plan records a `migratedToLatest: false` "while T091 is open" rather
than fixing it. Version 1 should close with the browser check green,
so this lands after `B158` and before `F117`. Depends on `B158`: the
number to reach, or the one source to prove, is 8 only once it lands.

## Shapes (for preparation)

- **One source**: the wasm binding exports the latest version (a
  function beside `openStorage`, answering `keepclone_core`'s
  constant), the worker reports it, and the check compares
  `migratedTo` with it. The check then proves "migrated to what this
  build knows", which is the claim it means, and no copy remains.
  Costs one exported function on the binding.
- **A comparing test**: a Rust test reads `check.mjs`, parses the
  constant and asserts it equals `LATEST_VERSION`, so `cargo test`
  goes red at the migration's own commit. Keeps the copy and ties a
  test to a JavaScript file's text.
- The first removes the thing that drifts; the second keeps the check
  independent of the build it checks.

# Goal

A migration that raises the schema version cannot leave the browser
check expecting the old one.

# Acceptance Criteria

- Either `check.mjs` holds no copy of the schema version and compares
  `migratedTo` with the version the wasm build reports, or a test in
  the ordinary `cd core && cargo test` fails when `check.mjs`'s
  constant and `LATEST_VERSION` differ (shown red once by hand, said
  in the result).
- `node core/bindings/wasm/check/check.mjs --browser chromium` passes
  every field at the task's base, which includes `B158`'s migration
  0008, `migratedToLatest` included.
- `doc/toolbox.md`'s check row still describes what the check proves.
- The core gate (`cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings`, `cargo test`) is clean.

# Evidence

- Found in the preparation and execution reports of 2026-09-26;
  re-read at e185e52 (lines above).
- `git log -S "SCHEMA_VERSION = 5" -- core/bindings/wasm/check/check.mjs`
  names be482b78; `git log -S "0006: a pulled row"` names 6b1e8dda
  (`Closes B143`).
- `T027`'s `30-plan.md`, "Seams with the tasks landing first":
  "check.mjs's SCHEMA_VERSION goes 6 -> 7".
- At d4517683: `core/bindings/wasm/check/check.mjs:31` (7),
  `core/crates/keepclone-storage/src/migrations.rs:124` (0007); on
  `B158`'s branch `migrations.rs:161` (0008) and `check.mjs:31` still 7.
- `B158`'s `50-result.md` (check.mjs left to this task); `F117`'s
  `30-plan.md`, Boundaries and the done gate ("`check.mjs` exits 1
  while `T091` is open").
