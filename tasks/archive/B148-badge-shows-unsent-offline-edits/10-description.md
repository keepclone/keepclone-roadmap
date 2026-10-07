# Show on the sync badge that edits typed offline have not gone out

**Answered by the maintainer (2026-10-06): option A**, with the
ADR-0032 revision as drafted in `30-plan.md` (taken unread). The mark
is grey, not red: it is an indicator a person looks up ("is anything
unsent? can I close the app?"), not a call for attention (D3).

# Abstract

Offline, with the app open, the sync icon's badge stays empty under the
crossed-out cloud even after the person typed, because it counts only
changes already queued for sending, and an edit is queued only during a
sync or when the app is left. So the icon does not show that edits have
not reached the server; the old client's badge showed their number about
5 seconds after typing. The app knows from the first keystroke that
something is unsent, but the sync status decision (`ADR-0032`) keeps
that off the badge; the maintainer chose a grey dot while anything
is unsent.

# Context

Found in `B138`'s execution, 2026-09-26 (its Follow-up). `U018`
(landed 0881419, 2026-09-26) since made the healthy idle glyph, the
headline and the tooltip read the flag with no count; it left the
badge on `queued` for this task.

```yaml
new_shell (main 4f4693cf):
  badge: mobile/lib/sync/widgets/sync_status_action.dart,
    isLabelVisible: queued > 0, label: queued
  glyph: health first; healthy idle reads the flag (U018); blocked is
    cloud_off_outlined whatever is owed
  queued: outbox rows; an edit becomes one when a pass seals it
  offline: the flush on leaving the foreground seals as it fails;
    staying in front, nothing seals, queued stays 0
  the_core_knows: has_undelivered_work, a bool, set by a queued row,
    an unsealed edit (SyncEngine::owes_edits, from the first
    keystroke) or an owed picture; no count of unsealed edits
old_client (frontend/, read in source, not on a device):
  badge: frontend/lib/sync/presentation/sync_status_icon.dart:58-60,
    isLabelVisible: pendingChanges > 0
  pendingChanges: record_snapshots rows (sync_repository.dart:248),
    written by snapshot_queue.dart's 5 s debounce, online or not
  offline: the crossed-out cloud with that number, the same sentence
ADR-0032:
  section 1: "the count on the badge where rows are queued"
  r2026-09-26: the flag feeds the glyph, headline, tooltip and exit
    question; "nothing of health, of the ladder in §2 or of the badge,
    which goes on counting rows"
  alternatives: "A count of the edits not sealed yet", rejected on
    2026-09-26
```

## The options

`30-plan.md` draws each against every status the core produces. In
short: (A) the badge shows while the flag is set, with the row count
where rows are queued and a dot with no number where none is — the
recommendation; (A2) that dot only where health is not healthy; (C)
the core seals on an unreachable pass, so the old client's number
comes back; (D) no mark. A count from a new core field is not among
them: ADR-0032 rejected it on 2026-09-26.

`v2.1` by the lead's placement. The old client had this, so if the
maintainer wants it in version 1 it moves before `F117`.

# Goal

Offline, with the app in front, the sync icon marks that edits made
here have not gone out, no later than the old client's badge did, and
ADR-0032 says what the badge reads.

# Acceptance Criteria

Written for the recommended option (A); a different answer from the
maintainer rewrites them before execution.

- The maintainer has confirmed the mark, and ADR-0032 has a Revisions
  entry saying what the badge reads and what that reverses of the
  2026-09-26 entry, with `revised:`, section 1 and `alternatives:`
  following, and `cairn adr check` clean.
- The badge is shown exactly while `Status.hasUndeliveredWork` is set:
  with the number of queued rows when `queued > 0`, and with no number
  otherwise. Widget tests on the fakes pin, each failing at the base:
  offline (blocked, `isOffline`, `queued` 0, flag set) shows a badge
  with no number over the crossed-out cloud; healthy idle with the
  flag set, and a picture owed alone, show the same; the flag clear
  hides it; `queued` 3 still shows "3".
- No core change and no bindings change: the core's half is the
  existing `an_edit_typed_offline_is_in_no_row_and_is_still_owed`.
- `mobile/doc/architecture/sync.md`, "An edit typed offline is in no
  row" and "A picture not uploaded yet has a section of its own", say
  what the badge reads.
- An emulator step is listed in the result and run: offline, type into
  a note, back to the list without leaving the app — the crossed-out
  cloud with a badge and no number; leave the app and come back — the
  number; online again — no badge once the pass has pushed.
- `cd mobile && fvm flutter analyze` is clean and `fvm flutter test`
  is green.

# Evidence

- `B138`'s `50-result.md`, Follow-up; `U018`'s `30-plan.md` D4 and the
  2026-09-26 ADR-0032 revision it wrote
- `mobile/lib/sync/widgets/sync_status_action.dart:47-49` (badge on
  `queued`); `frontend/lib/sync/presentation/sync_status_icon.dart:58-60`
  (badge on `pendingChanges`)
- `mobile/doc/architecture/sync.md`, "An edit typed offline is in no
  row"
- `doc/adr/0032-what-the-app-says-about-sync.md`: section 1, the
  alternatives, Revisions 2026-09-16 and 2026-09-26
- `core/crates/keepclone-core/tests/application_sync.rs`:
  `an_edit_typed_offline_is_in_no_row_and_is_still_owed`;
  `core/doc/architecture/application-api.md`, "Undelivered work is
  three questions, not one"
