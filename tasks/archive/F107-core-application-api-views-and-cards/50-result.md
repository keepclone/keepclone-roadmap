# Result

## Commit

```text
feat(core): let a shell ask the core for the list it draws

The facade handed out every note whole and told nobody when one
moved, so no shell could draw a list from it. The core now takes
one command vocabulary, answers one reply, and projects views a
screen opens, sizes and windows: a card carries everything a
height is predicted from and never the body, the four filters and
four orders are the ones the list already offers, and the trash
answers only what is inside the account's own retention window.

A command or a pass raises at most one event per open view, naming
the range that moved and whether it moved because of this shell's
own command. The range comes from diffing the cards a view last
answered — not their ids, which is what left both spikes drawing a
preview that was gone.

A register can now be cleared as well as written, which is what a
restore and the palette's Default are; two devices, one clearing
and one setting, land on the same one of the two.

Closes F107
```

## Summary

Unit 2a of F100: the application API on `keepclone-core`, list side. A
new `application` module beside `account/` holds the whole of it —
`Application<H, C>` as the single owner of an `Account`, the `Command` /
`Reply` / `CoreEvent` vocabulary as plain serde data, the projection a
screen windows, and the note commands a list offers mapped onto the
facade.

A reviewer deciding where to look: `src/application/messages.rs` is the
contract and is the file to read first; `src/application.rs` is
`dispatch` and the reprojection; `tests/application.rs` is the
specification in executable form, 38 tests.

The two things worth arguing about are both on the new page. A view
holds `Vec<Card>` rather than ids, because an id diff cannot see another
device's edit under the manual order. And `moved_range` is a positional
scan with nothing trimmed, so an insertion at the head names the whole
tail — accepted, and a trap block says why a narrower diff is the wrong
trade.

## Changes

```yaml
core/crates/keepclone-core/src/application.rs:
  Application, dispatch, the reprojection and the events. dispatch
  splits on whether a command moves the account: a write reprojects
  with Origin::Local { command_id } and a pass with Origin::Remote,
  a refusal with neither. Native, like Account
core/crates/keepclone-core/src/application/messages.rs:
  the whole vocabulary — Command, Reply, Failure, CoreEvent, Origin,
  ViewSort, ViewFilter, PassOutcome, Card and what a card is measured
  from. No cfg, no document import, no usize: the wasm clippy line
  compiles it for a browser
core/crates/keepclone-core/src/application/views.rs:
  View, what each filter admits over the retention window, the four
  orders with the Dart list's tie-breaks and the id that closes every
  one, and moved_range
core/crates/keepclone-core/src/application/cards.rs:
  a note as a card: labels resolved through the alias chain and
  ordered by the fold, attachments as the grid plan's inputs, colour
  verbatim
core/crates/keepclone-core/src/application/preview.rs:
  the runs, headings, indents and checklist rows a card is measured
  from, under the list's bounds or the trash's tighter ones
core/crates/keepclone-core/src/application/name_order.rs:
  name_order.dart's fold ported as a table, and the total order over it
core/crates/keepclone-core/src/application/notes.rs:
  the note commands and the trash window read off the settings record
core/crates/keepclone-core/src/account/notes.rs:
  set_note_meta / set_note_label / move_note, each applying through the
  open session when an editor holds the note and to the stored note
  otherwise
core/crates/keepclone-core/src/lib.rs:
  mod application and its re-exports
core/crates/keepclone-document/:
  Document::remove_meta, its Loro half, editor::clear_meta and its
  export, Session::clear_meta, and the Recording fake's delegation.
  Nothing else in that crate moved
core/crates/keepclone-core/tests/application.rs:
  38 tests over dispatch
core/crates/keepclone-core/tests/support/two_devices.rs:
  two devices of one account over one FakeServer and one ManualClock,
  beside support/mod.rs rather than in it, so the five files that say
  `mod support;` compile what they compiled before
```

## Tests

Every line of the plan's done gate, from the worktree root:

```text
cd core && cargo fmt --check                                  clean
cd core && cargo clippy --all-targets -- -D warnings          clean
cd core && cargo test                                         61 suites ok,
                                                              0 failed
cd core && cargo clippy --target wasm32-unknown-unknown \
    -p keepclone-wasm -- -D warnings                          clean
cd core && cargo test -p keepclone-core --test application    38 passed
cairn arch check                                              10 notices,
                                                              no error
```

The mechanical lines, each printing what it is specified to print:

```text
grep usize|std::ops::Range|cfg( over messages.rs, comments filtered   nothing
grep label_count|preview: String over messages.rs                     nothing
git diff --name-only main... -- core/bindings frontend                nothing
git diff --name-only main... -- core/Cargo.toml Cargo.lock
    rust-toolchain.toml                                               nothing
grep application-api core/doc/architecture.md                         3 lines
grep src/application core/doc/slices/application/application.md       7 lines
```

The wasm target and a clang that can reach it are installed on this
machine, so that line ran for real rather than being reported as
unrunnable.

Nothing was checked by hand or on a device: this unit adds no wire
format and no screen, and the live (`--ignored`) tests belong to the two
units after it.

`du -sh core/target`: **12G**.

## Documentation

```yaml
core/doc/architecture/application-api.md (new):
  the rule the shape is held to, the vocabulary and why each shape is
  its shape, what Start drops, the card field by field, the filters and
  orders, the trash window, the projection and how a range is computed,
  what a reprojection costs and where an index would go (T027), why a
  list command on an open note is an undo step, why CreateNote leaves
  the note closed, and what the module does not own. Two trap blocks:
  a card diff and not an id diff is what keeps a list fresh, and an
  insertion at the head reports the whole tail
core/doc/architecture.md:
  the index row, the application API in the "what is built" note, and
  the two new traps in the paragraph that says where traps live
core/doc/slices/application/application.md:
  the seven new files and the fixture in the file map, and the rule
  that a shell drives the account through this API rather than through
  Account directly
core/doc/architecture/document.md:
  a register may be cleared — a key removed and not a value meaning
  "none" — beside the last-writer-wins paragraph, and clear_meta in the
  operations table
doc/adr/0013, doc/adr/0015:
  one path each added to binds:, because the retention window and the
  manual order now govern core code too. No rationale, status or other
  field touched
```

Deliberately left alone: `doc/architecture.md` at the repo root, which
describes the wire and is unchanged by this task; `frontend/**`, read as
the specification and not edited; and the bindings' pages, since no
binding exposes this API yet.

## Follow-up

- **`T027` — index a view's projection.** A projection reads every note
  the device holds and builds a card for each one the filter admits,
  once per open view per command or pass. Accepted for the baseline,
  named in the plan's Risks and on the API page; it shows as a pass
  taking visibly longer as an account grows.
- **`is_image` is constant today.** `attach_picture` admits nothing but
  a picture, so no test can tell the flag from `true`. It earns one when
  a non-picture attachment exists.
- **ADR-0015's `binds:` may want the facade's notes file.**
  `account/notes.rs` now writes a rank between two neighbours and has
  always minted one above every note; the addition this task made, as
  the plan specified, names `src/application/**` only.
- **`NoteChanged` and `StatusChanged` are declared and raised nowhere.**
  F108 and F109 own them, as the plan's Boundaries require.
