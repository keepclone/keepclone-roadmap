# T106 plan — hold each checked command to one transaction

Prepared against `28dcc0ac` (agent1, level with main). Prepared under a
lead: no maintainer in the session, so each open question is closed by
a default listed below.

## Open to veto

| # | Default taken | Why | The other choice |
|---|---|---|---|
| V1 | The check is a **count of transactions** the storage begins, read by a test before and after one account call: a checked command begins exactly one | Every read and write the engine makes goes through `Storage::transaction`; the count sees a second one whatever the code between them does. Precedent: `note_rows_decoded`, `documents_decoded` are counters tests read and no shell does | A harness knob that lands a page between two transactions (rejected, see Strategy); a type or a compile-fail test (rejected); a `cairn arch check` rule (cannot: it does not open `.rs` files, `core/CLAUDE.md`) |
| V2 | The counter lives on `keepclone_storage::Storage` and is passed up as `SyncEngine::transactions_begun` and `Account::transactions_begun`; not on `Application`, not a message | `Storage::transaction` is the one funnel; the account is the narrowest boundary a test can drive one command through (the application adds its own reads around a command) | Count in the engine (many call sites, no single funnel); on `Application` (counts the trash pre-check and the reprojection too) |
| V3 | Scope: the seven commands whose check runs in a `checked_write` today — `MoveNote` (ordinary and unplaced run), `DeleteForever`, `PurgeLabel`, `KeepCopyContent`, `KeepNote`, `EmptyTrash`, the due-trash sweep | The Goal says "each command that reads before it writes"; these are the ones that already promise one transaction. The AC named four; `KeepNote` landed in the same file since, and the trash pair carries the same promise in its docs | The four the AC named only |
| V4 | Commands that read in one transaction and write in another today (table under Analysis) **stay as they are** | Milestone admits no behaviour change; none loses or sticks anything today (nothing lands inside a command), and most are CRDT edits that merge | Convert them to `checked_write` here (a refactor, wider than the task) |
| V5 | The account-level tests go in `application_checked.rs`, a new section after the existing ones, header extended; the two `pub(crate)` trash commands are tested in `account/notes.rs`'s test module | One file holds both halves of the claim: a page beside the command, and one transaction inside it | A new `tests/account_checked.rs` |
| V6 | The test asserts the accepted path of each command (the one that writes) | A split shows only where a write follows the read: a refusal returns from the first transaction either way | Also assert the refusal path (cannot fail under M11) |

## Analysis

### Where a command runs (28dcc0ac)

```text
SD  a checked command, today

shell ── Command ──▶ Application::dispatch_now      application.rs:192
                     └ write_and_follow             application.rs:269
                       └ write (the match)          application.rs:551
                         └ Account::<command>       account/*.rs
                           └ SyncEngine::checked_write   sync/src/checked.rs:345
                             └ Storage::transaction (BEGIN IMMEDIATE)
                                                    storage/src/lib.rs:131
                               └ closure: reads and writes on one &Connection
```

- `Storage` holds one `Connection` (`keepclone-storage/src/lib.rs:36-38`).
  Its only explicit transactions are `transaction` (131-145) and
  `clear_account_data` (105-113). `get`/`set` (74-92) run on the
  connection in autocommit; the engine uses them for `meta` keys only
  (`engine.rs:1319,1327`, `limits.rs:39,72`, `peer.rs:47`).
- `SyncEngine` owns the `Storage` (`engine.rs:428`). Every engine read
  (`read_note`, `read_map`, `record_ids`, walks) and write
  (`write_note`, `write_records`, `delete_record`) runs its own
  `storage.transaction`. `split()` (`engine.rs:863`) lends the storage
  and a `Writing` apart so `checked_write` can run the write inside the
  transaction it opened.
- `CheckedWrite` (`checked.rs:139-319`) is the only way a closure
  reaches the database; its module doc (1-19) states the rule: every
  value the refusal or the write depends on is read on that connection,
  never from the shell's session.
- Counters tests read and no shell does, the precedent for V1/V2:
  `SyncEngine::documents_decoded` (`engine.rs:890`),
  `SyncEngine::note_rows_decoded` (`engine.rs:904`),
  `Account::note_rows_decoded` (`account.rs:468-473`),
  `Application::note_rows_decoded` (`application.rs:638-644`, "No shell
  reads it; it is not a message").

### The commands whose check runs in one `checked_write`

| Command | Account method | Lines | What it reads, then writes |
|---|---|---|---|
| `MoveNote` | `move_note` | `account/notes.rs:855-879` | the three ids held (B078's probe), ranks, order, unplaced run (`unplaced_run` 1175-1192, B085); ranks written via `Placing` |
| `DeleteForever` | `delete_forever` | `account/notes.rs:905-923` | trash stamp, quarantine; tombstone |
| `EmptyTrash` | `empty_trash` (`pub(crate)`) | `account/notes.rs:981-986`, walk `delete_trashed` 1069-1084 | every note's stamp, quarantine; tombstones |
| `EmptyDueTrash`, `Start` | `sweep_trash` (`pub(crate)`) | `account/notes.rs:954-964` | same walk, by the seven days |
| `PurgeLabel` | `purge_label` | `account/labels.rs:147-170` | labels record, entry state; labels and notes |
| `KeepCopyContent` | `keep_copy_content` | `account/copies.rs:91-114` | notice, both notes; both notes, deletes, notice |
| `KeepNote` | `keep_note` | `account/copies.rs:134-153` | notice, both notes; copy's stamp, notice |

Read from the code: each method above begins exactly one transaction —
`self.seconds()` reads the clock only (`account.rs:481-483`), and inside
the closure the storage is borrowed by `checked_write`, so no helper can
open a second. `oldest_trash_stamp` (`notes.rs:993-1013`) also uses
`checked_write` but writes nothing; it is not a command and is out of
scope.

### Commands that read in one transaction and write in another today

None is a live fault: the owner serves a command to its end before it
applies a page (ADR-0038, "One writer"; `beside_the_page` in
`application_checked.rs:33-53` can land a page only before or after a
command). Each is latent: it would act on a stale read only if a later
change let something land between its two transactions.

| Command | Where | The read | Kind |
|---|---|---|---|
| every command `writes_into_the_note` names (`Edit`, `Undo`, `Redo`, `SetPinned`, `SetArchived`, `SetColour`, `AddLabel`, `RemoveLabel`) | `application.rs:551-556`, `application/notes.rs:86-108`, list at `application.rs:1007-1020` | the trash stamp, for `NoteInTrash` | a decision, documented as read apart on purpose ("what Keep shows, not an invariant", `application/notes.rs:80-84`) |
| `Trash` | `application/notes.rs:65-73` | the trash stamp, so a second Trash keeps the first stamp | a decision, read apart, not documented as deliberate |
| `AddLabel` | `account/notes.rs:791-797` (`label_ends_at_purge`) | whether the label is purged, so a purged id is not written | a decision, read apart, not documented as deliberate |
| `RemoveLabel` | `account/notes.rs:803-807` (`carried_label_ids`) | the ids the label resolves from | an input to the edit |
| `SetPinned`, `SetArchived`, `SetColour`, `Restore`, `AddLabel`, `RemoveLabel` on a closed note | `apply_to_note`, `account/notes.rs:1393-1412` | the stored note | a CRDT edit; `write_note` merges it into the row |
| `CreateNote` | `account/notes.rs:273-285`, `rank_above_every_note` 1417-1429 | every note's rank | an input to the new note's rank |
| `CreateLabel`, `RenameLabel`, `TrashLabel`, `RestoreLabel`, `RenameDevice` | `account/labels.rs:76-91`, `edit_labels` 351-367, `rename_device` 281-298 | settings, labels or devices map | a CRDT edit of the map, merged on write |
| `SetSnapshotCadenceSeconds`, the settings writes | `account.rs:225-238`, `249-259` | settings map | a CRDT edit of the map |

T106 changes none of them (V4). Under the new check, none would need to
change, because the check applies only to the seven above. Converting
any later is a refactor today, not a bug fix: nothing is lost or stuck.

## Implementation Strategy

1. **Count.** `Storage` gains a `u64` field, incremented each time
   `transaction` begins one (before `work` runs, so a rolled-back
   transaction counts). Exposed read-only as
   `Storage::transactions_begun`, then `SyncEngine::transactions_begun`
   and `Account::transactions_begun`, each documented as a count a test
   reads and no shell does, and as not a message.
2. **Hold each checked command to one.** For each of the seven, a test
   drives the accepted path at the account and asserts the count moved
   by exactly one across the call.
3. **Prove each test can fail.** Each mutation in the AC, applied alone
   and reverted, turns its test red.
4. **Write the surprise down.** A trap on `application-api.md`: a test
   that lands a page beside a command cannot see a split, and the count
   is what does.

Rejected on the way:

- **A harness knob that lands a page inside a command.** Applying a
  page needs `&mut SyncEngine`, which `checked_write` holds borrowed.
  A hook in `Storage::transaction` could only write raw SQL under the
  engine, bypassing its kept documents and row cache, so the test would
  check the cache rather than the state. And it is a seam in a crate
  every shell links.
- **A type that forces one transaction.** The account owns the engine
  and can call `checked_write` twice; preventing that means moving the
  engine behind a per-command token across `Account`. Wide, and a
  compile-fail test needs a new dependency.
- **An architecture check.** `cairn arch check` reads the slice
  registry and not `.rs` files.
- **A source-text test** (one `checked_write` per method body). Catches
  only the spelling of the mutation, not a second transaction through
  `read_note` or `delete_record`.

## Files to Modify

| File | Why |
|---|---|
| `core/crates/keepclone-storage/src/lib.rs` | the counter on `Storage`, incremented in `transaction` |
| `core/crates/keepclone-sync/src/engine.rs` | `transactions_begun`, beside `note_rows_decoded` |
| `core/crates/keepclone-core/src/account.rs` | `Account::transactions_begun`, beside `note_rows_decoded` |
| `core/crates/keepclone-core/tests/application_checked.rs` | header extended; one section of account-level tests for `MoveNote` (both shapes), `DeleteForever`, `PurgeLabel`, `KeepCopyContent`, `KeepNote` |
| `core/crates/keepclone-core/src/account/notes.rs` | in its test module (1470-), the tests for `empty_trash` and `sweep_trash` |
| `core/doc/architecture/application-api.md` | the trap (V1's reason, the counting test); the counter named where `note_rows_decoded` is (around 2081) |
| `core/doc/slices/storage/storage.md` | the `src/lib.rs` line lists `Storage`'s functions |

## Task Checklist

1. Check the assumptions below against the tree; log a broken one.
2. Add the counter and its two pass-throughs.
3. Add the tests. What each must prove:
   - an accepted move between two ranked notes begins one transaction
   - an accepted move beside a note nobody has placed (the unplaced
     run) begins one transaction
   - an accepted Delete forever begins one transaction
   - an accepted purge of a trashed label begins one transaction
   - keeping a copy's content begins one transaction
   - keeping the note over its copy begins one transaction
   - an Empty trash that deletes a note begins one transaction
   - a sweep that deletes a due note begins one transaction
4. Run the mutations, each alone, and record which test went red:
   M11 (probe in one `checked_write`, placement in a second); the
   unplaced run read in one, ranked in a second; for each other
   command, its checks in one `checked_write` and its writes in a
   second (or through the engine's own write call).
5. Write the trap and the two doc lines.
6. Run the product checks.

## Boundaries

- **No behaviour change.** No command's reply, event or write changes.
  The counter is read only by tests.
- **`core/crates/keepclone-core/src/application/messages.rs` is not
  touched**, and no `Command` or `Reply` gains a variant: the count is
  not reachable from a shell's command (AC).
- **The Flutter binding (`core/bindings/flutter/`) and its generated
  code are not touched, and nothing is regenerated.** The binding
  carries only the message types; `Account` and `Application` methods
  never reach Dart.
- **No hook, callback or cargo feature in `keepclone-storage` or
  `keepclone-sync`.** The counter is a plain field and a getter.
- **The commands in the "read in one, write in another" table are not
  converted** (V4). A finding about one is a line under "Noticed".
- **`beside_the_page` and the existing ten tests in
  `application_checked.rs` stay as they are**: they prove the other
  half of the claim, which side of the command a page lands on.
- **`checked.rs` is not changed.** `CheckedWrite`'s surface is what
  the commands use; nothing here needs a new reader on it.
- `oldest_trash_stamp` is not given a test: it writes nothing.

## Definition of done

Product checks (from `doc/toolbox.md`):

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && cargo build --target wasm32-unknown-unknown -p keepclone-wasm
```

The last line because `keepclone-storage` builds for the browser too;
it needs a system clang that targets wasm32 (toolbox row). Where the
machine lacks it, the result says so.

Assumptions about the tree at `28dcc0ac`:

- `Storage::transaction` is the only path by which `keepclone-sync`
  begins a transaction; the only other explicit one is
  `clear_account_data` (`storage/src/lib.rs:105-113`), which no command
  in scope calls.
- Each of the seven account methods in the Analysis table begins
  exactly one transaction on its accepted path today.
- `Device` in `tests/support/two_devices.rs:48` is
  `Account<FakeServer, ManualClock>`, so an integration test can call
  `move_note`, `delete_forever`, `purge_label`, `keep_copy_content` and
  `keep_note` directly; `empty_trash` and `sweep_trash` are
  `pub(crate)` and reachable only from inside the crate.
- `a_note_behind_the_horizon` (`two_devices.rs:446`) is how a test gets
  a copy with a notice, as `application_checked.rs:246-265` does.
- `account/notes.rs`'s test module (1470-1608) has `an_account()` and
  `a_note_trashed_eight_days_ago()`.
- No binding file names `note_rows_decoded` or `Account` methods; the
  Flutter binding's generated code refers only to
  `keepclone_core::application::messages`.

## Risks

- **The count misses a read that is not a transaction.** A check read
  from an open note's session or the engine's kept copy (memory)
  before `checked_write` leaves the count at one. `checked.rs:16-19`
  forbids it; no test here catches it. What would show it: a mutation
  reading the stamp through `Account::note_meta` on an open note stays
  green. Say so in the result rather than widen the task.
- **`get`/`set` on `meta` are autocommit and not counted.** A check
  moved onto a `meta` key would escape. None is there today.
- **A legitimate extra transaction turns a test red.** Someone adding a
  read outside the closure for a reason of their own meets the test.
  That is the rule (ADR-0038 r8); the assertion message names it.
- **`B176` (in progress) edits `keepclone-storage/src/lib.rs`** — a new
  removal function. Different lines; a rebase conflict at most.
