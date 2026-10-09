# Plan — T074

## Open to veto

Prepared under a lead; the maintainer was not in the session. Each row
is a default taken, open to veto before execution.

| # | Default taken | Why | The alternative |
|---|---|---|---|
| 1 | A rename of a trashed label is documented as the code has it: it leaves the trash, active under the new name. The rule is not changed | `Labels::rename` says so on purpose ("and makes it active"); renaming a label is asking to use it; the shell reaches it only from a rename row left open while a pull trashes the label | Refuse the rename with a new `Failure` (a message change, in the message slot after F153, plus a shell sentence), or rename and keep it trashed |
| 2 | The rule goes in `core/doc/architecture/application-api.md`, "Labels, and the names that must not be lost": a `RenameLabel` row in the table, the "Trashing keeps the name" paragraph corrected, and one `###` heading with a `trap:` block | That section already holds the `CreateLabel` half and the answers; a trap makes `cairn context` hand the rule to whoever edits `Labels::rename` or the label commands. There is no core labels page | `doc/architecture/account-records.md`'s Labels section (the record's semantics), or a new core labels page |
| 3 | `RenameLabel` of a purged id joins `TrashLabel` and `RestoreLabel` in the purged-id tests | Same refusal path (`no_such_label`), same goal; today only an id never known is tested for it | Trash and Restore only, as the task first said |
| 4 | A new application-level test pins the rename of a trashed label | The doc claim needs a check that can fail; no test at any layer renames a trashed label | Document it with no test |
| 5 | "Comes back under what it was called" is corrected where it is written: the API doc's paragraph and the doc comments of `trash_label` (application) and `rename_label` (application and account) | A create typed "work" brings back a trashed "Work" as "work"; a rename brings it back under the new name. Doc comments only, outside `messages.rs` | Leave the comments; fix the API doc only |
| 6 | No mobile doc change | `mobile/doc/architecture/labels.md` already says a create matching a trashed label is drawn among the labels in use, and every write re-reads `Labels`, so a rename's result is drawn as the core answers it | Add a sentence on the rename case to the mobile page |

## Held for the maintainer

None. No ADR changes: ADR-0018 says a trashed label is reversible and
does not say how it comes back; this task writes down how.

## Analysis

```yaml
how a trashed label leaves the trash, today:
  RestoreLabel:
    core/crates/keepclone-document/src/account/labels.rs, Labels::restore
    — active under the name it was trashed with
  CreateLabel under its name:
    Labels::create (:181) — find_by_name matches the trashed entry by
    the document crate's fold; writes active(name as typed) under the
    trashed id; LabelCreated answers that id
  RenameLabel:
    Labels::rename (:206) — refuses blank, purged, or a name another
    label holds; otherwise writes active(new name) whatever the state,
    so a trashed label leaves the trash
commands on a purged id:
  application/labels.rs on_label -> no_such_label -> resolve_label;
  Labels::resolve answers None for a purged id, so TrashLabel,
  RestoreLabel and RenameLabel answer NoSuchLabel and write nothing.
  PurgeLabel answers NoSuchLabel through Account::purge_label
docs:
  application-api.md :2016 table — CreateLabel's trashed row is there;
  RenameLabel has no trashed row; :2028 "Trash/Restore: Done, or
  NoSuchLabel"; :2051 "the label comes back under what it was called";
  :315 already claims NoSuchLabel for Trash and Restore of a purged id
  application/labels.rs :189 trash_label's comment says the same "comes
  back under what it was called"; :163 rename_label's says nothing on
  a trashed label; account/labels.rs :93 the same
tests:
  application_account.rs :348 create under a trashed name (same
  spelling); :439 Rename/Trash/Restore/Purge of an id never known;
  :588 Purge of a purged id. account_records.rs: create under a
  trashed name with another spelling. Nothing renames a trashed label
  or sends Trash/Restore/Rename with a purged id
```

## Implementation Strategy

Documentation and tests only; no behaviour changes.

1. **Tests**, in `application_account.rs`'s labels section, beside
   `a_label_already_deleted_forever_is_no_such_label` and
   `a_name_a_trashed_label_answers_to_brings_it_back_under_its_own_id`,
   using the helpers already there (`create_label`, `trash_label`,
   `purge_label`, `labels`, `labels_on_the_card`). The claims:
   - **R1** — a rename of a trashed label answers `Done`; afterwards
     `Labels` lists it under the same id, not trashed, under the new
     name, and the note that carried it draws it again.
   - **P1** — `TrashLabel`, `RestoreLabel` and `RenameLabel` of a label
     deleted for good each answer `NoSuchLabel` carrying the id as sent.
   - **P2** — none of the three writes: the labels record takes no
     write, no label comes back into `Labels`, and the purged name is
     not listed. A check on the label list alone cannot see a write
     that leaves the list as it was; the executor picks an observation
     that can.
2. **The API doc**: a `RenameLabel` row for a trashed label in the
   table; the "Trashing keeps the name" paragraph names the three ways
   out and the name each comes back under; one `###` heading stating
   the claim — a create or a rename brings a trashed label out of the
   trash — with a `trap:` block binding
   `core/crates/keepclone-document/src/account/labels.rs` and
   `core/crates/keepclone-core/src/application/labels.rs`, then the
   prose: why (a create or a rename is asking to use the label), and
   what a shell sees (the label drawn among those in use after its
   re-read).
3. **Doc comments**: `trash_label` (application), `rename_label`
   (application and account) say which name a label comes back under.

Rejected on the way: a document-crate test for the rename (the
contract is the command; `Labels::rename`'s comment already states it
there); a mobile test (the shell re-reads `Labels`; nothing in Dart
decides this).

## Files to Modify

```yaml
core/crates/keepclone-core/tests/application_account.rs:
  R1, P1, P2 in the labels section
core/doc/architecture/application-api.md:
  the labels section only (:2016 onward) — table row, paragraph,
  new trap heading; the :315 PurgeLabel row only if it must name
  RenameLabel beside Trash and Restore
core/crates/keepclone-core/src/application/labels.rs:
  doc comments of trash_label and rename_label; no code
core/crates/keepclone-core/src/account/labels.rs:
  doc comment of rename_label; no code
```

No other file.

## Task Checklist

1. Check the assumptions below against the tree; log any that broke.
2. Write R1, P1 and P2; run them, and see each fail against a change
   that breaks its claim.
3. Edit the API doc's labels section and the three doc comments.
4. Run the core gates and `cairn arch check`; confirm `cairn context
   core/crates/keepclone-core/src/application/labels.rs` lists the new
   trap.
5. Write the result; name the Open-to-veto rows the change rests on.

## Boundaries

- **No behaviour change.** The bodies of `Labels::create`,
  `Labels::rename`, `Labels::trash`, `Labels::restore`, the account's
  and the application's label functions stay as they are. A test that
  fails against today's code is a finding for the lead, not a fix here.
- **`core/crates/keepclone-core/src/application/messages.rs` is not
  touched**, doc comments included: they are copied into the generated
  Dart, and a change there is a regeneration that lands alone in the
  message slot (after F153). No binding, no migration.
- **No two-device cases.** A rename against a concurrent trash, or a
  purge against a rename elsewhere, is T039's.
- **No retention for the label trash.** ADR-0013's seven days are a
  note's; labels do not use that mechanism (ADR-0013, labels note).
- `mobile/`, `core/bindings/`, `doc/adr/`, `doc/architecture/` (the
  root's) are not touched.
- In `application-api.md`, nothing outside the labels section and the
  :315 row: B149 and F153 edit its transfer and status sections.

## Definition of done

Product checks (`doc/toolbox.md`, `core/CLAUDE.md`):

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cairn arch check
```

No device. Everything runs on the host.

Assumptions about the tree at `e5e25a1f`:

- `Labels::rename` writes `active(name)` without looking at whether the
  entry is trashed; it refuses only a blank name, a purged id, and a
  name another label answers to.
- `Labels::resolve` answers `None` for a purged id, and `on_label`
  refuses through `no_such_label` before any edit.
- No test at any layer renames a trashed label, or sends `TrashLabel`,
  `RestoreLabel` or `RenameLabel` with a purged id.
- The API doc's labels table has no `RenameLabel` row for a trashed
  label, and :2051 says the label "comes back under what it was called".
- The Android labels screen offers no rename on a row under Deleted
  labels (`mobile/lib/notes/labels/widgets/label_rows.dart`,
  `DeletedLabelRow`).

## Shared files and landing order

```yaml
B149 (in progress):  application-api.md — its transfer-ends table;
                     different section
F153 (ready):        application-api.md — vocabulary and status;
                     different section. T074 takes no message slot
B164, B166 (ready):  no file in common (transfer.rs and http.rs are
                     not T074's)
B183, B187, B147:    landed; T074 starts from them
T039 (backlog):      application_account.rs's labels section too
order:               after B149, to spare it a rebase; free of F153
```

## Risks

- **A rebase over B149 or F153 in `application-api.md`.** Different
  sections; a textual conflict would show as one in the rebase.
- **A trap whose `binds:` names a path that moved.** `cairn arch check`
  reports it.
- **P2 passing while a write happens.** A purged entry written again as
  purged leaves every list the same, and `LabelsChanged` is compared,
  not raised per write; only an observation of the record itself can
  fail there.
