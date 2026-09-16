# Give the core the note document and its editor

# Abstract

A note is a CRDT document of our own whose body is one text with
attributes per line; the core owns the model, every editing operation,
undo and the format.

# Context

ADR-0039 replaces AppFlowy's document with a model this project defines
and makes the core the editor's backend. As revised on 2026-09-17:

```yaml
note:
  title:       plain text CRDT, one line; marks refused, a pasted newline becomes a space
  meta:        last-writer-wins registers by Lamport clock then peer id: pinned,
               archived, colour, rank, trashed_at, created_at, show_checkboxes
  labels:      add-wins set of label ids
  attachments: add-wins set of blob references (ADR-0034's list, as a set)
  body:        one rich text; every line ends in its \n; an empty body holds no lines
body:
  character:   marks {bold, italic, underline}
  line:        attributes on the line's terminating \n, never expanding
    heading:   none | 1 | 2
    checked:   bool
    indent:    0 | 1
    rank:      an ADR-0015 rank string; the checklist's order; none while
               checkboxes are hidden
  markers:     "* ", "- ", "1. " are text, recognised after leading spaces
```

**This is the third round.** The first pass built a movable list of
blocks; after a playground the maintainer changed the foundation to one
text (2026-09-16; ADR-0039 r11-r16; `40-log.md`, "Sent back"). The second
pass built one text, and it is on the branch, uncommitted, 149 tests
green. **The maintainer reviewed it on 2026-09-17** in a playground and
against Google Keep: most of it stands, a checklist's order moves from
the text to a rank per line, and six behaviours are wrong (`40-log.md`,
"Review of the second pass"). This round changes the crate; it does not
rebuild it.

The behaviours are those of `frontend/doc/architecture/editor-screen.md`
("A list marker is text on the line", "Checkboxes are a mode over the
note", "A ticked item sinks, and nests one level", "An item is taken
away by its own control", "A checklist line is dragged by its handle"),
read against the revised model: where they describe a sink or a tree,
the model wins. `core/doc/architecture/document.md` is the
specification as built and changes with this round.

Search over the plaintext is not this task; the crate exposes the
plaintext and nothing more. The wire is F098's.

## What the maintainer settled (2026-09-16)

Kept as decided; the points marked *changed* were revised on 2026-09-17,
below.

```yaml
body:        one Loro Text; the title stays its own one-line Text
line_attrs:  heading, checked, indent, as marks on the line's \n that never
             expand (Quill's convention)
join:        when two lines join, the surviving line keeps the first line's
             attributes; the maintainer's Keep experiment is a named test
markers:     text; recognised after typed leading spaces; return continues
             with the same leading spaces and the next marker
                                                   # how a list ends: changed
checkboxes:  show_checkboxes is a register, not derived; every hard line is
             one item, a soft-wrapped line belongs to its item
tick:        sets `checked`, moves nothing; the checked section is a view;
             a checked line is not draggable            # "no ranks": changed
drag:        a cut and reinsert, its duplicate accepted             # changed
registers:   ordered by Loro's Lamport clock then peer id
gate:        ADR-0039's state-size gate (D9) stands; a note grown large is
             copied, a copy being a new document without history
undo:        ordinary typing is grouped into steps; an automatic marker
             edit is its own step
f098:        a checkpoint keeping history to the horizon is F098's
```

## What the maintainer settled on review (2026-09-17)

```yaml
confirmed:
  - D11: a drag carries the line's nested lines, ticked ones included
  - D13: undo grouping as built
  - D14: carets cross an import as anchors
  - D15: backspace at the start of an unticked item joins onto the item
         above in the unchecked view, cutting the text across a ticked line
  - the carrier: a mark on the \n whose value names that \n
  - accepted anomalies: a tick lost to a concurrent join; the undo seam
    case; an edit concurrent to a D15 cut
order:       each line carries a rank string as a line attribute (the same
             carrier), minted with ADR-0015's rank-between. The checklist
             reads in rank order; a drag rewrites only the moved family's
             ranks (and indents), never the text; a return mints a rank
             between its item and the next; showing checkboxes gives ranks
             in text order to lines without one; hiding checkboxes moves the
             text into rank order in one commit, the one place text moves,
             its concurrent anomaly accepted. The D15 join still cuts text.
             Why: on Keep, an item dragged on two offline devices comes out
             once, and an edit made on either device stays with the dragged
             item, in both directions
empty:       an empty checklist is an empty body (D12 changed). When the last
             item goes nothing renders, and the shell offers "add item",
             which creates the first item
markers:     ending a list removes the automatic marker and its leading
             spaces. On "  * hello\n  * ", a backspace right after the
             automatic continuation, or a return on the line of only spaces
             and a marker, gives "  * hello" and an empty line below it
bugs, present in both passes, fixed in the new crate only:
  4.1: return on an indented item gives an indented item
  4.2: a family can be dropped into a nested position: right after a flat
       item that has children, or into any gap between two nested items,
       but not after the last nested item of the last family; the whole
       family becomes nested
  4.3: a flat item with children can be indented unless it is the first
       item; it and its children then sit nested under the item above
  4.4: ticking a nested item shows its parent greyed in the checked section
       as context, while the parent stays unchecked where it is (Keep)
  remove: on Keep, a ticked item emptied by selecting its text and
       backspacing stays; further backspaces do not remove it. Its X removes
       the item and changes no neighbour
known difference, accepted for now: one text keeps the phone's "x"
       ("Aliane1aBxb") where Keep drops it ("Aliane1aBb"); dropping it would
       need each character's insertion origin, which Loro does not expose
```

Taken in preparation without the maintainer, open to veto at
`roady task ready`: the hide that moves the text also clears the ranks;
a line without a rank sorts right after the line before it in text
order; lines tied on a rank are re-ranked by the operation that needs a
rank between them; a backspace at the start of any ticked line writes
nothing (Keep was observed on an empty one); showing checkboxes on a
body of one empty line gives one empty item; the rank function is a
module of `keepclone-document`.

# Goal

A core crate in which a note's body is one CRDT text with per-line
attributes, a checklist is ordered by a rank on each line, every editing
operation Keep's editor needs is a function on it, undo is local and
grouped, and the document exports and imports the deltas and checkpoints
F098 will carry.

# Acceptance Criteria

Standing from the second pass, green again after this round:

- Every operation in the plan's table exists and is tested against the
  behaviour `editor-screen.md` states, as revised by the settled points
  above.
- The maintainer's experiment passes as a named test: two devices from
  "line1\nline2\nline3", with the edits in ADR-0039's `one-text.md`,
  converge on "Aliane1aBxb\nClicne3c" on both.
- Two documents converge when a tick meets a concurrent edit of that
  line and a join meets a concurrent edit, in both arrival orders.
- Local undo reverts this device's last step and leaves a remote edit in
  between intact; a run of typing is one step, an automatic marker edit
  a step of its own.
- The body holds no movable list and no block identity; a line's
  attributes, its rank included, survive a checkpoint round trip.

New in this round, each a named test or a gate line:

- **Ranks.** A port of ADR-0015's rank-between passes the Dart tests'
  documented examples, refusals and properties. With checkboxes shown
  the checklist reads in rank order; showing checkboxes gives every line
  without a rank one, in text order, and changes no visible order.
- **Drag.** A drag changes no character of the body. The same family
  dragged to two places on two offline devices comes out once, whole, at
  the same place on both, in both peer orders. An item dragged on one
  device and edited on the other carries the edit to its new place,
  whichever device dragged.
- **4.2.** A family dropped right after a flat item with children, or
  between two nested items, comes out with every member nested; dropped
  after the last nested item of the last family, or between two flat
  items, it stays flat.
- **4.1.** Return at the end of a nested item gives a nested, unchecked
  item directly below it in the checklist.
- **4.3.** Indenting a flat item with children nests it and its children
  under the item above; indenting the first item writes nothing.
- **4.4.** A ticked nested line whose parent is unticked is preceded in
  the checked section by that parent once, marked as context, while the
  parent also stands in the unchecked section.
- **Remove.** The item's X removes exactly its family's characters and
  newlines and writes no other line's text or attribute; a backspace at
  the start of a ticked line, empty or not, writes nothing; a backspace
  at the start of an empty unticked item still joins it onto the item
  above.
- **Empty checklist.** Removing the last item leaves a body with no
  lines and a checklist with no items; "add item" on it creates one
  empty item; with checkboxes hidden that body reads as an empty note,
  and typing into it works.
- **Markers.** On "  * hello\n  * ", a backspace right after the
  automatic continuation, and a return on the second line, each leave
  "  * hello" and an empty line.
- **Hide.** Hiding checkboxes after a drag leaves the text in rank order
  and every tick, indent and rank cleared, in one commit; hiding on a
  note whose text order already is its rank order moves no line.
- The state size is re-measured with ranks and written into ADR-0039's
  `state-size.md`, with the gate's verdict.
- `core/doc/architecture/document.md` specifies the rank model and every
  changed operation, and its accepted anomalies match ADR-0039's;
  ADR-0039 keeps `built: partial`, its `built_note` no longer naming the
  2026-09-17 revision as unbuilt.

# Evidence

- ADR-0039 as revised 2026-09-17 (r17, r18) and its detail `one-text.md`
  (Keep's drag, the dropped "x"); ADR-0015 for rank strings; ADR-0040 for
  the sync surface; ADR-0026 and `doc/architecture/versioning.md`
- `40-log.md`: both passes, their Loro facts, the carrier's probes, the
  maintainer's two reviews
- `frontend/doc/architecture/editor-screen.md`: the behaviours; its "A
  ticked item sinks" section describes the Flutter tree's greyed parent
  copy and its line ranks, which this round's view resembles
- `frontend/lib/core/util/rank_between.dart` and
  `frontend/test/core/rank_between_test.dart`: the function and its
  tests; the core has no rank function (grep over `core/`, 2026-09-17)
- Loro 1.16.0, read in the pinned source on 2026-09-16:
  `LoroText::mark` with `ExpandType::None`; `LoroText::get_cursor`;
  `UndoManager` grouping; two concurrent writes of one mark key on one
  `\n` resolve to one value (`40-log.md`, "Step 3")
