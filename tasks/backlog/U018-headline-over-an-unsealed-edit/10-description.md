# Decide whether the sync headline says changes wait while an edit is unsealed

**A decision for the maintainer.** It changes ADR-0032, which only the
maintainer revises; it waits in the backlog for that word. No
design-sparring session is needed unless the maintainer asks for one.

# Abstract

Online and idle, just after typing, the sync screen contradicts
itself until the next pass. Its headline reads "Everything is synced".
The outbound line under it (`B138`) reads "Changes made here have not
reached the server yet." Both are right by their own rule. The headline
reads `queued`, as ADR-0032 records, and an edit is in no row until a
pass seals it. The line reads the core's `has_undelivered_work`. The
person meets this pair every time they type and look within 5 seconds.

# Context

Found in `B138`'s execution and review, 2026-09-26 ("Open for the
maintainer" in its result). A headline widening was tried during
`B138`'s review and then dropped, because it contradicted ADR-0032.

```text
SC  the sync screen, online, idle, an edit typed < 5 s ago

  today                               (a), glyph following
  +-------------------------------+   +-------------------------------+
  | (cloud, check)                |   | (cloud, up arrow)             |
  | Everything is synced          |   | Changes waiting to be sent    |
  | Changes made here have not    |   | Changes made here have not    |
  | reached the server yet.       |   | reached the server yet.       |
  +-------------------------------+   +-------------------------------+
  the next pass seals the edit into a row: queued 1, then 0 once pushed
```

The rule as recorded:

```yaml
ADR-0032 table: healthy, idle, nothing queued -> cloud with a check,
  "Everything is synced"; healthy, idle, changes queued -> cloud with
  an up arrow, "n change(s) waiting to be sent"
ADR-0032 r2026-09-16: the undelivered flag (then a picture's bytes)
  "feeds that one predicate and nothing else - not health, not the
  ladder, not the badge", so the icon settles over a picture that has
  not gone up; a bool and not a count, since a count would republish
  a status compared by value (section 7)
mobile/doc/architecture/sync.md, "An edit typed offline is in no row":
  the headline, tooltip, glyph and badge read queued; the pair is held
  for the maintainer
```

Offline the pair agrees: the headline says the changes are saved on
this device.

## The options

- **(a) Revise ADR-0032.** The headline and tooltip read
  `has_undelivered_work` when no row is queued: "Changes waiting to be
  sent", with no count. Two sub-choices for the glyph:
  - it follows (cloud with an up arrow);
  - it stays on `queued` (checked cloud under that sentence).
  - Pro: the page stops contradicting itself. The flag is already a
    bool on the status, so no republish on anyone else's timer.
  - Con: it reverses part of 2026-09-16. The flag also carries owed
    pictures, so the headline, and the glyph if it follows, would stop
    settling over a picture that has not gone up. A picture that sits
    owed for a long time (a slow link, F150's upload limit) would then
    keep the icon off the check.
  - Cost: a small shell change and about four tests.
- **(b) Keep the headline as recorded.** The line below is the only
  surface that says the edit waits.
  - Pro: no ADR change.
  - Con: the contradiction stays, and the person meets it daily.

**The lead recommends (a), with the glyph following.** The 2026-09-16
reasoning was about pictures, and about a count that would re-render
the list on someone else's timer. An unsealed edit is a new fact. It
lives in the core, and the old client never had it: its rows appeared
about 5 s after typing, so its headline never had this gap. That
makes it a new insight for the record, not a reversal of the old
argument. The pictures consequence above is part of what the
maintainer weighs.

## Neighbour

`B148` (the badge offline, over the same unsealed edits) needs a count
and an ADR-0032 revision too. If (a) is taken, whoever writes the
revision should say whether the badge moves with it.

# Goal

The maintainer has chosen between (a) and (b). If (a), ADR-0032 is
revised and the headline, the tooltip and, if chosen, the glyph say
that changes wait while `has_undelivered_work` is set and no row is
queued.

# Acceptance Criteria

- The maintainer's choice is recorded here, including the glyph
  sub-choice under (a).
- Under (a):
  - ADR-0032 carries a revision entry saying what the flag now feeds,
    and why an unsealed edit differs from the 2026-09-16 case.
  - The shell's headline, tooltip and semantics value (and the glyph,
    if chosen) read the flag.
  - Widget tests pin the online idle pair: an unsealed edit, and a
    picture owed.
  - `mobile/doc/architecture/sync.md`'s section drops "held for the
    maintainer".
- Under (b): the doc section says the pair is intended, and why. The
  task closes with no code change.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `B138`'s `50-result.md`: "Open for the maintainer", Deviations (the
  headline widening dropped in review), emulator step 6 (screenshot the
  pair)
- `doc/adr/0032-what-the-app-says-about-sync.md`: "What the user
  sees", and the Revisions entry of 2026-09-16
- `mobile/doc/architecture/sync.md`, "An edit typed offline is in no
  row"
- `mobile/lib/sync/sync_words.dart` (`outboundImpact`, the headline)
