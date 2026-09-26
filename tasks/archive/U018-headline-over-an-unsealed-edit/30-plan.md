# Plan — U018: the headline, the tooltip and the glyph read the flag

Read at main d4517683 (the shell's lines are unchanged since
2ad2b39b). Mobile only; one ADR revision; no core change.

## Decisions (defaults taken; each open to veto at the gate)

```yaml
D1 wording:  # OPEN TO VETO — the maintainer has not seen the words
  default: "Changes waiting to be sent" — the counted sentence ("n
    changes waiting to be sent") without its number, so unsealed and
    queued read as the one state they are to the person; plural with no
    number, as B138's line already is
  B: "Your changes are waiting to be sent" — warmer, matches "Uploading
    your changes…" and "Your changes are saved on this device."; longer
    tooltip, no longer the counted sentence's twin
  C: "Changes not sent yet" — terse; reads as a fault on a calm icon
  D: "Saving your changes" — Keep's verb; rejected: names an activity
    that is not running (section 4), r2's defect turned round
D2 glyph: idle and hasUndeliveredWork -> cloud_upload_outlined, the flag
  alone. The core sets it whenever queued > 0 (core account.rs:343-347)
  and the fixture follows (status_fixture.dart:48-49); B138 read the
  flag alone in outboundImpact. "queued > 0 || flag" rejected: two
  predicates for one fact is how a glyph and its line drift
D3 no pulse: the arrow stands still while idle; the pulse stays the
  activity's (section 5; sync_status_action.dart:80-82)
D4 badge: untouched, queued (B148 argues its mark against this revision)
D5 order: downloading, uploading, queued 1, queued n, the flag, then
  "Everything is synced" / "Nothing is waiting to sync" — the flag
  before both settled arms, the never-synced one too
D6 ADR-0032: Revisions entry, table row, one "Cost accepted" bullet,
  revised: + 2026-09-26, two alternatives: entries (OPEN TO VETO); no
  new rationale claim, the entry rests on r2. Earlier entries are dated
  reasoning and are not edited; the new one names what it reverses
D7 the trap keeps its heading; binds: gains sync_status_action.dart
```

```text
SC  the list's icon and the sync screen, online, healthy, idle (D1 wording)

 healthy idle              unsealed edit / picture owed   rows queued (2)
 icon: cloud ✓ still       icon: cloud ↑ still            icon: cloud ↑ still, badge 2
 tip:  Everything is       tip:  Changes waiting to be    tip:  2 changes waiting to
       synced                    sent                           be sent
 ┌───────────────────────┐ ┌───────────────────────────┐ ┌──────────────────────────┐
 │Everything is synced   │ │Changes waiting to be sent │ │2 changes waiting to be   │
 │Last synced just now   │ │Last synced just now       │ │sent                      │
 │                       │ │                           │ │Last synced just now      │
 │Nothing is waiting to  │ │Changes made here have not │ │                          │
 │go out.                │ │reached the server yet.    │ │2 changes made here have  │
 │Next sync in 3s [Sync  │ │Next sync in 3s [Sync now] │ │not reached the server    │
 │                  now] │ │(picture owed: ── Pictures │ │yet.                      │
 │── What is set aside   │ │ waiting to go out, Note · │ │Next sync in 3s [Sync now]│
 │No record is held, and │ │ 1a2b3c4d, Not uploaded    │ │── What is set aside      │
 │none arrived that could│ │ yet., Open note)          │ │No record is held, …      │
 │not be read.           │ │── What is set aside …     │ │                          │
 └───────────────────────┘ └───────────────────────────┘ └──────────────────────────┘
 only the middle column changes: today it reads "Everything is synced"
 under cloud ✓ over the same line
```

**A correction the revision carries.** The option text says the old
client never had this gap. It had the window: its rows were written
after a 5 s debounce (`frontend/lib/sync/data/snapshot_queue.dart:63`),
and meanwhile its headline and glyph read `pendingChanges` 0 and said
"Everything is synced" under the check (`sync_status_text.dart:180`,
`sync_status_icon.dart:77`). What it never had was a line saying
otherwise — its outbound line read the same rows (`:59`) — nor the fact
on its status: `hasUnqueuedEdits` was asked by the exit question alone
(`frontend/lib/sync/sync_module.dart:539-540`). The draft says that.

## Analysis (d4517683)

```yaml
mobile/lib/sync/sync_words.dart:
  19-23    sentenceFor: health first; healthy -> _healthySentence
  59-84    outboundImpact: queued n counted, else the flag (B138)
  251-261  _healthySentence: reads queued only, so an edit typed < 5 s
           ago says "Everything is synced"
mobile/lib/sync/sync_screen.dart:
  126 headline sentenceFor; 135 the line outboundImpact; the screen's
  AppBar (72) carries no glyph — the glyph is the list's
mobile/lib/sync/widgets/sync_status_action.dart:
  35-46 tooltip and Semantics value = sentenceFor; 47-49 Badge on
  queued; 50-54 pulse on healthy and activity != idle; 73-88 _glyphFor,
  idle when queued > 0 -> cloud_upload_outlined, else the check
mobile/test/sync/status_fixture.dart:9-12,48-49: the flag defaults to
  queued > 0 || pictures owed; set with neither = the unsealed edit.
  Already follows the core: no change
core (not touched):
  keepclone-sync/src/engine.rs:1059-1068 owes_edits' doc: "a caller
    counting only queued rows would therefore answer that everything is
    synced while the newest edit is still on this device alone" — the
    shell's headline is that caller
  keepclone-core/src/application.rs:247 every writing command restates:
    the first keystroke raises StatusChanged, so the icon turns as the
    person types and back after the push; the bool already republishes
    when it moves, so reading it adds none
  keepclone-sync/src/blobs.rs:242-251 pending excludes too large;
    389-406 free_unnamed drops a pending blob no note names unless a
    delete is still owed for it
  tests/application_sync.rs:300 an_account_with_work_owed_never_says_
    everything_is_synced (online, queued 0, flag set, cleared by the
    next pass — this task's state); :347 B138's offline pin
    -> no new core test
tests today: none asserts the online unsealed pair; sync_words_test
  :15-32, sync_status_action_test :29-44/:100-128, sync_screen_test
  :42-85 (blocked health) pin the neighbours
ADR-0032: nothing depends on it (cairn adr graph); ADR-0037 r5 reads
  the flag for the exit question, which does not move; it binds no
  mobile path (F117 moves ADR-0032's binds)
```

## Implementation Strategy

One predicate, two places: `_healthySentence` gains an idle arm on
`hasUndeliveredWork` after the counted arms; `_glyphFor`'s idle arrow
reads the flag instead of `queued`. Tooltip and semantics value follow,
being the one sentence (section 2). The ADR and `sync.md` change in
the same pass.

Rejected: a separate headline function (breaks the one-sentence rule
that keeps tooltip and headline equal); a count (no core field;
section 7); the flag in health or loudness (colour stays `loudness`).

## Files to Modify

```yaml
mobile/lib/sync/sync_words.dart: the flag arm (D1, D5), with a doc
  comment on why rows alone are not enough
mobile/lib/sync/widgets/sync_status_action.dart: _glyphFor on the flag
  (D2), its comment naming the unsealed edit and the owed picture
mobile/test/sync/sync_words_test.dart, sync_status_action_test.dart,
  sync_screen_test.dart: the claims below
mobile/doc/architecture/sync.md: the trap and the picture section
doc/adr/0032-what-the-app-says-about-sync.md: as drafted below
```

## Task Checklist

1. Baseline: analyze clean, test green; record the counts.
2. Tests first, each seen failing at d4517683.
3. `_healthySentence` arm; `_glyphFor` on the flag.
4. ADR-0032 edits; `cairn adr check`.
5. `sync.md` trap and picture section.
6. Format, analyze, test, `cairn context`, the greps below.
7. Result: the emulator steps, the proposed commit message.

## Tests (claims; the executor designs them)

```yaml
sync_words (headline = tooltip = semantics value):
  - healthy, idle, synced before, queued 0, flag set -> the D1 sentence
  - the same with a picture owed (flag derived) -> the D1 sentence
  - never synced, flag set -> the D1 sentence, not "Nothing is waiting
    to sync"
  - uploading / downloading with the flag set still name the activity
  - queued n keeps its count (the existing :25 test runs with the flag
    derived true; nothing to add); nothing owed -> "Everything is
    synced" (existing)
sync_status_action:
  - idle, flag set, queued 0 -> the up arrow, badge label hidden
  - a picture owed alone -> the up arrow
  - that arrow does not pulse; uploading still does
  - tooltip and semantics value are the D1 sentence
sync_screen:
  - online, healthy, idle, flag set: the D1 headline above "Changes
    made here have not reached the server yet.", and "Everything is
    synced" nowhere on screen
each new claim fails at d4517683; no fixture change; no core test
```

## Pages and records

**ADR-0032.** `revised: [2026-09-14, 2026-09-16, 2026-09-24,
2026-09-26]`. `alternatives:` gains (D6):

```yaml
- name: The headline and the glyph on queued rows alone
  rejected_because: >-
    An edit is a row only once a pass seals it, so for up to a cadence
    after typing, and offline while the app stays in front, rows alone
    call the account up to date over work it does not have — the
    claimed delivery this record exists to remove.
- name: A count of the edits not sealed yet
  rejected_because: >-
    The core counts none, and a number moving with each note's first
    edit would republish a status compared by value (section 7).
    Whether anything waits is the fact the person reads.
```

The table's first two rows become three (the rest unchanged):

```text
| healthy | idle, nothing owed | cloud with a check | Everything is synced |
| healthy | idle, changes queued | cloud with an up arrow | *n* change(s) waiting to be sent |
| healthy | idle, no row queued, work owed | cloud with an up arrow | Changes waiting to be sent |
```

with a sentence under it: work owed is `has_undelivered_work` — an
edit no pass has sealed yet, or a picture not uploaded yet.

"Cost accepted" gains:

```text
- **A picture on its way keeps the icon off the check.** An owed
  picture is work the account does not have, so the arrow stands until
  it is up — longer on a slow link. The sync screen lists it under
  *Pictures waiting to go out*, so the icon and that section agree.
```

Revisions entry (the maintainer reads it at the gate):

```text
- **2026-09-26** — The headline, the tooltip and the glyph read the
  undelivered flag too (task `U018`).

  An edit becomes a row only when a pass seals it, so for up to a
  cadence after typing, and offline for as long as the app stays in
  front, `queued` is 0 while the edit is on this device alone. Read
  from rows, the healthy idle cell said "Everything is synced" under
  the check over it — the delivery r2 says the icon must never claim —
  while the sync screen's outbound line, reading the core's
  `has_undelivered_work`, said beneath it that changes made here had
  not reached the server.

  So with no row queued and the flag set, the healthy idle cell is the
  cloud with an up arrow and "Changes waiting to be sent", on the glyph,
  the tooltip, the semantics value and the headline alike. The flag now
  feeds those and the exit question; it still feeds nothing of health,
  of the ladder in §2 or of the badge, which goes on counting rows.

  The 2026-09-16 entry kept the flag off every surface for two reasons,
  and neither reaches this. It was about a picture's bytes, not an edit;
  and it refused a count, which would republish a status compared by
  value once per picture. The flag is already a bool on the status and
  already republished when it moves, so reading it republishes nothing,
  and no number is said. The old client had the same window — its rows
  were written after a five-second debounce, and it said "Everything is
  synced" meanwhile — but nothing on its screen said otherwise, and the
  unsealed edit was never on its status. Here the core states it.

  **What it reverses.** The flag cannot tell an edit from a picture, so
  a picture on its way now keeps the icon off the check, where the
  2026-09-16 entry, and the first 2026-09-14 entry before it, let it
  settle. A picture refused as too large is not owed and still lets it
  settle, as that entry decided.
```

**mobile/doc/architecture/sync.md.** Trap "An edit typed offline is in
no row": `binds:` + `mobile/lib/sync/widgets/sync_status_action.dart`;
425-433 rewritten to the rule — the headline, tooltip and glyph read
the rows first and the flag after them, as the line does (the
2026-09-26 revision), the sentence named; the badge reads `queued`
alone; a picture owed keeps the arrow; the arrow does not pulse. "Held
for the maintainer" goes; "Offline the pair agrees" stays. Section "A
picture not uploaded yet…", 465-468: "Not in the headline, the badge or
the tooltip" becomes: in the headline, tooltip and glyph as a fact,
through the flag; not on the badge, and never as a number. No history
narration. Not edited: core's `application-api.md` (its axes do not
move), ADR-0037, the frontend docs, ADR-0032's `binds:`.

## Emulator steps (next APK batch; main's `.so` serves)

1. Install the branch's APK, sign in, online; let the list settle: the
   cloud with a check, no badge.
2. Open a note, type one character, press back to the list.
3. At once: the cloud with an up arrow, still, no badge. Long-press:
   the tooltip reads the D1 sentence. Screenshot.
4. Tap the icon within the 5 s cadence: the D1 headline above "Changes
   made here have not reached the server yet."; no "Everything is
   synced". Screenshot. If the pass landed first, back and repeat 2.
5. Stay through the next pass: "Uploading your changes to the server"
   for about a second, then "Everything is synced" over "Nothing is
   waiting to go out."; back on the list, the check.
6. Emulator network speed low, attach a picture: the arrow while
   *Pictures waiting to go out* lists the note, the check once its card
   is gone.

## Boundaries

- No core change: no field, no message; `core/` untouched.
- The badge (`sync_status_action.dart:47-49`) stays on `queued` (B148).
- `outboundImpact` (`sync_words.dart:59-84`) and the counted headline
  sentences are not reworded.
- Health first stays: blocked and broken never reach the flag arm;
  colour stays `loudness`; the pulse stays activity-only; health,
  loudness, remedy and severity never read the flag.
- `frontend/` read-only; ADR-0032's `binds:`/`detail:` (F117) and its
  earlier Revisions entries not edited.
- `sync.md`'s other sections (F150 edits the one-guard paragraph).

## Definition of done

```sh
cd mobile && fvm dart format .     # no files changed after
cd mobile && fvm flutter analyze   # No issues found
cd mobile && fvm flutter test      # all green
cairn adr check                    # clean
cairn context mobile/lib/sync/widgets/sync_status_action.dart
                                   # lists "An edit typed offline is in no row"
grep -n "Changes waiting to be sent" mobile/lib/sync/sync_words.dart
                                   # one hit (D1 wording)
grep -n "idle when status.queued > 0" mobile/lib/sync/widgets/sync_status_action.dart
                                   # nothing
grep -n "hasUndeliveredWork" mobile/lib/sync/widgets/sync_status_action.dart
                                   # one hit, in _glyphFor
grep -n "isLabelVisible: (status?.queued ?? 0) > 0" mobile/lib/sync/widgets/sync_status_action.dart
                                   # one hit: the badge unchanged
grep -n "held for the maintainer" mobile/doc/architecture/sync.md          # nothing
grep -n "Not in the headline, the badge or the tooltip" mobile/doc/architecture/sync.md  # nothing
grep -n "2026-09-26" doc/adr/0032-what-the-app-says-about-sync.md
                                   # revised: and the Revisions entry
git diff --stat d4517683 -- core frontend   # empty
```

## Risks

- **The arrow never settles**: a pending blob no note names keeps the
  flag set. `free_unnamed` drops it on the next transfer pass unless a
  delete is owed for it, which the next online pass settles; step 6 and
  a long idle look at the icon would show a stuck arrow.
- **The icon turns on the first keystroke**, where the old client's
  turned 5 s later. Intended (r2); the device batch confirms it reads
  calm (still, no pulse).
- **A long picture upload** holds the arrow (F150's budget, a slow
  link): the accepted cost, said in the revision.
- **A test outside the claims going red** would be a status the fixture
  now derives as owed under "Everything is synced"; none at d4517683.
- **F150 edits `sync.md`** in another section: a textual merge only.
