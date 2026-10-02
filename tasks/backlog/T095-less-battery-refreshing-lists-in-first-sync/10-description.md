# Spend less battery refreshing note lists during a first sync

# Abstract

During a first sync, every page of notes pulled from the server rebuilds
each open note list from all the notes received so far, so 10,000 notes
rebuild the lists about a hundred times instead of once. With two lists
open the sync's work grows from 5.6 s to 9.9 s on a development
computer, about 77% more, and so more battery and heat on a phone,
though no action waits on it. Which fix to take (rebuild once at the
end, less often, or only for the page's notes) is the maintainer's
choice, because rebuilding once at the end keeps the list still until
the last page.

# Context

Found in `F151`'s execution and review. Read on
`feat/F151-park-the-record-pass` (tip `2e0e72f8`).

```yaml
core/crates/keepclone-core/src/application/record.rs (F151):
  138      record_events(stepped.applied || ended.is_some())
  194-214  record_events: reproject(Origin::Remote) when a step applied
           rows, and at the pass's end; "a rebuild walks every note the
           views list"
core/doc/architecture/application-api.md (F151):
  1385-1394 "On a first sync of 10,000 notes the reprojection per page
           is 44% of the pass ... Reprojecting once at the drain instead
           would give that back and leave the list still until the last
           page, which is a behaviour this page does not choose"
  1396-1406 the table below
```

```yaml
a first sync, release, host, ms, median of 3 (fake server, no network):
                          the whole pass   its longest step   steps
  N = 1,000,  two views        496               54              12
  N = 1,000,  no view          436               43              12
  N = 10,000, two views       9857              162             102
  N = 10,000, no view         5563              101             102
taken by: what_a_command_waits_behind_a_record_pass
  (core/crates/keepclone-core/tests/keystroke_over_a_session.rs)
```

At 1,000 notes the cost is 60 ms of 496 ms. It only matters at the
account sizes where the walk is long.

## Options (the maintainer's call)

| Option | What the person sees | Cost |
|---|---|---|
| **As built** | The list fills page by page as the first sync comes in, as each page lands | the walk per page: +77% CPU at 10,000 notes, +14% at 1,000 |
| **Once at the drain** | The list stays as it was until the last page, then fills at once. At 10,000 notes on a phone that could be many seconds of an empty or stale list | none beyond the held pass's one walk |
| **Throttled** | The list fills in jumps, at most every N pages or M ms, and at the drain | a walk per jump; N or M to choose, and a timer or counter in the pass |
| **Only the page's notes** (`T092`'s incremental projection) | As built | about one page's notes per step. Needs T092's projection from what changed, which is designed for keystrokes and not yet built |

How Keep behaves on a first sync is not checked here. Whether it
fills the list progressively should be looked at before choosing.

## Placement: v2.1

A first sync of 10,000 notes is beyond the accounts version 1 serves.
`T094` (v2.0) measures 1,000 notes on a phone, where this costs about
60 ms in all on the host. If T094's phone figure shows the per-page
walk hurts at 1,000, this moves up.

## Related costs: the transfer steps' rebuilds (added 2026-09-26)

`B171` (its `50-result.md`, Findings to file, 2 and 3) made a transfer
step rebuild the views when the attachment standing moved, and the
standing now includes which pictures the account deleted that this
device holds no bytes for. Two rebuilds of the same kind as the
per-page one follow, both a walk of every note the views list:

```yaml
core/crates/keepclone-core/src/application/transfer.rs (main 77dfd0f6):
  63, 80   before = attachment_standing(), read ahead of each step
  170-179  pictures_moved: before != after
  192-205  transferred: reproject(Origin::Remote) when pictures_moved
a_free_of_an_unnamed_deleted_marker: >-
  when the edit that removed a picture arrives, the next transfer's
  free forgets its deleted_on_account row; the standing moves, and that
  step rebuilds the views although no card changes (the pull already
  rebuilt them). One walk per such free.
a_first_sync_of_an_account_with_deleted_pictures: >-
  each download step answered deleted (410) moves the standing and
  rebuilds the views: one walk per deleted picture the device learns
  about. Unmeasured.
```

They are folded in here rather than filed alone because the fix is
the same question - how often a sync step may walk the views - and an
option chosen for the pulled pages (once at the drain, throttled, or
only what changed via `T092`) answers them too. The first costs one
walk per removal and is harmless on its own; the second grows with the
account's deleted pictures and matters only where the per-page walk
does.

## Neighbours

- `T092`: incremental projection. If it lands first, the fourth option
  costs nothing extra and this task may close into it.
- `T093`: the note index's cold fill, the other 10,000-note finding.
- `T094`: the phone measurement that decides whether this moves.

# Goal

A first sync's per-page re-projection costs no more than the option
the maintainer chooses allows, and the person sees the list behave
the way that option says.

# Acceptance Criteria

- The maintainer's option is recorded in this task before it is
  prepared.
- `what_a_command_waits_behind_a_record_pass` at 10,000 notes, two
  views, shows the whole pass within a margin of the no-view figure
  that the chosen option states (unless "as built" is chosen, in which
  case this task closes with the reasoning written into
  `application-api.md`).
- The two transfer-step rebuilds above are measured or weighed under
  the chosen option, and either follow it or `application-api.md` says
  why they stay.
- `application-api.md`'s paragraph says which behaviour was chosen,
  and drops "a behaviour this page does not choose".
- A test pins what the views raise during a multi-page first sync
  under the chosen option (after every page, at the throttle, or only
  at the drain).
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- `F151`'s `50-result.md`, "Measurement" and "Findings to file",
  `reprojection_per_page`
- `core/crates/keepclone-core/src/application/record.rs:138, 194-214`,
  `core/doc/architecture/application-api.md:1385-1406` (F151's branch)
- Depends on `F151`: the per-page step exists only there
