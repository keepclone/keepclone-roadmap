# Plan: B115

Prepared against `d04fe2b`. Line numbers are from that commit. Core
only: no message change, no shell change (both argued below).

## Analysis

Ranked by how much of the fix each site carries.

```yaml
1 the tie of the rebase (core/crates/keepclone-core/src/application/view_log.rs):
  116-130 ViewLog::rebase: every kept entry of the field against the
          applied operation, `transform(entry, op, First::Left)` and
          `transform(op, entry, First::Right)` - the entry's text goes
          first in both halves, fixed. 119-125 the comment tying that to
          Anchoring::Forward
  414-423 First; 432-481 transform: already parameterised on who goes
          first; nothing to change in it
2 the mapping of an insertion point (view_log.rs):
  218-272 rebase_operation: InsertText 229-232, SplitLine 244-246 and
          TitleInsert 254-257 map Forward; DeleteForward 241-243 Forward
          (kept); Backspace 238-240 Backward (kept); ranges through
          map_range (no tie) and over() 280-285 (Forward..Backward, kept)
  179-208 map_offset: Backward stops before an insert exactly at the
          position (192-194); a position inside a delete returns at once
          (200-202), before any insert the same delta makes after it
  28-40   Anchoring's doc: "A held caret is neither" - B094 left the
          operation's rule standing apart from the caret's
3 the one place that knows the document (core/crates/keepclone-core/src/application/editor.rs):
  254-276 held_offset: before = map Backward, after = map Forward; after
          when they differ and `before` starts a line in the document
          (account.note_starts_a_line), else before. B094's rule, today
          used by hold_caret (224-252) alone
  142-169 edit: rebased (372-390) maps the operation only when the view
          is not current; account_for (392-422) then forget_before(view)
          and log.rebase(field, in_view delta) - the rebase reads the
          operation in the VIEW's coordinates, and nothing carries the
          tie from rebased to account_for today (none was needed: it
          was a constant)
  rebase_operation is a pure function of the log; the line-start test
  needs the document, so the per-operation tie is decided in editor.rs,
  as held_offset decides the caret's
4 docs stating the old tie:
  core/doc/architecture/application-api.md:758-764 "The tie is answered
    the same way in both directions" (the other device's text goes
    first); 766-773 "A held caret ties the other way ... Only the caret"
  core/doc/architecture/document.md:1101-1104 (HoldCaret ties the same
    way through the view log); 1131-1134, the trap's last sentence
    ("Anything that holds a caret by offset against an older view has
    to decide the same way against the document")
  view_log.rs:28-35, 119-125, 414-418, 613-616 (doc comments)
```

**No message change.** `Command::Edit { note_id, operation, view }`
(`messages.rs:139-142`), `Command::HoldCaret` (153-157) and
`Reply::Edited` (530) keep their shape: the tie is where the core
writes an offset the shell already sends, decided from the log and the
document, which the core alone holds. No binding is regenerated.

**No shell change.** The shell sends the same operations; what moves is
where the core writes them. After the keystroke the shell holds its
caret against the view it names (`_holdCaret`, B103's carry), and that
hold maps through the entry the new rebase left behind, so it resolves
after this device's own character (`Wonde|REMOTE`) with no shell code
involved. A `SplitLine` in a row takes its caret from the answer
(`decidesCaret`, `open_note_editor.dart:1166`), which is document
coordinates already. B094's D2 keeps a composing region a change only
touches, so `Wonde` + `REMOTE` against its end keeps the region.

**Convergence is not at stake.** The rebased operation is written into
a document that already holds the other device's text, so it is a
Loro op whose neighbours both replicas know: every device integrates it
at the same index. Loro's own interleaving (by peer) decides only
inserts neither side had seen, and the view log is not involved in
those (B041's plan: "Loro's own interleaving rule never sees the two").
So whichever device places second decides, and the other reads the
same text. Both peer orders are still pinned, to show the answer is the
transform's and not a peer tie-break that happened to agree.

## The rule, case by case

`|` is the caret the shell drew; the remote change was absorbed before
the operation, which names the older view. "d04fe2b" is today.

```yaml
# insertion points (InsertText, TitleInsert; SplitLine keeps Forward, V1)
split word  Wond| + REMOTE at 4, e:        d04fe2b WondREMOTEe   B115 WondeREMOTE
mid-word    Wo|nd + X at 2, e:             d04fe2b WoXend        B115 WoeXnd
two inserts Wond| + AA at 4, BB at 4, e:   d04fe2b WondBBAAe     B115 WondeBBAA
            (BB after AA instead):         d04fe2b WondAABBe     B115 WondeAABB
remote return at the caret
            Wond| + \n at 4, e:            d04fe2b Wond\ne\n     B115 Wonde\n\n
                                           (e no longer jumps to the other device's line)
a return typed at the tie (V1, decided 2026-09-26: Forward, Keep's way)
            Wond| + REMOTE, SplitLine 4:   both WondREMOTE\n|
            checklist milk| + " 2L":       both "milk 2L",""  (new row empty)
D1 row start, a checklist return above
            milk\n|tea + \n at 5, e:       both milk\n\netea (e on tea's row)
            the same with oats\n at 5:     both milk\noats\netea
D1's cost   milk\n|tea + REMOTE at 5, e:   both milk\nREMOTEetea
note start  |Oat milk + "oat " at 0, Z:    both oat ZOat milk
automatic marker (the core's own unseen change)
            1. milk, return, oats at 8:    both 1. milk\n2. oats
title       Shop| + XX at 4, !:            d04fe2b ShopXX!       B115 Shop!XX
            |Shop + "The " at 0, !:        d04fe2b The !Shop     B115 !The Shop
                                           (a title has no line start)
# positions that do not take the rule
remote delete spanning the caret
            Wo|nd - 1..3, e at 2:          both Wed
remote delete of the character before the caret
            Wond| - 3..4, e at 4:          both Wone
DeleteForward at the tie
            Wond|\nx + REMOTE, del-fwd 4:  both WondREMOTEx (never the R)
Backspace at the tie
            Wond| + REMOTE, backspace 4:   both WonREMOTE
a range (DeleteText, marks):               unchanged (map_range, over())
# two operations in one window, and the other device's side
paste a\nb  Wond| + REMOTE at 4:           d04fe2b WondREMOTEa\nb  B115 Wonda\nREMOTEb
            (the \n makes b's point a line start, and D1 sends b after
             the remote text; a cost, a finding - below)
word replaced from its first letter
            wond| at a line start + REMOTE, delete 0..4 + Wonder at 0:
                                           both REMOTEWonder (D1)
            the same mid-line (milk wond|): d04fe2b milk REMOTEWonder
                                           B115 milk WonderREMOTE
remote delete-and-replace over the caret:  not pinned - the answer follows
            the delta's spelling (delete then insert: before; insert then
            delete: after), and the held caret takes the same map, so the
            two agree; B094 left the same case unpinned
the reverse race (the other device's view of the same tie)
            A types e at Wond| and pushes; B's core absorbs it; B's shell
            sends REMOTE at 4 against its older view:
                                           d04fe2b both WondeREMOTE
                                           B115 both WondREMOTEe
            (B's text goes before the e B had not seen, as A's e went
             before the REMOTE A had not seen: the device that places
             second keeps its text at its caret, and the other reads it)
both typed before either imported:         Loro's peer order, no view log;
                                           unchanged
```

Keep: not checked, and cannot be: Keep shows no remote caret, and its
window (if any) is not observable by hand. Keep's list items are
separate texts, so a return at an item's end there makes a new item
after the item whatever another device appended to it — which is why
the maintainer decided V1 (below) for Forward on 2026-09-26.

## Implementation Strategy

1. **One decision for the caret and the insertion point.** Lift the
   body of `held_offset` into a helper in `editor.rs` that answers the
   tie (`Anchoring`) for a position of a field computed against a view:
   `Backward`, except in the body where the two mappings differ and the
   `Backward` one is a line's start in the document, then `Forward`;
   the title is always `Backward`. `held_offset` becomes that helper
   plus one `map_offset`. Where `before == after` the answer is
   `Backward` (as `held_offset` answers today); either is consistent,
   as long as the map and the rebase read the same one.
2. **The typed insertion arms take it.** `rebase_operation` maps
   `InsertText` and `TitleInsert` with the tie the caller decided;
   `SplitLine` keeps `Forward` and passes `Forward` to the rebase (V1,
   the second rule, one match arm); every other arm keeps its anchoring
   (`Backspace` Backward, `DeleteForward` Forward, ranges through
   `map_range` and `over`).
   The decision runs only when the view is not current: the ordinary
   keystroke still costs one comparison and no document read.
3. **Both halves of the rebase read the same tie.** `ViewLog::rebase`
   takes it: `Forward` is today's pair (the entry first in both calls),
   `Backward` flips both (`transform(entry, op, First::Right)`,
   `transform(op, entry, First::Left)`). `edit` carries the tie from
   `rebased` to `account_for`. For an operation that writes no insert
   the value is immaterial (a deletion never ties, `transform`'s doc),
   and the plan does not care which it passes.
4. **An account error from the line-start read is refused as the
   hold's is** (`refused(error, note_id)`), never folded into
   `ViewOutOfDate`, which would send the shell to re-read for a note
   that is not open.

Rejected on the way:

```yaml
the tie inside rebase_operation, from the log alone:
  the line-start test needs the document; the log holds deltas with
  lengths, not text
a per-entry tie (decide at each unseen change):
  B094's rule is decided once, on where the position ends up; a
  per-entry answer is a third rule the caret does not follow, and the
  rebase would need the list of them
the line-start exception refined to "after only when the remote text
  ends a line" (both `before` and `after` line starts):
  removes the paste and first-letter-replacement costs, but turns the
  automatic list marker case red - the marker is an unseen change at a
  line start that does not end in a \n, and "oats" typed after a
  return would land before "2. " (1. milk\noats2. ); it also parts the
  keystroke's rule from the caret's, which the anchor cannot follow
pure Backward (no exception) for operations:
  the D1 keystroke lands on the other device's new row, and the marker
  case goes red as above
a message field for the tie: nothing a shell could choose
```

## Files to Modify

```yaml
core/crates/keepclone-core/src/application/view_log.rs:
  Anchoring's doc (one rule for a typed insertion and a held caret;
  Forward left to a return, DeleteForward and a range's start, and why
  a return keeps it: Keep's items); rebase takes the
  tie, its comment redone; rebase_operation's insertion arms take the
  caller's tie; First's doc; the unit test's doc (613-616) and a
  sibling pinning the op-first pair
core/crates/keepclone-core/src/application/editor.rs:
  the shared tie decision, held_offset over it, edit/rebased/
  account_for carrying it
core/crates/keepclone-core/tests/application_view.rs:
  new tests, the flipped ones, the property test's model
core/crates/keepclone-core/tests/support/two_devices.rs:
  only if the peer order cannot be pinned without it - a device on a
  file database whose `peer_id` meta row is written first
  (`<settings_id> <peer>`, as keepclone-sync/tests/peer.rs:79-85
  writes one)
core/doc/architecture/application-api.md: 758-773 and a trap (below)
core/doc/architecture/document.md: 1101-1104, 1131-1134
```

## Tests

Each new one is seen red on d04fe2b where the table says the answer
moves, and each names the mutation a reviewer repeats to see it red
again. All in `application_view.rs` through `Session::dispatch`.

```yaml
split word, both peer orders:
  claim: Wond| + remote REMOTE + e against the older view reads
         WondeREMOTE, and a caret held after the e resolves to 5
  red on d04fe2b: yes
  mutation: InsertText's arm back to Forward
reverse race, both peer orders:
  claim: the other device, an application with its own view log,
         absorbs this device's e and sends REMOTE at the same offset
         against its older view; both devices read WondREMOTEe after a
         pass each way
  red on d04fe2b: yes (both read WondeREMOTE)
  mutation: InsertText's arm back to Forward
the composing pair, one entry:
  claim: ab + XX at 1, then Y at 1 and W at 2 against one older view,
         reads aYWXXb (W stays against the Y typed before it)
  red on d04fe2b: yes (aXXYWb)
  mutation: the rebase's entry half left entry-first while the map
            flips (reads aYXXWb)
the composing pair, two entries:
  claim: ab + XX at 1 + the other device deleting that XX, then Y at 1
         and W at 2 against one older view, reads aYWb
  red on d04fe2b: no - it guards the pair
  mutation: the rebase's operation half left entry-first while the
            entry half flips (reads aWYb)
D1 keystroke:
  claim: milk\ntea + oats\n landed at 5, x at 5 against the older view,
         reads milk\noats\nxtea
  red on d04fe2b: no - must stay green
  mutation: the line-start exception dropped for operations (reads
            milk\nxoats\ntea; row 22's marker test goes red with it)
title:
  claim: Shop + XX at 4 + ! at 4 reads Shop!XX
  red on d04fe2b: yes
  mutation: TitleInsert's arm back to Forward
a return at the tie (V1, decided 2026-09-26):
  claim: Wond + REMOTE at 4 + SplitLine 4 reads WondREMOTE\n, and the
         answer's caret is 11; a checklist milk + " 2L" appended at 4 +
         SplitLine 4 reads "milk 2L" and an empty row
  red on d04fe2b: no - must stay green
  mutation: SplitLine's arm given the keystroke's tie (reads Wond\nREMOTE
            and "milk" / " 2L")
DeleteForward and backspace at the tie:
  claim: the table's two rows
  red on d04fe2b: no
  mutation: DeleteForward's arm flipped to the insertion tie
```

"Both peer orders" means the same test with the two devices' peers
swapped, as `keepclone-document/tests/convergence.rs:95` runs its ties;
how the peer is pinned is the executor's (the file-database meta row
above is one way).

Existing tests that pin the old tie and flip, each named in the log
with its old and new answer:

```yaml
application_view.rs:
  an_opening_position_holds_on_to_the_text_that_followed_it (row 3):
    Oat oat Xmilk -> Oat Xoat milk; its name and doc restate the rule
  a_second_operation_lands_after_the_first_through_two_unseen_changes:
    aXWY -> aWYX
  a_delete_beginning_where_the_other_device_inserted_keeps_that_text:
    aXXWc -> aWXXc
  every_character_ends_up_where_the_two_devices_put_it: the model's
    "a local insertion goes immediately before the local character it
    was typed in front of" becomes "immediately after the local
    character before it; at offset 0 (the note's start, a line start)
    before the first local character" - seeds unchanged
view_log.rs unit test two_insertions_at_one_position_put_the_entrys_text_first:
  transform is unchanged, so it stays green; its doc stops calling it
  the rule
stays green, and must: row 13 (the note's start), row 22 (the marker),
  a_range_end_tied_to_a_remote_insertion_leaves_the_next_operation_alone
  (ZXXWbc, held by D1 at the note's start), every other row, and every
  B094 test (application_view 647-674, application_editor's caret
  tests, keepclone-document/tests/session.rs)
```

## Documentation

- `application-api.md`: the two paragraphs at 758-773 become one rule
  — a typed insertion and a held caret computed against an older view
  go before text another device put exactly there, except on a line's
  start; a return goes after it, so the new row is empty as in Keep;
  both halves of the rebase read the tie the mapping chose — with the
  paste cost named. Under the existing trap "An offset is
  counted in the view the operation names", a new heading stating the
  claim, e.g. **"An insertion's tie is decided once, and both halves
  of the rebase read it"**, with a `trap:` block binding
  `core/crates/keepclone-core/src/application/view_log.rs` and
  `core/crates/keepclone-core/src/application/editor.rs`: the map and
  the transform disagreeing leaves the log in a frame nothing stands
  in, and no single-operation test sees it.
- `document.md`: 1101-1104 names the keystroke beside `HoldCaret`;
  the trap's last sentence (1131-1134) says "holds a caret or places an
  insertion by offset".

## Task Checklist

1. Baseline the three core gates on the untouched tree; record counts.
2. Write the new tests; record each red (or green where the table says
   it must stay) in `40-log.md`.
3. The shared tie decision in `editor.rs`, `held_offset` over it; B094's
   tests green.
4. `rebase_operation`'s insertion arms and `ViewLog::rebase` take the
   tie; `edit` carries it. New tests green.
5. Flip the four existing tests and the property model; see each
   mutation in the Tests table turn its test red, and record it.
6. Docs and the trap; the gates.

## Boundaries

```yaml
messages.rs, core/bindings/, mobile/ (all of it):
  untouched - no message, no binding, no shell change
keepclone-document (anchor, resolve, starts_a_line):
  untouched - the held caret's rule is B094's and stays as it is
view_log.rs transform, map_offset, map_range, over, written_by:
  no behaviour change; the tie reaches transform through its existing
  First argument
Backspace, DeleteForward, DeleteText, TitleDelete, marks:
  their anchoring and spans do not move
the current-view path:
  an operation naming the view the core holds reads no document and
  decides no tie (row 17's one comparison)
B111: separate - the answered caret raced after the answer is not this
  task's; no anchor is added to Reply::Edited
T044/T045 (the line-indexed refusal, the 64-entry cap): untouched
```

## Definition of done

```sh
cd core && cargo fmt --check                              # clean
cd core && cargo clippy --all-targets -- -D warnings      # clean
cd core && cargo test                                     # all green
cd core && cargo test -p keepclone-core --test application_view
                                                          # all green, the new tests listed
git diff d04fe2b --stat -- core/crates/keepclone-core/src/application/messages.rs core/bindings mobile core/crates/keepclone-document
                                                          # empty
grep -n "at: body(at, Anchoring::Forward)\|title(at, Anchoring::Forward)" core/crates/keepclone-core/src/application/view_log.rs
                                                          # nothing
grep -n "entry wins the tie" core/crates/keepclone-core/src/application/view_log.rs
                                                          # nothing
cairn context core/crates/keepclone-core/src/application/view_log.rs
                                                          # lists the new trap
```

Plus: every new test's red (or required green) and every mutation's red
recorded in `40-log.md`. No phone or emulator check gates it (Risks).

## Open to veto (defaults taken in preparation)

```yaml
V1_a_return_keeps_Forward:
  decided: by the maintainer on 2026-09-26, the alternative - SplitLine
    keeps Forward: Wond| + REMOTE + return reads WondREMOTE\n|, and a
    checklist return at milk| after the other device appended " 2L"
    reads "milk 2L" / "" - the appended text stays on its item and the
    new row is empty, as Keep's separate items behave
  cost: a second rule, one match arm (SplitLine maps Forward and hands
    Forward to the rebase); a paste the shell sends as InsertText and
    SplitLine pieces is placed by two rules at its line break. If the
    property test's operations include SplitLine, its model places a
    return after the remote text, as today
  was_the_default: SplitLine tying like a keystroke (Wond\n|REMOTE;
    "milk" / " 2L"), for one rule over every insertion
V2_the_rule_verbatim:
  default: B094's rule exactly (after only where `before` is a line's
    start in the document)
  why: the automatic list marker and D1 need it; the refinement
    (after only where the remote text also ends a line) turns the
    marker case red
  cost: a paste with a line break at the tie reads Wonda\nREMOTEb, and
    a word replaced from its first letter at a line's start still
    lands after the remote text - both need a second operation in the
    one-keystroke window; filed as a finding, not pinned
V3_tie_where_both_mappings_agree:
  default: Backward, as held_offset answers
  why: consistent either way; this keeps one function for both
V4_line_start_read_failing:
  default: refused with the account's error, as the hold is
  alternative: ViewOutOfDate - wrong: re-reading does not open a note
V5_both_peer_orders:
  default: the split-word and reverse-race tests run in both orders
  why: the answer must be the transform's, not a peer tie-break
```

## Risks

```yaml
the map and the rebase disagreeing on a path the tests miss (an
  operation whose delta is not the one it named, a return written at
  at+1): the property test with its model flipped runs 24 rounds x 5
  seeds against one older view; the two composing-pair tests carry the
  mutations
the line-start read against the wrong text: it must read the document
  before the operation runs, which is where rebased() sits; reading it
  in account_for (after) answers for a document the op already changed
the window cannot be seen by hand: a keystroke between the pass that
  lands the insert and the reconcile is milliseconds. No phone check is
  asked; the composing side is B094's D2 (a region a change only
  touches is kept), and nothing the IME sees changes except which text
  stands after its word. If the maintainer wants one in the next batch:
  on the S23 with SwiftKey, type fast at the end of a word while the
  emulator appends at the same point; the word must never read split
  (WondREMOTEe). Not a gate
```

## Re-score

```yaml
impact: 3        # unchanged: a one-keystroke window, now also the reverse race
confidence: 7    # unchanged
ease: 4          # unchanged: two files of core and four test flips
ICE: 84
ai_confidence: 4 # V1 decided by the maintainer 2026-09-26 (a return keeps
                 # Forward); V2 is not yet put; unvetoed, it is a 5
```
