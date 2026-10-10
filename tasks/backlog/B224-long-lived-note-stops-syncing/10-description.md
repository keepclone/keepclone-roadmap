# A list edited every day stops reaching the other devices after about three months, for good

# Abstract

A note that keeps growing every day, such as a shopping list whose
ticked items stay on it and which gains about 2,000 characters a day,
stops reaching the person's other devices after about three months (101
days). Its checkpoint then exceeds the server's size limit for one row,
the server refuses it every time, and the note's later edits stay on the
one device where they were typed. The sync screen shows the server's
code and offers Report, nothing the person can do to get the note
syncing again.

# Context

## What goes wrong

- A note's checkpoint is one row on the server. A checkpoint is the
  note's whole text plus every change of the last ninety days (the
  horizon, `HORIZON_MILLIS` in `core/crates/keepclone-sync/src/pass.rs`,
  ADR-0040).
- The server refuses a row whose `content_json` is longer than
  1,048,576 characters, with `content_too_large`
  (`SNAPSHOT_CONTENT_MAX_LENGTH`,
  `backend/src/main/kotlin/com/keepclone/backend/sync/dto/SyncDtos.kt`;
  ADR-0012, "A ceiling on `content_json`"). The record's whole group of
  rows in that push is refused, not only the checkpoint.
- The device holds the refused row as `RejectedPermanently`
  (`core/crates/keepclone-core/tests/application_rows.rs`,
  `a_rejected_row_reaches_a_shell_typed_and_with_its_code_verbatim`).
  The status's remedy is `Report`
  (`core/crates/keepclone-core/src/application/status.rs`). The sync
  screen says "The server would not accept this change. Reason:
  content_too_large." (`mobile/lib/sync/sync_words.dart`). Retry sends
  the same row, which is refused again.
- The note keeps growing, so the next checkpoint is larger still. From
  that day on, the note's edits never reach the other devices.
- ADR-0039 ("Cost accepted") says a note grown large is copied, because
  a copy is a new document without the history. That copy is not built.
- ADR-0012 argues the 1 MiB limit "refuses nothing a client would ever
  legitimately send", from a note at Keep's size with no history. Since
  ADR-0039 a checkpoint carries ninety days of history, so that argument
  no longer covers a note that grows daily.

## The figures

Source: T053's measurement (`50-result.md`, "Summary" and "Follow-up";
`40-log.md`), the arm `what_a_typed_character_adds_to_the_stored_note`
in `core/crates/keepclone-sync/tests/editor_write_cost.rs`, written up
in `core/doc/architecture/sync.md`, section "Ninety days of typing keep
a note under the row limit, and a list only just" (on T053's branch,
tip `8a107f3f`; not on main at `d2f62a40`). Profile: 2,000 characters a
day into one note, seven keystrokes a second, characters that do not
compress.

```yaml
sealed checkpoint after 90 days, content_json characters:
  list (words of six, scattered, kept):  983,299  (94% of the limit)
  journal (typed in sequence, kept):     535,469  (51%)
row limit reached after:
  list:                       202,843 characters, about 101 days
  journal:                    550,908 characters, about 275 days
  scattered single characters: 102,097 characters, about 51 days
                               (an upper bound: its cost rises with
                               the note)
  typed, then deleted:        never; past the horizon its checkpoint
                               stays the same size
history share of the list's checkpoint at 90 days: 48%
the note's state alone, with no history, reaches the limit at about
  373,000 characters
```

Removing the history from the checkpoint would therefore about double
the time to the limit for the list. It would not remove the limit.

## Against Google Keep

Google Keep stops a note at about 20,000 characters (from memory, not
verified for this task). This app has no such stop. The list above
holds 202,843 characters on the day it stops syncing, about ten times
what Keep allows. A note Keep allows never reaches the limit here.

## The mechanisms to choose between

No recommendation; the choice is a product decision.

| mechanism | gain | cost |
|---|---|---|
| Build ADR-0039's copy of a note grown large: past a size, the core replaces the note by a new document with its text and no history | Removes the stop for any note whose text alone fits a row; already decided in ADR-0039 | The copy is a new document: an edit another device made to the old one has to be merged into it or kept apart; undo and the history before the copy are gone; when to copy needs a size rule |
| Compact the history before the checkpoint: a checkpoint carries less than ninety days of changes, or none | Small change in the core; about doubles the time to the limit for the list (state alone fits to about 373,000 characters) | Moves the day, does not remove it; a shorter history weakens ADR-0040's horizon, so a device offline longer than the new horizon can no longer merge |
| A bigger row limit on the server (`SNAPSHOT_CONTENT_MAX_LENGTH`) | One constant and its test; ADR-0012 revised | Moves the day, does not remove it; every device downloads, decrypts and stores a larger row; ADR-0012's argument for the number has to be made again |

## Placement

Proposed for v2.1. The note's later changes are lost to the other
devices, and v2.1's scope rule lets a found task in only if it loses
data or blocks a task there. It needs a design-sparring round before it
is prepared, since the mechanism is a product decision.

Related, not a dependency: U015 makes a sync the server refuses every
time turn amber after a day and red after a week (RFC013); this
note's refusal is one such case.

# Open questions

- Which mechanism, or which combination. For example, a copy alone, or
  a copy plus a stop like Keep's.
- Whether a length stop like Keep's (about 20,000 characters) is a
  mechanism of its own. The table above does not weigh it.
- What the person sees on the day a note is copied, or stopped, and on
  the other devices.
- What happens to the note that is already refused on the day the fix
  ships. Nothing has shipped, so this is about the design, not about
  migration.

# Goal

A note edited every day for any length of time keeps reaching the
person's other devices. Where the app cannot carry a note any further,
it says so in words the person can act on, before the edits stop
syncing.

# Acceptance Criteria

To be rewritten once the mechanism is chosen. What any choice must
show:

- A note grown past the size where its checkpoint would exceed the row
  limit still syncs its later edits to a second device, shown in a test
  of the core against the fake server with the backend's limit.
- No row the core seals for such a note is longer than the server's
  limit.
- The docs that state the limit and its reason agree with the chosen
  mechanism: ADR-0012's ceiling section, ADR-0039's "Cost accepted", and
  the `sync.md` section T053 added.

# Evidence

- T053, `50-result.md`, "Follow-up": a list reaches the row limit after
  about 101 days; its rows are then refused `content_too_large` for
  good.
- `SNAPSHOT_CONTENT_MAX_LENGTH = 1_048_576` in `SyncDtos.kt`; the refusal
  in `SyncService.kt` (`contentJson.length >
  SNAPSHOT_CONTENT_MAX_LENGTH`); `SyncApiTest.kt` tests the ceiling.
- The device's hold for a permanent refusal and its `Report` remedy, in
  `application_rows.rs` and `status.rs`, at `d2f62a40`.
- ADR-0039, "Cost accepted": "a note grown large is copied". `git grep`
  at `d2f62a40` finds no code that copies a note by its size.
