# B062 plan: the devices screen says a time a person reads

One screen, one shared function beside `relativeTime`, one slice edge.
Nothing in the core or the generated package changes.

## Open to veto

| # | Default taken | Why | The other way |
|---|---|---|---|
| V1 | **Relative words under a week, then a date.** "just now", "N minutes/hours/days ago" through `relativeTime` while the stamp is less than 7 days old; from 7 days on the local date, "Sep 12", with the year when it is not this one ("Sep 12, 2025") | Android's own rule (`DateUtils.getRelativeTimeSpanString`: relative to a week, then an abbreviated date); Keep's "Edited …" also turns to a date. The rows here that matter most are old: the phone to remove, the key from last spring. "Last seen 412 days ago" makes the person count back | (b) `relativeTime` with no end ("40 days ago"), exactly the old client and "Last synced …". (c) always a date: loses "just now" on the phone in hand |
| V2 | **The date rule is a new function beside `relativeTime`** in `lib/notes/editor/relative_time.dart`. `relativeTime` itself does not change, so "Last synced …", "Edited …", "Deleted …" and "Tried …" read as before | The file is already "the one way the app says how long ago"; keeping the date beside it makes "Last synced" adopting the same rule later a one-call change. Changing the other surfaces is not this task's goal | (b) change `relativeTime` itself: every surface turns to a date after a week, as Keep's footer does; touches sync and editor words and their tests. (c) a date function private to auth: a second place time is said |
| V3 | **The word stays "Last seen"** | The server writes `last_seen_at` when a request authenticates, not when a pull drains (`backend/doc/architecture/authentication.md`). "Last synced" on the sync screen is that other fact, about this device; one word for both would claim they are the same | The old client's "last synced" |
| V4 | **The current device keeps its time**: "This device · last seen 4 minutes ago" | The shape the screen has today; the time is what the server recorded. The server refreshes it at most every 5 minutes, so the phone in hand can read up to "4 minutes ago" — true, and harmless | A label with no time ("This device · now"): reads better in hand, but says something the server did not record |
| V5 | **The parse lives in the auth slice**: one private function in `devices_screen.dart`, `DateTime.tryParse`, then the shared words. `T042` can lift it into `lib/core` with the `i64` conversion if it chooses `DateTime` as the shell's time type | `T042` has not chosen the type or the place yet; a parse in `lib/core` now would pick for it | Parse in `lib/core` now, as an extension on `Device` and `ApiKey` |
| V6 | **`auth` gains one edge, to `editor` via `relative_time.dart` only**, as `sync` has | The precedent edge, for the same reason: one wording for time | Move `relative_time.dart` into `T063`'s new `shared` slice first: waits for `T063`, and moves `sync`'s edge too (a later fold, named under Shared) |
| V7 | **Text that does not parse is shown as it came, with no log line** | The criterion; the visible text is the signal, and a log in `build()` repeats on every redraw. Nothing a person typed is in it, but nothing is gained either | A warning logged once per screen |
| V8 | **The time is worked out when the list is drawn; nothing ticks** | The list redraws on every load and every action; "Last synced …" does the same | A timer redrawing each minute |

What the person sees change (nothing else changes):

| Where | Old | New |
|---|---|---|
| a device row's subtitle | `Last seen 2026-10-08T14:03:11.482913Z` | `Last seen 1 day ago` |
| this device's subtitle | `This device · last seen 2026-…Z` | `This device · last seen 3 minutes ago` |
| a key row's title | `Created 2026-05-02T09:12:40.120004Z` | `Created May 2` (`May 2, 2025` in another year) |
| a key row's subtitle | `Last used 2026-…Z` | `Last used 2 hours ago` |
| the key's revoke button, spoken | `Revoke the key created 2026-…Z` | `Revoke the key created May 2` |

## Analysis

```yaml
the screen, at 3d04d23a:
  mobile/lib/auth/devices_screen.dart
    19-31    DevicesScreen(core, crossing): no clock
    196-241  build: the switch; the ListView arm builds _DeviceTile per
             device and _ApiKeyTile per key
    291-325  _DeviceTile: subtitle 312-316 interpolates lastSeenAt raw
    327-350  _ApiKeyTile: title 338 createdAt raw, subtitle 339
             lastUsedAt raw, semanticLabel 343 createdAt raw
the words:
  mobile/lib/notes/editor/relative_time.dart
    relativeTime(int millis, DateTime now): just now / minutes / hours /
    days, no end; a future instant is "just now"
  callers: sync/sync_words.dart (Last synced, Nothing has come in since,
           Not synced since, Tried), notes/editor/widgets/
           editor_bottom_bar.dart:222 (Edited, Deleted)
  mobile/test/notes/editor/relative_time_test.dart: its buckets
the clock seam to copy:
  editor_bottom_bar.dart:85 `final DateTime Function() now`;
  note_editor_screen.dart:900 `widget.now ?? DateTime.now`
the values:
  Device.createdAt, lastSeenAt: String; ApiKey.createdAt: String,
  lastUsedAt: String? - re-exported from lib/core/core_bindings.dart.
  Device.createdAt is not shown and stays not shown.
  The server writes them through Jackson as ISO-8601 instants
  ("…T14:03:11.482913Z"); the core passes the text through
  (core/crates/keepclone-core/src/application/messages.rs:1826,1911)
the tests:
  mobile/test/auth/devices_screen_test.dart:14-31 fixtures with
  date-only stamps ('2026-09-01'); :39 expects 'Created 2026-09-02';
  :180 finds the label 'Revoke the key created 2026-09-02'; _pump at
  ~240-280 builds DevicesScreen with no clock
  mobile/test/auth/no_secret_is_rendered_test.dart:600-615 builds the
  screen with the same kind of fixtures and asserts no time
the slice registry:
  mobile/doc/slices/auth/meta.yml: one edge, core
  mobile/doc/slices/sync/meta.yml: the precedent edge to editor via
  relative_time.dart, "so the two cannot drift"
  mobile/doc/slices/auth/auth.md "## The one edge it has"
  mobile/doc/slices/editor/editor.md:22-23 the relative_time.dart row,
  and "## Its edges" names who reaches the slice
```

Decisions and principles: no ADR binds the time words. `P001` keeps
words in the shell, which is where `relativeTime` and `sync_words.dart`
already are. The core's choice to hand the text over unparsed is kept;
the shell now parses it, which is what that choice left to the shell.

### How B062 relates to T042

```yaml
T042: the core's i64 timestamps (PlatformInt64: int on Android, BigInt
      on the web) converted in one place in lib/core. Its open question:
      which type (DateTime or int millis) and where.
B062: String stamps, not i64. Nothing of T042 exists to reuse, and
      B062 needs none of it: no depends_on.
what T042 would later fold:
  - B062's one private parse in devices_screen.dart, if T042 makes
    DateTime the shell's time type: "the core's time, into the
    shell's type, in one place" then covers strings too
  - the new function's int-millis parameter, with relativeTime's, if
    the type becomes DateTime: both signatures change together
```

## Implementation Strategy

1. **The words.** Beside `relativeTime`, one function taking the same
   `(int millis, DateTime now)`: under 7 days of elapsed time it answers
   `relativeTime`; from 7 days on, the local date as English month
   abbreviation and day, with `, <year>` when the local year is not
   now's. A suggested name is `relativeTimeOrDate`. The month names are
   written out: the app's words are English, and a 12-name list is
   cheaper than `intl`. A future instant stays "just now", through
   `relativeTime`. The doc comment says why a week (Android's rule)
   and why local.
2. **The clock.** `DevicesScreen` takes `DateTime Function() now`,
   defaulting to `DateTime.now`, as the editor does. `build` reads it
   once and hands the instant to both tiles.
3. **The parse.** One private top-level function in
   `devices_screen.dart`, stamp and now in, words out:
   `DateTime.tryParse`; null → the stamp as it came; else the new
   function on its `millisecondsSinceEpoch`. Its doc comment says why
   the shell parses (the core passes the text on purpose) and that
   `T042`'s conversion is where it would move.
4. **The four places**: both `_DeviceTile` subtitles, `_ApiKeyTile`'s
   title, its "Last used" subtitle, and the revoke icon's
   `semanticLabel`.
5. **The registry and the pages**: `auth`'s edge to `editor` via
   `mobile/lib/notes/editor/relative_time.dart`, with its why; the
   auth page's edges section; the editor page's `relative_time.dart`
   row and its edges section (auth reaches it too).

Rejected on the way: a `Device`/`ApiKey` extension in `lib/core` (V5);
changing `relativeTime` (V2); `MaterialLocalizations.formatShortMonthDay`
— a localised date inside an English sentence, and no short "with the
year" form in the default English set.

## Files to Modify

```yaml
mobile/lib/notes/editor/relative_time.dart:   the date-after-a-week
  function beside relativeTime; relativeTime unchanged
mobile/test/notes/editor/relative_time_test.dart:   its claims
mobile/lib/auth/devices_screen.dart:   the now seam, the parse, the four
  places
mobile/test/auth/devices_screen_test.dart:   a pinned now, wire-shaped
  fixtures, the claims; the two expectations that name raw stamps
mobile/doc/slices/auth/meta.yml:   the edge to editor
mobile/doc/slices/auth/auth.md:   "## The one edge it has" becomes two
mobile/doc/slices/editor/editor.md:   the relative_time.dart row, and
  "## Its edges" names auth as a slice that reaches it
```

## Task Checklist

1. Check the assumptions below; a broken one is a line in `40-log.md`.
2. Add the function to `relative_time.dart`. Claims for its test: six
   days and 23 hours still read relative; seven days reads month and
   day; a stamp in another local year carries the year; a future
   instant is "just now"; `relativeTime`'s own tests stay as they are.
3. Add the clock and the parse to `devices_screen.dart`; apply them in
   the four places.
4. Update `devices_screen_test.dart`. Claims: a device seen an hour
   before `now` reads "Last seen 1 hour ago" from a stamp shaped as the
   wire's (microseconds, `Z`); this device reads "This device · last
   seen …"; a key created more than a week before reads its date in
   the title and in the revoke button's label; "Last used" reads
   relative; a stamp that does not parse is shown as it came. Every
   test that asserts a time pins `now`; none depends on the year it
   runs in or on the host's time zone.
5. The registry and the two pages (step 5 of the strategy).
6. `fvm dart format .`, `fvm flutter analyze`, `fvm flutter test`,
   `cairn arch check`.

## Boundaries

- **`core/` and `mobile/packages/keepclone_core/` are untouched.** The
  core keeps passing the text; its doc comments there stay (changing
  them means regenerating the bindings, the core's business).
- **`relativeTime`'s words and signature do not change**, and
  `sync/sync_words.dart` and `notes/editor/widgets/editor_bottom_bar.dart`
  are not edited: "Last synced …", "Edited …", "Deleted …", "Tried …"
  say what they said.
- **`relative_time.dart` stays where it is** (V6).
- In `devices_screen.dart`, only the tile texts, the semantic label,
  the constructor's clock and handing it to the tiles. Not
  `_NameADevice` (`B058`), not `_CouldNotRead` or the `confirmStep`
  import (`T063`), not the `Scaffold` body's wrapper (`B061`), not the
  tiles' icons, tooltips, taps or the "Remove/Sign out <name>" label.
- **No new dependency**: no `intl`, no `flutter_localizations`.
- **No timer** on the screen (V8).
- `Device.createdAt` stays unshown.
- `frontend/` is read, never edited.

## Definition of done

Product checks (`doc/toolbox.md`):

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn arch check
```

By hand, the lead's call: the shell on the emulator against a running
stack (`doc/toolbox.md`, "The shell on the emulator, against the
packed release library"), Account → Devices, to see the server's own
stamp read.

Assumptions about the tree at `3d04d23a`, for the executor to check:

- `lastSeenAt`, `createdAt` and `lastUsedAt` are rendered in
  `mobile/lib` only in `auth/devices_screen.dart`.
- `relativeTime` is called only from `sync/sync_words.dart` and
  `notes/editor/widgets/editor_bottom_bar.dart`, with
  `(int millis, DateTime now)`.
- Only `devices_screen_test.dart:39` and `:180` assert a raw stamp.
- `mobile/doc/slices/auth/meta.yml` has the one edge, to `core` —
  unless `T063` has landed its edge to `shared` first (see Shared).
- The server's stamps are ISO-8601 instants ending in `Z` with zero
  to six fraction digits, and `DateTime.tryParse` reads them.

## Shared with tasks in flight

```yaml
T063 (executing):
  mobile/lib/auth/devices_screen.dart:   the confirmStep import (9),
    the _CouldNotRead arm (203-206) and class (375-401) → TroublePanel.
    B062: the constructor (20-27), the ListView arm's tile calls
    (211-229), the tiles (291-350). Neighbouring lines in one switch.
  mobile/doc/slices/auth/meta.yml:   both add a may_depend_on entry
    (T063: shared; B062: editor) - the same list, adjacent lines
  mobile/doc/slices/auth/auth.md:   T063 the listing (25-27) and,
    likely, the edges section B062 rewrites; whichever lands second
    words the heading for both edges
  later fold: T063's `shared` slice is where relative_time.dart would
    move (V6); not in either task
B061 (ready):
  devices_screen.dart:   the Scaffold body into a SafeArea (202);
    devices_screen_test.dart:   side and bottom claims. Different
    lines, no shared decision
B058 (ready):
  devices_screen.dart:   _NameADevice (249-289); likely
    devices_screen_test.dart. Different lines
B059 (prepared):   recovery_kit_dialog.dart and auth.md's listing row;
  nothing shared with B062
T079 (in review):   editor test fakes; relative_time_test.dart is not
  among them; nothing shared
on the board, not in flight:
  T042: see Analysis, "How B062 relates to T042"
```

## Risks

- **Two keys created on the same day, more than a week ago, share a
  label** ("Revoke the key created May 2"). The visible rows have the
  same words; the position tells them apart. Accepted.
- **Time zone in tests.** The date is local; a test whose stamp sits
  near midnight UTC could read a different day on another host. Shows
  as a test that passes here and fails on a machine in another zone.
- **The real clock in a test.** A fixture asserted against
  `DateTime.now` reads a different date next year. Shows as a test
  that fails on January 1.
- **A stamp with more than six fraction digits.** If `tryParse`
  refuses it, the row shows the raw text (criterion 2): visible, not
  broken. Shows on the by-hand check.
- **Merge order with T063 and B061** on `devices_screen.dart` and the
  auth slice files: neighbouring hunks, textual conflicts at most.
