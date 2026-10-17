# Result — D040

## Commit

Committed by the executor under the lead's permission, on branch
`doc/D040-message-comments-need-a-regeneration`, tip `0324aafd`, base
176a145b.

```text
doc(core): warn that a comment in messages.rs needs a regeneration

The generator copies the /// comments of the core's message types into
the committed Dart. Nothing said so, so a doc-only edit there passed
every test and left a stale Dart half for the next regeneration to
show as an unrelated diff. A trap on messages.rs now says so, and the
gate line and the toolbox row name the file beside api.rs.

Closes D040
```

Steps the lead's brief took over: the status changes (`roady task
start` / `roady task review` not run), the branch base (176a145b, not
`main`), the commit, and the store commit of this log and result.

## Summary

Docs only. bindings.md gains a trap section bound to `messages.rs`,
placed after "The generator writes a third-party crate's Dart to its
own directory" (above B045's section). The gate sentence and the
toolbox regeneration row name `messages.rs` beside `api.rs`.

## Acceptance Criteria

- **Trap section in bindings.md.** Heading "A doc comment in
  `messages.rs` is copied into the committed Dart"; `trap:` block binding
  `core/crates/keepclone-core/src/application/messages.rs`; prose naming
  the copied comments (struct, enum without data, variant, field), where
  they land (`messages.dart`, a field also in `messages.freezed.dart`),
  what is not copied, and that the gate applies to a doc-only edit.
  Shown by `git diff 176a145b -- core/doc/architecture/bindings.md`.
- **Gate line and toolbox row name `messages.rs`.** bindings.md:24-25
  and toolbox.md:734-736 now name `keepclone-core`'s
  `application/messages.rs` beside `api.rs`. On 176a145b both said only
  `api.rs` (checked before the edit).
- **`cairn context` shows the trap.** `cairn context
  core/crates/keepclone-core/src/application/messages.rs` lists "A doc
  comment in `messages.rs` is copied into the committed Dart" under
  traps and `bindings.md#a-doc-comment-in-messagesrs-is-copied-into-the-committed-dart`
  under read next. On 176a145b it listed four traps, none about
  comments.

## Changes

| File | What it now does |
| ---- | ---------------- |
| `core/doc/architecture/bindings.md` | New trap section on `messages.rs` doc comments; the gate sentence names `messages.rs` |
| `doc/toolbox.md` | The regeneration row says to run after an edit to `api.rs` or `messages.rs`, a doc comment counting |

## Tests

- `cairn arch check`: "no findings", before and after.
- `cairn context` on `messages.rs`: lists the new trap (above).
- Pre-commit hook (`roady task check`, `cairn adr check`, `cairn arch
  check`): three "no findings".
- No cargo or Flutter check: no code changed.

## Documentation

The two pages above. Left alone, by the plan's Boundaries: B045's
section, the field-rename trap, the third-party-Dart trap's prose, the
bare-name toolbox row, `core/CLAUDE.md`, `mobile/CLAUDE.md`.

## Follow-up

None.
