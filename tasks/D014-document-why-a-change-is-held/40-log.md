# Log: D014

## Preparation

- The abstract as filed was already false when it was written. The three
  reasons were on `doc/architecture/sync-loop.md` from 610dc761
  (2026-09-17); the task was created 2026-09-22 from `F115`'s preparation,
  which read the frozen `frontend/` page. The task was trimmed to what
  the live page lacks, not cancelled: the entry paths into
  `rejected-permanently`, what is not a hold, and a route from the code
  through `cairn context`.
- `frozen-by-owning-domain` needed no question: `ADR-0028`'s 2026-09-17
  revision already says no domain holds a version.
- The page stays at the root rather than moving under
  `core/doc/architecture/`, as the old criterion asked; veto row 1 says
  why.

## Execution

Branch `doc/D014-document-why-a-change-is-held`, cut from f3c63e77 as the
lead's brief said; tip 4de7baa6. Status changes and the store commit are
the lead's.

Assumptions, checked on f3c63e77:

- Broken: "no other enum names a hold". `HoldReason` is defined three
  times, not twice: also `keepclone-core/src/application/messages.rs`,
  the copy a shell's binding is generated from. `application/rows.rs`
  maps it and branches on it (`can_retry`). The trap binds both, so the
  criterion "the files that define or branch on a hold reason" holds;
  veto row 3's list had four of the six. The generated bindings (`frb_
  generated.rs`, the Dart package) are not bound: generated output.
- Held, wider than written: `rejected-permanently` is set only in
  `push.rs` (155, 274, 296), and cleared only by `retry_rejected`,
  `retry_rejected_record` and `superseding_base`. Every hold also goes
  with its record's outbox on more paths than a tombstone or a cut:
  `delete_here`, a fork (`fork.rs:80`), a rebuild on a cut
  (`rebuild.rs:41`), a refetch (`fetch.rs:206`), a losing account record
  (`account_records.rs:177`). The page lists them on one line.
- Held: the other two are set and cleared only by `gate_hold` through
  `gate` (`seal.rs:74`); `gate` skips `rejected-permanently` rows.
- Held, narrower than written: `newest_min_write` is lowered by an
  applied row (`apply.rs:606`); `rebuild.rs:50` sets it, but the rebuild
  drops the record's rows first, so it never clears a held row.
- Held: `is_frozen_by_quarantine` excludes `missing-history`.
- Held: `push.rs:55` sends nothing while `awaits_reread`; a full account
  sends only checkpoints with no hold set (`push.rs:58-110`).

The not-a-hold list says the status's account state and health carry a
full account, a sign-out, an upgrade and an unreachable server; it does
not claim the status carries a rejoin's re-read or a merge.
