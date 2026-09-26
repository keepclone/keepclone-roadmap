# Log: B115

Executed on `fix/B115-keystroke-before-a-remote-insert`, cut from main at
`e185e52`. V1 = B (a return keeps `Forward`) and V2 (B094's line-start
rule verbatim) as the maintainer settled them on 2026-09-26.

## Drift since the plan's d04fe2b

```yaml
view_log.rs, editor.rs, application_view.rs:
  unchanged since d04fe2b (git diff d04fe2b --stat is empty for them);
  every line the plan names stands where it says
application-api.md:
  moved, same text: "The tie is answered the same way in both
  directions" 758-764 -> 802-808; "A held caret ties the other way"
  766-773 -> 810-817; the trap "An offset is counted in the view the
  operation names" at 737
document.md:
  moved, same text: HoldCaret paragraph 1101-1104 -> 1106-1109; the
  trap's last sentence 1131-1134 -> 1138-1139
messages.rs, support/two_devices.rs:
  changed since d04fe2b by other tasks (B143 and earlier), so the
  plan's gate line `git diff d04fe2b --stat -- messages.rs core/bindings
  mobile keepclone-document` can never be empty; it is run against the
  branch's base e185e52 instead, which is what it means
```

## A gate line written before V1

The plan's grep `at: body(at, Anchoring::Forward)\|title(at,
Anchoring::Forward)` expects nothing; it was written while a return
still took the keystroke's tie, and V1 keeps `SplitLine` forward. At the
base it hits 230 (InsertText), 245 (SplitLine), 255 (TitleInsert). It
comes out empty after all, and not by dodging it: every insertion arm
(`InsertText`, `SplitLine`, `TitleInsert`) maps with the one `tie` that
`tie_of` answers and `ViewLog::rebase` is handed, `SplitLine`'s being
`Forward` there. That is the plan's own step 3 made structural (the tie
the mapping used is the tie the rebase reads), so no arm spells its tie
apart from the rebase's.

## Baseline at e185e52

```text
cargo fmt --check                              exit 0
cargo clippy --all-targets -- -D warnings      exit 0
cargo test                                     1241 passed, 0 failed, 46 ignored
  application_view                             46 passed
grep insertion arms at Forward                 230, 245, 255
grep "entry wins the tie"                      119
git diff e185e52 --stat messages/bindings/mobile/document   empty
```

A first baseline run raced with the test-support edit (it compiled the
half-written helper); the edit was set aside and the baseline rerun on
the clean tree. The numbers above are the clean run.

## Tests first: red at the base

Peer pinning: `TwoDevices::shell_on_peer` writes the engine's `peer_id`
meta row (`<settings_id> <peer>`) into a device's own database file
before the account opens it. `inserts_neither_device_had_seen_are_ordered_by_the_peers`
guards that it is real: the two orders give two texts.

New and flipped tests, run at e185e52 (`cargo test -p keepclone-core
--test application_view`: 49 passed, 9 failed):

```text
a_character_typed_before_a_remote_insert_is_drawn_stays_on_its_word  RED
  left: "WondREMOTEe"  right: "WondeREMOTE"
the_device_that_places_second_keeps_its_text_at_its_caret           RED
  left: "WondeREMOTE"  right: "WondREMOTEe"
a_second_character_follows_the_first_before_a_remote_insert         RED
  left: "aXXYWb"  right: "aYWXXb"
a_character_typed_in_the_title_lands_before_a_remote_insert_at_it   RED
  left: "ShopXX!"  right: "Shop!XX"
the_titles_start_ties_as_the_rest_of_it                             RED
  left: "The !Shop"  right: "!The Shop"
flipped, row 3 (renamed a_character_lands_before_the_text_the_other_device_put_at_it)
  left: "Oat oat Xmilk"  right: "Oat Xoat milk"
flipped, a_second_operation_lands_after_the_first_through_two_unseen_changes
  left: "aXWY"  right: "aWYX"
flipped, a_delete_beginning_where_the_other_device_inserted_keeps_that_text
  left: "aXXWc"  right: "aWXXc"
flipped model, every_character_ends_up_where_the_two_devices_put_it
  left: "01aB23A456789"  right: "01Ba23A456789"
```

Green at the base, and must stay green:

```text
a_return_before_a_remote_insert_is_drawn_leaves_the_insert_on_its_line  (V1)
a_return_at_an_items_end_leaves_what_the_other_device_appended_on_it    (V1)
a_character_typed_on_a_row_start_lands_on_its_row                       (D1)
a_second_character_follows_the_first_through_an_insert_and_its_delete
a_forward_delete_at_a_remote_insert_takes_the_character_that_was_drawn
a_backspace_at_a_remote_insert_takes_the_character_that_was_drawn
a_keystroke_after_an_automatic_list_continuation_lands_past_it          (row 22)
the_head_of_the_text_is_not_a_special_case                              (row 13)
a_range_end_tied_to_a_remote_insertion_leaves_the_next_operation_alone
every B094 caret test
```

The split-word, reverse-race and both return tests run in both peer
orders through two shells, each with a view log of its own (`Pair`),
rather than a shell and a bare account: the reverse race needs the
other device to rebase too, and one helper then serves both races.

## The fix, and where it differs from the plan's wording

- `editor.rs`: `held_offset`'s body lifted into `caret_tie` (answers an
  `Anchoring`); `held_offset` is that plus one `map_offset`. `typed_tie`
  asks it for `InsertText` only; anything else, the title included, is
  `Backward` with no document read. `rebased` runs it only when the
  view is not current. A failed line-start read is `refused(error)`
  through a `NotRebased::Account` variant, never `ViewOutOfDate` (V4).
- `view_log.rs`: `rebase_operation` takes the typed tie and answers
  `(operation, tie)`; `tie_of` is the one match saying which operation
  takes which tie (`InsertText`/`TitleInsert` the typed one, everything
  else `Forward`), and every insertion arm maps with that `tie`.
  `ViewLog::rebase(field, delta, tie)` gives the tie to the same side in
  both calls. `edit` hands the tie from `rebased` to `account_for`.
- The plan had `SplitLine` "keep Forward and pass Forward to the
  rebase" as its own arm; it goes through `tie_of` instead, so the map
  and the rebase cannot part for it either. Same behaviour.

After the fix: `application_view` 58 passed, 0 failed.

## Mutations, each seen red

```text
M1a InsertText back to Forward (tie_of)          7 red: split word
    (WondREMOTEe), reverse race (WondeREMOTE), one-entry pair (aXXYWb),
    row 3, the two flipped composition rows, the property test
M1b TitleInsert back to Forward (tie_of)         2 red: Shop!XX -> ShopXX!,
    !The Shop -> The !Shop
M2  SplitLine given the keystroke's tie          3 red: the return test
    (typed_tie and tie_of both)                  (caret not 11), the
    checklist return ("milk\n 2L"), and the existing
    a_return_at_an_items_end_leaves_the_items_new_text_on_it (Milk\nQy\nNext)
M3  rebase's entry half entry-first, map flipped 3 red: one-entry pair
    (Backward => Left, Left)                     (aYXXWb), split word's
    held caret (11, not 5), the property test
M4  rebase's operation half entry-first          1 red: the two-entry
    (Backward => Right, Right)                   pair (aWYb); no other
    test sees it
M5  line-start exception dropped for typing      5 red: D1 (milk\nxoats\ntea),
    row 22's marker (1. milk\noats2. ), row 13 (Zoat Oat milk),
    a_range_end_tied_... (WZXXbc), the property test
M6  DeleteForward flipped to Backward            1 red: WondEMOTE\nx
M7  Backspace flipped to Forward                 2 red: WondREMOT, row 5
```

The automatic list marker (row 22) stays green under the fix and goes
red only when the line-start exception is dropped (M5), which is the
plan's finding that V2 (the rule verbatim) is what keeps it.

## The disk filled mid-run

The M7 run first failed to link (`ld terminated with signal 7 [Bus
error]`): `/` was at 100% with 169 MB free. The two cargo targets hold
66 GB and 77 GB, and `/tmp` holds ~4.2 GB of `keepclone-core-*.sqlite`
files (55k) that `support::temporary_location` never removes. This
task's own peer databases (14 MB, `keepclone-core-peer-*`) were deleted;
nothing else was touched. Space came back (14 GB) from outside, and M7
was rerun.

## Docs

`application-api.md`: the two paragraphs ("The tie is answered the same
way in both directions", "A held caret ties the other way") are now
"A typed character goes where the caret is drawn" and "A return goes
after it", with the paste cost named; a new trap under the existing
one, "An insertion's tie is decided once, and both halves of the rebase
read it", binding `view_log.rs` and `editor.rs`. `document.md`: the
HoldCaret paragraph names the typed character beside it and the return
after; the trap's last sentence says "holds a caret or places a typed
insertion". The paste cost is B129 already on the board, so no new
finding for it. ADR-0039 untouched (the plan asks nothing of it).

## Done gate at 8959c208

```text
cargo fmt --check                              clean
cargo clippy --all-targets -- -D warnings      exit 0
cargo test                                     1255 passed, 0 failed, 46 ignored
  application_view                             test result: ok. 58 passed; 0 failed
git diff e185e52 --stat -- messages.rs core/bindings mobile keepclone-document
                                               empty
grep insertion arms at Forward                 nothing
grep "entry wins the tie"                      nothing
cairn context view_log.rs                      traps: An offset is counted in the
                                               view the operation names; An
                                               insertion's tie is decided once,
                                               and both halves of the rebase read it
cairn arch check                               10 notices (unused may_depend_on),
                                               the same the hook printed at the
                                               first, test-only commit
cairn adr check                                not run: no record changed
```

## Review round 1 (on 8959c20)

- The paste cost was misstated in `application-api.md` (it blamed the
  line-start rule). The shell sends a paste as pieces
  (`body_operations.dart` `splitKeepingLineBreaks`); `a\nb` at `Wond|`
  with `REMOTE` landed unseen reads `WondaREMOTE\nb`: `a` takes the
  typed tie (before), the return keeps Forward (V1), and `b` meets no
  remote insert at its offset (before == after). The cost is V1's two
  rules, not D1's. The paragraph now says so. B129's
  `10-description.md` updated the same way (its paste row and abstract;
  the first-letter replacement row stays, `REMOTEWonder`); left
  uncommitted in the store for the lead.
- The rebase's operation half answering entry-first under Backward was
  seen by one session test only, and the property test survived it on
  every seed. New unit test
  `a_backward_rebase_carries_the_operation_to_the_next_entry_before_it`
  (two entries: insert XX at 1, then its delete; op Y at 1, Backward):
  second entry `[Retain(2), Delete(2)]`. Under the mutation (Backward
  => Right, Right) it is red: `left: [Retain(1), Delete(2)]`.
- Nits: the split-word test's doc says what the window is, not whose
  it was; `peer_location` ignores only `NotFound` and panics on any
  other failure to remove a stale file; `00-meta.yml`'s
  `ai_confidence_reason` says V1 and V2 were both settled on 2026-09-26
  (the score left to the lead).
- History rebuilt so `Closes B115` is on the tip only: the new test
  commit sits after the fix, and the paste rewording is folded into the
  doc commit (tree identical to the pre-rebuild commits).
- Gate at 74b466fa: `cargo fmt --check` clean; clippy exit 0; `cargo
  test` 1256 passed, 0 failed, 46 ignored; `application_view` 58 passed.
  The `keepclone-core-peer-*` databases were deleted after each run.
