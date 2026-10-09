# Plan

## Open to veto

Prepared under a lead. Each row is a default taken without the
maintainer; any can be vetoed.

| # | Default | Rejected, and why |
| --- | --- | --- |
| V1 | The test runs on `wasm32-unknown-unknown` under Node, through `wasm-pack test --node`. | A headless browser (`--firefox`, `--chrome`): the unit is fixed when cargo resolves features, not by the JavaScript engine, and wasm-pack would download a geckodriver or chromedriver that nothing here pins (ADR-0010). |
| V2 | The test lives in `keepclone-document`, where `text_edit` decides the unit. | `keepclone-core`: `view_log` is gated out on wasm32. `keepclone-wasm`: a binding sees only the facade, and the facade has no document surface on wasm32 until F099. |
| V3 | The application submodules stay native; AC 1 is met by the reason already written (description, "Decided"). | Lifting the gate: `Application` needs the account's HTTP adapter and clock, which are F099's. |
| V4 | `view_log` stays where it is. | Moving the transform into a crate both targets build: it is arithmetic that does not depend on the target, so moving it pins nothing. |
| V5 | One new dependency: `wasm-bindgen-test`, as a dev-dependency of `keepclone-document` for `wasm32-unknown-unknown` only, at the version that pairs with the locked `wasm-bindgen` 0.2.128. | Writing a harness by hand over `check.mjs`: more code than the test it would run. |
| V6 | The native test of the unit stays; the wasm run adds the same claim on the second target, not a replacement. | Replacing it: `cargo test` would stop checking the unit. |
| V7 | The test builds under the document crate's own feature set, not unified with `keepclone-wasm`'s. The gap is written into the trap. | Unifying with the binding's graph: no toolbox command does it today, and only a crate added to the binding alone could open the gap. |
| V8 | The task adds a `doc/toolbox.md` row and extends the trap in `core/doc/architecture/document.md`. It adds no CI step and no hook. | Leaving the docs: AC 2 asks for the row, and the trap is where the next reader of `text_edit` looks. |

New tooling, V5: `wasm-bindgen-test` buys a Rust test run on wasm32.
It costs one crate and its macro crate in `Cargo.lock`, a download
the first time, and a version that must move whenever `wasm-bindgen`
moves. The runner binary comes with the `wasm-bindgen` CLI that
`wasm-pack` already fetches at the locked version. Node is already used
by the browser check and the playground driver.

## Analysis

- `text_edit` (`core/crates/keepclone-document/src/loro/document.rs:
  862-874`) copies Loro's `Retain` and `Delete` counts and counts an
  `Insert` with `chars().count()`. Loro counts its deltas in UTF-16
  when loro-internal's `wasm` feature is on. With the feature on, the
  two would disagree on any character outside the Basic Multilingual
  Plane.
- Every other position in `src/loro/` either uses an explicit Unicode
  method or goes through `convert_pos`.
- `keepclone-document` already builds for `wasm32-unknown-unknown`: the
  browser build compiles it through `keepclone-sync`, and the playground
  row builds it alone.
- `core/.cargo/config.toml` sets the `getrandom` backend for the wasm
  target; a test build reads it as long as cargo starts in `core/`.
- No `wasm-bindgen-test`, no `wasm32` test row and no test runner
  configured for the target exist today.

## Implementation Strategy

Run the unit claim from `tests/text_changes.rs` on wasm32 as well.
Whether the existing tests carry both attributes or a new wasm-only
test file states the claims is the executor's choice. The command that
runs it gets a toolbox row and is the AC 2 evidence; a mutation the
executor picks is the AC 3 evidence.

Claims the wasm run must prove:

- C1: built for `wasm32-unknown-unknown`, an import that moves text
  past an astral character reports the counts in Unicode scalars.
- C2: the same holds for a local commit.
- C3: the run fails when loro-internal's `wasm` feature is on in that
  build.
- C4: the command executes at least one test; a run that reports zero
  tests is not a pass.

## Files to Modify

```yaml
core/crates/keepclone-document/Cargo.toml:
  the wasm32-only dev-dependency, with a comment saying what it is for
core/Cargo.lock: what that adds
core/crates/keepclone-document/tests/text_changes.rs, or a new file in
  tests/: the claims above on wasm32
core/crates/keepclone-document/src/loro/document.rs:
  the doc comment on text_edit only: it names the test that holds it
doc/toolbox.md:
  a row for the command, beside the other wasm rows; the `cargo test`
  row's sentence on "the wasm half" stays true
core/doc/architecture/document.md:
  the trap "Loro's cursor positions are event indices, not characters"
  covers the text deltas too, names the row, and states the V7 gap
core/CLAUDE.md:
  the sentence listing the wasm rows, if it no longer lists them all
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Add the dev-dependency; confirm `Cargo.lock` keeps `wasm-bindgen`
   at its version.
3. Make the wasm run state C1 and C2; show C4 from its output.
4. Show C3 with a mutation, then revert it.
5. Write the toolbox row, the trap and the doc comment.
6. Run the Definition of done.

## Boundaries

- Do not touch `application.rs`, `lib.rs`, `view_log.rs`,
  `messages.rs` or anything under `core/bindings/`. The gate is F099's;
  `messages.rs` and the bindings are where B043 and T043 land.
- Do not change what `text_edit` or any other production code in
  `keepclone-document` does; only its doc comment may change.
- Add no dependency other than V5. Do not bump `wasm-bindgen`, install
  a webdriver, or add CI.

## Definition of done

Product checks:

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && cargo build --target wasm32-unknown-unknown -p keepclone-wasm
cd core && cargo clippy --target wasm32-unknown-unknown \
    -p keepclone-wasm -- -D warnings
the new row's command
cairn arch check
```

Assumptions about the tree:

- `text_edit` is the only place in `src/loro/` that reads a Loro event
  count without `convert_pos`.
- No crate in the workspace turns on loro-internal's `wasm` feature.
- `view_log.rs` has no `cfg` of its own and reads only `TextEdit`
  counts.
- `wasm-bindgen-test` is not in `core/Cargo.lock`.
- B043 and T043 change none of the files above. T085 changes
  `core/Cargo.lock`; if it lands first, rebase onto it.

## Risks

- No `wasm-bindgen-test` release pairs with `wasm-bindgen` 0.2.128
  without a bump. Shows as a resolution error. Stop and report it: a
  bump is outside the Boundaries.
- `wasm-pack test` compiles every test target of the crate for wasm32.
  A test file that does not build there shows as a compile error; the
  run can be narrowed to one test target.
- The runner exits 0 when it finds no test. C4 is what catches it.
