# Decide whether a note's row gets a second stored form, so a reopen stops decoding every change the horizon holds

# Abstract

A note's row holds every change made inside ADR-0040's ninety-day
horizon, and opening the note decodes all of them. On the host, B109
measured about 1.74 µs for each keystroke the row holds. A phone is
likely three to five times slower. So a note typed into every day
opens more slowly the longer it has been in use. Google Keep does not
behave like this: a note opens at the same speed however often it was
edited. `B118` keeps the reopen within a bound but cannot remove the
cost, because the cost is in the form the row is stored in. Only a
second stored form would remove it, so this is a storage decision.

# Context

## What a reopen decodes, at 26eabe0

```yaml
core/crates/keepclone-core/src/account/notes.rs:290-297
  open_note -> stored_note -> engine.read_note -> from_local
core/crates/keepclone-document/src/loro/document.rs:156-161, 612-637
  opened_over: a blank document imports the whole row
core/crates/keepclone-sync/src/pass.rs:75
  HORIZON_MILLIS = 90 days: nothing inside it is ever cut
core/crates/keepclone-sync/src/compact.rs
  compaction cuts an idle note's row at now - horizon, no closer
```

B109's arms: the row decode went from 240 to 3,044 µs over 1,600
keystrokes, while the row's bytes grew 7%. The cost follows the number
of changes held, not the size of the row.

## Why it is a decision and not a fix

The row is also what the account syncs and seals (ADR-0040): a
checkpoint is the row as stored. A second form beside it would be
derived, device-local and invalidated whenever the row changes. That
is the same kind of structure `T027`'s index is. Candidate shapes,
none examined:

- **Accept it.** The horizon caps the history, and B118's bound caps
  the multiple. This is only a decision once the figure for a
  realistically long-lived note is known.
- **The state alone, beside the row.** Open from it and fetch the
  history only when a merge needs it. Loro's shallow form refuses a
  concurrent delta from before its root (B118's plan: rejected as a
  session form for that reason).
- **The editing form, cached.** Keep what B118's `for_editing`
  builds, so that a reopen skips the parse. Whether Loro offers any
  stored form of it has not been checked.
- **A shorter horizon for the local row than for the account.** This
  touches ADR-0040's horizon, so it needs a revision.

## Why v2 after F117, not v3

Nothing has shipped, so a second table or column costs a migration
step and nothing more. `T027` adds the first device-local table derived
from a note row, and the second is best decided while that pattern is
fresh. The cost is paid at open, not on every keystroke, and B118
bounds it. That is why this comes after the shell transition and not
before it.

## Open questions

- What does a reopen cost on a phone for a note a year old, edited
  daily? No figure exists.
- Does B118's editing-form decode change this term's slope? B118
  answers that, which is why this task depends on it.
  Partly answered 2026-09-25, from `B118`'s execution (`50-result.md`,
  Follow-up): a compacted note's reopen (checkout to the root, then the
  updates since it) costs 3.5 ms at 400 keystrokes held, against 1.5 ms
  for today's decode, and it grows more slowly. At small histories it
  costs more; its linear part is this task's question.

# Goal

A recorded decision on whether a note is stored in a second form so
that a reopen does not grow with the history the horizon holds. The
decision is backed by a figure on a phone.

# Acceptance Criteria

- The reopen is measured after `B118`, on the host and on a phone, for
  a note holding 1,600 and 20,000 keystrokes inside the horizon.
- The options above are argued with the maintainer against ADR-0040
  and `T027`'s index. The answer is recorded: an ADR if a form is
  added or the horizon moves, or the reason this is accepted, placed
  where `storage.md` readers find it.
- Any work the decision creates is filed as its own task.

# Evidence

- Found in `B118`'s preparation (2026-09-25; `10-description.md`, "The
  reopen stays linear in the history held", and `30-plan.md`,
  Boundaries: "the reopen's own linear cost (F1)").
- `B109`'s `40-log.md`: row decode 240 -> 3,044 µs over 1,600
  keystrokes, bytes +7%
- `core/crates/keepclone-sync/src/pass.rs:75`,
  `core/crates/keepclone-document/src/loro/document.rs:156-161`
- `T027`: the first derived device-local table
- ADR-0040: the horizon and what a checkpoint is
