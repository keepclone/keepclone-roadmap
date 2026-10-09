# Result

## Commit

```text
test(core): count text positions on the browser build too

An edit's offsets are counted in Unicode scalars, and the document
crate copies Loro's delta counts into them. Loro counts in UTF-16
whenever loro-internal's `wasm` feature is on, and only a native test
checked the unit, so nothing would notice the browser build counting
differently. The web client would then put text in the wrong place
after any emoji.

The text change tests now also run on wasm32 under Node, through
wasm-bindgen-test, a wasm32-only dev-dependency pinned to the version
the locked wasm-bindgen asks for. A new test pins a local commit's
counts past astral characters, as one already did for an import.

Closes T046
```

Committed as `2654b76cae8fb5a8ed1a32df6a9c39559018b54e` on
`test/T046-text-positions-on-the-browser-build`, rebased onto
`f3c63e77` (main, T043) with no conflict. Steps the lead took over: `roady task
start`, `roady task review` and the store commit; the commit in the
worked repository was made here, with the lead's permission.

## Summary

`tests/text_changes.rs` in `keepclone-document` runs on both targets.
On wasm32 one `use wasm_bindgen_test::wasm_bindgen_test as test;`
turns each `#[test]` into a wasm-bindgen test, so all 11 tests of the
file run there, not only the two claims. The command is
`cd core && wasm-pack test --node crates/keepclone-document --test text_changes`
and has a row in `doc/toolbox.md`.

Where to look first: the new test
`a_local_commit_reports_what_it_moved_in_unicode_scalars`, and the
trap in `core/doc/architecture/document.md`, which now covers the text
deltas and says what holds the unit.

One finding changes the picture the plan had. loro-internal 1.16.0's
`wasm` feature asks for `wasm-bindgen = "=0.2.100"`; the lock holds
0.2.128, and `wasm-bindgen-test = "=0.3.78"` asks for exactly 0.2.128.
So any crate that turns the feature on today gets a resolution error
before anything compiles. The test run is the guard for the day a Loro
release drops that exact pin.

## Acceptance Criteria

```yaml
AC1 the reason for the wasm32 gate is established and written down:
  evidence: >
    Read, not changed (V3). core/doc/architecture/application-api.md
    ("Application ... carries the same cfg as Account until the browser
    shell lands a clock and a fetch adapter"), account.md's trap
    "Session's default ports are safe only behind the native gate"
    (SystemTime::now() compiles for wasm32 and panics), account.rs's
    module comment (reqwest on tokio; fetch comes with F099). The gate
    is still needed: the account has no browser HTTP adapter or clock.
AC2 the scalar unit is exercised for the browser target, with a row:
  evidence: >
    `wasm-pack test --node crates/keepclone-document --test text_changes`
    from core/: "Running tests/text_changes.rs (...wasm32-unknown-unknown
    .../text_changes-….wasm)", "running 11 tests", "test result: ok.
    11 passed". C1 is an_import_reports_what_it_moved_in_unicode_scalars,
    C2 a_local_commit_reports_what_it_moved_in_unicode_scalars, both in
    that run. Row: doc/toolbox.md, after the wasm build row.
  can_fail: >
    C4: with the wasm attribute import switched off, the same command
    prints "no tests to run!" and exits 0 — the zero-test pass the row
    warns about. On the base tree there is no wasm-bindgen-test at all,
    so the file has no test the runner can see.
AC3 a deliberate break of the unit fails that run:
  evidence:
    - mutation: >
        text_edit counts an insert in UTF-16
        (`insert.encode_utf16().count()`). The wasm run fails:
        a_local_commit_reports_what_it_moved_in_unicode_scalars,
        left [Retain(1), Insert(2), Retain(4), Delete(1)],
        right [Retain(1), Insert(1), Retain(4), Delete(1)];
        "10 passed; 1 failed", exit 1. Reverted.
    - mutation: >
        loro-internal = { version = "=1.16.0", features = ["wasm"] }
        added to the document crate's wasm32 dev-dependencies. The run
        fails before compiling: "failed to select a version for
        `wasm-bindgen` … versions that meet the requirements `=0.2.100`
        … previously selected package `wasm-bindgen v0.2.128`", exit 1.
        Reverted; the lock file compared equal afterwards.
  not_shown: >
    A run with the feature on that reaches the assertions. It needs
    loro-internal and loro-common with their `=0.2.100` pin relaxed,
    through a [patch.crates-io]; the session's permission check refused
    that edit. The tests assert on Retain and Delete past astral
    characters, which are exactly the counts the feature turns into
    UTF-16, but that run itself was not made.
AC4 cargo test and the wasm check are clean:
  evidence: see Tests.
```

## Changes

```yaml
core/crates/keepclone-document/Cargo.toml:
  wasm-bindgen-test =0.3.78 as a dev-dependency for wasm32 only, with
  why it is there and why it is pinned exactly.
core/Cargo.lock:
  8 packages added (wasm-bindgen-test, -macro, -shared, async-trait,
  cast, libm, minicov, oorandom); wasm-bindgen stays 0.2.128.
core/crates/keepclone-document/tests/text_changes.rs:
  runs on wasm32 too (the cfg'd import), says so in its module comment,
  and gains a_local_commit_reports_what_it_moved_in_unicode_scalars:
  a retain, an insert and a delete each past or of an astral character.
core/crates/keepclone-document/src/loro/document.rs:
  text_edit's doc comment names the test and the run that hold it.
  No code changed.
core/doc/architecture/document.md:
  the trap is renamed "Loro's cursor positions and text deltas count
  events, not characters", binds the test file and the manifest too,
  and says what holds the unit (the resolution error, the wasm run) and
  the V7 gap.
doc/toolbox.md:
  a row for the wasm run, with the cargo tree line that asks which of
  loro-internal's features the browser build turns on.
core/CLAUDE.md:
  the sentence on rows outside the three lines names the new one.
```

## Tests

```yaml
cd core && cargo fmt --check: clean
cd core && cargo clippy --all-targets -- -D warnings: clean
cd core && cargo test --no-fail-fast: >
  99 test binaries, 1753 passed, 0 failed, 58 ignored (after the rebase)
cd core && cargo build --target wasm32-unknown-unknown -p keepclone-wasm: clean
cd core && cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm -- -D warnings: clean
cd core && cargo clippy --target wasm32-unknown-unknown -p keepclone-document --tests -- -D warnings: >
  clean; added, because no other line lints the test file's wasm32 half
cd core && wasm-pack test --node crates/keepclone-document --test text_changes: 11 passed, 0 failed
cd core && cargo test -p keepclone-document --test text_changes: 11 passed (10 before)
cairn arch check: no findings
on a device: nothing
```

Downloaded: the crates.io index update and the 8 crates above. The
wasm-bindgen-test-runner 0.2.128 that wasm-pack uses was already in
`~/.cache/.wasm-pack/` (fetched 2026-09-05); nothing else was fetched.

## Documentation

Updated: the trap in `core/doc/architecture/document.md`, the new
toolbox row, `core/CLAUDE.md`, the doc comment on `text_edit`. Left
alone: `bindings.md`, which lists the binding's lines and not the
document crate's; the `cargo test` row, whose "the wasm half of the
same suite is a check of its own" stays true.

## Follow-up

None filed. Open for the lead: whether the feature-on run that reaches
the assertions is wanted (AC3, `not_shown`); it needs the patch the
permission check refused, or a permission to make it.

## Noticed

- `core/doc/architecture/document.md:388-393`: the trap names only the new `wasm-bindgen-test` pin as what keeps the lock off wasm-bindgen 0.2.100; `sqlite-wasm-vfs 0.2.0` already asks for 0.2.104, so the guard would hold without it. Incomplete, not false (reviewer's nit, not changed after the review).
