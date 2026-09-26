# Stop a pending import from looking like a settled one

# Abstract

`merge_edit` reads only `applied` from the import outcome and never the
`pending` flag. Since B143, a pulled row that waits is kept in
`sync_waiting`, and every path that could seal over it reads that
table, including the part of a partly applied row that still waits.
What is left is the local path. Preparation established from the code
that a local edit's import cannot come back pending while the core's
callers keep one invariant. This task writes that argument down where
`merge_edit` is documented. It also makes `merge_edit` refuse a pending
local import instead of answering as if it had settled, so a caller
that ever breaks the invariant fails loudly and loses no edit.

# Context

**Re-scoped 2026-09-26 twice**: first after B143's preparation, then in
this preparation against B143 as landed (114b560, then e185e52).

## Which imports can answer pending (at e185e52)

```yaml
a pulled row whose predecessor is missing:  happens (B143's case).
  apply.rs:133-146 keeps the sealed row in sync_waiting; 486-510 store
  only what applied, and no sync_records row when nothing did.
a partly applied pulled row (applied && pending):  possible in Loro;
  no fixture builds it. apply.rs:137-141 keeps the WHOLE sealed row in
  sync_waiting and the stored row takes the applied part; import_waiting
  (186-200) imports the whole row again, which is idempotent for what
  already applied; retry_quarantine (257-264) does the same. The
  residue is not lost.
a local edit merged into the stored row (merge_edit, including the
kept copy's keystroke delta):  cannot, while the invariant below holds.
a note taken in for editing (LoroDocument::for_editing):  cannot. It
  imports its own document's export from its own root. The guard
  (loro/document.rs:171-175) turns a pending answer into Refused, which
  open_session (notes.rs:604-607) and Kept::held_as (engine.rs:333-345)
  return as an error, never silently.
the refresh of an open note (notes.rs:511-517, session.import):
  cannot, by the same argument with the two documents swapped. It also
  reads only `applied`. A pending answer there would leave the view
  behind the row, not the row behind the edit.
```

## Why a local edit's import cannot wait

`merge_edit` imports `edited.export_delta(stored.version())`
(`engine.rs:1192-1193`), which is Loro's updates from the stored
document's version vector. Every change in that delta depends only on
changes already in the stored version or in the delta itself, with one
exception: an export from a **shallow** document silently leaves out
every change before its root (loro-internal 1.16.0,
`src/oplog/change_store.rs:726-731`, where the span is clamped to
`shallow_since_vv`). A dependency that is in the stored version but
before the stored document's own root is refused, not left pending
(`src/loro.rs:764-770`, `BehindCheckpoint`). So a local import can
answer pending only when `edited` is shallow at a root whose history the
stored row lacks.

That never happens today, because every `edited` descends from the row
it is merged into:

- **A note written through its open session.** The session was opened
  from the row (`for_editing` keeps the row's root,
  `loro/document.rs:153-158`) or created here. The stored version never
  shrinks while the session is open: compaction skips an open note
  (`compact.rs:28`), and pulls, fetches and releases only add. The one
  shrink, a fork reset, is followed by `refresh_after`
  (`account.rs:321-331`), which reopens the session from the reset row
  (`notes.rs:500-506`) inside the same command, before any keystroke
  can merge.
- **A note no session holds, an account record, and the engine's own
  repairs** (`account.rs:204-211`, `account_records.rs:141-181, 262-268`).
  Each decodes the row, edits it and merges it in one call or one
  transaction.

The invariant is a contract on the callers, and `merge_edit` cannot see
it. `SyncEngine::write_note` accepts any document, and F151 (park the
record pass, refresh an open note in its page's step) reopens the window
between a fork reset and the refresh. If the invariant breaks, today's
code answers `Ok`:

- with `applied && pending`, it writes a row without the waiting part;
- with `!applied`, it writes nothing.

A checkpoint sealed from that row then claims a state that lacks the
edit, and nothing is kept to import again: `sync_waiting` is keyed by a
pulled row's `seq`, and a local edit has none.

## Relation to B136

B136 wants the kept copy put back when a write applies nothing. That is
safe only when nothing is left pending. This task makes a pending
answer a refusal, so afterwards `!applied` in `merge_edit` means
"nothing applied, nothing waits". B136 stays a task of its own: it is
v2.1, it is about the cost of a decode, and it needs its own test
through a real command. It depends on this task.

# Goal

A local edit whose import would wait is refused, never stored as if it
had settled. The reason it cannot happen through the core's own callers
is written down where `merge_edit` is documented.

# Acceptance Criteria

1. A `keepclone-sync` test merges an edit exported from a document that
   is shallow at a root the stored row lacks. At the base it answers
   `Ok` and the row lacks the edit. After the change the write is
   refused, and the stored row and the record's `due_at` are unchanged.
2. The partly applied variant (part of the edit applies, part waits):
   at the base a row is written without the waiting part. After the
   change the write is refused and nothing of it is stored.
3. `merge_edit` reads `pending` before `applied`. A refusal is an
   existing error (`SyncError::LocalDocument(DocumentError::Refused)`):
   no new variant, no new message.
4. `core/doc/architecture/sync.md` carries the argument above as a
   trap binding `engine.rs` and `keepclone-core/src/account/notes.rs`,
   and `merge_edit`'s doc comment points at it.
5. The existing keystroke, fork and waiting-row tests pass unchanged, and
   so does the core gate in `core/CLAUDE.md`.

# Evidence

- `T024`'s `50-result.md` Follow-up: `ImportOutcome.pending` kept in
  the decoded copy
- `core/crates/keepclone-sync/src/engine.rs:1160-1206` (merge_edit),
  `:333-345` (held_as)
- `core/crates/keepclone-document/src/document.rs:66-77`
  (`ImportOutcome`), `loro/document.rs:662-668` (export_delta),
  `:707-724` (import), `:153-178` (for_editing and its guard)
- loro-internal 1.16.0 `src/oplog/change_store.rs:718-752`
  (`export_blocks_from`), `src/loro.rs:764-770`
- `B143`'s `50-result.md`: the partly applied path is untested; Follow-up
- `ADR-0040` r7: what waits, and where
- `B136`, `F151`, `T034`
