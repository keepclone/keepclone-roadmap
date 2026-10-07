# Plan — B148: the badge over work no row holds

Read at main 4f4693cf (U018 landed as 0881419). Mobile only under the
recommendation; one ADR-0032 revision, which is the maintainer's and
was held for the maintainer and is answered: **A, 2026-10-06**, the
revision as drafted below, the badge grey (D3).

## The fork (answered 2026-10-06: A)

ADR-0032's 2026-09-26 entry says the flag feeds "nothing ... of the
badge, which goes on counting rows", and §1 says "the count on the
badge where rows are queued". Any mark over an unsealed edit reverses
that sentence, so every option but D is a revision, and the options
differ in what the person sees. The maintainer picks from the table.

### What the person sees, per status

The glyph and the headline are the same under every option (U018 and
health first decide them); only the badge column moves. `•` is a
Material 3 small badge (a dot, no number), `n` the count of queued
rows, `—` no badge.

```text
status the core produces           glyph              headline = tooltip             today  A    A2   C
---------------------------------  -----------------  -----------------------------  -----  ---  ---  ---
before the first read              cloud (plain)      "Sync status" (name only)      —      —    —    —
online, idle, nothing owed         cloud ✓            Everything is synced           —      —    —    —
online, idle, edit typed < 5 s     cloud ↑ still      Changes waiting to be sent     —      •    —    —
online, idle, picture owed only    cloud ↑ still      Changes waiting to be sent     —      •    —    —
online, uploading                  cloud ↑ pulsing    Uploading your changes to ...  n/—    n/•  n/—  n/—
online, idle, rows queued (n)      cloud ↑ still      n changes waiting to be sent   n      n    n    n
OFFLINE, in front, edit typed      cloud-off, grey    Offline. Your changes are      —      •    •    n*
                                                      saved on this device.
offline, nothing owed              cloud-off, grey    (the same sentence)            —      —    —    —
offline, app left and back         cloud-off, grey    (the same sentence)            n      n    n    n
  (the exit flush sealed the rows)
offline, picture owed only         cloud-off, grey    (the same sentence)            —      •    •    —
offline > 24 h / > 7 days          cloud-off amber /  Not synced since ... Check     as the offline rows above
                                   red                the connection and sync again.
last sync failed, rows sealed      cloud-off          The last sync failed. Trying   n      n    n    n
  (the push answered 5xx)                             again shortly.
last sync failed before sealing    cloud-off          (the same)                     —      •    •    n*
account full                       sync_problem, red  Your account is out of         n      n    n    n
  (rows sealed, held by the gate)                     storage.
update required, edit unsealed     sync_problem, red  This app is too old to sync    —      •    •    n*
                                                      some records. Update it.
a record set aside (held row)      sync_problem       remedy sentence                n      n    n    n
signed out                         the account closes; no presence, the action draws nothing
n* = after the next pass that ends before its push, not at the keystroke
"update required" and "failed before sealing" are drawn for a pass that
stops before step 6 of sync-loop.md; one that seals first is the n row
```

```text
SC  the list's app bar, offline, app kept in front, one note typed into

  today            A / A2           C (after the next pass)   old client (5 s)
  ☁̸                ☁̸•               ☁̸ 1                       ☁̸ 1
  no badge         dot, no number   the count of rows         the count of rows
  leave the app and come back: every option shows ☁̸ n (the exit flush sealed)
```

### The options

- **(A) The badge shows while `has_undelivered_work` is set; a number
  when rows are queued, a dot when none is.** One predicate for the
  badge, the same the glyph reads since U018 (U018's D2: two
  predicates for one fact is how a glyph and its line drift). Offline
  in front, the dot appears at the first keystroke, sooner than the
  old client's 5 s. Online it mirrors the old client too: its badge
  showed "1" between the debounce and the push; here a dot shows for
  up to a cadence. Costs: an owed picture wears the dot (the glyph
  already carries that cost, r2026-09-26); online the dot stands
  beside an arrow saying the same; offline the dot turns into a number
  when the person leaves the app and returns, since the rows are then
  sealed; no number where the old client had one. Mobile only, no
  bindings change.
- **(A2) The same dot, only where health is not healthy.** The badge
  says what the glyph cannot: online the arrow already says it, so no
  dot there. Costs: the badge reads health and the flag, two
  predicates for one fact, and a picture owed online gets no dot while
  offline it does. Mobile only.
- **(C) The core seals on a pass that ends before its push, as the
  exit flush already does** ("seal every owed edit as a delta and keep
  it queued"). The old client's number comes back, and the badge stays
  on `queued` with ADR-0032 unrevised on the badge. Costs: a change to
  the engine's pass (`doc/architecture/sync-loop.md`, step 6 and the
  exit-flush table): every offline pass past a cadence seals a delta
  per edited note, so a long offline session stores and later pushes a
  delta per quiet period instead of what one pass would seal on
  reconnect; the number appears at the next pass, not the keystroke;
  core, `cargo ndk` for the APK, and a sync-loop decision the
  maintainer owns. Out of proportion for a badge.
- **(D) No mark.** The tooltip, the semantics value and the sync
  screen's outbound line ("Changes made here have not reached the
  server yet.") already say it; Google Keep, the reference, shows no
  count of unsent edits anywhere. Costs: the goal's "as the old client
  did" is dropped, and offline the badge still appears only after the
  app has been left. B148 would be cancelled.

A count from a new core field is not offered: ADR-0032 rejected "A
count of the edits not sealed yet" on 2026-09-26, and U018 argued it.

**Recommendation: (A).** From the person's side the question offline
is "did what I just typed go anywhere?"; the crossed-out cloud says
sync is not happening and nothing about what waits, and its sentence
is the same with nothing typed. A dot at the first keystroke answers
it where they look, with no number the core cannot give. One rule —
the badge marks work owed, and counts it where rows hold it — reads
the same field the glyph does, so the two cannot drift, and the
picture cost is the one U018 already accepted.

## Decisions (defaults under A; each open to veto)

```yaml
D1 the mark: Material 3's small Badge — `Badge(label: null)` with
  isLabelVisible true — a 6 dp dot; no new widget, no text
D2 predicate: isLabelVisible reads status.hasUndeliveredWork alone;
  label is the count when queued > 0, else null. "queued > 0 ||
  flag" rejected: the core sets the flag whenever a row is queued
  (account.rs:648-650), and the fixture follows (status_fixture.dart)
D3 colour: grey — a scheme token such as onSurfaceVariant, for the
  dot and the number alike, so they read as one mark. The maintainer's
  reason (2026-10-06): the badge is an indicator a person looks up
  ("is anything unsent? can I close the app?"), not a call for
  attention; red says "look here". A lead with a better reason for
  another colour may choose it and say why in the result
D4 semantics: unchanged. The dot adds no text to the tree; the
  sentence on the semantics value already says what waits online, and
  offline says the changes are saved on this device
D5 every health: the badge ignores health, as A says; blocked and
  broken states draw it the same way
D6 ADR-0032: a Revisions entry, §1's badge clause, the table's note,
  `revised:`, one `alternatives:` entry (the badge on rows alone);
  the 2026-09-26 entry is not edited, the new one names what it
  reverses. Drafted below; OPEN TO VETO
D7 the trap "An edit typed offline is in no row" keeps its heading and
  binds; its badge sentence is rewritten to the rule
```

## Analysis (4f4693cf)

```yaml
mobile/lib/sync/widgets/sync_status_action.dart:
  47-49   Badge(isLabelVisible: queued > 0, label: Text(queued))
  73-90   _glyphFor: health first; healthy idle reads the flag (U018);
          blocked -> cloud_off_outlined whatever is owed
mobile/lib/sync/sync_words.dart:
  271-277 _blockedSentence: offline -> "Offline. Your changes are saved
          on this device." with or without anything owed
  78-84   outboundImpact: rows, then the flag (B138); not touched
mobile/test/sync/sync_status_action_test.dart:
  46-53   "an edit not sealed yet shows the arrow, with no number":
          asserts isLabelVisible false — U018's D4, which A reverses;
          the test keeps its "no number" claim and loses the hidden one
  138-147 "the badge counts what is queued, and hides at nothing"
mobile/test/sync/status_fixture.dart: flag derived from queued and
  owed pictures unless set; set with neither = the unsealed edit.
  No change
core (not touched):
  keepclone-sync/src/engine.rs owes_edits: records_owing, any record
    with a due time, i.e. from the first keystroke
  keepclone-core/src/application.rs: every writing command restates
    the status, so the first keystroke raises StatusChanged
  tests/application_sync.rs an_edit_typed_offline_is_in_no_row_and_
    is_still_owed: offline, Unreachable pass, queued 0, flag set,
    cleared by the pass that completes -> the core's half, no new test
frontend (read only): sync_status_icon.dart:58-60 the badge on
  pendingChanges; snapshot_queue.dart the 5 s debounce, online or not
ADR-0032: binds status.rs, mobile/lib/sync/**, sync.md; nothing
  depends on it (U018's graph)
```

## Implementation Strategy

One predicate: the badge's visibility reads the flag; its label is the
row count or nothing. The glyph, the sentence and health are left
alone. The ADR and `sync.md` change in the same pass.

Rejected on the way: a new widget for the dot (Material's small badge
is it); a count from the core (ADR-0032's alternative); the flag in
health or loudness (offline is already blocked, and the dot is not a
fault); a second sentence for offline-with-edits (the headline is not
this task's, and D013 reads ADR-0032's costs on this shell).

## Files to Modify

```yaml
mobile/lib/sync/widgets/sync_status_action.dart: the Badge on the flag
  (D1, D2), a comment saying why the flag and not the rows, and the
  class doc's line on the badge if it names one
mobile/test/sync/sync_status_action_test.dart: the claims below; the
  46-53 test keeps "no number" and drops "hidden"
mobile/doc/architecture/sync.md: the trap's badge sentence (472-473),
  the picture section's "It is not on the badge" (508)
doc/adr/0032-what-the-app-says-about-sync.md: as drafted below
```

## Task Checklist

1. Baseline: format, analyze, test; record the counts and the greps.
2. Tests first, each seen failing at the base.
3. The Badge on the flag.
4. ADR-0032 edits; `cairn adr check`.
5. `sync.md`: the trap and the picture section.
6. Format, analyze, test, `cairn context`, the greps below.
7. Result: the emulator steps, the proposed commit message.

## Tests (claims; the executor designs them)

```yaml
sync_status_action:
  - offline (blocked, isOffline, queued 0, flag set): the crossed-out
    cloud and a badge with no number
  - healthy idle, flag set, queued 0: a badge with no number (the
    46-53 test, reversed on visibility only)
  - a picture owed alone: a badge with no number
  - the flag clear: no badge, whatever the health
  - queued 3: "3", as today (the existing 138-147 test)
  - broken, account full, queued 2: "2"
each new or changed claim fails at the base; no fixture change; no
core test
```

## Pages and records

**ADR-0032** (drafted for the maintainer; the date is the day it is
written):

- `revised:` gains the date.
- §1, "and the count on the badge where rows are queued" becomes "and
  the badge, which marks it and counts it where rows are queued".
- Under the table, the "Work owed" sentence gains: "The badge is shown
  while work is owed, with the number of queued rows where there are
  any and no number where none is."
- `alternatives:` gains:

```yaml
- name: The badge on queued rows alone
  rejected_because: >-
    Offline, with the app in front, no pass seals, so rows alone leave
    the badge empty over every edit made there and fill it only once
    the app has been left: the same edits counted or not by whether
    the person went away.
```

- Revisions entry:

```text
- **<date>** — The badge marks work owed, and counts it where rows
  hold it (task `B148`).

  Offline, with the app in front, a pass that cannot reach the server
  seals nothing, so an edit typed there is in no row and `queued`
  stays 0. The badge counted rows, so it stayed empty over those edits
  under the crossed-out cloud, which says sync is not happening and
  nothing of what waits; only the flush on leaving the foreground
  sealed them and let a number appear.

  So the badge is shown while `has_undelivered_work` is set: with the
  number of queued rows where there are any, and with no number where
  none is. The flag feeds the badge too; it still feeds nothing of
  health or of the ladder in §2. No number is said for what no row
  holds, for the reason the 2026-09-26 entry gives.

  **What it reverses.** The 2026-09-26 entry left the badge on rows.
  The flag cannot tell an edit from a picture, so a picture on its way
  wears the mark too, as it already keeps the glyph off the check.
  Online the mark stands beside the arrow for up to a cadence after
  typing, saying the same thing twice; one rule for every health is
  the price of the mark saying it where the glyph cannot.
```

**mobile/doc/architecture/sync.md.** The trap "An edit typed offline
is in no row": "**The badge reads `queued` alone**: it is a count, and
the flag has none to give." becomes the rule — the badge reads the
flag, with the row count as its label where rows are queued and no
label otherwise, the revision named. "A picture not uploaded yet…":
"It is not on the badge, which counts rows" becomes: on the badge as
a mark with no number, through the flag. No history narration. Not
edited: core's `application-api.md` (the status does not move),
ADR-0037, `frontend/`, ADR-0032's `binds:` and earlier entries.

## Emulator steps (next APK batch; main's `.so` serves, no cargo)

1. Install the branch's APK, sign in, online; let the list settle: the
   cloud with a check, no badge.
2. `adb shell svc wifi disable` and `adb shell svc data disable`; wait
   for a pass: the crossed-out cloud, no badge.
3. Open a note, type one character, back to the list — without leaving
   the app: the crossed-out cloud with a dot, no number. Screenshot.
4. Home, then back into the app: the crossed-out cloud with "1" (the
   exit flush sealed it). Screenshot.
5. Network back on; wait for or tap *Sync now*: the pulse, then the
   check and no badge.
6. Online, type into a note, back: the arrow with a dot, still; after
   the next pass the check and no badge.

## Boundaries

- No core change: no field, no message, no bindings; `core/`,
  `mobile/lib/core/`, `mobile/packages/` untouched.
- The glyph (`_glyphFor`), the colour (`_colourFor`, `loudness`), the
  pulse (`_WhileWorking`) and every sentence in `sync_words.dart` —
  `_blockedSentence`'s offline sentence included — are not changed.
- Health first stays: health, loudness, remedy and severity never read
  the flag.
- The badge's colour is D3's grey, set on the Badge itself; no theme
  change.
- `frontend/` read only; ADR-0032's `binds:`/`detail:` and its earlier
  Revisions entries not edited.
- `sync.md`'s other sections.

## Definition of done

```sh
cd mobile && fvm dart format .     # no files changed after
cd mobile && fvm flutter analyze   # No issues found
cd mobile && fvm flutter test      # all green
cairn adr check                    # clean
cairn context mobile/lib/sync/widgets/sync_status_action.dart
                                   # lists "An edit typed offline is in no row"
grep -n "isLabelVisible: (status?.queued ?? 0) > 0" mobile/lib/sync/widgets/sync_status_action.dart
                                   # nothing
grep -n "isLabelVisible: status?.hasUndeliveredWork" mobile/lib/sync/widgets/sync_status_action.dart
                                   # one hit (or the executor's equivalent
                                   #  spelling, named in the result)
grep -n "The badge reads \`queued\` alone" mobile/doc/architecture/sync.md
                                   # nothing
grep -n "It is not on the badge" mobile/doc/architecture/sync.md
                                   # nothing
grep -n "task \`B148\`" doc/adr/0032-what-the-app-says-about-sync.md
                                   # one hit: the Revisions entry
git diff --stat <base> -- core frontend mobile/lib/core mobile/packages
                                   # empty
```

## Risks

- **A dot that never leaves**: a pending blob no note names keeps the
  flag set (U018's first risk; its emulator step 7). The dot would
  stand with the arrow; step 6 and a long idle look show it.
- **The dot turns into a number on return**: offline, leaving the app
  seals the rows, so "•" becomes "n". Intended under A (the number
  counts rows); the device batch confirms it reads as progress, not a
  jump.
- **Grey too faint to see** (D3): a grey dot over a grey crossed-out
  cloud. The screenshot in step 3 shows whether it stands out from the
  glyph; if not, the result says so and proposes a token.
- **A test outside the claims going red**: a test asserting no badge
  over a status the fixture derives as owed. The 46-53 test is the one
  known at 4f4693cf.
