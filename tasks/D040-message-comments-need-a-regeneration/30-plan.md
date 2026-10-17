# Plan — D040

## Open to veto

Defaults taken in preparation under the v2.1 lead; the maintainer was
not asked.

| # | Default | Alternative | Why this one |
| - | ------- | ----------- | ------------ |
| 1 | A `trap:` block, not a plain heading | Plain heading in bindings.md | The reader is whoever edits `messages.rs`, a core crate file that does not look like generator input. `cairn context` on it reaches that reader; a plain heading reaches only someone already on bindings.md |
| 2 | `binds:` names `messages.rs` only | Also bind `api.rs` | `api.rs`'s comments are copied too, but its reader is told already: the gate line and the toolbox row both say an `api.rs` edit is a regeneration |
| 3 | Placed right after "The generator writes a third-party crate's Dart to its own directory" | Beside "A field renamed in Rust is a Dart analyzer error at every call site", the other `messages.rs` trap | That section already says where the copies land and names the "regenerating moves nothing" gate; it is also above B045's insertion, so its line numbers do not move |
| 4 | The gate line names `messages.rs` | Say why it need not | A doc-only edit there moves committed Dart, so it does need the gate |
| 5 | Fold in the toolbox row (`doc/toolbox.md:734`) | Leave it, file nothing | It says "Run after any edit to `api.rs`", the same gap one page over; one clause, same claim |
| 6 | Heading: "A doc comment in `messages.rs` is copied into the committed Dart" | Any wording that states the claim | A heading has to read as a claim on its own (`doc/architecture/traps/schema.yml`, `title`) |

## When to start

B045 (in review, branch `fix/B045-no-extra-line-on-empty-list-return`,
tip 276aabce) adds the section "One call is synchronous, and only
because it is pure" to the same page, after its line 458. Cut this
task's branch **from main after B045 has landed**, so the two edits
do not collide.

## Analysis

The generator reads `rust_input: crate::api,
keepclone-core::application::messages`
(`mobile/packages/keepclone_core/flutter_rust_bridge.yaml:7`) and
copies doc comments of what it translates into the committed Dart:

```yaml
read at 106ba3cb, frb 2.13.0:
  copied into lib/src/rust/third_party/keepclone_core/application/
    messages.dart:
      - the /// on a struct     (ChecklistRow: messages.rs:2059-2064
                                 -> messages.dart:337-342)
      - the /// on a fieldless enum   (Activity, Heading, ...)
      - the /// on a variant    (Command::Start: messages.rs:27-29)
      - the /// on a field      (Reply::Counted.archived_count:
                                 messages.rs:755-756 -> messages.dart:2209)
  also into messages.freezed.dart:
      - a field's ///           (same comment -> messages.freezed.dart:12990)
  not copied:
      - the //! module header   (messages.rs:1-14)
      - plain // comments
      - the /// above an enum with data (Command: messages.rs:19-21,
        Reply: messages.rs:740-742)
```

`core/doc/architecture/bindings.md` at 106ba3cb:

```yaml
:18-27   "What is committed, and why"; the gate sentence at :24-26
         says "a task that touches `api.rs` proves regenerating changes
         nothing"
:356-373 "The generator writes a third-party crate's Dart to its own
         directory" - trap binding lib/src/rust/third_party/**
:375     next heading, "`flutter_rust_bridge` turns a failing Dart
         callback into a Rust panic"
:942-977 "A field renamed in Rust is a Dart analyzer error at every call
         site" - the one trap already binding messages.rs
nothing on doc comments
```

`doc/toolbox.md:733-735`, the regeneration row: "Run after any edit to
`api.rs`, and commit what it wrote".

`cairn context core/crates/keepclone-core/src/application/messages.rs`
lists four traps today; none is about comments.

## Implementation Strategy

One phase, docs only. A new trap section in bindings.md: the heading
(row 6), a `trap:` block binding
`core/crates/keepclone-core/src/application/messages.rs`, then prose:

- which comments are copied and where they land (the table above, in
  words), as what frb 2.13.0 does;
- the rule that does not depend on that list: any `///` edit in
  `messages.rs` is a regeneration, and the gate applies to it — point at
  the toolbox row rather than repeating its commands;
- why it is missed: `cargo test` and `fvm flutter test` stay green, and
  the stale Dart shows up as an unrelated diff in the next task that
  regenerates.

Then one clause each in the gate sentence (bindings.md:24-26) and the
toolbox row (toolbox.md:734) naming `messages.rs` beside `api.rs`.

Rejected: a plain heading (row 1); a trap on `api.rs` (row 2); a check
that fails a commit with stale comments — that is a guard, not a doc,
and out of this task.

## Files to Modify

| File | Why |
| ---- | --- |
| `core/doc/architecture/bindings.md` | The new trap section; the gate sentence names `messages.rs` |
| `doc/toolbox.md` | The regeneration row's "Run after any edit to" names `messages.rs` |

## Task Checklist

1. Check the assumptions below against the tree; log any that broke.
2. Write the trap section after the third-party-Dart section.
3. Name `messages.rs` in the gate sentence.
4. Name `messages.rs` in the toolbox row.
5. Run the Definition of done checks.

## Boundaries

- **Docs only.** `messages.rs`, `api.rs`, `frb_generated.rs` and
  everything under `mobile/packages/keepclone_core/lib/src/rust/` do not
  change, and nothing is regenerated.
- **No other section of bindings.md changes**: not B045's "One call is
  synchronous, and only because it is pure", not the field-rename trap,
  not the third-party-Dart trap's prose.
- In `doc/toolbox.md`, only the one sentence at :734. The bare-name row
  (:776) already names `keepclone-core`'s public surface and stays.
- No new trap on `api.rs`, and no edit to `core/CLAUDE.md` or
  `mobile/CLAUDE.md`.
- The trap binds the code, never bindings.md itself
  (`doc/architecture/traps/schema.yml`, `binds`).

## Definition of done

Product checks (the pre-commit hook's three, plus the trap's reader):

```sh
roady task check
cairn adr check
cairn arch check
cairn context core/crates/keepclone-core/src/application/messages.rs
```

No cargo or Flutter check: no code changes.

Assumptions about the tree, to check before the first edit:

- main holds B045's section in bindings.md.
- bindings.md's gate sentence still says only `api.rs`, and the
  third-party-Dart section is still followed by the frb-callback-panic
  heading.
- `doc/toolbox.md`'s regeneration row still says "Run after any edit to
  `api.rs`".
- The copied and not-copied lists in Analysis still hold in the
  committed `messages.dart` and `messages.freezed.dart` (frb still
  2.13.0).
- `cairn arch check` is clean on main before the edit.

## Risks

- **B045 not yet in main.** The two edits sit in different places, but
  the brief is to cut after it lands; a branch cut earlier needs a
  rebase onto it.
- **The copied list is frb behaviour, not ours.** A frb bump can change
  which comments land. The prose names the version for the list and
  states the rule (any `///` edit is a regeneration) apart from it, so
  a bump leaves the rule true.
- **A heading with backticks.** The anchor drops punctuation; whether
  `cairn context` prints and links it right shows in its output.
