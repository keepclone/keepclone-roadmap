# T075 result

## Commit

Committed on `refactor/T075-move-sort-and-layout-saves-to-settings`
under the lead's permission, cut from main at `0166a47b`. Tip:
`47b4f5ec`.

```text
39239579 refactor(mobile): give the settings commands their own home, apart from sync
         (footer: Closes T075)
47b4f5ec test(mobile): pin what the list does when a sort is not stored
         (body names T075, no keyword)
```

Steps the lead took over from the skill: the branch was cut from main's
hash, not `main` by name; `roady task start` and `roady task review` are
the lead's, and no `roady task` status command ran here; the commits
above were made on the lead's permission; this file and `40-log.md` are
left uncommitted in the store.

## Summary

The five settings commands (`settings`, `setSnapshotCadenceSeconds`,
`markRecoveryKitSaved`, `setNoteSort`, `setNoteLayout`) left `CoreSync`
for a new `extension CoreSettings on CoreClient` in
`mobile/lib/core/core_settings.dart`, unchanged and in the same order.
The five callers each swap one import line. A new list-screen test pins
what a refused sort does. Where to look: `core_settings.dart`'s header,
and the new test.

## Acceptance Criteria

```yaml
the five members are CoreSettings', not CoreSync's:
  evidence: >-
    grep -c for the five names: core_sync.dart 0, core_settings.dart
    10; on the base core_sync.dart has 10 (scratchpad
    T075-base-core_sync.dart). The member bodies and doc comments are
    copied verbatim, so each sends the Command it sent before. The
    existing tests that check those Commands pass unchanged:
    settings_screen_test.dart (SetSnapshotCadenceSeconds),
    account_screen_test.dart (MarkRecoveryKitSaved),
    notes_list_selection_test.dart (SetNoteSort),
    notes_list_screen_test.dart (SetNoteLayout, Settings).
  callers change imports only: >-
    git diff 0166a47b on the five callers is one line each,
    core_sync.dart -> core_settings.dart. analyze is clean, so no
    caller lost a member and none keeps an unused import.
a list-screen test pins what a refused sort does:
  test: >-
    notes_list_screen_test.dart, "a sort the core will not store says
    so, and leaves the sort in force and the view as they were"
  S1 the sentence: >-
    fails when the _say line is removed from _chooseSort's catch
    (T075-mutation-s1.txt: found 0 widgets with the sentence)
  S2 the sort in force stands: >-
    shown by re-opening the sheet: the arrow, drawn on the sort in force
    only, is still Last edited's ("Sort oldest first"), none is
    Title's. Fails when `_sort = chosen` moves before the write, while
    S1 and S3 still pass (T075-mutation-s2.txt)
  S3 the view stands: >-
    no CloseView and no OpenView after the refusal. Fails when the
    catch re-opens the view under the old sort (T075-mutation-s3.txt:
    Command.closeView(viewId: view-1) sent)
the two pages that list the seam's files name the new one:
  evidence: >-
    mobile/doc/architecture.md (the lib/core/ shape block) and
    mobile/doc/slices/core/core.md (the file list; its subject now ends
    "and the account's settings and this device's"). No other page
    names CoreSync or a moved member (grep over mobile/doc, doc,
    core/doc).
analyze, test, arch check: see Tests.
```

## Changes

```yaml
mobile/lib/core/core_settings.dart: new. CoreSettings, the five members,
  and a header saying what it covers and that the device's half no pass
  carries
mobile/lib/core/core_sync.dart: the five members removed; header and
  every sync member as they were
mobile/lib/notes/list/notes_list_screen.dart,
mobile/lib/settings/settings_screen.dart,
mobile/lib/auth/account_screen.dart,
mobile/lib/auth/offer_recovery_kit.dart,
mobile/lib/auth/recovery_kit_dialog.dart: the import line only
mobile/test/notes/list/notes_list_screen_test.dart: `refusingSort` on
  _Account, a SetNoteSort refusal branch, and the new test after the
  layout's refusal tests
mobile/doc/architecture.md, mobile/doc/slices/core/core.md: name
  core_settings.dart
```

## Tests

Outputs in the scratchpad
`/tmp/claude-1000/{keepclone}-agent1/48355f8a-3b6e-4d49-935b-c5a81e780aca/scratchpad/`.

```yaml
fvm dart format .:     222 files, 0 changed (T075-format.txt)
fvm flutter analyze:   No issues found (T075-analyze.txt)
fvm flutter test:      +1877, All tests passed (T075-test.txt)
cairn arch check:      no findings
cairn adr check:       no findings
new test alone:        passes (T075-new-test.txt); fails under each of
                       three mutations (T075-mutation-s1/s2/s3.txt)
device:                none; nothing on screen changes
```

## Documentation

Updated the two pages above. Left alone: `mobile/doc/architecture/*.md`
(Boundaries; none names `CoreSync` or a moved member) and
`mobile/doc/architecture/editor.md`, which names `core_editor.dart` as a
trap path, not as a file list.

## Follow-up

None.
