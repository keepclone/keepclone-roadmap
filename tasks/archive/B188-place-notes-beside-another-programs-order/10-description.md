# Place notes where expected beside one ordered by another program

# Abstract

A note's place in the manual order is stored as a short text that this
app always writes in one form; a note synced from another build or
program can carry one it never writes, such as an empty text. Each part
of the app then reads it its own way: the list sorts it as plain text, a
drag beside it fails with an internal error, a new note or a conflict
copy beside it gets no place at all, and with an empty one a new note
meant for the top lands among the other notes instead. A move that names
no neighbouring note also puts the note in the middle of the order,
whatever the account holds.

**Deprecated, 2026-10-03.** `U021` was decided: every note has a rank,
as a guarantee of the data model, and the core ranks a pulled note
whose rank is missing or one it would never mint (ADR-0015 r4). No
foreign rank then survives a pull, so none of the readings below can
occur. Its one other part, a move naming neither neighbour, moves into
`U023` unchanged, which builds the guarantee. The readings below stay
as the record of what a foreign rank did.

# Context

Found in `B085`'s preparation, 2026-09-27 (its `30-plan.md`,
Boundaries: "A rank `rank_between` refuses (foreign, `""`, ending in
`a`) is not handled here"; Risks: "A foreign lowest rank"). `B085`
ranks the unranked run on a move and keeps these readings unchanged.

```yaml
read at eb105d44:
  core/crates/keepclone-document/src/rank.rs:
    rank_between refuses a bound outside a-z (OutsideAlphabet) or
    ending in 'a' (EndsInLowest); None or "" is no bound
  core/crates/keepclone-core/src/application/views.rs:196-200:
    Axis::Rank(Option<String>) - any text sorts as a string; "" before
    every other rank, None before that
  core/crates/keepclone-core/src/account/notes.rs:
    rank_in (:1036): any MetaValue::Text is the rank, "" included
    rank_of (:968): hands it on to rank_between; a refusal answers
      the MoveNote Internal, nothing written
    rank_above_every_note (:1021): rank_between(None, lowest).ok() -
      a refused lowest leaves the new note unranked; a lowest of ""
      mints "n", among the ranked notes rather than above them
  core/crates/keepclone-sync/src/fork.rs:302-330 rank_above_every_note
    the conflict copy's: the same .ok(), the copy keeps the note's rank
  the checklist (editor/ranks.rs): reads such a rank as none, and
    re-ranks the line with the placed one (D16) - per B085's
    preparation, not read at the line here
```

```yaml
the readings, one foreign rank at a time:
  ending in 'a', e.g. "ca":
    view: sorted as a string        move beside it: Internal
    new note below it: unranked (then B085's run)
  "":
    view: first of the ranked       move beside it: no bound -> can
    new note: "n"                   land above it, though the view
                                    shows it first
  outside a-z e.g. "N1":
    view: sorted as a string        move beside it: Internal
```

**How such a rank arises.** Nothing this build writes: the old client
refused a note without a proper rank at the payload (F026), and every
rank `rank_between` returns is inside its own rules. It comes from a
record another build or another implementation wrote, which the core
admits (ADR-0024 holds only what cannot be applied, and a rank is a
text register that applies).

**Against Keep.** Keep's order is the service's; a note it shows in a
place is where a drop beside it lands.

## Open questions

- **The one reading.** The default: a rank `rank_between` would refuse
  is read as no rank everywhere — the view sorts it with the unranked
  notes, and B085's run ranks it with them on the next move beside
  it — so each path meets one case it already handles. The
  alternative: normalise such ranks when a pull applies them, which is
  a write no command asked for and is U021's question.
- **`""`.** Whether it is "no rank" (the default above) or a rank the
  mint must place against; `rank.rs`'s "`""` is no bound" is shared
  with the checklist and `rank_above_every_note` and may not move.

## Widened, 2026-09-27: a move naming neither neighbour

Found in `B085`'s execution (its `50-result.md`, Findings): a
`MoveNote` with `previous_note_id` and `next_note_id` both `None`
reaches `rank_between(None, None)` through `rank_of`
(`account/notes.rs:1066-1078` at `4f4693cf`) and mints `"n"`,
whatever the account holds. The note then stands mid-account in any
view that shows it beside others, not where the drop put it. It is
the same "no bound" reading as `""` above, from the other side: no
bound is read as the middle of the alphabet rather than as "the only
note here".

Whether a shell sends it is unchecked. `CardDrag.moveIn`
(`mobile/lib/notes/list/drag/card_drag.dart:204-213`) names `null` at
a section's ends, so a section holding only the dragged note gives
(None, None) if the drop is a move at all; `_inOrder` (178-191) gives
it when neither neighbour is still in the view. A test on the shell
side says which is reachable. The core's answer should not depend on
it: the default is that (None, None) keeps the note's own rank when it
has one, and otherwise ranks it where the view already shows it.

# Goal

A note carrying a rank this build did not mint stands in the view
where every drop, new note and copy beside it expects it to stand.

# Acceptance Criteria

- For each of `""`, a rank ending in `a` and one outside `a`-`z`: a
  test places a note by `MoveNote` directly before and after it, and a
  new note above every note, and each lands where the manual view then
  shows it; no answer is `Internal`.
- The note carrying the foreign rank keeps its place against every
  other note, until a move ranks it.
- A `MoveNote` naming neither neighbour does not move the note among
  the notes the view shows beside it (a core test over an account of
  several ranked notes); whether a shell drop can send it is named in
  the result.
- `core/doc/architecture/` says how a rank this build did not mint is
  read, on the page that describes ranks, as a heading stating it.
- The `cd core` gates in `CLAUDE.md` are clean.

# Evidence

- `B085`'s `30-plan.md`, Boundaries and Risks, 2026-09-27
- `rank.rs:1-70`, `views.rs:196-200`, `account/notes.rs:968-1041`,
  `keepclone-sync/src/fork.rs:302-330` at eb105d44
- `F026`'s `10-description.md`, "Settled" (2026-08-15): the old client
  required a rank on every note
- `B085`'s `50-result.md` (Findings: "A move naming neither
  neighbour"), and `account/notes.rs:1066-1078`,
  `mobile/lib/notes/list/drag/card_drag.dart:178-213` at `4f4693cf`,
  2026-09-27
