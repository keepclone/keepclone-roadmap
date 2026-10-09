# T042 plan: every core time reaches a screen as a DateTime

One new file in `lib/core` turns each time field into a `DateTime`.
The time words take a `DateTime` and move to `shared`. No word a
person reads changes. Nothing in the core or the generated package
changes.

## Open to veto

| # | Default taken | Why | The other way |
|---|---|---|---|
| V1 | **Re-scope, not deprecate.** The task's reason (a Flutter web build reading `PlatformInt64` as `BigInt`) is void: ADR-0038 drops Flutter web, and `PlatformInt64` is `int` on Android and iOS. The new goal is the three units read at five call sites | The unit trap is real and present: Note's stamps are seconds, Status's millis, Device's text; the more sheet does `* 1000` by hand. One getter per field decides each unit once | **Deprecate**: nothing is wrong on screen today, each call site is tested, and `B221` changes the same call sites anyway |
| V2 | **The shell's time type is `DateTime`** | The words, the clock and the countdown already work in `DateTime`; a `DateTime` carries no unit, so seconds against millis cannot come back | `int` millis: the screens keep converting, and Note's seconds still need `* 1000` at the reader |
| V3 | **One file, `mobile/lib/core/core_times.dart`: an extension per generated value (`Status`, `Schedule`, `Note`, `Device`, `ApiKey`), one getter per time field, all twelve** | `lib/core` is the seam and already holds extensions (`CoreNotes on CoreClient`, …). A getter on the value adds no second model, which `core_bindings.dart` forbids. All twelve, `Device.createdAt` with no reader included, so "every core time converts here" is true | Free functions taking a number (`timeFromMillis(int?)`): each caller still picks the unit. In `shared`: it reaches nothing and must not know the core (`shared.md`) |
| V4 | **A getter is named after its field with `At` turned into `Time`**: `lastSyncedTime`, `nextPassTime`, `updatedTime`, `lastSeenTime`, … | An extension cannot reuse the field's name (the field wins). One rule means one search finds both; the concept keeps its stem | `lastSynced`, `nextPass`, `updated`: shorter, but `updated` and `created` read as booleans |
| V5 | **A server stamp that does not parse answers `null`**, and the devices screen shows the stamp as it came (`B062`'s V7 kept) | The person still sees the server's own words, as today | A sealed result type (`parsed` / `unparsed`): more code for one screen |
| V6 | **The words take `(DateTime when, DateTime now)` and say the local calendar day of `when` whatever its zone** | `B062` named this fold. A parsed `…Z` stamp is a UTC `DateTime`; today it goes through millis and comes back local, so the words must take over that step or a date near midnight shifts a day | Getters answer `.toLocal()` and the words trust them: the same result, but the words break for any UTC caller |
| V7 | **`relative_time.dart` moves to `mobile/lib/shared/`** (its test to `mobile/test/shared/`) | Every caller's import changes in this task anyway. `auth`'s only edge to `editor` is this file; it goes. `shared` stays a slice that reaches nothing. `B062`'s V6 named this as the later fold | Leave it in `editor`: no slice record changes, and `auth` and `sync` keep reaching into the editor for a word function |
| V8 | **The sync clock and the countdown read the getters too** | Then no file above `lib/core` turns a core number into a time; their behaviour is unchanged | Leave the clock on `int`: it compares instants and says no words, but two of the five sites stay |
| V9 | **Presence checks stay on the raw field** (`note.trashedAt != null`, `status.lastSyncedAt == null`) | They ask "is there one", not "when"; six lines in `sync` and the editor would change for nothing | Route them through the getters too |
| V10 | **`B221` stays separate** | This task changes no visible word; `B221` changes what a person reads and has two product questions open (Keep's cut-off, the sync headline) | Merge: one pass over the same call sites, but a refactor then waits on product answers |
| V11 | **The rule is recorded on `mobile/doc/slices/core/core.md`**, with a trap heading for the three units, and no grep gate in `doc/toolbox.md` | The page of the seam is where a screen writer looks; the trap reaches `cairn context` for the file | A gate line like the one-file rule for `package:keepclone_core` |

What the person sees change: nothing.

## Analysis

### The task's claim, against the tree (main, 6ee846ce)

```yaml
claimed (f91e505): three files in mobile/lib/sync read PlatformInt64 raw
true now:
  - the three files still read raw, at new lines, and two more fields
    arrived: Schedule.nextTrashDueAt (the clock) and Status.lastStallAt
    (the "Tried …" line)
  - "nothing in mobile/lib reads updatedAt yet" is stale: F141 reads
    Note.updatedAt and Note.trashedAt, in seconds, for the more sheet
  - B062 added a fourth shape: the server's text, parsed in auth
the reason is void:
  ADR-0038: "Flutter web and Flutter Linux are dropped"; the
  browser's client is F099, React over the core in a worker.
  mobile/CLAUDE.md: "This tree is Android only."
  PlatformInt64 is a Dart int on every target mobile/ builds.
```

### Every place a core time becomes a time or words

```yaml
mobile/lib/notes/editor/relative_time.dart:
  :13-14  relativeTime(int millis, now): DateTime.fromMillisecondsSinceEpoch
  :38-39  relativeTimeOrDate(int millis, now): the same, then
          relativeTime(millis) under a week; month/day/year of the
          local `when` from a week on
mobile/lib/sync/sync_words.dart:          Status, millis, raw int
  :64-66   lastSyncedFor        lastSyncedAt -> relativeTime
  :117-122 inboundImpact        lastSyncedAt -> relativeTime
  :147-151 picturesFailedFor    lastStallAt  -> relativeTime
  :381-386 _staleSentence       lastSyncedAt -> relativeTime (through
                                sentenceFor; also the indicator's
                                tooltip, sync_status_action.dart:46)
  :346     presence only        lastSyncedAt == null
mobile/lib/sync/sync_clock.dart:          Schedule, millis
  :112     _fired: Map<DueWork, int>
  :244-255 _earliestOn: four instants compared as int
  :266     _fired[due.what] = due.millis
  :318-324 _Due(millis); `at` = DateTime.fromMillisecondsSinceEpoch
mobile/lib/sync/sync_screen.dart:         Schedule, millis
  :270     _NextPass keeps nextPassAt in `int? _at`
  :279-281 DateTime.fromMillisecondsSinceEpoch(at) - now -> "Next sync in Ns"
mobile/lib/notes/editor/:                 Note, SECONDS
  note_editor_screen.dart:937             reads updatedAt, trashedAt
  widgets/editor_bottom_bar.dart:8        NoteStamps = ({int? updatedAt,
                                          int? trashedAt})
  widgets/editor_bottom_bar.dart:220-222  `seconds * 1000` -> relativeTime
mobile/lib/auth/devices_screen.dart:      Device, ApiKey, server text
  :401-405 _said: DateTime.tryParse -> millisecondsSinceEpoch ->
           relativeTimeOrDate; unparsed text shown as it came
  :342     device.lastSeenAt; :373 apiKey.createdAt; :372,378 lastUsedAt
  :392-400 doc comment names T042 as where the parse would move
presence only, no conversion:
  open_note_editor.dart:1074,1186; copy_review_screen.dart:215,432,467,473
not a time, out of scope:
  QuarantinedRow.seq, Failure.outOfRange(value, least, most) — no reader
  Reply.trashWindow(days) — an int of days, read by core_notes.dart:64
  trash_view.dart — says the window's days, no per-note date
lib/core today: reads no time field; core_sync.dart hands Status and
  Schedule through unchanged
```

### Where the conversion goes, and the slices

```yaml
core (lib/core): the getters. It already owns the generated values'
  re-export and every extension over the seam; may_depend_on [] stays.
shared (lib/shared): the words. It "owns how a shared sentence is
  spelled" and reaches nothing; the words take DateTime and name no
  core type, so may_depend_on [] stays. The conversion cannot go here:
  it names Status, Note, Device, which are the core's.
slice records after the move:
  shared/meta.yml:   unchanged (owns lib/shared/**)
  shared/shared.md:  the relative_time.dart row
  auth/meta.yml:     the edge to editor goes (relative_time.dart was its
                     one port); auth.md says so
  sync/meta.yml:     editor's port keeps note_editor_screen.dart only;
                     the shared edge's why gains the time words; sync.md
  editor/editor.md:  the relative_time.dart row and the auth/sync lines
                     at :93-97 go
  core/core.md:      the core_times.dart row, the section, the trap
```

### How T042 relates to B221

```yaml
T042: one conversion. Each core time reaches a screen as a DateTime;
      the words take a DateTime. No visible change.
B221: one wording rule. Every surface says relativeTimeOrDate; open
      product questions (Keep's cut-off, the sync headline).
order: T042 first makes B221 a change of which function each call site
       names. B221 written before T042 edits the same lines.
merge: no (V10).
```

## Implementation Strategy

1. **The getters.** `mobile/lib/core/core_times.dart`, importing
   `core_bindings.dart`: `extension StatusTimes on Status`,
   `ScheduleTimes on Schedule`, `NoteTimes on Note`,
   `DeviceTimes on Device`, `ApiKeyTimes on ApiKey`. Each getter
   answers `DateTime?`: null where the field is absent, and for a
   server stamp also where it does not parse. Millis and seconds go
   through `DateTime.fromMillisecondsSinceEpoch`; text through
   `DateTime.tryParse`. The file's doc names the three units and why
   they are decided here.
2. **The words.** Move `relative_time.dart` to `mobile/lib/shared/`.
   Both functions take `(DateTime when, DateTime now)`;
   `relativeTimeOrDate` reads month, day and year from `when` in local
   time. Words, cut-offs and the future-is-"just now" rule are
   unchanged. The doc comment's list of callers stays true.
3. **The call sites.** `sync_words.dart` reads `lastSyncedTime` and
   `lastStallTime`; the clock holds `DateTime` in `_Due` and `_fired`;
   `_NextPass` holds a `DateTime?`; `NoteStamps` carries `DateTime?`s
   read through `updatedTime` and `trashedTime`, and the `* 1000`
   goes; `devices_screen.dart`'s `_said` takes the getter's answer and
   the raw stamp for the unparsed case, and its doc comment loses the
   `T042` sentence.
4. **The records.** The slice pages and `meta.yml`s as in Analysis;
   `mobile/doc/architecture/editor.md:1136` stops saying "read raw".

Rejected on the way: a `CoreTime` value class (a second model of
what `DateTime` already is); converting in `core_sync.dart` and
handing screens a shell `Status` (the converter layer `core_bindings`
forbids); a `.toInt()` for a web build (no Flutter web target exists).

## Files to Modify

```yaml
mobile/lib/core/core_times.dart:              new; the twelve getters
mobile/test/core/core_times_test.dart:        new; each field's unit
mobile/lib/notes/editor/relative_time.dart ->
  mobile/lib/shared/relative_time.dart:       moved; DateTime parameters
mobile/test/notes/editor/relative_time_test.dart ->
  mobile/test/shared/relative_time_test.dart: moved; DateTime arguments,
                                              the zone claim
mobile/lib/sync/sync_words.dart:              :66,122,151,386 read getters
mobile/lib/sync/sync_clock.dart:              _fired, _earliestOn, _Due
mobile/lib/sync/sync_screen.dart:             _NextPass
mobile/lib/notes/editor/widgets/editor_bottom_bar.dart: NoteStamps,
                                              _heading, the import
mobile/lib/notes/editor/note_editor_screen.dart: _readStamps
mobile/lib/auth/devices_screen.dart:          _said, its callers, import,
                                              doc comment
mobile/doc/slices/core/core.md:               row, section, trap
mobile/doc/slices/shared/shared.md:           row
mobile/doc/slices/editor/editor.md:           :22 row, :93-97
mobile/doc/slices/auth/meta.yml, auth.md:     the editor edge goes (:54)
mobile/doc/slices/sync/meta.yml, sync.md:     editor port, shared why (:72)
mobile/doc/architecture/editor.md:            :1136, "read raw"
tests whose words must not move (read, change only an import if any):
  mobile/test/sync/sync_words_test.dart, sync_clock_test.dart,
  sync_screen_test.dart, auth/devices_screen_test.dart,
  notes/editor/note_editor_screen_test.dart
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Write `core_times_test.dart`'s claims first: a Note stamp of N
   seconds is the instant N seconds after the epoch; a Status or
   Schedule stamp of N millis is N millis after it; a server stamp
   with six fraction digits and `Z` parses to its instant; an
   unparseable stamp and an absent field answer null.
3. Add `core_times.dart`.
4. Move `relative_time.dart` and its test; change both signatures; add
   the claim that a UTC `when` near midnight is said as its local day.
5. Move each call site onto the getters; drop the `* 1000`.
6. The devices screen: the getter's answer, the raw text when null.
7. Slice records and pages; `editor.md:1136`.
8. `grep -rnE 'fromMillisecondsSinceEpoch|fromMicrosecondsSinceEpoch|DateTime\.(try)?[pP]arse|\* 1000' mobile/lib`
   and `grep -rn 'T042' mobile/` and record what each finds.
9. The product checks.

## Boundaries

- **Do not touch `mobile/packages/keepclone_core/`.** It is the
  core's generated half; `T031` and `T035` regenerate it.
- **No word a person reads changes.** Not the cut-offs, not "just
  now" for a future time, not the devices screen's week rule. That is
  `B221`'s, and every existing test asserting a sentence stays
  unchanged and green.
- **No new type between the screens and the generated values.** No
  shell `Status`, no `CoreTime` class; getters only.
- **`shared` gains no edge.** `relative_time.dart` imports nothing
  from `lib/core` or any feature slice.
- **The clock's firing rule is unchanged**: per kind, an instant not
  later than the last fired is skipped (`mobile/doc/architecture/sync.md`,
  "The schedule is instants, not a period").
- **`_NextPass` keeps its one-shot re-read every second**; no
  `Timer.periodic` (the same trap).
- **Presence checks stay as they are** (V9).
- **No `intl`, no new dependency.**

## Definition of done

Product checks:

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn arch check
```

Assumptions about the tree, to check before the first edit:

- `relativeTime` and `relativeTimeOrDate` are called only from
  `sync_words.dart`, `editor_bottom_bar.dart`, `devices_screen.dart`
  and their own test.
- `fromMillisecondsSinceEpoch` appears in `mobile/lib` only in
  `relative_time.dart`, `sync_clock.dart` and `sync_screen.dart`;
  `DateTime.tryParse` only in `devices_screen.dart`.
- No file in `mobile/lib/core` reads a time field.
- `auth`'s only port into `editor` is `relative_time.dart`; `sync`'s
  are `note_editor_screen.dart` and `relative_time.dart`.
- Tests build `Status`, `Schedule` and `Note` with plain `int`s
  (`test/sync/status_fixture.dart`, `test/notes/editor/note_fixture.dart`),
  and keep doing so.
- The generated field names and units are as in the description's
  Context; `T035` lands no field change.

## Shared with tasks in flight

```yaml
T031 (in-progress; core): edits mobile/doc/architecture.md:21 and the
  generated package. T042 touches neither; it edits files under
  mobile/doc/architecture/ and mobile/doc/slices/ that T031 does not.
T035 (core): regenerates mobile/packages/keepclone_core — doc comments
  only, no field change. T042 reads the package, never writes it.
B221 (backlog, no milestone): the same call sites and relative_time.dart.
  After T042 its Context paths (relative_time.dart's place, the int
  millis signature) are stale; it should follow T042.
B167, D043 (backlog): bound to sync_clock.dart; neither in flight.
```

## Risks

- **A date shifts by a day.** A parsed `…Z` stamp is a UTC
  `DateTime`; if the words read its month and day without going local,
  a time near midnight is said on the wrong date. Shown by the zone
  claim in step 4 failing on a host east or west of UTC.
- **The clock fires twice or goes quiet.** `DateTime` has no `<=`; an
  `isAfter` turned the wrong way re-fires an instant or skips a new
  one. Shown by `sync_clock_test.dart`'s existing claims.
- **A seconds field read as millis.** The exact bug this removes, made
  once in the getter. Shown by the Note claim in step 2.
- **`cairn arch check` reports the auth edge.** A declared edge with
  no import may or may not be a finding; removing it is the plan
  either way, and the check says which.
