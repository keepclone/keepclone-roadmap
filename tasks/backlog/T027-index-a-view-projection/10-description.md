# Give a projection an index so a view does not decode every note

# Abstract

`F107`'s views build every card by reading every note whole, on every
pass and every command, so a list costs a walk of the whole account.

# Context

`F107` builds the list side over `Account::notes()`, which answers every
note in the account whole. A view reprojects from that on every pass and
after every command — and a `ViewChanged` range is computed by diffing
the cards the view last answered against its new ones, which needs the
new ones first.

That is the right baseline: it is correct, it has no cache to invalidate,
and the cut it proves is the vocabulary, not the cost. At ten thousand
notes it is a decrypt-and-decode of the account for a keystroke-adjacent
command.

`core/doc/architecture/application-api.md` — the page `F107` creates —
names where an index belongs. This task fills that place, behind the
command vocabulary, so nothing about the API a shell sees changes.

## Open questions

- What the index holds: the card as projected, or the few fields the
  sorts and filters order by, with the card built for a window only.
- What keeps it honest across a sync pass that lands records the local
  write funnel never saw.

# Goal

A view answers a window and a count without decoding the notes outside
it, and the order and the events it reports stay exactly what `F107`
pinned.

# Acceptance Criteria

- The cost of a reprojection at 10 000 notes is measured before and
  after, and both numbers are written down.
- `F107`'s application tests pass unchanged: the same orders, the same
  tie-breaks, the same `ViewChanged` ranges, the same `origin`.
- A sync pass that lands a remote record is reflected in the next
  window, with a test that fails if the index is only maintained by
  local commands.
- `core/doc/architecture/application-api.md` describes what the index
  holds and what maintains it; `cd core && cargo fmt --check`,
  `cargo clippy --all-targets -- -D warnings` and `cargo test` clean.

# Evidence

- `F107`'s `10-description.md` — `notes()` answering every note whole,
  the windowed view, and the diff that computes a `ViewChanged` range
- `core/crates/keepclone-core/src/account.rs` — the account the walk
  goes through
- `core/doc/architecture/application-api.md`, once `F107` has written it

## Found by F107's review

`names_of` in `core/crates/keepclone-core/src/application.rs` calls
`Account::resolve_label` once per carried label per note, which re-reads
the settings and labels records each time and defeats the map its own
comment says is resolved once per projection; it also drops a resolve
error silently. Folding the name into that map belongs with the index.
