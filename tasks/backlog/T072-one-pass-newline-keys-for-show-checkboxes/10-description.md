# Mint newline keys in one pass when checkboxes are shown

# Abstract

`show_checkboxes` mints each keyless line's key alone, reading the whole
body per line to find its `\n`: a long note costs lines × characters.

# Context

```yaml
core/crates/keepclone-document/src/:
  editor/checklist.rs:23-50  show_checkboxes: key_of, place_line per line
  editor.rs:347-379          mint_key: newline_key, set_line_attribute
  loro/document.rs:229-237   newline_position: to_string and a scan
  loro/document.rs:430-447   set_line_attribute, newline_key: each calls it
  editor/text.rs:146-153     a multi-line paste mints per line alike
```

`T068` (ready) adds a one-pass `Document::newline_keys()` for row ids;
`show_checkboxes` can take its keys from it (a mark moves no character,
so they stay valid across the writes). No message changes.

Open: minting is one of three body reads per line; the key write and
the placement each call `newline_position` again, so minting alone
cuts a third and stays quadratic. Batch the writes too, or stop there?

# Goal

Showing checkboxes reads the body for its keys once, not once per line.

# Acceptance Criteria

- `show_checkboxes` takes its keys from `newline_keys()`, which yields
  the same keys and placement (checklist and convergence tests green).
- A test or a timing on a long note pins what the answer above chose.
- `cargo fmt --check`, `cargo clippy -D warnings`, `cargo test` pass.

# Evidence

The lines above at `628429a`; T068's `30-plan.md` (Strategy, Risks).
