# Say what a refused Start leaves open, or close every session

# Abstract

`Application::start` drops every view and anchor, then aborts on the
first editor session the engine refuses to close, so the sessions after
it stay open with their anchors already gone — and neither the page nor
the doc comment says so.

# Context

`Start` is what a restarted shell sends before it can draw. It clears
the views, then closes every editor session; closing one seals it, so
nothing a person wrote is lost. The failure path is where the contract
stops being stated:

```yaml
application.rs:393  fn start(&mut self)
  self.views.clear()                 # every view and anchor dropped
  self.close_every_editor()          # aborts on the first engine error
  Err(error) -> Reply::Refused { failure: refusal(error) }
```

The sessions after the failing one are still open in `self.editors`,
their anchors are already dropped, and the refusal names neither which
session failed nor what stayed open. A shell that retries `Start` will
re-attempt them; a shell that gives up is talking to a core whose editor
state does not match the one the doc comment describes.

The doc comment on `start` describes the success path only, and
`application-api.md` describes `Start` the same way.

# Goal

A refused `Start` has one stated outcome, and a test holds the core to
it.

# Acceptance Criteria

- One of the two, decided and implemented: either every session is
  attempted and the refusal names what stayed open, or
  `application-api.md` states the partial state a refusal leaves and the
  doc comment on `start` says it too.
- A test drives an engine that refuses to close one session of several
  and pins whichever answer was chosen.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean.

# Evidence

- `F108`'s `50-result.md` — the review that found it
- `core/crates/keepclone-core/src/application.rs:384-402` — `start` and
  its doc comment
- `core/doc/architecture/application-api.md` — the page `Start` is
  specified on
