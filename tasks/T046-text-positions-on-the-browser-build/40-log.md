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
