# ADR: Google Keep import and what lossless means

# Abstract

Decide the mapping before writing the importer

# Context

Takeout's Keep export carries per note: title, textContent or listContent
with per-item isChecked, labels, color, isPinned, isArchived, isTrashed,
annotations (web link previews), attachments, sharees, createdTimestampUsec
and userEditedTimestampUsec.

**Nobody has opened one.** Every task in this milestone rests on what the
archive actually carries, and three of them hold a question only a real
archive answers: whether `listContent` carries nesting and whether it
carries a checked item's position before it was ticked (`F017`), what an
annotation's fields really are (`F018`), and how an attachment file sits
beside the JSON (`F015`, now `v2`).

**Opening one is therefore this task's first act, and the fixture it
yields is this task's output.** Moved here from `T012` on 2026-08-25: a
harness that only exists after the importer cannot guide the four mappers
that precede it, and the fixture is the same real archive this task has to
open anyway. `T012` consumes it.

## What v2 settled that changes the mapping

`F062` cut a note's markup back to Keep's, and two mapping rows follow from
it that did not exist when this task was written:

- **A list marker is text on the line.** There is no bulleted or numbered
  block to map onto, so `textContent` is lines, verbatim, with no markup
  inferred from them: a line reading `* milk` imports as those characters.
  The `* ` to `•` transform is a typing behaviour and the importer never
  runs it.
- **There is no link block.** A link is an `href` on a text run inside a
  paragraph; the block map names page, paragraph, heading and an error
  builder. Wherever an annotation lands, it is not a block.

## An annotation is removable, so it is not the link

Observed against Keep on 2026-08-25: an annotation renders as a card below
the note's labels - preview image, preview text - and its overflow menu
offers **Remove** and **Copy URL**. Removing the card leaves the link in
the text. So an annotation cannot be a rendering of an `href` in the delta;
it is a first-class list on the note, and this task is where that is
written down. `F018` implements it and `F063` consumes the same decision
from the other side, for a link the user pasted rather than imported.

# Goal

Decide for each field: mapped to a first-class field, carried in the
document, or reported as not imported - and state that nothing is dropped
without the user being told. Note what Takeout itself omits (reminders are
not in the export) so that gap is not mistaken for ours. Produce the
fixture archive the rest of the milestone is built and checked against.
prototype.md currently lists Keep import as out of scope and changes in the
same pass.

# Acceptance Criteria

- An ADR maps every field Takeout carries to a first-class field, to the
  document, or to the not-imported report.
- The ADR states that nothing is dropped without the user being told.
- What Takeout itself omits - reminders are not in the export - is named, so
  that gap is not mistaken for ours.
- **A real Takeout archive has been opened**, and what it carries is
  recorded rather than inferred from a schema: whether `listContent`
  carries nesting, whether it carries a checked item's position from before
  it was ticked, what an annotation's fields are, and how attachment files
  sit beside the JSON.
- **The fixture archive exists**, covering every field in the mapping, and
  is stored where the mappers and `T012` read it. `T012` diffs against it;
  it does not build it.
- **`textContent` maps to lines verbatim**: no markup is inferred from the
  text, per `F062`.
- **Where an annotation lives is decided here**, as a model question rather
  than a rendering one, on the evidence that Keep's card is removable while
  the link stays.
- doc/prototype.md's out-of-scope line changes in the same pass, as a
  product decision taken with the user rather than silently.

# Evidence

- prototype.md:54-56
- Google Takeout Keep JSON schema
- ADR rules in CLAUDE.md
- `F062` `50-result.md` - what a note may carry after v2, and why there is
  no list block and no link block to map onto
- `ADR-0007` - the checklist model `F017` maps into
- User observation against Keep, 2026-08-25: an annotation renders below
  the labels and on the note card, and its menu offers Remove and Copy URL
- User decision, 2026-08-25: this task produces the fixture archive, not
  `T012`
