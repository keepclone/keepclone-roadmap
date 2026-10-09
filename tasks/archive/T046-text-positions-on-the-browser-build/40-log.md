# Log

## Preparation

- The description said the code that applies edits is left out of the
  browser build. Half of it is: `view_log` and the editor session are
  gated, but the document crate, where the unit is decided, is compiled
  into the browser build through `keepclone-sync`. The test therefore
  belongs in `keepclone-document`, not behind the gate.
- The earlier `ai_confidence_reason` said the reason for the gate was
  written down nowhere. It is written in `application-api.md:46-52`,
  `account.md:335-349` and `account.rs:13-15`, so AC 1 is met by
  reading, and the gate stays.

- 2026-10-09 lead: readied. V1 to V8 are the lead's decisions, open to veto. V5 adds `wasm-bindgen-test` as a wasm32-only dev-dependency (what it buys: a Rust test that runs on the browser target under Node; what it costs: one more version that moves with wasm-bindgen); the lead took it as the obvious default for the task's goal and did not put it to the maintainer.

## Execution

Branch `test/T046-text-positions-on-the-browser-build`, cut from
1080c0f9 (main) in the agent2 slot. The lead started the task and owns
the status changes and the store commit.

Assumptions:

- `text_edit` is the only event-count read without `convert_pos` in
  `src/loro/`: held. The other reads are `len_unicode`, `convert_pos`
  (document.rs 651/674, body.rs 136) and `to_delta` in body.rs, which
  reads insert strings only.
- No crate turns on loro-internal's `wasm` feature: held.
  `cargo tree --workspace --target all -e features -i loro-internal`
  shows `counter` and `default` only.
- `view_log.rs` has no `cfg` of its own and reads only `TextEdit`
  counts: held (only `#[cfg(test)]` on its test module).
- `wasm-bindgen-test` is not in `core/Cargo.lock`: held.
- T085 has not landed (main is 1080c0f9); nothing to rebase onto.

Findings that change the picture:

- `wasm-bindgen-test 0.3.78` pairs with the locked `wasm-bindgen
  0.2.128` (it asks for `=0.2.128`, `js-sys =0.3.105`,
  `wasm-bindgen-futures =0.4.78`, all already locked). The lock grew by
  8 packages, not 2: `wasm-bindgen-test`, `-macro`, `-shared`,
  `async-trait`, `cast`, `libm`, `minicov`, `oorandom`. `wasm-bindgen`
  did not move.
- loro-internal 1.16.0's `wasm` feature asks for
  `wasm-bindgen = "=0.2.100"` (and loro-common's the same). With the
  lock at 0.2.128, turning the feature on is a resolution error before
  anything builds. So today the feature cannot be switched on at all,
  and the wasm test run is the guard for a Loro release that drops
  the exact pin. Written into the trap.
- `wasm-pack test` passes arguments after `--` to the test runner, not
  to cargo; `--test text_changes` goes without `--`. It runs cargo
  inside the crate's directory; `core/.cargo/config.toml` and
  `rust-toolchain.toml` are still found above it.
- On wasm32 a plain `#[test]` does not run: the runner prints
  `no tests to run!` and exits 0. The file imports
  `wasm_bindgen_test as test` on wasm32, so every test in it runs on
  both targets (11, not only the two claims).
- The existing local-commit test has no astral character, so C2 needed
  a new test: `a_local_commit_reports_what_it_moved_in_unicode_scalars`.
  It inserts an astral character too, so the `Insert` count that
  `text_edit` computes itself is pinned as well as Loro's `Retain` and
  `Delete`.

Blocked: the mutation with the feature really on. Relaxing the
`=0.2.100` pin in scratch copies of loro-internal and loro-common and
pointing a `[patch.crates-io]` at them was refused by the session's
permission classifier ("Untrusted Code Integration"). Not worked
around. The feature-on run that was possible fails at resolution; the
run that reaches the assertion used an in-repo mutation instead
(inserts counted in UTF-16). Both are in the result.

Branch tip: `1d202007411ced28bd5c81db2565d3cb75ee42fd`.

`cargo tree … -e features -i loro-internal` was going to be a code block
in the trap; a toolchain command needs a toolbox row, so it went into
the new row as its second line and the trap points there.

- 2026-10-09 lead: the executor could not run the "feature on, reaching the assertions" probe: loro-internal's `wasm` feature pins wasm-bindgen 0.2.100 while the lock holds 0.2.128, so the configuration cannot compile today, and the harness refused the patched crate copies that would force it (recorded as friction, task-execute-T046.md). Lead's decision: the task is complete without that probe. The unit-break mutation (inserts counted in UTF-16 inside text_edit) shows the wasm run fails on a UTF-16 unit, which is the claim; the feature-on run is a guard for a Loro release that drops the pin, and the trap says so. Open to veto. Review round 1 starts at 1d202007 in slot agent2.

- Rebased onto `f3c63e77` (T043) with no conflict; branch tip now `2654b76cae8fb5a8ed1a32df6a9c39559018b54e`. All checks clean again: native tests 1753 passed, 0 failed, 58 ignored; wasm run 11 passed.

- 2026-10-09 lead: review round 1 at 1d202007, exit accept, 0 blocking findings, 1 nit (in the result's Noticed), no RFC; the reviewer ran every probe itself, confirmed the loro-internal pin from the cached manifests and wrote nothing in the store. Reviewed in slot agent2 detached at the tip. Then rebased by the executor onto f3c63e77 with no conflict and every suite rerun; no new review. Accepted at 2654b76c.
