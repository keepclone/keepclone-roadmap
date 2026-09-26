# Let the sync headline and its glyph say changes are waiting while an edit is unsealed

**Decided by the maintainer on 2026-09-26: option (a), the glyph
following.** This task began as "Decide whether the sync headline says
changes wait while an edit is unsealed"; the options and the lead's
reasoning are kept below under "The decision", and the task is now
the work that answer asks for.

# Abstract

Online and idle, just after typing, the sync screen contradicts
itself until the next pass. Its headline reads "Everything is synced".
The outbound line under it (`B138`) reads "Changes made here have not
reached the server yet." Both are right by their own rule. The headline
reads `queued`, as ADR-0032 records, and an edit is in no row until a
pass seals it. The line reads the core's `has_undelivered_work`. The
person meets this pair every time they type and look within 5 seconds.

The fix: the headline, the tooltip and the glyph read
`Status.has_undelivered_work` too, with no count, and ADR-0032 gains a
revision saying so and why.

# Context

Found in `B138`'s execution and review, 2026-09-26 ("Open for the
maintainer" in its result). A headline widening was tried during
`B138`'s review and then dropped, because it contradicted ADR-0032;
`B138` landed as 8c3fac5 with the pair held for the maintainer.

```text
SC  the sync screen, online, idle, an edit typed < 5 s ago

  today                               after this task
  +-------------------------------+   +-------------------------------+
  | (cloud, check)                |   | (cloud, up arrow)             |
  | Everything is synced          |   | Changes waiting to be sent    |
  | Changes made here have not    |   | Changes made here have not    |
  | reached the server yet.       |   | reached the server yet.       |
  +-------------------------------+   +-------------------------------+
  the next pass seals the edit into a row: queued 1, then 0 once pushed
```

## The rule as recorded today

```yaml
ADR-0032 "What the user sees": healthy, idle, nothing queued -> cloud
  with a check, "Everything is synced"; healthy, idle, changes queued
  -> cloud with an up arrow, "n change(s) waiting to be sent"; every
  cell's sentence is also the tooltip and the semantics value
ADR-0032 r2026-09-16: the undelivered flag (then a picture's bytes)
  "feeds that one predicate and nothing else - not health, not the
  ladder, not the badge", so the icon settles over a picture that has
  not gone up; a bool and not a count, since a count would republish
  a status compared by value (section 7)
mobile/doc/architecture/sync.md, "An edit typed offline is in no row"
  (the trap B138 wrote, binding sync_words.dart and sync_screen.dart):
  the headline, tooltip, glyph and badge read queued; the pair is held
  for the maintainer
```

Offline the pair agrees: the headline says the changes are saved on
this device.

## Where the shell reads it, at 2ad2b39b (unchanged at d4517683)

```yaml
mobile/lib/sync/sync_words.dart:
  19-22     sentenceFor: healthy -> _healthySentence
  251-261   _healthySentence: idle, queued 1 / n -> "... waiting to be
            sent"; idle otherwise -> "Everything is synced", or
            "Nothing is waiting to sync" before the first sync
  78-80     outboundImpact: already reads hasUndeliveredWork (B138)
mobile/lib/sync/sync_screen.dart:
  126       the headline: sentenceFor(status, now)
mobile/lib/sync/widgets/sync_status_action.dart:
  35-47     tooltip and Semantics value: sentenceFor
  48-49     the badge: queued (not this task; B148)
  73-89     _glyphFor: idle when queued > 0 -> cloud_upload_outlined;
            idle -> cloud_done_outlined
mobile/test/sync/status_fixture.dart:
  aStatus: hasUndeliveredWork defaults to queued > 0 or a picture owed
mobile/test/sync/sync_words_test.dart, sync_screen_test.dart,
  sync_status_action_test.dart: where the pair is pinned
```

## The decision

The options put to the maintainer:

- **(a) Revise ADR-0032.** The headline and tooltip read
  `has_undelivered_work` when no row is queued: "Changes waiting to be
  sent", with no count. The glyph either follows (cloud with an up
  arrow) or stays on `queued`.
- **(b) Keep the headline as recorded.** The line below is the only
  surface that says the edit waits; the contradiction stays.

**Chosen: (a), the glyph following.** The reasoning, which the
revision records:

- **The 2026-09-16 reasoning does not reach this case.** It was about
  pictures, and about a count that would re-render the list on someone
  else's timer. The flag is already a bool on the status, so reading
  it republishes nothing new; no count is said, so section 7 holds.
- **An unsealed edit is a fact the status now carries.** It lives in
  the core. The old client had the window too — its rows were written
  after a 5 s debounce, and it said "Everything is synced" meanwhile —
  but its outbound line read the same rows, so nothing on its screen
  contradicted the headline, and its unsealed edits reached only the
  exit question (`SyncModule.hasUndeliveredWork`), never the status.
  Here the core states the fact and `B138`'s line says it, so the
  headline reading it closes the claimed delivery ADR-0032's r2 names.
- **The cost, accepted with it.** The flag also carries owed pictures,
  so the headline and the glyph will no longer settle over a picture
  that has not gone up. That reverses the part of 2026-09-16 (and of
  the first 2026-09-14 entry's "the icon settles") that kept the icon
  on the check over an owed picture. A picture that sits owed for long
  (a slow link, `F150`'s upload limit) keeps the icon off the check.
  The sync screen already lists it under *Pictures waiting to go out*,
  so the headline and that section now agree too.

# Goal

Online and idle, whenever something made here has not reached the
account — an edit not sealed yet, or a picture owed — the headline,
the tooltip and the glyph say changes are waiting, with no number, and
ADR-0032 says why.

# Acceptance Criteria

- `_healthySentence` (or what replaces it): idle, `queued` 0 and
  `hasUndeliveredWork` set -> "Changes waiting to be sent", no count;
  this comes before both the "Everything is synced" and the "Nothing
  is waiting to sync" arms. Queued rows keep their counted sentence.
  The words are the plan's default and open to the maintainer's veto
  at the gate (`30-plan.md` D1); a vetoed wording changes the string,
  not these criteria.
- The tooltip and the button's semantics value follow, since they read
  the same sentence.
- `_glyphFor`: idle and `hasUndeliveredWork` set -> the cloud with an
  up arrow, as for queued rows, standing still (the pulse stays the
  activity's); the check only when the flag is clear.
- The badge is unchanged (`queued`); `B148` decides it.
- ADR-0032 gains a Revisions entry dated 2026-09-26 and the date in
  `revised:`, written per `doc/adr/00-RULES.md`: what the flag now
  feeds (the exit question, the headline, the tooltip, the glyph —
  still not health, the ladder or the badge), why an unsealed edit
  differs from the 2026-09-16 case, and the owed-picture cost it
  accepts. The "What the user sees" row and "Cost accepted" say the
  same. Every record whose reasoning the change touches is named and
  updated in the same pass (`cairn adr graph ADR-0032`), and
  `cairn adr check` stays clean.
- `mobile/doc/architecture/sync.md`, "An edit typed offline is in no
  row": the trap says the headline, tooltip and glyph read the flag,
  binds `sync_status_action.dart` too, and drops "held for the
  maintainer"; the badge still reads `queued`. The owed-picture
  section no longer says a picture is kept out of the headline and
  the tooltip.
- Widget and unit tests on the fakes pin, online and idle: an unsealed
  edit (`queued` 0, flag set) and a picture owed each give the waiting
  sentence and the up-arrow glyph; nothing owed gives the check and
  "Everything is synced". Each fails at d4517683.
- An emulator step is listed in the result and run: online, type into
  a note, back to the list — the icon is the up-arrow cloud — and open
  the sync screen within 5 s: the headline reads "Changes waiting to
  be sent" over `B138`'s line; after the next pass the headline says
  "Everything is synced" and the icon settles on the check.
- `cd mobile && fvm flutter analyze` is clean and `fvm flutter test` is
  green.

## Neighbours

`B148` (the badge offline, over the same unsealed edits) takes the same
answer and depends on this task: its mark is argued against this
revision, not beside it. `D013` (ADR-0032's costs on this shell's
screens) is v2.1 and reads the revision this task writes.

# Evidence

- `B138`'s `50-result.md`: "Open for the maintainer", Deviations (the
  headline widening dropped in review), emulator step 6 (screenshot the
  pair); its landing, 8c3fac5
- `doc/adr/0032-what-the-app-says-about-sync.md`: "What the user
  sees", "Cost accepted", and the Revisions entries of 2026-09-14 and
  2026-09-16
- `mobile/doc/architecture/sync.md`, "An edit typed offline is in no
  row"
- The shell's lines above, read at 2ad2b39b and again at d4517683
- The core says the same of itself: `owes_edits`' doc
  (`keepclone-sync/src/engine.rs`) — a caller counting only queued
  rows "would therefore answer that everything is synced while the
  newest edit is still on this device alone" — and its test
  `an_account_with_work_owed_never_says_everything_is_synced`
- The old client's window: `frontend/lib/sync/data/snapshot_queue.dart`
  (a 5 s debounce), `sync_status_text.dart` (headline and line on the
  same rows)
- The maintainer's answer, 2026-09-26: option (a), glyph following
