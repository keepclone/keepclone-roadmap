# Say an old sync or edit time as a date, not "400 days ago"

# Abstract

The sync screen can say "Last synced 40 days ago", and a note's more
sheet "Edited 400 days ago", so the person has to count back to know
when that was. Google Keep's "Edited …" turns into a date once the
edit is old ("Edited Sep 12"). After `B062` the Devices screen does
the same past a week, and these screens still count days, so two
screens of this app say an old time two different ways.

# Context

```yaml
mobile/lib/notes/editor/relative_time.dart (at 42c76bb0):
  relativeTime(int millis, DateTime now): "just now",
  "N minutes/hours/days ago", with no end; a future instant is
  "just now"
every surface that uses it:
  sync screen (mobile/lib/sync/sync_screen.dart:155-169, words in
  mobile/lib/sync/sync_words.dart):
    - "Last synced …"                      lastSyncedFor, :65
    - "Nothing has come in since …, so this device may not be
       showing the latest."                inboundImpact, :121
    - "Tried …." after a picture download failed
                                           picturesFailedFor, :150
    - headline "Not synced since …. Check the connection and sync
       again."                             _staleSentence, :388,
                                           through sentenceFor
  sync icon (mobile/lib/sync/widgets/sync_status_action.dart:46):
    - its tooltip and spoken value are sentenceFor, so the same
      "Not synced since …"
  note editor's more sheet
  (mobile/lib/notes/editor/widgets/editor_bottom_bar.dart:222):
    - "Edited …" on a live note, "Deleted …" on a trashed one
tests that assert these words:
  mobile/test/notes/editor/relative_time_test.dart
  mobile/test/sync/sync_words_test.dart
  mobile/test/notes/editor/note_editor_screen_test.dart
```

`B062` (ready, v2.1) gives the Devices screen relative words under 7
days and a local date from 7 days on ("Sep 12"; "Sep 12, 2025" in
another year), through a new function beside `relativeTime`. It
leaves `relativeTime` unchanged on purpose (its plan's V2), so this
task is the other half: every caller above moves to that same
function. That is why this depends on `B062`: one rule, written once,
reused here.

The week is Android's own rule
(`DateUtils.getRelativeTimeSpanString`: relative words up to a week,
then an abbreviated date). Keep's "Edited …" footer is the reference
for the editor. Keep has no sync screen; for the sync words the
reference is this app's own Devices screen after `B062`.

The old client (`frontend/`) counted days with no end ("40 d ago"),
so this drops no old-client behaviour.

"Deleted …" rarely reaches a week: the trash keeps a note seven days
(`B183`). It moves with the rest so that one function says every time.

Proposed milestone: none for now, a candidate for v5 ("designed, not
needed to be usable"). It loses no data and blocks no v2.1 task; the
wording is right, only less handy for an old time.

# Open questions

- Where does Keep turn "Edited …" into a date? The finding says
  "after a while"; nobody has looked at Keep on a device with an old
  note. The default is `B062`'s week; a different cut-off would apply
  to the Devices screen too.
- Should the sync headline keep relative words past a week? "Not
  synced since 40 days ago" says how long it has been, which is what
  the warning is about; "Not synced since Sep 12" says when. The
  default is the date, the same rule everywhere.

# Goal

Every place the app says how long ago something was uses one rule:
relative words for a recent time, a date for an old one.

# Acceptance Criteria

- "Last synced …", "Nothing has come in since …", "Not synced since …"
  (on the sync screen and on the sync icon's tooltip and spoken
  label), "Tried …", "Edited …" and "Deleted …" read relative words
  under a week and a local date from a week on, with the year when it
  is not this one, from the same function the Devices screen uses.
- Under a week, each says what it says today.
- No caller of `relativeTime` is left in `mobile/lib` outside that
  shared function, or `relativeTime` itself takes the rule.
- Tests show the date on a time older than a week for the sync words
  and for the more sheet, with a pinned clock that does not depend on
  the year or time zone the test runs in.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `mobile/lib/notes/editor/relative_time.dart` at 42c76bb0: no branch
  past days.
- The callers listed in Context, found with
  `grep -rn relativeTime mobile/lib`.
- `B062`'s `30-plan.md`, V1 and V2: the week rule, and `relativeTime`
  left unchanged.
