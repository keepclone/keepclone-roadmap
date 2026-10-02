# Say so when a note list could not be brought up to date

# Abstract

When the core fails to rebuild an open note list after a change, it
keeps the old list, reports nothing, and goes on answering the app from
it. The person sees a list that looks right but is out of date, and
nothing anywhere says so; the core's API page even claims the next read
would fail.

# Context

In `core/crates/keepclone-core/src/application.rs`, `reproject` walks
every open view and does this per view:

```rust
let Ok(cards) = self.project(&sort, &filter) else {
    continue;
};
```

On a failure the view keeps `view.cards` from the last successful pass.
No `CoreEvent` is pushed, no error is returned — `reproject` answers
`Vec<CoreEvent>` and a failure simply contributes nothing to it. The
commands that read a view, `ViewCount` and `ViewWindow`, answer out of
those cached cards, so they succeed with stale data.

The page claims otherwise. `core/doc/architecture/application-api.md`
says that after such a failure "the next command that reads the account
fails in the caller's hands" — which overstates what the code does,
because the reading commands never touch the account.

The cost is the worst shape a failure can have: the list is wrong, it
looks right, and nothing anywhere says so.

## Why it depends on F109

`F109` declares `NoticeRaised` and the typed status vocabulary, and it
is the unit that settles how the core tells a shell that something is
wrong. A report invented here would either duplicate that vocabulary or
have to be rewritten into it. `F109`'s description does not cover this
case and its `30-plan.md` does not exist yet, so this stands as its own
task rather than as a criterion inside `F109`.

## Open question

Whether a view whose reprojection failed keeps answering from its old
cards — with the shell told, and deciding what to draw — or whether the
reading commands start refusing. The first keeps a list on screen during
a transient failure; the second makes the failure impossible to ignore.

# Goal

A shell can tell the difference between a view that did not change and a
view that could not be rebuilt.

# Acceptance Criteria

- A failed reprojection reaches the shell through the vocabulary `F109`
  declares, naming the view, rather than being dropped by a `continue`.
- `ViewCount` and `ViewWindow` on a view whose last reprojection failed
  behave as the decision above settles, and that behaviour has a test
  that fails if the report is dropped again.
- `core/doc/architecture/application-api.md` describes what actually
  happens; the sentence about the next command failing in the caller's
  hands is corrected rather than left standing.
- `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings` and
  `cargo test` are clean.

# Evidence

- `core/crates/keepclone-core/src/application.rs:175-200` — `reproject`,
  and the `let Ok(cards) = … else { continue; }` that swallows it
- `core/doc/architecture/application-api.md`, "The projection, and how a
  range is computed" (the pseudo-code) and line 261, the overstated
  claim
- `F107`'s `50-result.md` — the task that built the view side
- `F109` — where the notice and status vocabulary is declared
