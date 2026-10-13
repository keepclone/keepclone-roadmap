# Plan: B186

## Open to veto

Prepared under a lead with the maintainer away; each row is the default
taken.

| # | Question | Default taken | Alternative not taken |
|---|---|---|---|
| 1 | Fall back, repair, or both | Both: reads answer as for an absent record at once; the next pass that reaches the server replaces the stored document from the account | Fall back only: settings writes refused and labels hidden for good. Repair only: an offline phone stays stuck until online |
| 2 | How the repair reaches the account's copy | The existing fetch (`records:fetch`, `refetch_due`), as a fork reset and a fresh device do; no endpoint, nothing on the server | A new server call or a server-side repair: needs the server to know which record is which (ADR-0001) |
| 3 | The damaged bytes | Kept in place, written over by nothing on this device, until the account's copy replaces them; not kept after (no table, no migration) | A side table keeping them for good: no build can read them and a report never carries a payload (ADR-0024 §9) |
| 4 | This device's settings changes not yet delivered | Dropped when the record is set aside: the ones in the damaged bytes cannot be read, and its sealed rows not yet sent go as a fork reset and a rebuild drop theirs (`store::forget_rows_of`). Said in the log (row 7) | Importing the sealed rows into the replacement and sending them: keeps a cadence or kit answer made in the last seconds, at the cost of a second import path |
| 5 | Settings writes while the record is set aside | Refused, as today, with the words each screen already has | Writing onto a blank record: mints change ids this device's peer already used, which the account's copy then collides with |
| 6 | Labels and device names while set aside | Read as none (no pointer), until the replacement; a label or device write is refused with the settings write | Finding the labels record without its pointer: a second way to adopt a record, for an offline window in a rare fault |
| 7 | Telling the person | One error-level line in the person's log, through the existing `CoreEvent::Logged`, on the pass that sets the record aside; no sync-screen sentence | No line (a recurring defect would repair itself unseen); a sync-screen sentence (a shell change, and the device is healthy again one pass later) |
| 8 | Status, messages, binding, shell | None change: no rung, count or remedy; no type in `messages.rs`; no binding regeneration; nothing under `mobile/` | A `quarantined_count` entry for the record: the quarantine holds rows from the server, and this is not one |
| 9 | ADRs | No revision. ADR-0024 §5 keeps its letter: the fallback catches the decode of the stored settings document only, never a `StorageError`, and holds nothing. ADR-0024 r1 holds: a pulled row left unapplied is owed by `refetch_due`, which is stored | A revision of ADR-0024 naming the case: the knowledge is about one record's local copy, so it goes to `core/doc/architecture/sync.md` as a trap |
| 10 | Scope | The settings record only | The labels and devices records fail the same way (a damaged labels record stops the list too): a sibling, reported to the lead to file |
| 11 | The Keep comparison in the abstract | Removed: how a Keep install with unreadable settings behaves is not something that can be checked | Keeping it |

## Analysis

What the person sees today, with the stored settings document damaged
(traced at cac8f57f, not run):

```text
SD  today: the settings document will not decode

 open ─▶ list: Command::Settings ─▶ account_settings
           ─▶ settings_record ─▶ read_map ─▶ MapRecord::from_local ✗
           list shows "This device's settings could not be read." [Try again ✗]
 a view's projection ─▶ labels_snapshot ─▶ settings_record ✗
 open a note ─▶ editor read_note ─▶ label_names ─▶ settings_record ✗
 edit a note ─▶ Writing::records ─▶ cadence_millis ✗
 sync ─▶ step 4 pull: a settings row ─▶ import ─▶ decode stored ✗
       ─▶ step 6 keep_account_records ─▶ stored_settings ✗
       ─▶ AccountError::Record ─▶ Cause::ThisDevice ─▶ Blocked, SyncNow
          (past the first window: "Changes made here have not reached
           the server" / "Sync has not finished on this phone" + report)
 nothing writes over the document, nothing replaces it: stuck for good
```

Readers of the settings record's stored document, by file:

```yaml
core/crates/keepclone-sync/src:
  engine.rs:1559   cadence_millis (checked.rs:121, engine.rs:965, 996)
  engine.rs:647    read_map, the facade's read of any map record
  fetch.rs:238     stored_settings (account_records.rs:67, 202)
  fetch.rs:179     pointed_at, bootstrap of a fresh device only
  apply.rs:544     import: a pulled row merges into the stored document
  engine.rs merge_edit: every write merges into the stored document
core/crates/keepclone-core/src:
  account.rs:581   settings_record: cadence, recovery kit, device names,
                   labels_view (account/labels.rs:325)
  account/labels.rs:395  labels_in, through CheckedWrite::map
```

What exists to build on:

- **The fetch of a record's rows.** `refetch_due` on a record makes the
  pass's step 5 ask `records:fetch` for every row the server holds of it
  and apply them (`fetch.rs` `refetch`, `fetched`); the fork reset sets
  it on a note (`fork.rs:89`), and bootstrap fetches the settings record
  of a fresh device the same way.
- **Dropping a record's rows on a reset.** `store::forget_rows_of`
  (`store.rs:665`) drops its outbox, held and waiting rows; `fork.rs`
  and `rebuild.rs` both call it before resetting a record.
- **A fallback for unreadable settings.** The device's own settings
  already fall back (`application/settings.rs:153`).
- **The peer.** A device writes every record under one peer id
  (`core/doc/architecture/document.md`, "A peer id is minted once per
  device and never leaves it"), so a document rebuilt without some of
  that peer's changes must not take a local write until it holds every
  change of the peer the account holds.

## Implementation Strategy

1. **One read of the settings record that falls back.** The stored
   settings document that will not decode reads as an absent record:
   no row, defaults, no labels or devices pointer. Only the decode
   error of the stored document falls back; a storage error and every
   other error propagate as today. Every reader in the table above
   except `import` and `merge_edit` goes through it — the cadence, the
   pass's step 6, a tombstone's merge, the facade's `settings_record`
   and `labels_in` — so no two readers disagree.
2. **Writes are not given the fallback.** `merge_edit` still decodes
   the stored document, so a settings write (alone, or with a labels or
   devices record in the same transaction) is refused as today, and
   nothing lands on the damaged bytes.
3. **The pass sets the record aside.** As every record pass and exit
   flush starts (`pass.rs` `first_step`, before `retry_quarantine`), one
   transaction: a stored, live, non-empty settings document that will
   not decode, not already set aside, gets `refetch_due`, loses its
   `due_at` and its rows (`forget_rows_of`), and keeps its bytes. The
   pass notes that it did, for row 7.
4. **No row is applied onto the damaged bytes.** A pulled row of the
   settings record while it is set aside and still will not decode is
   left to the fetch, which asks for every row the server holds of it;
   the cursor moves on, and `refetch_due` is the stored promise that the
   row comes back (ADR-0024 r1).
5. **The fetch replaces it.** In the fetch's transaction, a settings
   record set aside whose document still will not decode is replaced by
   one holding nothing before the fetched rows apply, so they apply as a
   fresh device's do; a row that will not apply is held as for any fetch.
   A fetch that brings no row of it leaves the record forgotten, as a
   record this device never held. The fetch then clears `refetch_due`
   as it does for every record it answers.
6. **One line in the person's log**, error level, said on the pass that
   set the record aside, through the existing `CoreEvent::Logged`. It
   names this device's copy of the account's settings and that the next
   sync replaces it; it carries no content, no id and no address
   (`application/pass_log.rs`'s rule).
7. **Docs** in the same change (Files below).

Rejected on the way: fall back only, and repair only (row 1); resetting
the document to a blank one at set-aside and refusing writes by a new
check (needs a new refusal, and discards the bytes before the account's
copy is in hand); holding the stored document in the quarantine (it
holds sealed rows from the server, keyed by `seq`; a local document has
neither).

## Files to Modify

```yaml
core/crates/keepclone-sync/src:
  engine.rs:      cadence_millis and the facade's settings read through
                  the fallback; how the pass reports a set-aside
  fetch.rs:       stored_settings through the fallback; fetched replaces
                  a set-aside settings document; the refetch's doc
  pass.rs:        the set-aside as the pass starts; the module doc's
                  step 5
  apply.rs:       a row of a set-aside settings record is left to the
                  fetch
  checked.rs:     the settings read labels_in makes, through the fallback
  store.rs:       only if a helper for the set-aside belongs there
  status.rs:      only if PassMoved carries the set-aside
core/crates/keepclone-core/src:
  account.rs:     settings_record through the fallback; what the pass
                  reports
  account/labels.rs: labels_in through the fallback
  application/pass_log.rs, and the call site that logs a record pass
                  (application/record.rs or sync.rs): the one line
tests:
  core/crates/keepclone-core/tests/<new>.rs: the Application claims
  core/crates/keepclone-sync/tests/<existing or new>.rs: engine claims
                  where cheaper
docs:
  core/doc/architecture/sync.md: the cadence paragraph (~311), the
                  pass's step 5, and a section with a trap block on the
                  set-aside and its replacement
  doc/architecture/account-records.md: the Settings section, what an
                  unreadable record reads as
  core/doc/architecture/application-api.md: "The log's lines" (~2935),
                  the line that is not a pass ending
```

## Task Checklist

1. Check the assumptions below against the tree; log any that broke.
2. Write the Application test that fails today (the first claim below)
   and see it fail for the reason traced above.
3. The fallback read, and every reader moved onto it.
4. The set-aside at the pass's start, and the pulled row left to the
   fetch.
5. The fetch's replacement, with nothing and with rows.
6. The log line.
7. The remaining claims below, each test seen to fail against a
   mutation of the code it guards.
8. The docs, in the same change.
9. The Definition of done's commands.

## Tests: the claims

Harness: `core/crates/keepclone-core/tests/support/two_devices.rs`
(`TwoDevices`, its `FakeServer` and `ManualClock`, `shell_over_a_file`),
with a second connection to the device's database file writing bytes no
decode reads into the settings record's `document` (the shape of
`attachments.rs:420-431`; the id is `Account::settings_id`). Engine-level
claims may use `core/crates/keepclone-sync/tests/support/fake_server.rs`
instead where that is cheaper. The executor picks each mutation.

1. With the settings document unreadable, `Command::Settings` answers
   the defaults, a view opens and windows the notes, and a note opens in
   the editor.
2. With it unreadable, a note edit is accepted, is not sent before the
   host's cadence and is sent after it, and the pass ends `Completed`.
3. With it unreadable, a settings write is refused, and the stored
   bytes are the same after it and after a pass that could not reach
   the server.
4. A pass whose pull brings another device's settings row, while this
   device's copy is unreadable, ends in its usual outcome; the
   replacement holds that row's change.
5. After one pass that reaches the server, the account's settings, its
   labels and its device names read on this device as another device
   wrote them.
6. After the replacement, a setting changed on this device reaches the
   account's other device, and a further change there reaches this one
   (no change id is used twice).
7. With no settings row on the server, after a pass the settings read
   as defaults, and a settings write is accepted and reaches the other
   device.
8. A settings row this device had sealed and not sent when its copy
   became unreadable is not sent after it.
9. The exit flush, with the copy unreadable, ends in its usual outcome,
   with or without its pull.
10. One error-level log line says the set-aside, once across two passes,
    and carries none of the markers `application_log.rs` checks for.
11. A storage error met reading the settings record is not answered as
    an absent record (a test where the harness can make the read fail,
    or the code read in the result).

## Boundaries

- **No write path gets the fallback.** `merge_edit` (and every write
  that reaches it) keeps decoding the stored document, so nothing lands
  on the damaged bytes or on a blank stand-in before the account's copy
  is in: this device's peer would mint change ids the account already
  holds.
- **The fallback is for a decode error of the stored settings
  document, and nothing else.** A `StorageError`, a type mismatch and
  every other error propagate as today (ADR-0024 §5: the catch never
  widens).
- **The labels and devices records keep their behaviour.** Their own
  decode errors are not given a fallback here (row 10).
- **The quarantine is not used for the stored document.** No row is
  held because the local document would not decode; `store::hold_row`
  and the status's counts are untouched.
- **`fork.rs` and `rebuild.rs` do not change.** Their shape is the
  model, not the code to bend.
- **The pass's step order does not change** (`pass.rs` module doc): the
  pull before the fetch before the seal.
- **No type in `core/crates/keepclone-core/src/application/messages.rs`
  changes**, so the Flutter binding is not regenerated, and nothing
  under `mobile/` or `backend/` changes.
- **No storage migration**, no table, no column: `refetch_due` and
  `records:fetch` are what exist.
- **The status ladder does not change**: `application/status.rs`,
  `application/sync.rs` `refused` and `Cause`.
- **The device's own settings' fallback** (`application/settings.rs`
  `note_sort`, `note_layout`) is not touched.
- **The sync crate names no record model**: the three `awk` checks in
  `doc/toolbox.md` stay empty (the settings record is known by its id).

## Definition of done

The product checks, from `doc/toolbox.md`:

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
```

```sh
awk 'FNR == 1 { t = 0 } /#\[cfg\(test\)\]/ { t = 1 } !t && FILENAME !~ /\/header\.rs$/ && /[\042\047](note|labels|devices|settings)[\042\047]/ { print FILENAME ":" FNR ": " $0 }' core/crates/keepclone-sync/src/*.rs core/crates/keepclone-sync/src/*/*.rs
awk 'FNR == 1 { t = 0 } /#\[cfg\(test\)\]/ { t = 1 } !t && FILENAME !~ /\/header\.rs$/ && /MetaKey::|MetaValue::|AttachmentRef|rank_between|\.attachments([^_[:alnum:]]|$)|\.meta\./ { print FILENAME ":" FNR ": " $0 }' core/crates/keepclone-sync/src/*.rs core/crates/keepclone-sync/src/*/*.rs
awk 'FNR == 1 { t = 0 } /#\[cfg\(test\)\]/ { t = 1 } !t && FILENAME !~ /\/(header|records|engine)\.rs$/ && /RecordType::(Note|Labels|Devices|Settings)/ { print FILENAME ":" FNR ": " $0 }' core/crates/keepclone-sync/src/*.rs core/crates/keepclone-sync/src/*/*.rs
```

Assumptions about the tree at cac8f57f, to check before the first edit:

- The readers of the settings record's stored document are the ones in
  the Analysis table; `settings_id` is read in `engine.rs`, `fetch.rs`,
  `account_records.rs`, `apply.rs`, `pass.rs` and `checked.rs` in the
  sync crate, and the facade reaches the record through `read_map` and
  `CheckedWrite::map` only.
- No test today spoils the settings record's row (F126's has gone).
- `records:fetch` answers every row the server holds of the records
  asked for in one answer, as bootstrap relies on.
- `refetch_due` on a live record that is not a note is read nowhere that
  assumes a note; `RecordRow::is_fetch_owed` needs it tombstoned too.
- `store::forget_rows_of` drops the outbox, held and waiting rows of a
  record, and nothing else of it.
- A fetch that has answered clears `refetch_due` (`fetch.rs`
  `mark_fetched`) whether or not it brought a row.

## Risks

- **A change id used twice.** If the replacement does not hold every
  change of this device's peer the account holds, the next settings
  write reuses ids; claim 6 is what shows it.
- **The recovery kit is offered again.** `recoveryKitSaved` reads false
  while the copy is set aside, and the shell asks at each opening
  (`mobile/lib/auth/offer_recovery_kit.dart`); accepting mints one more
  key, and marking it saved is refused until the replacement. Accepted:
  that file's rule is that asking again is the right side to err on.
- **A labels or devices record's tombstone during the window** is
  forgotten without its merge into the adopted record, because which
  record is adopted cannot be read; a write a third device made into it
  only is lost. Accepted as the pointer race's own rarity is
  (`doc/architecture/account-records.md`).
- **A defect that writes unreadable bytes on every write** would set the
  record aside on every pass after one; the log line repeats each time,
  which is what makes it visible.
- **Damage arising mid-pass** refuses that one pass as today; the next
  one sets the record aside.
- **The first label's pointer lost with an undelivered settings
  change** (row 4) leaves the labels record unpointed: its labels show
  again once a label is next created here and the existing republish
  merges it.
