# Plan — B051

## Analysis

```yaml
today:
  RemoveLabel:  application.rs:336 -> notes.rs set_label ->
                Account::set_note_label(note, id, false) ->
                NoteWrite::Label { id, carried: false }: the one id
  AddLabel:     the same path, carried: true; writes the id verbatim,
                an alias's included (no normalisation)
  on a merge:   keep_labels (keepclone-sync account_records.rs) writes
                the loser `merged:<survivor>` in the labels record only;
                no note is touched - ADR-0018, and it stays so
  on read:      resolve_carried/names_of/carries resolve every carried id
  precedent:    Labels::purge (keepclone-document account/labels.rs)
                answers every id resolving to the target, and
                Account::purge_label strips them all, stored and open
messages:       none change: no regeneration, not the runs-alone slot
```

## Decided here

```yaml
where the rule lives (the one real fork):
  A, taken: Account::set_note_label resolves; one write, as purge_label
  B: application/notes.rs sends a write per id - N commits for one tap
  C: a document-crate op - needs the labels record inside a note op
set taken off:  every id resolving to the target, plus the id given
AddLabel:       as given - ADR-0018; Labels lists no alias to a shell
on a merge:     notes resolved on read, never rewritten - ADR-0018
```

## Implementation Strategy

1. Factor purge's set out of `Labels::purge` into one `Labels` method
   answering every id that resolves to where a given id resolves
   (empty when it resolves to nothing). `purge` calls it.
2. `account/labels.rs` asks it of the record (`labels_view`).
3. `set_note_label` for `carried: false` takes off that set ∪ the id
   given, in one `apply_to_note`: on the stored note every
   `editor::remove_label` then one engine write if anything changed;
   through an open session one `remove_label` per id, as
   `purge_label` does. `NoteWrite`'s removal carries the set.
4. `set_note_label`'s doc says removal resolves; `application-api.md`
   "Labels, and the names..." gains the claim as a heading and a
   `trap:` binding `account/notes.rs` (`doc/architecture/traps/`).

## Against F128 (ready, not landed)

- F128's factored helper is the *projection* rule (carried ids to
  *active* survivors, in `application.rs`). B051 needs its inverse on
  the *write*, in `account/`, which cannot call up into `application`,
  unfiltered (a trashed label's alias comes off too). Both rest on
  `Labels::resolve`; B051 reuses purge's set, not F128's helper, and
  depends on nothing in F128's branch.
- Overlap is `tests/application.rs` only (both append). **B051 first
  is cheaper**: small, outside the slot, F128's rebase is an append.
  If F128 is on main first: rebase, keep both test blocks, use any
  "ids resolving to" helper it added in the document crate instead of
  a second, and add one assertion that `LabelsCarried` over the note
  answers `None` after the removal (F129's need). Generated files are
  never touched either way.

## Files to Modify

```yaml
keepclone-document/src/account/labels.rs: the factored set
keepclone-core/src/account/labels.rs:     the account's read of it
keepclone-core/src/account/notes.rs:      set_note_label, NoteWrite
keepclone-core/tests/application.rs:      the tests below
core/doc/architecture/application-api.md: the paragraph and trap
read only: application.rs, application/notes.rs, application/views.rs
```

## Task Checklist

- [ ] Baseline: the done gate below, before any edit
- [ ] The tests below, written first and seen red for the right reason
- [ ] Factor the set out of `purge`; purge's tests stay green
- [ ] The account read and the resolving removal; the tests go green
- [ ] Doc comment, `application-api.md` paragraph and trap
- [ ] The done gate

## Load-bearing tests (claim; mutation a reviewer repeats)

Fixture as `a_note_carrying_an_alias_of_the_label_is_in_its_view`;
driven through `Command`; "neither" read on `Account::note(..).labels`
and the card's `labels`.

| claim | mutation |
| --- | --- |
| merged; note given the loser; remove the survivor: neither id, no chip | remove only the id given (today) |
| a note carrying both ids ends with neither | stop at the first match |
| the same on a note an editor holds open | resolve on the stored branch only |
| a note carrying the loser, remove the loser: gone | take off only the resolved survivor |
| an id the labels record does not know still comes off | drop the id given from the set |
| `AddLabel` of the loser writes the loser, one id | normalise adds |
| purge still strips aliases (existing tests) | break the factored set |

## Boundaries

- Core only; no shell. No change to `Command`, `Reply`, `Failure`,
  `CoreEvent` or any value type; `api.rs` and generated files untouched.
  If one proves unavoidable, stop and say so: it joins the runs-alone slot.
- Unchanged: `AddLabel`'s path, `keep_labels`, `resolve_carried`/
  `names_of`/`carries`, `NoteOperation::RemoveLabel` (the raw editor
  op, unreachable from `Command`), and what `purge_label` does.

## Definition of done

```sh
export CARGO_TARGET_DIR={keepclone}/agent2/core/target
cd core && cargo fmt --check                              # clean
cd core && cargo clippy --all-targets -- -D warnings      # clean
cd core && cargo test                                     # all green
git diff --stat d9e5509 -- core/bindings \
  mobile/packages/keepclone_core/lib/src/rust             # prints nothing
```

No regeneration, no Flutter gate. After a rebase onto F128, diff from
the main commit rebased onto instead of `d9e5509`.

## Open to veto

| # | default taken | the other way |
| --- | --- | --- |
| V1 | the rule in `Account::set_note_label`, one note write | resolve in `application/notes.rs`, one write per id |
| V2 | removal takes off the id given too, so an unresolvable id still comes off | only ids that resolve |
| V3 | a trashed label's aliases come off with it (no active filter) | only an active label's |
| V4 | `AddLabel` writes the id as given | normalise to the survivor |
| V5 | an open note: one undo step per id taken off, as `purge_label` | one undo group for the removal |
| V6 | B051 lands before F128 | after, with the `LabelsCarried` assertion |

## Risks

- An open note carrying both ids takes two undo steps; the first undo
  brings the label back, the second shows nothing. Rare; V5.
- A concurrent add of the loser elsewhere keeps the label: add wins.
