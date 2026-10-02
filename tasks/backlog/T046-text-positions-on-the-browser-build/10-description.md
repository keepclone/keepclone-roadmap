# Test how the editor counts text positions on the browser build too

# Abstract

An edit names its place in a note by counting Unicode characters (scalar
values), but the code that applies edits is left out of the browser
(WebAssembly) build, so it is never compiled or tested there. That the
browser counts the same way rests on how a library is built, not on a
test that would fail. Nothing breaks while no browser app reaches the
editor, but the web client (F099) will, and it is cheaper to pin before
that app is written.

# Context

```yaml
core/crates/keepclone-core/src/application.rs:35-64
  #[cfg(not(all(target_family = "wasm", target_os = "unknown")))]
  gates every submodule - editor, notes, labels, lifecycle, session,
  settings, sync, views and view_log
core/crates/keepclone-core/src/lib.rs:26
  pub mod application is not gated; only its submodules are
```

`B041` settled that an edit's offsets are counted in Unicode scalars,
and the transform that applies them lives in `view_log`. On wasm32 that
module does not exist, so nothing compiles it, nothing tests it, and
`doc/toolbox.md` has no `cargo test --target wasm32` row to run it
with. The argument that the unit is the same in a browser is the
argument that Loro's wasm feature is off — a property of a dependency's
build, not a test.

Nothing is broken today, because no browser shell reaches the editor
yet. `F099` is where it stops being theoretical, and it is cheaper to
close before that shell is written than during it.

# Goal

The offset unit the browser will run under is pinned by something that
fails when it changes.

# Acceptance Criteria

- Why the application submodules are excluded on wasm32 is established
  and written down; if the exclusion is no longer needed, it goes.
- The scalar-unit property is exercised for the browser target — a wasm
  test run, or the transform moved somewhere both targets build — and
  the command has a row in `doc/toolbox.md`.
- A deliberate break of the unit fails that run.
- `cd core && cargo test` and the wasm check are clean.

# Evidence

- `B041`'s `50-result.md` Follow-up — nothing pins the scalar unit on
  wasm32, noted for `F099`
- `core/crates/keepclone-core/src/application.rs:35-64` — the cfg
- `core/crates/keepclone-core/src/lib.rs:26`
- `F099` — the shell that will run it
