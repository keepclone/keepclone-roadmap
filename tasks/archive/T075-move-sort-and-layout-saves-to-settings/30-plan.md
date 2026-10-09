# T075 plan

## Open to veto

Prepared under a lead at main `0166a47b`, with no maintainer in the
session. Each row is the default taken; the task follows it unless the
maintainer says otherwise.

| # | Default taken | Why | The alternative |
| --- | --- | --- | --- |
| 1 | **A new extension, `CoreSettings` in `mobile/lib/core/core_settings.dart`.** The description's "the extension that holds the device's settings commands" does not exist | `lib/core/` groups the typed surface by subject, one file each; settings is a subject of its own (`Settings` is one reply with an account half and a device half) | Put the two writes in `CoreViews`: they shape a view, but the view takes its sort as an argument and never stores one; the screen stores it |
| 2 | **All five settings commands move**, not only the two writes: `settings`, `setSnapshotCadenceSeconds`, `markRecoveryKitSaved`, `setNoteSort`, `setNoteLayout` | Moving two leaves the read and two writes of the same `Settings` in `CoreSync`, the same misplacement. Every caller uses only these from `core_sync.dart`, so each still changes one import line | Move the two only, as the old criterion said; the other three stay misplaced |
| 3 | **Members keep their names, signatures, order and doc comments** | A move, not a rewrite: one concept keeps one name, and a renamed member would touch every caller beyond its imports | Rename on the way (say `setSort`); no gain |
| 4 | **The sort's refusal test goes in `notes_list_screen_test.dart`, beside the layout's**, with a refusal flag on its `_Account` as `refusingLayout` is | That fake already stores the device's sort and layout and models a refused write; the sort's other tests in `notes_list_selection_test.dart` use a fake with no settings writes | Put it in `notes_list_selection_test.dart`'s `the sort` group and teach `_Keep` a refusal |
| 5 | **The sentence is pinned as it reads today**, "The sort could not be changed. Try again." | The task pins behaviour; the wording is not its subject. Writing sentences once is `T063`'s | Reword it to match some other sentence |

## Held for the maintainer

None. The change moves code inside one slice and adds a test; no
screen, message, record or ADR changes, and no user sees a difference.

## Analysis

At main `0166a47b`:

```yaml
mobile/lib/core/core_sync.dart:
  header (:4-9) names the pass, the schedule, the status and what is
  not moving. :138-161 are five members that are none of those:
    settings()                  reads Settings (account + device)
    setSnapshotCadenceSeconds   writes Settings.account
    markRecoveryKitSaved        writes Settings.account
    setNoteSort                 writes Settings.device; "No pass
                                carries it"
    setNoteLayout               writes Settings.device
callers, and what each takes from core_sync.dart:
  lib/notes/list/notes_list_screen.dart:8    settings :188,
                                             setNoteSort :680,
                                             setNoteLayout :701
  lib/settings/settings_screen.dart:5        settings :66,
                                             setSnapshotCadenceSeconds :110
  lib/auth/account_screen.dart:8             settings :61
  lib/auth/offer_recovery_kit.dart:6         settings :63
  lib/auth/recovery_kit_dialog.dart:6        markRecoveryKitSaved :134
  none of the five uses any sync member of CoreSync
other importers of core_sync.dart (keep it, untouched):
  lib/sync/*, lib/sync/widgets/set_aside_card.dart, test/sync/*,
  test/notes/list/notes_list_under_sync_test.dart
the sort's refusal, notes_list_screen.dart:676-688 (_chooseSort):
  on a throw from setNoteSort it says the sentence and returns before
  `_sort = chosen` and before the view is re-opened
the layout's refusal is pinned:
  test/notes/list/notes_list_screen_test.dart:434 (the sentence, the
  list as it was) and :453 (the next toggle still stores)
the sort's other list tests:
  test/notes/list/notes_list_selection_test.dart:853-918 (stored and
  re-opened; after the screen went; the sort in force writes nothing)
docs naming the seam's files:
  mobile/doc/architecture.md:51-53 (the shape block)
  mobile/doc/slices/core/core.md:12-16 (the file list and what the
  typed files cover)
```

`cairn context` for the touched paths: the `core` slice may reach
nothing, and every feature slice already reaches `mobile/lib/core/**`,
so a new file there changes no slice edge. ADR-0038 and P001 bind the
seam; the move keeps the shell a thin caller of the core's commands.

## Implementation Strategy

Cut the five members out of `CoreSync` and paste them, unchanged and in
the same order, into `extension CoreSettings on CoreClient` in a new
`core_settings.dart`. Give the file a header doc in the style of its
siblings: what it covers (the account's settings and this device's,
read in one answer) and the one surprise worth stating (the device's
half no pass carries). Each of the five callers replaces its
`core_sync.dart` import with `core_settings.dart`. Update the two doc
pages. Add the sort's refusal test.

Rejected on the way: rows 1-2 above; a re-export of `CoreSettings` from
`core_sync.dart`, which would keep callers compiling while leaving the
misplacement visible in every import.

## Claims the tests must prove

```yaml
S1 the sentence:
  a sort the core refuses makes the list say "The sort could not be
  changed. Try again."
S2 the sort in force stands:
  after the refusal the sort in force is still the one before it, so
  the screen did not take the refused sort as stored
S3 the view stands:
  a refused sort closes and re-opens no view
the move:
  no new test. It is shown by analyze, by every existing test that
  drives a settings command passing unchanged, and by the members'
  absence from core_sync.dart
```

The executor picks how each claim is shown and which mutation of
`_chooseSort` shows the test can fail.

## Files to Modify

```yaml
mobile/lib/core/core_settings.dart:   new; CoreSettings and its header
mobile/lib/core/core_sync.dart:       the five members removed; header
                                      untouched
mobile/lib/notes/list/notes_list_screen.dart:   import line only
mobile/lib/settings/settings_screen.dart:       import line only
mobile/lib/auth/account_screen.dart:            import line only
mobile/lib/auth/offer_recovery_kit.dart:        import line only
mobile/lib/auth/recovery_kit_dialog.dart:       import line only
mobile/test/notes/list/notes_list_screen_test.dart:
  a refusal flag for SetNoteSort on _Account, and the test (S1-S3)
mobile/doc/architecture.md:           the shape block names
                                      core_settings.dart
mobile/doc/slices/core/core.md:       the file list names it, and its
                                      subject joins "the pass and the
                                      status"
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Create `core_settings.dart`; move the five members; remove them
   from `core_sync.dart`.
3. Swap the import in the five callers.
4. Add the refusal flag and the test; show it fails against a mutation
   of `_chooseSort`.
5. Update the two doc pages.
6. Run the product checks.

## Boundaries

```yaml
behaviour:
  every moved member sends the same Command and answers the same type;
  no signature, name or doc comment's meaning changes
notes_list_screen.dart:
  the import line only. _chooseSort, _toggleLayout and the sentences
  stay as they are; B057 (timing slips in the sort) is not folded in
callers:
  import lines only; no caller is otherwise edited
core_sync.dart:
  only the five members leave; its header and every sync member stay
test/support/fake_core_client.dart:
  untouched; F153 edits it, and fakes that refuse what the core refuses
  are T083's
notes_list_selection_test.dart:
  untouched; its sort tests already pass and are not moved
not touched:
  mobile/packages/keepclone_core/, core/, backend/, any message or
  binding, mobile/doc/architecture/*.md, the slice meta.yml files
```

## Definition of done

The product checks, from `doc/toolbox.md`:

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn arch check
```

Assumptions about the tree, to check before the first edit:

- The five members are the last five of `CoreSync`
  (`core_sync.dart:138-161`), and no other extension declares a member
  of the same name.
- They are called through the extension only from the five `lib/`
  files above; no file under `test/` or `tool/measure/` calls them as
  methods (the tests send their commands through the fake).
- None of the five callers uses any other `CoreSync` member, so
  `core_sync.dart` drops out of their imports entirely.
- No file is named `core_settings.dart` and nothing declares
  `CoreSettings`.
- Only `mobile/doc/architecture.md` and
  `mobile/doc/slices/core/core.md` list the seam's files.

The task needs no device and no emulator: nothing on screen changes, so
no frames are drawn and there is no "## Device check". It needs no
message or binding change and no migration.

## Risks

```yaml
an import left behind:
  a caller keeping core_sync.dart unused, or missing core_settings.dart.
  Shows as an analyzer warning or error
a member lost in the move:
  shows as an analyzer error at its caller
an in-flight task adds a settings member to CoreSync:
  none of B149, F153, B164 or B166 touches core_sync.dart; a rebase
  conflict there would show it
S2 taken as shown by S1 and S3:
  a _chooseSort that sets the sort in force before the write still
  says the sentence and re-opens nothing; only a check of the sort in
  force afterwards fails on it
```

## Shared with other tasks

```yaml
B149 (in progress):  nothing; core and ADR-0032 only
F153 (ready):        no file. It edits mobile/lib/sync/sync_screen.dart
                     (which imports core_sync.dart, untouched here),
                     core_editor.dart and test/support/fake_core_client
                     .dart; T075 touches none of them. Its doc edits are
                     mobile/doc/architecture/sync.md and pictures.md,
                     not the two pages here
B164 (ready):        nothing; core only
B166 (ready):        nothing; core only
backlog neighbours:  T063 (sentences and fakes written once) and T083
                     (fakes that refuse) touch the same test file's
                     fake later; B057 touches _chooseSort. None is in
                     flight
```

T075 can land in any order with them. It is not a message change and
does not need the message slot.
