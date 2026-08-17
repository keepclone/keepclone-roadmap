# Persist the notes order in the account settings

# Abstract

The sort order is chosen every launch, because nothing stores it

# Context

`NotesListCubit` seeds its state with `NoteSortOrder.lastEdited` and
`setSortOrder` only emits (`notes_list_cubit.dart:33,117`). Nothing writes
the choice anywhere, so every launch starts over and a user who reordered
their notes by hand (`F026`) finds the list back on last-edited.

The account already has a place for settings that belong to the account
rather than to the device: the settings record, reached through
`SettingsService`, carrying the trash window and the snapshot cadence
(`settings/domain/client_settings.dart`). Beside it sits
`DevicePreferences`, which holds the theme and the dismissed banner — the
things that describe *this installation*
(`frontend/doc/architecture/settings-and-bootstrap.md`).

The user asked on 2026-08-15 for the order to live in the account settings.

## The invariant this must not break

`SettingsService` mints nothing on a read: an absent value returns a default
and writes no row, so an account that never changed a setting still has no
settings record at all — which is deliberate, because the record's existence
is itself something the server can see (`doc/security.md`). Defaulting to
manual therefore has to be a **read-side default**, not a value written at
first launch.

# Goal

The order the user chose is the order they get, on this device and on their
others, and choosing nothing costs no settings record.

# Acceptance Criteria

- The chosen `NoteSortOrder` is stored in the account's settings record and
  read back on launch.
- With nothing stored, the list uses the manual order `F026` made the
  default — resolved on read, writing nothing.
- Changing the order from the sort sheet writes it once and takes effect
  immediately; a change made on another device arrives through ordinary
  sync, the way the trash window already does.
- The settings payload gains a field and no format generation is bumped:
  the change is additive and older readers round-trip it
  (`doc/adr/0026-payload-format-versioning.md`).
- An order this build does not recognise — a newer generation's — falls
  back to the default rather than throwing.
- Covered by tests: the default over an absent row, a round trip through
  the record, and that reading the order writes nothing.

## Not in scope: the column count

The one-versus-two column toggle is left where it is, and confirmed by the
user on 2026-08-15: it is **a view control on this device**, not an account
setting. It describes the screen in front of you — a phone and a desktop
want different answers — which is exactly the line
`settings-and-bootstrap.md` draws between the settings record and
`DevicePreferences`. That it does not survive a restart today is a separate
question and a separate task.

The order is the opposite case, and that is why it goes in the account: the
manual order it selects is itself account-wide, because ranks travel in the
payload (`doc/adr/0015-ordering-via-rank-strings.md`).

# Evidence

- User instruction, 2026-08-15: persist the ordering in the account
  settings, and make the custom order the default when nothing is set
- `frontend/lib/notes/presentation/notes_list/notes_list_cubit.dart:33` —
  the hardcoded initial order; `:117` — `setSortOrder`, which only emits
- `frontend/lib/settings/domain/client_settings.dart` — the read-side
  defaults this follows
- `frontend/lib/settings/domain/settings_service.dart:20-27` — why reading
  a setting must not create the record
- `frontend/doc/architecture/settings-and-bootstrap.md` — account setting
  versus device preference
- `F026` — where the manual order and its default come from
