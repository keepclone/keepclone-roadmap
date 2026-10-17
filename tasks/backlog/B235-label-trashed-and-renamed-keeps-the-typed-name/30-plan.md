# Plan — B235

Prepared 2026-10-18 under the v2.1 lead, on `agent1` at `8d3a6706`
(level with `main`). Nobody was there to ask, so every open question
is closed by a default. The defaults are listed below for the lead
or the maintainer to veto.

## Open to veto

| # | Default taken | Why | Rejected |
| --- | --- | --- | --- |
| V1 | **Name and state merge separately**, measured against the entry this device started from. On a rebuild, each field takes the side that changed it. The name takes this device's value when both sides changed it, as a rename against a rename already does. | Option a needs a third value; see Analysis, "The two values are not enough". The same rule settles the races next to this one in every sync order: a rename-then-delete against a rename, a restore against a rename, and a trash-then-restore against a trash. | The RFC's two-value rule: it undoes a phone's own rename-then-delete, and its own restore, whenever another phone cuts the record for any reason. A narrow rule for rename against trash only: it leaves a restore against a rename to the peer numbers. |
| V2 | **A restore cuts the labels record**, as a trash does. | Without it, one race still depends on the peer numbers: phone A trashes, syncs, restores and syncs again while phone B renamed the label offline. B rebuilds on the trash cut, then merges A's restore delta. Both changes carry the same Lamport count, so the peer number decides. | Leave the restore as a delta (the RFC left this open). |
| V3 | **A create that brings a trashed label back cuts the record too.** A create of a new label does not. | It is a restore by name (application-api.md, "A create or a rename brings a trashed label out of the trash"). Without it, the V2 race stays open through the # picker. | Cut on every create: that costs a rebuild on every other device for no race. |
| V4 | **A phone that trashed and then restored a label before syncing changed nothing.** Against a trash on the other phone, the label ends trashed on both. | This follows from V1: the entry ends as it started. It is the same in both sync orders. | "The restore wins": that needs intents, not values, and adds a second rule. |
| V5 | **The adopted-record merge, the second caller of `replay`, passes no starting value**, so it writes the losing record's entries exactly as today. | Label ids are random per label, so two records rarely share one. The merge has no common version to measure from. | Making up a starting value for the merge. |
| V6 | **One name for "a write that cuts".** `Write::RemovesAName` / `KeepsEveryName` become `Write::Cuts` / `Write::Merges`. `SyncEngine::write_records_removing_a_name` becomes `write_records_cutting`, and its parameter and `CheckedWrite::write_records`' parameter become `cutting`. The docs that give "removes a name" as the only reason to cut are reworded. | The engineering review of RFC016: a trash removes no name, and one name should not carry two meanings. | Keep the names and add a second meaning in a doc comment. |
| V7 | **Where the starting value travels:** a new field on `Rebuild` (`started_from`, the same map type as `replayed`), and a new parameter on `Labels::replay` and `records::replay`. `Settings::replay` and `Devices::replay` keep their signatures and behaviour. | This is the smallest change that keeps the sync crate free of any record's model (ADR-0023). | Changing the value type of `ReplayedEntries`: that touches all three views. |
| V8 | **Nothing says what was dropped.** | RFC016 makes that a task of its own. | — |

## Analysis

### What happens today (checked against the tree)

```yaml
core/crates/keepclone-core/src/account/labels.rs:
  rename_label   :97-106   edit_labels(Write::RemovesAName)  -> cut_due
  trash_label    :110-115  edit_labels(Write::KeepsEveryName) -> delta
  restore_label  :117-125  edit_labels(Write::KeepsEveryName) -> delta
  create_label   :76-91    engine.write_records (settings + labels), no
                           cut, even when Labels::create restores a
                           trashed label (its answer is then not the
                           minted id)
  edit_labels    :351-369  Write -> the `cutting` list
  Write          :537-544
core/crates/keepclone-document/src/account/labels.rs:
  Labels::replay :331-356  markers first, then writes this device's own
                           value for each replayed key through `write`
                           (whose purge guard is at :410-422)
  trash :227, restore :239, create :181, rename :206
core/crates/keepclone-document/src/loro/map_record.rs:
  ReplayedEntries :26, Rebuild :30-33
  rebuild        :144-155  cut alone + own value per key from keys_beyond
  keys_beyond    :159-182  the clamped version `from`; keys come from the
                           changes between `from` and this record's tip
core/crates/keepclone-sync/src/records.rs:
  rebuild_on_cut :107-127, replay :190-214 (the one dispatch by type)
core/crates/keepclone-sync/src/account_records.rs:
  merge_into     :125-160  the second caller of records::replay; it
                           replays every entry of the losing record
core/crates/keepclone-core/tests/application_label_race.rs:
  :330 a_rename_and_a_trash_of_one_label_at_once_end_on_one_whole_entry
  :1-23 the module doc, which says no winner is pinned
```

The description's mechanism holds in its first half. A rename cuts and
a trash does not (`:103` and `:112`). When the trash syncs first, the
renaming phone merges a delta, and the peer number breaks the Lamport
tie. That explains T039's fourth case.

### The two values are not enough

The RFC says `Labels::replay` "holds both values it needs": the cut's
entry and this device's own. It does not. Replay cannot tell "the cut
changed this entry at the same time as me" from "the cut holds the entry
as I found it". A rule that sees only two values gets ordinary cases
wrong. Each of these cases needs another phone to cut the labels record
for an unrelated reason, such as a rename of another label:

```yaml
this phone renamed "errands" to "chores", then deleted it, offline:
  own: trashed(chores)   cut: active(errands), untouched by the other
  two-value rule (cut active, own trashed -> take the cut's name):
    trashed(errands)     the person's rename is undone
this phone restored "errands" from Deleted labels, offline:
  own: active(errands)   cut: trashed(errands), untouched by the other
  two-value rule (trash wins): trashed(errands)   the restore is undone
```

What tells the cases apart is the value this device held when it last
agreed with the cut. That is the value at `from` in `keys_beyond`: the
newest version both hold, as this record sees it.

### The rule (V1)

These are the label entries a rebuild writes back. `S` is the entry
this device started from, `O` is this device's own entry now, and `C`
is the cut's entry. The rule applies only when all three are `active`
or `trashed`. In every other case, replay writes `O`, as today:
`merged`, `purged`, no `S` (a key created after the cut, or the merge
caller), and a purge marker.

```yaml
state: O's if O's state differs from S's, else C's
name:  O's if O's name differs from S's, else C's
```

| Race (`S` = active "errands") | `O` | `C` | Written |
| --- | --- | --- | --- |
| rename here, trash there | active chores | trashed errands | trashed chores |
| trash here, rename there | trashed errands | active chores | trashed chores |
| rename against rename | active chores | active tasks | active chores (as today) |
| rename+trash here, rename there | trashed chores | active tasks | trashed chores |
| trash+restore here, trash there | active errands | trashed errands | trashed errands (V4) |
| rename+trash here, unrelated cut | trashed chores | active errands | trashed chores |
| restore here (`S` trashed), unrelated cut | active errands | trashed errands | active errands |
| restore here, rename there (`S` trashed) | active errands | active tasks | active tasks |

When `C` equals `S`, the rule writes `O`: today's behaviour, unchanged.
When `O` equals `S`, it writes `C`, and nothing is replayed.

With the trash and the restore cutting (V2, V3), every race between
two of rename, trash and restore goes through the rebuild in both sync
orders. The peer numbers then decide none of them.

## Implementation Strategy

1. **The starting value.** `MapRecord::rebuild` also answers, for each
   key it replays, the value this record held at `from`. When the key
   had no value there, it answers none. The keys still come from the
   changes and are never found by comparing states (trap: "A rebuild
   that compares values silently undoes another device's write").
   `loro` 1.16.0 has `LoroDoc::fork_at` and `vv_to_frontiers`. Whether
   `fork_at` accepts a version at the root of a record that was cut
   before is the first thing to prove; see Risks.
2. **The rule.** `Labels::replay` takes the starting values and applies
   V1 per entry. It goes on writing through `Labels::write`, so the
   purge guard holds.
3. **The dispatch.** `records::replay` passes the starting values on to
   `Labels` alone. `rebuild_on_cut` hands over the rebuild's values.
   `merge_into` hands over an empty map (V5).
4. **The cuts.** In `keepclone-core`, `trash_label` and `restore_label`
   write with the cutting kind. `create_label` cuts the labels record
   only when `Labels::create` answered an id other than the minted one,
   which means it restored a trashed label.
5. **The names (V6).** Rename the enum, the engine method and the two
   parameters, and fix every caller, the sync crate's tests included.
6. **The records and docs** (listed under Files).

## Files to Modify

```yaml
core/crates/keepclone-document/src/loro/map_record.rs:
  Rebuild gains the starting values; rebuild computes them at `from`
core/crates/keepclone-document/src/account/labels.rs:
  Labels::replay takes them and applies V1; the trash and restore doc
  comments say the caller cuts
core/crates/keepclone-document/tests/account_records.rs: the replay
  tests' call sites gain the argument; new tests (below)
core/crates/keepclone-document/tests/map_record.rs: the starting-value test
core/crates/keepclone-sync/src/records.rs: replay and rebuild_on_cut
  pass the values on
core/crates/keepclone-sync/src/account_records.rs: merge_into passes none
core/crates/keepclone-sync/src/engine.rs, checked.rs: V6 renames
core/crates/keepclone-sync/tests/{keystrokes,account_records,peer}.rs:
  V6 call sites
core/crates/keepclone-core/src/account/labels.rs: the trash, restore and
  create cuts; Write renamed; doc comments
core/crates/keepclone-core/tests/application_label_race.rs: the module
  doc; :330 pins the outcome; the new race tests
doc/adr/0018-records-on-the-wire.md: "The labels record" says how an
  entry merges on a rebuild; a revision dated at landing; `revised:`
doc/adr/0040-notes-sync-as-encrypted-deltas-and-checkpoints.md: the
  writes that cut (:301-306), and why a trash and a restore cut;
  built_note wording; a revision dated at landing; `revised:`
doc/adr/README.md: ADR-0040's row, if its wording changes
doc/architecture/account-records.md: "Labels" (:160-165 "one whole
  entry", :185-188 the writes that cut)
doc/architecture/history.md: :38-42 and "A removed name leaves the
  account" (:76-94): a trash and a restore cut although they remove no
  name, and why; what a label rebuild writes back
doc/security.md: :212-213, the writes that cut
core/doc/architecture/sync.md: :42, the section at :1453 (its heading,
  the method name, the rebuild paragraph at :1489-1500)
core/doc/architecture/document.md: the rebuild line at :1798; a new
  trap: a rebuild needs the value this device started from
core/doc/architecture/application-api.md: :2495, a trash and a restore
  cut the labels record
```

## Task Checklist

1. Check the assumptions below against the tree. A broken one is a log
   line.
2. Prove that a starting value can be found on a record that was cut
   before. If it cannot, stop and report: V1 rests on it.
3. Add the starting values to `Rebuild` and thread them through
   `records::replay`. Settings and devices behave the same.
4. Apply V1 in `Labels::replay`.
5. Make the trash, the restore and the create-that-restores cut.
6. Rename for V6.
7. Write the tests (claims below). Pin T039's test at `:330` and update
   the module doc.
8. Update the records and docs. Run `cairn adr check`.
9. Run the Definition of done.

### What the tests must prove

Each test is a claim. How to show it is the executor's choice.

Document crate:

- D1: For each key it replays, a rebuild answers the value this device
  held at the newest version it shares with the cut. For a key this
  device created after that version, it answers none. This holds on a
  record that was cut before.
- D2: A rename here against a trash in the cut, and a trash here against
  a rename in the cut, both end as a trashed entry with the typed name.
- D3: A rename-then-trash made here survives a cut that left the entry
  as this device found it, and so does a restore made here (the
  two-value trap).
- D4: A trash-then-restore here against a trash in the cut ends trashed
  (V4). A restore here against a rename in the cut ends active under the
  typed name.
- D5: A rename against a rename still ends on this device's name.
- D6: A purged id stays purged when replayed with a starting value.
- D7: The merge of an adopted record, given no starting values, writes a
  trashed entry and a renamed entry as it does today (V5).

Application, through the shell's commands: each in the four cases (both
sync orders, both peer orders), and the file run 20 times because the
ids are random.

- A1: A rename against a trash ends with "chores" under Deleted labels
  on both devices. The note's chips match the list. Each device whose
  list moved was told. A restore on either device then brings "chores"
  back active, with its chip, on both.
- A2: A label trashed and synced on one device, then restored there,
  while the other device renamed it offline, ends active under the typed
  name on both (V2). The same holds when the label comes back through a
  create of its name (V3).
- A3: A create of a new label does not cut, and a create that brings a
  trashed label back does.
- A4: T039's three other races keep their tests, unchanged.

## Boundaries

- **The core's messages, the binding and the shell do not change.**
  Leave `core/crates/keepclone-core/src/application/messages.rs`,
  `core/bindings/**`, `mobile/**` and `frontend/**` alone. Nothing new
  crosses the binding, so no regeneration and no device are needed.
  The Android labels screen offers no rename on a deleted label, and it
  keeps that.
- **No wire or server change.** `wire.rs` and `backend/` stay as they
  are. A trash's push becomes a `cuts_history` checkpoint, which the
  wire already carries for any record.
- **The sync crate names no record's model** (ADR-0023). The starting
  values are plain map values. `LabelEntry` does not appear in
  `keepclone-sync`. Only the type-to-view mapping in `records.rs` knows
  the labels.
- **`keys_beyond` keeps its rule.** Keys come from changes, never from
  comparing states. Only the value written for a replayed label key
  changes.
- **The settings and devices records behave as before**, and so does
  `rename_device`.
- **Leave alone** `Labels::write`'s purge guard, `repair_purged`,
  `collapse_duplicate_names`, and the purge path (`purge_label`,
  `Purging`). Also leave `Labels::rename`, which makes a trashed label
  active (trap in application-api.md: "A create or a rename brings a
  trashed label out of the trash").
- **Only three writes gain a cut:** the label trash, the label restore,
  and a create that restores a trashed label. No other write changes
  kind.
- **Telling the person what was dropped is out of scope** (V8).
- **Other tests:** an existing test whose expectation moves because a
  trash or a restore now cuts is a finding. This includes the two in
  `application_sync.rs` at `:2242` and `:2329`, which pin what a pass
  that pulls a label trash says. Report it in the log with its output.
  Never change the expectation silently.

## Definition of done

Product checks (doc/toolbox.md):

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && cargo test -p keepclone-core --test application_label_race   # 20 runs
cd core && cargo build --target wasm32-unknown-unknown -p keepclone-wasm
# the three awk lines of "awk … core/crates/keepclone-sync/src/*.rs"
cairn arch check
cairn adr check
```

These are not needed: the binding regeneration (`api.rs` is
untouched), `fvm flutter test`, a device or the golden-path check, and
the backend suite. One run is optional, against a backend of your own:
the `live_*` line, since `live_convergence` trashes a label against a
real server.

Assumptions about the tree, checked before the first edit:

- `Write::RemovesAName` is used only at `core/.../account/labels.rs:103`
  and `:364`, and `KeepsEveryName` only at `:112`, `:122` and `:365`.
- `write_records_removing_a_name` is called from `keepclone-core` at
  `account/labels.rs:293` and `:367`, and from the sync tests at
  `keystrokes.rs:462` and `:513`, `account_records.rs:381` and `:426`,
  and `peer.rs:342`. `core/doc/architecture/sync.md:1456` names it.
- `records::replay` has two callers, `rebuild_on_cut` and
  `account_records.rs:152`. `Labels::replay` is called only through it
  and from the document crate's tests.
- `Rebuild` is built only in `map_record.rs`. Outside the document
  crate's tests, only `records.rs` reads it.
- `create_label` can tell a restore from a new label by comparing
  `Labels::create`'s answer with the minted id.
- T039's helper `assert_told_where_it_lost` already copes with a list
  that differs from both devices' own writes.

## Risks

- **`fork_at` may refuse a version at the root of a record that was cut
  before.** Nearly every real labels record has been cut, because one
  rename is enough. V1 would then never apply outside a fresh account.
  D1's case on a record cut before shows it. If it fails, stop and
  report rather than fall back.
- **A device that sealed its own cut before pulling another's** already
  holds its change below the record's root. The change then is not
  among the replayed keys, and it is lost. That path exists today for a
  rename. A trash now takes it too. If A1 fails in one sync order, look
  here first, and file it rather than widen this task.
- **More rebuilds.** Every trash and restore costs each other device a
  rebuild and one more pass. The race tests allow 10 rounds before
  failing. Tests that count passes or events after a pulled label trash
  may move (see Boundaries).
- **The combined entry is one that neither phone wrote** ("chores" in
  the trash). The rebuilding device has to owe a cut for it (`wrote` in
  `rebuild_on_cut`). If it does not, the first device keeps its own
  entry and A1's lists differ.
- **The server sees more cuts.** A host logging requests sees a
  `cuts_history` checkpoint on a trash or a restore. It still cannot
  tell which record was cut, or what it held. `doc/security.md` says
  this, and its list of the writes that cut changes.
