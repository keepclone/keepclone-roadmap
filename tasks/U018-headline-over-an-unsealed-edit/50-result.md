# Result — U018

## Commit

afece3e4 on `feat/U018-headline-over-an-unsealed-edit`, over d4517683:

```text
fix(sync): say changes are waiting while an edit is not sealed yet

For up to a cadence after typing, an edit is in no outbox row, so a
headline, tooltip and glyph reading queued alone said "Everything is
synced" under the check, while the sync screen's line beneath them
said changes made here had not reached the server. A picture owed
did the same.

They now read the core's has_undelivered_work after the rows:
"Changes waiting to be sent" under a still up arrow, no number. The
badge keeps counting rows. ADR-0032 gains the 2026-09-26 revision,
its table row and the cost it accepts: a picture on its way keeps
the icon off the check.

Closes U018
```

## Summary

Online, healthy and idle, with no row queued and
`Status.hasUndeliveredWork` set — an edit no pass has sealed yet, or a
picture not uploaded yet — the headline, the tooltip and the button's
semantics value read "Changes waiting to be sent" (no number), and the
glyph is the cloud with an up arrow, standing still. Counted rows keep
their counted sentence; the badge still counts `queued`; health, colour
and the pulse are untouched. ADR-0032 records why (maintainer's option
(a), 2026-09-26).

## Changes

```yaml
mobile/lib/sync/sync_words.dart:
  _healthySentence: an idle arm on hasUndeliveredWork after the counted
  arms and before both settled arms, with a doc comment on why rows
  alone are not enough
mobile/lib/sync/widgets/sync_status_action.dart:
  _glyphFor: idle arrow on hasUndeliveredWork instead of queued > 0;
  the badge line unchanged
mobile/test/sync/sync_words_test.dart: group "work owed that no row
  holds, online and idle" — unsealed edit, picture owed, never synced,
  activity still named over the flag
mobile/test/sync/sync_status_action_test.dart: arrow for the unsealed
  edit (badge hidden) and for a picture owed; the arrow still while
  uploading pulses; tooltip and semantics value
mobile/test/sync/sync_screen_test.dart: online, the waiting headline
  above B138's line, "Everything is synced" nowhere
mobile/doc/architecture/sync.md:
  trap "An edit typed offline is in no row": binds sync_status_action
  too; the rule for the healthy idle cells; the badge on queued alone;
  "held for the maintainer" gone
  "A picture not uploaded yet…": in the headline, tooltip and glyph as
  a fact through the flag, not on the badge, never a number
doc/adr/0032-what-the-app-says-about-sync.md:
  revised: + 2026-09-26; two alternatives (rows alone; a count of
  unsealed edits); the table's first row "nothing owed" and a new row
  "idle, no row queued, work owed"; a sentence defining work owed; a
  "Cost accepted" bullet (a picture on its way keeps the icon off the
  check); the 2026-09-26 Revisions entry as the plan drafted it
```

## Tests

- Base d4517683: 1592 passing. The new claims run there: 8 red, each
  for the named reason (see the log); one guard (`an activity is still
  named over it`) green by design.
- Tip: `fvm dart format .` 0 changed; `fvm flutter analyze` No issues
  found; `fvm flutter test` 1601 passing; `cairn adr check` no
  findings; the Definition-of-done greps as expected; `core`,
  `frontend`, `mobile/lib/core`, `mobile/packages` untouched.
- Not run: the emulator steps below — for the next APK batch.

## Emulator steps (U018)

Main's `.so` serves; no core change.

1. Install the branch's APK, sign in, online; let the list settle: the
   cloud with a check, no badge.
2. Open a note, type one character, press back to the list.
3. At once: the cloud with an up arrow, still, no badge. Long-press:
   the tooltip reads "Changes waiting to be sent". Screenshot.
4. Tap the icon within the 5 s cadence: "Changes waiting to be sent"
   above "Changes made here have not reached the server yet."; no
   "Everything is synced". Screenshot. If the pass landed first, back
   and repeat 2.
5. Stay through the next pass: "Uploading your changes to the server"
   for about a second, then "Everything is synced" over "Nothing is
   waiting to go out."; back on the list, the check.
6. Emulator network speed low, attach a picture: the arrow while
   *Pictures waiting to go out* lists the note, the check once its card
   is gone.

## Documentation

Updated: ADR-0032 (as above), `mobile/doc/architecture/sync.md` (the
trap and the owed-picture paragraph only). Left alone, as the plan
says: core's `application-api.md` (its axes do not move), ADR-0037
(the exit question does not move), the frontend docs, ADR-0032's
`binds:`/`detail:` and earlier Revisions entries. `cairn adr graph
ADR-0032`: no record depends on or refines it.

## Open for the maintainer (veto at accept)

- D1's words, "Changes waiting to be sent".
- The ADR-0032 edits, above all the two `alternatives:` entries (the
  lead's brief listed the other edits; the plan's D6 drafts these).

## Findings to file

None.

## Follow-up

- `B148` argues the badge against this revision.
- `D013` reads this revision for ADR-0032's costs on this shell.
