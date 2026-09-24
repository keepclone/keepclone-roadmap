# Plan: B094

Prepared against `929c11a`. Line numbers are from that commit.

## Analysis

```yaml
core, the anchor (keepclone-document/src/loro/document.rs:453-484):
  anchor(at):  Loro's cursor on the character AT `at`, Side::Middle
  resolve:     get_cursor_pos(cursor).current.pos, event -> unicode
  loro 1.16.0: the side is ignored for a live character
               (loro-internal state.rs:2122 get_relative_position ->
               get_text_index_of_id); it matters only for id: None
               (an empty body: Left -> 0, Right -> len). Cursor::new
               is public. A deleted id takes the trace-back path
               (loro.rs:1923) and answers `update: Some(..)`
  so:          the caret follows the character after it, and a remote
               insert between the two neighbours (which is where any
               insert at the caret's offset lands) puts it after the
               inserted text — at a line's end (the neighbour is the
               `\n`), mid-word, and at the note's end (the last line
               ends in `\n`, document.md:93) alike
core, the hold (keepclone-core/src/application/editor.rs:224-254):
  hold_caret maps the shell's offset through the view log with
  Anchoring::Forward (:238-243), so an insert absorbed before the hold
  also puts the caret after it; view_log.rs:28-35 documents Forward as
  "the rule the session's own caret already uses"
core, the operation tie (view_log.rs:110-130, rebase_operation
  :215-265): an insertion point is mapped Forward and the entry goes
  first in `transform` — D3 leaves both as they are
message: HoldCaret { note_id, at, view } and ResolveCaret are unchanged;
  the anchor never crosses the boundary (application-api.md:584), so
  the bias is core-internal: no message change, no binding regenerated
shell (mobile/lib/notes/editor):
  open_note_editor.dart _holdCaret (494-507) holds after every write and
    keystroke; _reconcileNow (536-580) resolves it; _showBody (636-666)
    writes it with body.writeValue; _showRows (672-696) carries each
    row through _writeRow (diff) and then _placeCaret (739-753) writes
    the resolved caret with no region, so writeValue re-carries it
  input/composing_region.dart carriedRegion: _joinsTheWord clears the
    region when the change starts at its end, or ends at its start, and
    leaves a letter touching it — `Wond` -> `WondREMOTE` is cleared
    whatever the caret does
  note_body_controller.dart:63-78 writeValue: the one place the caret
    and the region are written together (body, and a row's field)
tests that use anchors as probes:
  document/tests/session.rs:221, :238       the D14 pair
  document/tests/checklist.rs:1324 (0,5,10) row starts: D1 keeps them
  document/tests/checklist.rs:1536 anchor(4) on `food`'s `\n` — after
    the change an anchor at 4 names `d`, and the probe can no longer
    tell where the new `\n` went
  core/tests/application_editor.rs:974, application_view.rs:614
```

## The rule, case by case

```yaml
# caret `|`, remote change at the caret's offset; "today" is 929c11a
line end `Wond|` + REMOTE:        today WondREMOTE|   after Wond|REMOTE
note end (last line's end):       as line end
mid-word `Wo|nd` + X:             today WoX|nd        after Wo|Xnd
plain return on the other device
  at `Wond|` (new \n at 4):       today Wond\n|\n     after Wond|\n\n
line start `milk\n|tea` + REMOTE: today REMOTE|tea    after REMOTE|tea (D1)
row start, checklist, a return on
  the row above (new \n after
  milk's, i.e. at the caret):     today own row       after own row (D1)
empty row, the same return:       today own row       after own row (D1)
note start `|milk` + REMOTE:      today REMOTE|milk   after REMOTE|milk (D1)
delete spanning `Wo|nd` (1..3):   W|d both
delete of the character before
  the caret only:                 where it stood, both
delete-and-replace over the caret
  (the other device retypes the
  word):                          not pinned — Loro places the new
                                  text around the tombstone
both devices type at one offset:  merge order is Loro's (peer), the
                                  same on both devices; the caret
                                  stands right after THIS device's
                                  own text in either order (today:
                                  after the other's text when it
                                  merges second)
insert absorbed before the hold
  (a caret held against an older
  view):                          the same as the insert imported
                                  after the hold, in every row above
```

Keep: not checked; Keep shows no remote caret. Google Docs is believed
to keep a collaborator's caret before text inserted at it — unverified.

## Implementation Strategy

1. **The anchor names the caret's side** (`loro/document.rs`). Not at a
   line's start: the character before the caret, marked so `resolve`
   adds one scalar when that character is live and nothing when it was
   deleted. At a line's start (`at == 0`, or a `\n` before it): the
   character at the caret, as today (D1). An empty body keeps Loro's
   own `id: None` cursor. The mark can be the cursor's own `side`
   (`Side::Right` = "just after this character", Loro's meaning of the
   field), which keeps `Anchor` Loro's cursor, encoded, as `document.md`
   says; the +1 is added **after** the event -> unicode conversion
   (trap "Loro's cursor positions are event indices").
2. **The hold agrees with the anchor** (`application/editor.rs`). A
   caret held against an older view resolves where it would have had
   the unseen change arrived after the hold: Backward, except where
   that lands on a line's start in the document — there Forward, which
   is D1 from the view log's side.
3. **The shell keeps the region** (`input/composing_region.dart`, D2):
   `_joinsTheWord` and the letter test go; a change that ends at or
   before the region shifts it, one that starts at or after its end
   leaves it, one that reaches into it clears it.
4. **The caret-touch guard** (`note_body_controller.dart` writeValue): a
   region the written caret does not touch (`start <= caret <= end`)
   is written as none. writeValue is where the anchor's caret and the
   diff's region meet, for the body and for a row; the title's caret
   comes from the same diff as its region and cannot disagree.

Rejected on the way:

```yaml
Loro Side::Left/Right on the character at the caret:
  the side is ignored for a live id (state.rs:2122); it would pass the
  empty-body test and nothing else
a bias field on HoldCaret:
  a message change (the runs-alone slot, a binding regenerated) for a
  choice with one answer; no caller wants Forward back
the character before, everywhere (no D1):
  a return on the row above pulls a row-start caret — an empty row's
  above all — into the other device's new row, with the focus
a sentinel for at == 0:
  D1 makes the note's start a line start, anchored as today
moving the region to end at the caret instead of clearing it:
  the review's rule is to clear; it costs the keyboard its word in the
  ambiguous-diff case only
```

## Files to Modify

```yaml
core/crates/keepclone-document/src/loro/document.rs:  anchor, resolve
core/crates/keepclone-document/src/document.rs:       the trait doc of
  anchor and resolve (:239-246): what the anchor names, D1
core/crates/keepclone-document/src/model.rs:606:      Anchor's doc
core/crates/keepclone-document/src/session.rs:531-539: Session::anchor doc
core/crates/keepclone-core/src/application/editor.rs: hold_caret mapping
core/crates/keepclone-core/src/application/view_log.rs: the Anchoring
  doc only (:28-35 and the rebase comment at :124) — the sentence tying
  Forward to "the session's own caret" is no longer true
core/crates/keepclone-document/tests/session.rs:      new anchor tests
core/crates/keepclone-document/tests/checklist.rs:    :1536's probe
core/crates/keepclone-core/tests/application_editor.rs: new tests
core/crates/keepclone-core/tests/application_view.rs:   new tests
core/doc/architecture/document.md: "Anchors: a caret across an import"
  (:1071-1079), D14 (:1756), and a trap (below)
core/doc/architecture/application-api.md: the editor session SD /
  HoldCaret paragraph, one sentence on which way the held caret ties
mobile/lib/notes/editor/input/composing_region.dart:  D2, its doc
mobile/lib/notes/editor/note_body_controller.dart:    the guard
mobile/test/notes/editor/input/composing_region_test.dart
mobile/test/notes/editor/note_editor_screen_test.dart (the "another
  device's edit is drawn while the keyboard composes" group)
mobile/test/notes/editor/note_checklist_body_test.dart (a row)
mobile/doc/architecture/editor.md: the glue bullet (:195-200) and the
  rules list under "A write keeps the keyboard's composition"
```

## Task Checklist

1. Baseline: the core and mobile gates below, on the untouched tree.
2. Write the core tests and see each red against today's anchor:
   - document (`session.rs`): line end, mid-word, both-type-at-once
     (the caret after its own text in either merge order), row start
     under a checklist return above and an empty row (green today,
     must stay green), note start, delete spanning the caret, delete of
     the character before it
   - core (`application_editor.rs`): `Wond|` + a remote `REMOTE` over a
     real pass resolves to 4
   - core (`application_view.rs`): the same insert absorbed before the
     hold, against the older view, resolves to 4; a line inserted at a
     row-start caret before the hold leaves the caret on its row
3. Anchor and resolve (step 1 of the strategy); the D14 pair, the
   checklist probes and every test above green. `checklist.rs:1536`
   keeps proving `food`'s own `\n` stays at 4 through a probe that
   names that `\n`, since an anchor at 4 no longer does.
4. hold_caret (step 2).
5. Shell tests, seen red first: `composing_region_test.dart` — the four
   glue tests flip to kept (letters after, a letter before, a space
   deleted either side), a change inside still clears, the property
   test untouched; the screen test `Wond` -> `WondREMOTE`, resolvesTo
   4, value is caret 4 and region 0..4; the `Wond Wond` guard test; a
   checklist row composing `Wond` + `WondREMOTE` keeps its region.
6. composing_region.dart (D2) and the guard.
7. Docs, then the gates.

## Trap to add

In `core/doc/architecture/document.md`, a heading stating the claim —
e.g. "An anchor names the character on the caret's side of its line" —
with a `trap:` block binding `keepclone-document/src/loro/document.rs`
and `keepclone-core/src/application/editor.rs`: Loro's side is ignored
for a live character, so the bias is which character is named; the
character before, one past it on resolve, not past a deleted one; at a
line's start the character after, because a checklist return writes
its `\n` after the item's own — exactly at the next row's start. The
glue rule's bullet in `mobile/doc/architecture/editor.md` is reworded
in its existing trap section, not a new one.

## Boundaries

```yaml
messages.rs, bindings/, mobile/packages/keepclone_core/:
  untouched — no message changes; the anchor is core-internal
view_log.rs rebase_operation, transform, map_offset, map_range:
  no behaviour change (D3); only the Anchoring doc comment is reworded
open_note_editor.dart:
  B103's rule — _answered, _answeredCaret, decidesCaret — and
  _reconcileNow's `answered ?? caret` untouched; _placeCaret's focusing
  rule untouched; _holdCaret/_resolvedCaret untouched
B111 (a return's answered caret raced by a remote edit): separate; no
  anchor is added for answered carets here
carriedOffset: untouched (it already keeps the caret before a change at
  it, which is what the title relies on)
frontend/: read-only reference
```

## Definition of done

```sh
cd core && cargo fmt --check                              # clean
cd core && cargo clippy --all-targets -- -D warnings      # clean
cd core && cargo test                                     # all green
cd mobile && fvm dart format .                            # 0 changed
cd mobile && fvm flutter analyze                          # No issues found
cd mobile && fvm flutter test                             # all green
grep -n "_joinsTheWord\|_isLetter" mobile/lib/notes/editor/input/composing_region.dart
                                                          # nothing
git diff 929c11a --stat -- core/crates/keepclone-core/src/application/messages.rs core/bindings mobile/packages
                                                          # empty
git diff 929c11a -- core/crates/keepclone-core/src/application/view_log.rs | grep -E "^[-+][^-+].*(First::|Anchoring::(Forward|Backward)[,)])"
                                                          # nothing
cairn context core/crates/keepclone-document/src/loro/document.rs
                                                          # lists the new trap
```

Plus: every new test recorded red before the change in `40-log.md`,
and the phone check (acceptance criteria) handed to the maintainer as
steps in `50-result.md` — the S23 with SwiftKey, B070 steps 2 and 8,
and a row-start caret under a return on the row above (D1).

## Risks

```yaml
the +1 in the wrong index space: an event index is not a unicode index
  with Loro's wasm feature; a native test passes either way — the +1
  goes after convert_pos
deleted-or-live read wrong: `update: Some` is the trace-back path's
  answer; a test deleting only the character before the caret shows it
a checkpoint-opened document: a deleted id whose history was cut is
  HistoryCleared -> MalformedAnchor -> the shell keeps its offset;
  unchanged from today
the line-start test read against the wrong text: the anchor reads the
  document at hold time; the hold's view-log path must decide against
  the document, not the shell's older view — the absorbed-before-hold
  row-start test shows it
SwiftKey's own reading of the text around the word: a kept region with
  letters glued after it may still suggest from `WondREMOTE`; only the
  phone check shows it
D3's window: a keystroke typed between the pass and the reconcile
  still lands after the remote text and splits the word; out of scope,
  a finding for the lead to file
```
