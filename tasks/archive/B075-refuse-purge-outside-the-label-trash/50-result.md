# Result — B075

## Commit

```text
fix(labels): delete a label forever only from the label trash

PurgeLabel purged whatever label the id resolved to, so a Delete
forever confirmed on one phone took a label another device had
restored meanwhile off every note, and its name out of the account's
history. Trash and restore each checked the state they expect; purge
did not.

The core now resolves the id in the same command that purges and
refuses anything but a trashed label with LabelNotInTrash, writing
nothing; an alias answers for its label, and a purged id stays
NoSuchLabel. The labels screen says "Restored on another device — not
deleted." and reads the labels again, so the row moves back among the
ones in use. The bindings are regenerated for the new variant.

Closes B075
```

Committed as `112e335` on `fix/B075-refuse-purge-outside-the-label-trash`,
one commit on `09c7c8f`.

## Summary

`Application::purge_label` resolves the id itself: `Trashed` purges as
before, any other resolved entry answers
`Refused { LabelNotInTrash { label_id } }` with the id as sent, nothing
resolves answers `NoSuchLabel`. `Labels::purge`, `Account::purge_label`
and the document crate are unchanged. The shell maps the variant to
B068's sentence and treats it as it treats `NoSuchLabel`: the row
closes and `Labels` is read again.

Defaults taken, all as the plan's "Open to veto": V1 the name and the id
as sent; V2 the check in `Application::purge_label`, no shared
transaction; V3 a purged id stays `NoSuchLabel`, pinned; V4 the shell
mapping in scope; V5 close and re-read; V6 B068's sentence; V7 an
unpulled restore is ADR-0013's; V8 B080 kept apart (it had already
landed).

## Changes

```yaml
core/crates/keepclone-core/src/application/messages.rs:
  Failure::LabelNotInTrash after NoSuchLabel, documented; PurgeLabel's
  doc names both refusals
core/crates/keepclone-core/src/application/labels.rs:
  purge_label resolves and refuses; a done() helper shared with on_label
core/crates/keepclone-core/tests/application_account.rs:
  restored, never trashed, restore pulled over TwoDevices, trashed,
  already purged; the name-loss test trashes shopping before purging
core/crates/keepclone-core/tests/application_purge.rs:
  an alias of a trashed label purges it; of an active one is refused
core/doc/architecture/application-api.md:
  the command table, the labels table, a paragraph beside DeleteForever
generated (by the generator only):
  core/bindings/flutter/src/frb_generated.rs,
  mobile/packages/keepclone_core/lib/src/rust/** — the variant and the
  Failure tags after it renumbered
mobile/lib/notes/labels/labels_screen.dart:
  the sentence; _outdatesTheRow decides the close-and-re-read
mobile/test/notes/labels/labels_screen_test.dart:
  the fake refuses a purge of an active label; a widget test for it
mobile/doc/architecture/labels.md:
  the refusals table, the re-read paragraph, a paragraph on the race
```

## Tests

```yaml
core gate:   fmt clean; clippy -D warnings clean;
             cargo test 990 passed, 0 failed, 39 ignored (baseline 983)
generator:   second run changed nothing; collision line printed nothing;
             package analyze no issues
mobile gate: dart format 176 files (0 changed); analyze no issues;
             flutter test 1132 passed (baseline 1131)
greps:       LabelNotInTrash in the Dart bindings 26 lines;
             in application-api.md 3
red first:   the three refusal tests failed against the old purge_label;
             the Ok(None) mutation and both shell mutations turned their
             tests red (40-log.md)
```

Nothing was checked on a device.

## Documentation

`core/doc/architecture/application-api.md` and
`mobile/doc/architecture/labels.md` as above. No ADR changes: ADR-0018
already puts deleting for good after the label trash.

## Follow-up

- A restore not yet pulled is still purged over (ADR-0013 r4's race);
  unchanged, as V7 says.

## After review

Final commit `b35575d` on `review/B075`: one commit on `cfd1ad4`, the
executor's message unchanged. The review added one core test,
`an_alias_of_a_label_deleted_forever_is_no_such_label`
(`application_purge.rs`), pinning the alias-ending-at-a-purge case the
description names; no production change. Gates on `b35575d`: core
991 passed, 0 failed, 39 ignored, fmt and clippy clean; mobile 1169
passed, analyze and format clean; regeneration changed nothing. The
review's seams, mutations and gates are in `40-log.md`.
