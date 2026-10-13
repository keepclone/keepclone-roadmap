# T097 plan: run device B's script in `cargo test`

## Open to veto

Prepared under a lead with the maintainer away. Each row is a default
taken where nobody could be asked.

| # | Point | Default taken | Why, and what was rejected |
|---|---|---|---|
| 1 | Shape | The script's steps move to `examples/second_device/script.rs`; the example's `main.rs` and a new test both use that one file | One body for the measurement and the test is the only shape where a reply the script reads is a reply a test reads. Rejected: a `Session` helper that drives a pass (covers the pass only, adds a method no shell needs); a `live_sync` row (still needs a backend) |
| 2 | Where the test lives | `core/bindings/flutter/tests/second_device.rs`, with the engine's fake server included by path, as `keepclone-core`'s tests already do | Rejected: a test in `keepclone-core` that includes a file from a binding's `examples/` (the core reaching into a binding) |
| 3 | New dev-dependencies of `keepclone-flutter` | `keepclone-sync`, `keepclone-crypto` and `serde_json`, the crates `fake_server.rs` imports; dev-dependencies only | `cairn arch check` reads no dev-dependency (`core/doc/slices/README.md`), so the slice registry gains no edge; the shipped library gains nothing |
| 4 | What the test claims | The script ends with the record pass completed, and the text it typed then reaches device A: A's next pass brings it to the start of the note's body | Reaching the end alone passes when the pass pushes nothing; the landing is what the measurement waits for |
| 5 | Which ways to name the note | Both: by id (what the measurement passes) and by title (the by-hand way, which reads four more replies) | The refusals (no note titled, several, both or neither variable set) are not run; they are messages, not the script |
| 6 | The environment | Read only in `main.rs`; the test hands the values to the script directly and reads no variable | Environment variables are process-wide, and tests run in parallel threads |
| 7 | The clock | The script runs over `keepclone_core::SystemClock`, as the example does; only the HTTP port is the fake | The test then differs from the live run in the server alone |
| 8 | Live or device step | None. "Unchanged for its caller" is shown by the release build row writing the same binary path, and by the diff keeping the environment names and the printed line | A live run needs a backend and proves the backend, which the measurement keeps doing |
| 9 | Docs | The toolbox's example row gains one paragraph; the slice page's layout block names the two files and the test; no new toolbox row (`cd core && cargo test` has one) | The measurement row and `mobile/tool/measure` do not change |
| 10 | Acceptance criteria | AC 1 keeps F151's case as the example mutation; AC 2 (by id and by title) is added; AC 3 now says "name, environment variables and output unchanged" instead of "runs against a live backend" | Follows rows 5 and 8 |

No SIGNAL: nothing here reaches a user, all of it is undone by a revert,
and no ADR or principle is touched.

## Analysis

```yaml
core/bindings/flutter/examples/second_device.rs:
  main: a current-thread tokio runtime, then enrol_and_type()
  enrol_and_type (50-74): reads the environment (named, which_note),
    opens Storage at KEEPCLONE_DATABASE, builds Session::new(storage,
    Keychain) — the platform HTTP client and SystemClock — then Enrol,
    Open, the note id (as given, or titled()), type_into()
  type_into (77-98): OpenNote, Edit (InsertText at 0), synced(), and
    prints "device B typed and pushed: {pass:?}"
  titled / live_notes / every_card (122-204): OpenView, ViewCount,
    ViewWindow, CloseView over the Notes list
  synced / ended (210-238): SyncPass answered Accepted, then take_call /
    arrived until the PassFinished naming the command
  send / expect / unexpected / Keychain: helpers; Keychain is the
    SecureStore in memory
  every step names Session<Keychain>, i.e. the default ports
core/crates/keepclone-core/src/application/session.rs:
  Session<S, H = NativeHttp, C = SystemClock>; new_with(storage, secrets,
  http, clock) takes any Http + Clone + 'static and Clock + Clone
  (line 94). So the steps can be generic over H and C with no core change
core/crates/keepclone-sync/tests/support/fake_server.rs:
  FakeServer, an Rc<RefCell<..>> (not Send); imports keepclone_crypto,
  keepclone_sync, serde_json. keepclone-core/tests/session.rs drives
  whole sessions over it — CreateAccount, Enrol (with the recovery code
  as the secret), Open, SyncPass — included by #[path]
core/bindings/flutter/Cargo.toml:
  no [dev-dependencies]; tokio is a regular dependency (macros come with
  the workspace's tokio)
mobile/tool/measure/support/measure.dart (runSecondDevice):
  the only automated caller; runs core/target/release/examples/
  second_device with KEEPCLONE_SERVER_URL, _API_KEY, _SECRET, _NOTE_ID,
  _TEXT, _DATABASE and checks the exit code
Reply::PassFinished: still a variant (the Lifecycle exit flush), so the
  pre-80266138 synced() compiles and is the natural mutation
```

## Implementation Strategy

Cargo builds `examples/<name>/main.rs` as the example `<name>`, so the
example becomes a directory with no change to its name or its binary's
path. `main.rs` keeps what belongs to a process: the runtime, the
environment, the database file, `Session::new`, and the printed line.
`script.rs` holds the steps, generic over the HTTP and clock ports,
taking what the environment gave as plain values. The test includes
`script.rs` and `fake_server.rs` by `#[path]`, sets up device A over the
fake server through its own session, runs the script as device B, and
checks rows 4 and 5's claims.

The script never moves into `src/`: that is the library the phone
loads, and the generator expands all of it (the trap "The generator
expands the whole crate, not just `rust_input`").

## Files to Modify

```yaml
core/bindings/flutter/examples/second_device.rs:
  becomes examples/second_device/main.rs (git mv, to keep its history):
  the runtime, the environment, the database, the session, the print
core/bindings/flutter/examples/second_device/script.rs: new; the steps,
  generic over the HTTP and clock ports
core/bindings/flutter/tests/second_device.rs: new; the test
core/bindings/flutter/Cargo.toml: [dev-dependencies] for the fake
  server, with a comment saying they serve the test alone
core/Cargo.lock: keepclone-flutter's dependency list, if cargo adds to it
doc/toolbox.md: the example's row (cargo build --release -p
  keepclone-flutter --lib --examples) says cd core && cargo test runs
  its script against the fake server, and what that does not cover
  (the backend)
core/doc/slices/bindings-flutter/bindings-flutter.md: the layout block
  names examples/second_device/ (main.rs, script.rs) and the new test
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Split the example into `main.rs` and `script.rs`; the steps take the
   session generic over the HTTP and clock ports.
3. Claim: the example still builds under its name and keeps its
   environment variables, refusals and printed line.
4. Add the dev-dependencies and the test.
5. Claim: by id, the script ends with the record pass completed, and
   device A's next pass shows B's text at the start of the note's body.
6. Claim: the same by title.
7. Claim: a change to a reply the script reads makes the test fail
   (F151's case is the natural mutation; the executor picks it and
   shows the red run).
8. Update the toolbox row and the slice page.
9. Run the Definition of done.

## Boundaries

- **No change to the command vocabulary** (`core/crates/keepclone-core/
  src/application/messages.rs`), to `Session` or to anything else under
  `core/crates/*/src/`. The task tests the script against the core as it
  is.
- **No change to the Flutter binding's API**: `bindings/flutter/src/**`
  (`api.rs`, `actor.rs`, `frb_generated.rs`, `third_party/`) and
  `mobile/packages/keepclone_core/` stay as they are, so nothing is
  regenerated.
- **Nothing of the script goes into `bindings/flutter/src/`**: that is
  the shipped library, and the generator expands every module in it.
- **`mobile/tool/measure/` does not change.** The binary keeps its path
  (`core/target/release/examples/second_device`), its environment
  variable names, its exit code on failure, and its printed line.
- **`fake_server.rs` is included as it is, not edited.** It belongs to
  the sync slice and every core test shares it. Something it cannot do
  for this test is a log line and a finding, not an edit here.
- **No regular dependency** is added to `keepclone-flutter`; only
  dev-dependencies, and only crates already in the workspace.
- **The test reads no environment variable** and opens no socket
  (`cargo test` touches no network, `core/CLAUDE.md`).
- **No live or device step** is added to any gate.

## Definition of done

Product checks (from `doc/toolbox.md`):

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && cargo build --release -p keepclone-flutter --lib --examples
```

Assumptions about the current tree, to check before the first edit:

- `examples/second_device.rs` is the only example of `keepclone-flutter`,
  and `measure.dart`'s `runSecondDevice` is its only automated caller.
- `Session::new_with` is public and generic over `Http + Clone +
  'static` and `Clock + Clone + 'static`; `keepclone_core` exports
  `SystemClock` and `Clock`.
- `fake_server.rs` needs `keepclone_crypto`, `keepclone_sync` and
  `serde_json` and nothing else outside `std`.
- Cargo discovers `examples/second_device/main.rs` as the example
  `second_device` with no `[[example]]` table.
- `cairn arch check` ignores `[dev-dependencies]`
  (`core/doc/slices/README.md`, "`[dev-dependencies]` aside").
- `Reply::PassFinished` still exists, so the pre-`80266138` `synced()`
  compiles as a mutation.

## Risks

- **The fake answers where the backend would not.** The test proves the
  script against the vocabulary and the fake's wire, not the backend;
  the measurement stays the backend's check. The toolbox paragraph says
  so.
- **The edit is not pushed under the test's setup** (cadence, clock):
  the landing claim (row 4) fails and shows it, rather than the test
  passing on a pass that pushed nothing.
- **The fake server is not `Send`.** The script has to run on one thread
  (a current-thread runtime, as `main.rs` does, or the core tests'
  `block_on`); a multi-thread runtime will not compile.
- **The database.** The example opens a file; the test needs one too if
  `:memory:` is refused by the session's storage. The storage crate's
  `tests/support/temporary_database.rs` is reachable by path, as
  `keepclone-core`'s tests reach it.
- **T028** edits the same `Cargo.toml` (a target dependency table): a
  merge conflict at most, in a different section.
