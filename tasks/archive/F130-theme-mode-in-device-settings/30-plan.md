# F130 — plan

## Open to veto

| # | default taken | the other way |
|---|---|---|
| 1 | **Theme stays in the shell (C)**; F130 carries the layout only | **A**: `theme` in `DeviceSettings`, same steps as the layout below; Open-only, so forgotten at sign-out, ignored before Open. **B**: a phase-free core read over a table `clear_account_data` spares; storage + session + `account.md` change, re-prepare |
| 2 | Layout is `note_layout: NoteLayout { Grid, List }`, default `Grid` | `note_columns: u32` bounded 1..2 — but a wide window's count is `F093`'s, derived from width, so the choice is grid/list |
| 3 | `Command::SetNoteLayout { layout } -> Done`, a sibling of `SetNoteSort` | one `SetDeviceSettings { settings }` — replaces the sort's command too |
| 4 | No event on a write: the only writer is this shell, `Done` is its answer, no pass can move it | a `SettingsChanged` event (none exists today, for any setting) |
| 5 | Unreadable stored value reads as `Grid`, like the sort | refuse — a list that will not draw over a preference |
| 6 | Stored in `meta` under `note_layout`, as serde JSON like the sort | a column of its own — nothing else reads it |
| 7 | Layout in this change, sort's lifetime (cleared at sign-out) | a later change — a second regeneration for one field |
| 8 | No shell wiring: the list keeps its unpersisted toggle until a follow-up | wire `notes_list_screen.dart` here — widens past "shell only compiles" |

Under A (#1), `theme: ThemeChoice { System, Light, Dark }` rides every
step beside the layout. **Never name it `ThemeMode`**: `core_bindings.dart`
re-exports every generated type, and `main.dart` imports Flutter's
`ThemeMode` too — an ambiguous import the moment `F121` uses it.

## Analysis

```yaml
messages.rs:1355      DeviceSettings { note_sort }; ViewSort :802
messages.rs:267       Command::SetNoteSort { sort }
settings.rs:24-29     NOTE_SORT_KEY, DEFAULT_NOTE_SORT
settings.rs:103-118   set_note_sort: serde JSON into set_device_meta
settings.rs:159-171   note_sort(): unreadable -> default
application.rs:371    write half dispatches SetNoteSort
application.rs:600    moves_the_account lists SetNoteSort
session.rs:166-       Settings routed only in Open (application-api.md
                      "The routing rule, whole")
storage lib.rs:102    clear_account_data drops every table — layout goes
                      at sign-out, which is the old client's behaviour
tests/application_account.rs:34-88  the two settings tests to extend
mobile/test: DeviceSettings(noteSort: ...) literals in six files:
  phase_route_test, offer_recovery_kit_test, account_screen_test,
  no_secret_is_rendered_test, notes_list_screen_test,
  notes_list_selection_test
```

No `SettingsChanged` event exists. `frontend/` stored the column count
as `1|2`; `mobile/` toggles `_columnCount` between the same two.

## Implementation Strategy

Mirror the note sort in every layer: one enum, one field, one command,
one key, one default, one fallback. `NoteLayout` is a unit enum derived
like `RecordKind` (`#[serde(tag = "type", rename_all = "camelCase")]`),
so the web client (`F099`) reads it unchanged. Its bare name must be
unique across what the generator scans (`bindings.md`, T064's trap).

Rebase onto whatever of B068, F125, F128 and F131 landed first; none
touches `DeviceSettings`, `SetNoteSort` or `settings.rs`:

```yaml
B068: Failure::NoteNotInTrash { note_id }
F125: enum Delivery, CardAttachment.delivery,
      CoreEvent::AttachmentsArrived { hashes },
      Status.notes_with_pictures_too_large
F128: Command/Reply::LabelsCarried, CarriedLabel, LabelCoverage
F131: Phase::NoAccount { cause }, NoAccountCause { SignedOut }
```

Never merge generated files: take either side, regenerate.

## Files to Modify

```yaml
core/crates/keepclone-core/src/application/messages.rs:
  NoteLayout, DeviceSettings.note_layout, Command::SetNoteLayout — each
  documented (why grid/list and not a count)
core/crates/keepclone-core/src/application/settings.rs:
  the key, the default, the write, the read with its fallback
core/crates/keepclone-core/src/application.rs: dispatch
core/crates/keepclone-core/tests/application_account.rs: the tests below
core/doc/architecture/application-api.md:
  vocabulary block (SetNoteLayout -> Done); "Settings, typed all the
  way down": device half, and why the theme stays in the shell
core/bindings/flutter/src/frb_generated.rs,
mobile/packages/keepclone_core/lib/src/rust/**: generator only
mobile/test/** (the six files above): the new required field
```

## Task Checklist

- [ ] Baseline the done gate; then the tests, red for the reason named
- [ ] `messages.rs`, `settings.rs`, `application.rs`; tests green
- [ ] `application-api.md`: both sections; no "used to be" sentence
- [ ] Regenerate; collision check prints nothing
- [ ] `mobile/test` literals; `mobile/` format, analyze, test
- [ ] Each mutation below applied, seen red, reverted

## Load-bearing tests

| claim | mutation a reviewer repeats |
|---|---|
| the layout survives closing and reopening the account | keep it in a field on `Application` instead of `meta` |
| nothing written reads as `Grid` | `DEFAULT_NOTE_LAYOUT = List` |
| a value this build cannot read reads as `Grid` | answer `Refused` on a parse failure |
| the layout does not reach the other device after a pass | write it to the account's settings record |
| setting it changes no view's answer and raises no event | push a `StatusChanged` from the handler |

## Boundaries

- No shell UI and no `mobile/lib` edit: `F121` is the settings screen,
  and wiring the list's toggle is a follow-up. No `CoreClient` method.
- The theme is not added under the default of #1; if A is taken, the
  plan grows by the one field, and nothing else changes.
- `SetNoteSort`, `ViewSort`, `AccountSettings`, the phase routing and
  `clear_account_data` do not change; no field is renamed (bindings trap).
- No storage migration: the layout is a `meta` row.
- Generated files only by the generator; never commit, never push.

## Definition of done

```sh
export CARGO_TARGET_DIR={keepclone}/agent2/core/target
cd core && cargo fmt --check                              # clean
cd core && cargo clippy --all-targets -- -D warnings      # clean
cd core && cargo test                                     # all green
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate \
  2>&1 | grep 'randomly pick one' \
  | perl -ne 'my ($k) = /\(key="([^"]+)"/; my %n; $n{$1} = 1 while /"name":"([^"]+)"/g; print "$k\n" if keys %n > 1'
                                                          # prints nothing
cd mobile && fvm dart format .                            # diff unchanged
cd mobile && fvm flutter analyze                          # no issues
cd mobile && fvm flutter test                             # all green
grep -rn "noteLayout" mobile/packages/keepclone_core/lib/src/rust \
  | wc -l                                                 # > 0
git diff --stat -- mobile/lib                             # empty
grep -n "column count stay" core/doc/architecture/application-api.md # none
```

## Risks

- Under A, a cold start paints the system theme until `Open` answers,
  failing `F121`'s "after a restart" on the first frame.
