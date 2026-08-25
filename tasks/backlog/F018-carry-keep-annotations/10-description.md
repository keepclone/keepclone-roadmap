# Carry Keep annotations into note content

# Abstract

Link previews are note data, not chrome

# Context

Keep attaches annotations to a note - web links with a title, url and
description - and nothing in the current model holds them.

## What Keep actually does with one, observed 2026-08-25

An annotation renders as a card, and the card is not part of the text:

```
note editor                       note card, in the list
┌────────────────────────┐        ┌──────────────────┐
│ title                  │        │ title            │
│ body …                 │        │ body …           │
│ [label] [label]        │        │ [label]          │
│ ┌────────────────────┐ │        │ ┌──────────────┐ │
│ │ ▤  preview text  ⋮ │ │        │ │ ▤ preview    │ │
│ └────────────────────┘ │        │ └──────────────┘ │
└────────────────────────┘        └──────────────────┘
   below the labels, one card        the same card, smaller
   per annotation. ⋮ opens
   Remove / Copy URL
```

**The overflow menu is what decides the model.** Remove takes the card away
and leaves the link in the text. So an annotation is not a rendering of an
`href` in the delta - it is a first-class list on the note, removable on its
own. `U004` writes that down; this task implements it.

## Two things v2 changed under this task

- **There is no link block.** `F062` cut the block map to page, paragraph,
  heading and an error builder; a link is an `href` on a text run. This
  task's original Goal proposed "appending them to the document as a link
  block", and no such thing exists. That option is gone rather than
  weighed.
- **A card is a measured thing now.** `F054` predicts a card's height from
  its rows before it is built and `F057` decides what those rows draw. An
  annotation card on a note card is new content inside that prediction and
  has to fit the bounds `F057` sets rather than reopen them.

## Where this stops, and F063 begins

Split with the user on 2026-08-25. This task owns the annotation - the
model, the card, the menu, in the editor and on the note card - drawn from
data the importer already has. **It fetches nothing.** `F063` owns a tap on
a link and the fetch that gives a *pasted* link a card at all, which is
where the privacy fork lives (`ADR-0001`: routing a URL through this
project's server would hand it note content). `F063` then fills this card
rather than inventing a second one.

# Goal

Give a note a list of annotations that survives the import, syncs, and
renders as Keep's card - below the labels in the editor and on the note's
card - with an overflow menu offering Remove and Copy URL.

# Acceptance Criteria

- Every annotation's url, title and description survives the import and is
  searchable.
- **An annotation is a first-class list on the note, not a run in the
  text**: removing one leaves the link in the body untouched. It lives
  where `U004` decided, and that decision is not retaken here.
- It reaches other devices in the note's ordinary snapshot. If it lives
  inside `content_json` nothing crosses the wire that did not before; if it
  is a field of its own, `ADR-0026` says whether the payload format
  generation moves.
- **The card renders below the labels in the editor**, one per annotation,
  and the overflow menu offers Remove and Copy URL. Remove is undoable the
  way every other note edit is.
- **The same card renders on the note's card in the list**, inside the
  height `F054` predicts and the rows `F057` decides - it must not make a
  card's height unpredictable.
- **The card draws what the archive gave it and fetches nothing.** If
  Takeout carries no preview image, the card has no image and that is not a
  gap this task fills - `F063` does, if its privacy fork allows it.
- A note with no annotation renders exactly as it does today, in both
  places.

# Open Questions

- **Does Takeout's annotation carry a preview image, or only url, title
  and description?** `U004` opens a real archive and this is one of the
  things it records. If there is no image, this card has a text-only form
  and `F063` is what ever gives it a picture. The criteria above are
  written to hold either way, but the card's layout is not: preparation
  needs the answer before it draws one.
- **A note with five annotations - five cards?** Keep shows one per
  annotation in the editor. What the *note card* does with more than one,
  when it has ten lines of room in total, is a question this shares with
  `F063` and `F057`.

# Evidence

- Google Takeout annotations schema
- U004 - where an annotation lives, and what the archive really carries
- User observation against Keep, 2026-08-25: the card below the labels, on
  the note card too, and its menu offering Remove and Copy URL - which is
  what makes it removable independently of the link
- User decision, 2026-08-25: this task builds the card, `F063` builds the
  fetch and the tap
- F062 `50-result.md` - there is no link block to append to
- F057, F054 - what a note card draws and how its height is predicted
