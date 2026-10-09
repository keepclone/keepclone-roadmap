# Log

- 2026-10-09 lead: prepared with no signal, readied. Launched after T063, B058 and B061 land: all three edit devices_screen.dart in neighbouring hunks. Finding to file (--milestone none): relativeTime never turns into a date, so "Last synced 40 days ago" where Keep shows a date; after B062 the devices and sync screens disagree past a week.

## Execution

Assumptions, checked at 1f65aa71 (main after T079, T063, B061):

- Stamps rendered only in `auth/devices_screen.dart`: held. Lines moved:
  the subtitles are now 316-318, the key tile 338-346, the constructor
  21-28, the ListView arm 211-240 (inside B061's `SafeArea`).
- `relativeTime` callers are only `sync/sync_words.dart` (four) and
  `editor_bottom_bar.dart:222`, with `(int millis, DateTime now)`: held.
- Only `devices_screen_test.dart:39` and `:180` assert a raw stamp: held.
- `auth/meta.yml` has one edge to `core`: broken as the plan foresaw.
  T063 landed the edge to `shared` first; the edge to `editor` went in
  after it. `auth.md`'s edges section already names `shared`, so its
  heading "Its edges" needed no rewording.
- ISO-8601 instants with six fraction digits and `Z` parse with
  `DateTime.tryParse`: held (the widget test feeds
  `2026-10-08T14:03:11.482913Z` literally).

Clock seam: the plan pointed at the editor's `final DateTime Function()
now` (required); the screen copies the editor screen's nullable form
(`widget.now ?? DateTime.now`), so no caller changes. `_said` sits
between the tiles and `_SectionHeader`, away from B058's `_NameADevice`.

The tests' clock is local noon and every date fixture is set in local
time, then written as the wire's UTC text: the dates hold in any host
zone. The one literal wire stamp is asserted only as relative words,
against a UTC-pinned clock, which no zone moves.

`cairn arch check` without the new `may_depend_on` entry reports
`devices_screen.dart:7` importing `relative_time.dart` as an undeclared
`auth` → `editor` edge; with it, no findings.

- 2026-10-09 lead: executor tip ad17f730, one commit over 1f65aa71 (main); reviewed there. No signal reported.

- 2026-10-09 lead, review round 1: exit accept, 0 blocking, 2 non-blocking findings, no RFC; the reviewer ran every probe but the emulator check. The lead sends finding 1 back (auth.md and the auth slice meta.yml claim the words are "Last synced"'s, true only under a week) as a doc fix for a re-check.

## Review round 1

Exit accept, one doc finding: `auth.md` and the auth `meta.yml` edge
said the devices screen speaks in the words of "Last synced …" and
cannot drift from it, which holds only under a week. Both now say the
words are shared under a week and a date follows from a week on, which
no other screen says yet (B221). `relativeTime`'s doc comment said
"either caller"; `relativeTimeOrDate` is a third, so the comment now
names it. Its code is unchanged. Commit `ea08d724`; format, analyze, test
(+1994) and `cairn arch check` clean.

- 2026-10-09 lead, review round 2: exit accept, 0 findings, 1 nit (in the result under Noticed), no RFC. Rebased onto 7d57e193 (main after T117) with no conflict; tip 12fc8927, two commits. After the rebase: dart format 0 changed, flutter analyze clean, flutter test +1998 all passed, cairn arch check no findings. Accepted. The emulator check in the plan is left to the maintainer (in the result).
