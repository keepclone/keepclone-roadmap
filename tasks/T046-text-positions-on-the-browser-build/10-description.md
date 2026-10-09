# Test how the editor counts text positions on the browser build too

# Abstract

An edit names its place in a note by counting Unicode characters (scalar
values). The document crate turns every change it reports into those
counts from what its CRDT library, Loro, says, and Loro says UTF-16
units instead whenever its `wasm` build feature is on. Only a native
test checks that unit today, so nothing would notice the browser
(WebAssembly) build counting differently; the web client (F099) would
then put text in the wrong place after any emoji.

# Context

```yaml
where the unit is decided:
  core/crates/keepclone-document/src/loro/document.rs:862-874 text_edit
    Retain and Delete are copied from Loro's text delta, which counts in
    Loro's "event" unit; Insert is counted with chars().count()
  loro-internal 1.16.0, src/handler.rs len_event and its siblings
    the event unit is UTF-16 when loro-internal's `wasm` feature is on,
    Unicode scalars when it is off
what does not depend on it:
  LoroText::insert / delete      take Unicode scalars explicitly
  anchor, resolve, character_id  convert with convert_pos (the trap
                                 "Loro's cursor positions are event
                                 indices" in core/doc/architecture/
                                 document.md)
  application/view_log.rs        the transform B041 added: integer
                                 arithmetic over the counts text_edit
                                 hands it, the same on every target
the browser build compiles the document crate:
  keepclone-wasm -> keepclone-core -> keepclone-sync ->
  keepclone-document -> loro (core/doc/architecture/bindings.md,
  "The wasm bundle carries no Loro until a caller reaches the account").
  In that graph loro-internal resolves with `counter` and `default`
  only (cargo tree --target wasm32-unknown-unknown -p keepclone-wasm
  -e features -i loro-internal).
the only test of the unit:
  core/crates/keepclone-document/tests/text_changes.rs
  an_import_reports_what_it_moved_in_unicode_scalars, native only
browser test tooling today:
  wasm-pack 0.15.0 builds; check.mjs drives the binding's crypto and
  storage in Firefox or Chromium; the playground driver drives the
  document in Chromium. None runs a Rust test on wasm32, and
  doc/toolbox.md has no row that does.
```

`B041` settled that an edit's offsets are counted in Unicode scalars.
The argument that the browser counts the same way is that no crate in
the build turns on loro-internal's `wasm` feature. That is a property
of the dependency graph, which any added dependency can change, and no
test fails when it does.

Decided: the application submodules stay native.
`core/crates/keepclone-core/src/application.rs:50-87` gates every
submodule except `messages`, and `lib.rs:18` gates the account. The
reason is written down: `Application` wraps the `Account`, which sends
through `reqwest` on tokio with the system clock
(`core/doc/architecture/application-api.md:46-52`,
`core/doc/architecture/account.md:335-349`, `account.rs:13-15`), and
`view_log` names the account's `NoteOperation`. Lifting the gate is
`F099`'s work: a browser clock and a `fetch` adapter.

For the web client's developer: the shell still converts the text
field's UTF-16 positions to scalars itself
(`core/doc/architecture/application-api.md`, "Offsets are Unicode
scalar values, and the shell converts"). This task pins that the core,
built for the browser, counts the same way on its side.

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
- `core/crates/keepclone-document/src/loro/document.rs:862-874` —
  `text_edit`, the comment that argues the unit from the feature
- `core/crates/keepclone-core/src/application.rs:50-87` — the cfg
- `core/crates/keepclone-core/src/lib.rs:18`
- `core/doc/architecture/bindings.md` — Loro is in the browser build's
  graph
- `F099` — the shell that will run it
