# Plan: D014

## Open to veto

Defaults taken in preparation, under a lead. Each holds unless the
maintainer says otherwise.

| # | Question | Default | Why |
| --- | --- | --- | --- |
| 1 | Which page carries the reasons | `doc/architecture/sync-loop.md`, section "The outbox gate"; no new page under `core/doc/architecture/` | It already has the three reasons and how they clear. The root `CLAUDE.md` describes the sync model once, at the root. A second page would be a copy. |
| 2 | How the next reader finds it | One `trap:` block under a new heading in that section, binding the files that define or branch on `HoldReason` | `cairn context` lists traps and their anchors under "read next"; it does not list an ADR's `detail:` page. The claim is a trap: who does not know it writes a branch that cannot fire. |
| 3 | Which files the trap binds | `core/crates/keepclone-sync/src/status.rs`, `core/crates/keepclone-core/src/account.rs`, `core/crates/keepclone-core/src/application/status.rs`, `mobile/lib/sync/sync_words.dart` | The two definitions and the two places that branch on a reason. `account.rs` is a large file; it is bound because the facade's `HoldReason` is defined there. |
| 4 | One vocabulary from column to screen | The page uses the code's names: `hold_reason` column values `frozen-by-quarantine`, `needs-a-newer-writer`, `rejected-permanently`, which are the Rust and Dart enum variants. "Held" means outbound only; an inbound row is "quarantined". The screen's sentences stay as they are | The sync screen speaks to the person, not in names (`sync_words.dart` says so). Renaming the reasons would touch the column, the bindings and the screen for no reader's gain. |
| 5 | `frozen-by-owning-domain` | Not named on the page. The page states the present fact: an edit under an open editor merges and holds nothing (`ADR-0040`) | `ADR-0028`'s 2026-09-17 revision already records it. Naming a removed reason is history narration, which docs here do not carry before release. |
| 6 | A test or a doc check that pins the count at three | None added | A fourth enum variant already fails to compile at `account.rs`'s `From`, `application/status.rs`'s `match` and `sync_words.dart`'s `switch`. The trap brings the page to whoever adds it. |
| 7 | `ADR-0028`'s fields | Add `doc/architecture/sync-loop.md` to `binds:`; set `detail:` to `doc/architecture/sync-loop.md` in place of the index; add `core/crates/keepclone-sync/src/status.rs` to `binds:` | The page describes the gate normatively. `status.rs` defines the enum the decision is about and is not bound today. A field fix changes no decision, so no revision entry. |
| 8 | Links from the component pages | `core/doc/architecture/sync.md` step 9 and the `HeldRows` line of `mobile/doc/architecture/sync.md` each link to the section; neither restates the reasons | One page, found from either side. |

## Boundaries

- Docs and `ADR-0028`'s frontmatter only. No code, no test, no
  screen wording. Nothing under `frontend/` is edited (`F117`).
- `ADR-0028`'s prose, revisions and every other record stay as they
  are. In `sync-loop.md`, only the gate section changes; the rest of the
  page, including its use of "held" for quarantined rows elsewhere, is
  out of scope.

## Definition of done

Product checks:

```bash
cairn adr check
cairn arch check
cairn context core/crates/keepclone-sync/src/status.rs
cairn context mobile/lib/sync/sync_words.dart
```

Assumptions about the tree, to check before the first edit:

- `HoldReason` has three variants in `keepclone-sync/src/status.rs` and in
  `keepclone-core/src/account.rs`, and no other enum names a hold.
- `rejected-permanently` is set only in `push.rs` (three places) and
  cleared only by `retry_rejected`, `retry_rejected_record`,
  `superseding_base` in `seal.rs`, and the record's own end (a tombstone
  or a cut deletes its outbox rows).
- The other two are set and cleared only by `gate_hold` through `gate`.
- `needs-a-newer-writer` clears when the app's `GENERATION` rises or a
  newer applied row lowers `newest_min_write` (`apply.rs`, `rebuild.rs`).
- A quarantined row with `error_type` `missing-history` freezes no
  outbox row (`store::is_frozen_by_quarantine`).
- Push sends nothing while `store::awaits_reread` is true, and on a full
  account sends only checkpoints, with no hold set (`push.rs:39-110`).

## Phases

1. Check the assumptions above against the tree. A broken one is a log
   line and changes what the page says, not the plan's shape.
2. In "The outbox gate" of `doc/architecture/sync-loop.md`: for each
   reason, every way a row gets it and every way it loses it. Say
   "quarantined" for the inbound row in that section.
3. Add, in the same section, a heading stating the claim (for example
   "A held row has one of three reasons, and nothing else is a hold"),
   the `trap:` block of veto row 3, and a short list of what is not a
   hold and where the row is meanwhile: a concurrent edit (merges), a
   device behind the horizon (forks into a copy and a notice, link the
   page's fork section), a full account (queued), a pass ending signed
   out, needing an upgrade, unreachable or 5xx/429 (queued), a rejoin's
   re-read waiting (queued), a behind checkpoint or `record_deleted`
   answered by a pull (queued, re-sent in the pass), an edit not sealed
   yet (no row).
4. Replace the reasons on step 9 of `core/doc/architecture/sync.md` with
   a link to the section; add the link to the `HeldRows` line of
   `mobile/doc/architecture/sync.md`.
5. `ADR-0028`'s frontmatter as in veto row 7.
6. Run the product checks; the two `cairn context` calls name the new
   heading.

## Risks

- The trap heading's anchor is what `cairn context` prints. A heading
  with backticks or punctuation makes an anchor that does not match a
  renderer's; the check run in phase 6 shows it.
- Phase 3's list can grow into a second sync-loop page. Each item is
  one line with a link, and nothing is explained twice.
