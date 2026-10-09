# T042 result

## Commit

Committed on `refactor/T042-convert-core-timestamps-in-one-place` as
`9a91db2d`, cut from `6ee846ce`:

```text
refactor(mobile): read every core time as a DateTime, in one file

The core answers times in three units: Unix millis on the status and
schedule, Unix seconds on a note, and the server's text on a device or
a key. Five places in lib turned one into a time themselves, and the
more sheet multiplied by 1000 by hand, so a note's stamp read the way
the sync words read theirs would say "Edited 20,000 days ago".

lib/core/core_times.dart now holds one getter per field. The time
words take a DateTime, say the local calendar day whatever zone it came
in, and move to shared, so auth no longer reaches into the editor. No
word on screen changes.

Closes T042
```

Steps the lead's brief took over from `task-execute`:

- status changes: the lead ran `roady task start T042` and runs
  `roady task review`; nothing was committed in the store.
- the commit: made on the task branch, with the lead's permission,
  instead of proposed.
- escalation: to the lead, not the maintainer. Nothing was escalated.

## Summary

`mobile/lib/core/core_times.dart` holds five extensions (`StatusTimes`,
`ScheduleTimes`, `NoteTimes`, `DeviceTimes`, `ApiKeyTimes`) with one
getter per time field, twelve in all, each answering `DateTime?`. The
time words moved to `mobile/lib/shared/relative_time.dart` and take
`(DateTime when, DateTime now)`; `relativeTimeOrDate` takes the local
calendar day of `when` itself. Every call site reads the getters:
the sync words, the sync clock, the countdown, the more sheet and the
devices screen. Presence checks stay on the raw field (V9). Where to
look: `core_times.dart`, the clock's two comparisons, and `_said` on
the devices screen.

## Acceptance Criteria

| Criterion | Evidence |
|---|---|
| One file in lib/core turns each of the twelve fields into a DateTime; nothing else in lib does | `grep -rnE 'fromMillisecondsSinceEpoch\|fromMicrosecondsSinceEpoch\|DateTime\.(try)?[pP]arse\|\* 1000' mobile/lib`: 3 hits, all in `core_times.dart`. On `6ee846ce` the same grep finds 6, in relative_time.dart, sync_clock.dart, sync_screen.dart, devices_screen.dart and editor_bottom_bar.dart. `grep -rn 'millisecondsSinceEpoch' mobile/lib` outside core_times.dart: none (base: devices_screen.dart:404). The twelve getters are in the file, one per field. |
| A server stamp that does not parse still shows as the server's text | `_said(when, stamp, now)` answers `stamp` when the getter is null; `core_times_test.dart` "a stamp that does not parse answers null"; `devices_screen_test.dart` passes unchanged. |
| Every sentence that says a time reads as today | No test that spells a time changed: `git diff -M 6ee846ce --stat -- mobile/test` lists only the moved `relative_time_test.dart` (its two helpers now hand a DateTime instead of millis; every assertion unchanged, three added) and the new `core_times_test.dart`. sync_words, sync_clock, sync_screen, devices_screen and note_editor_screen tests all pass in the full run. |
| Tests show each field's unit, and the local calendar day whatever the zone | `test/core/core_times_test.dart`: millis on Status and all four Schedule instants, seconds on Note (a first run with a wrong epoch constant showed a seconds field read wrong fails it: 2032 against 2031), six-digit `…Z` server text, unparsed and absent answer null. `test/shared/relative_time_test.dart` "a date is the local calendar day, whatever zone it came in": three UTC instants near local midnight. With `.toLocal()` removed, this host (Europe/Berlin) fails two (`Expected: 'May 10' Actual: 'May 9'`; `Expected: 'Jan 1' Actual: 'Dec 31, 2030'`), and `TZ=America/New_York` fails the third (`Expected: 'May 9' Actual: 'May 10'`); restored, all pass under Berlin, New York and UTC. |
| analyze clean, test green, arch check clean | See Tests. |
| mobile/doc says where the conversion lives, why one place, three units | `mobile/doc/slices/core/core.md`: the `core_times.dart` row and the section "The core answers times in three units, and one file reads them", a trap bound to core_times.dart and the eight files that read core times; `cairn context mobile/lib/sync/sync_words.dart` now lists it. |

## Changes

```yaml
mobile/lib/core/core_times.dart:     new; the twelve getters and why
mobile/lib/shared/relative_time.dart: moved from notes/editor; DateTime
                                     parameters; the local day taken here
mobile/lib/sync/sync_words.dart:     lastSyncedTime, lastStallTime
mobile/lib/sync/sync_clock.dart:     _fired and _Due hold DateTime;
                                     isAfter/isBefore for <= and <
mobile/lib/sync/sync_screen.dart:    _NextPass holds DateTime?; still a
                                     one-shot timer each second
mobile/lib/notes/editor/widgets/editor_bottom_bar.dart:
                                     NoteStamps = DateTime? updatedTime,
                                     trashedTime; the `* 1000` is gone
mobile/lib/notes/editor/note_editor_screen.dart: _readStamps via getters
mobile/lib/auth/devices_screen.dart: _said takes the getter's answer and
                                     the raw stamp; no parse; no editor
                                     import
mobile/test/core/core_times_test.dart: new; each field's unit
mobile/test/shared/relative_time_test.dart: moved; DateTime arguments,
                                     the zone claims
mobile/doc/slices/core/core.md:      row, section, trap
mobile/doc/slices/shared/shared.md:  row; why the words take a DateTime
mobile/doc/slices/editor/editor.md:  row and the auth/sync time lines gone
mobile/doc/slices/auth/meta.yml, auth.md: editor edge gone; the words
                                     named under the shared edge
mobile/doc/slices/sync/meta.yml, sync.md: editor port is
                                     note_editor_screen.dart alone; the
                                     words named under the shared edge
mobile/doc/architecture/editor.md:   the more sheet's stamps read through
                                     the getters, not raw
```

## Tests

```text
cd mobile && fvm dart format .     Formatted 237 files (0 changed)
cd mobile && fvm flutter analyze   No issues found!
cd mobile && fvm flutter test      01:17 +2043: All tests passed!
cairn arch check                   no findings
```

By hand: the zone claim under three zones, as above. No device check:
the plan names none and no word on screen changes.

## Documentation

Updated as listed under Changes. Left alone:
`mobile/doc/architecture/sync.md` ("each Unix millis or absent", about
what the core answers, still true) and `mobile/doc/architecture.md`
(T031 edits it).

## Follow-up

- `B221` (backlog) names `lib/notes/editor/relative_time.dart` and the
  `int` millis signature in its Context; both are now stale. The plan
  already says B221 follows T042.

Noticed:

- `Status.lastSyncedAt`'s doc comment in the generated package names no
  unit, where every other time field does; millis comes from
  application-api.md and the clock. It is the core's doc, outside this
  task.

Tip after round 1: `6aaa2ebd` (a second commit: two doc sentences, no code change).

# Noticed
- Status.lastSyncedAt's doc comment in the generated core names no unit where every other time field does (executor, nit; the core's doc).
