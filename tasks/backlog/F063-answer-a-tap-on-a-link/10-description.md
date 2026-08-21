# Answer a tap on a link, and show what it points at

# Abstract

A link opens on double-tap and shows nothing about itself

# Context

A pasted URL already becomes a link. `pasteCommand` matches a URL or a
phone number and gives the run an `href`
(`paste_command.dart:132-150`), and `F062` guarantees that survives its
sweep of AppFlowy's markup.

**What happens when you touch one is wrong for a phone.** `noteEditorStyle`
builds `EditorStyle.desktop()` on every platform, so the editor gets
`defaultTextSpanDecoratorForAttribute` rather than the mobile one
(`editor_style.dart:127` against `:171`). The desktop rule is:

```yaml
single tap, editable note:  places the caret
double tap:                 opens the link
ctrl or meta + click:       opens the link
single tap, read-only note: opens the link
```

So a link does open - by double-tap, undiscoverable on a phone - and it
opens straight into a browser with nothing in between. Keep answers a
single tap with `<link> [Open] [Edit]`, which is both discoverable and
recoverable: it says where you are about to go and lets you fix a link you
mistyped.

**And a link shows nothing about itself.** Keep renders a preview card -
title, description, image - under the body of the note, and the same card
on the note's card in the list. This app renders the bare URL in both
places.

That card is the expensive half, and not because of the drawing. Something
has to *know* the title and the image, which means fetching them, which is
the first time this app would reach a host that is not its own server. The
options are not equivalent and one of them is closed:

| who fetches | what it costs |
|---|---|
| the client, directly | the site learns the reader's IP and that they kept the link; no preview offline |
| this project's server | **the server learns the URL** - note content, which ADR-0001 says it never sees. Handing it over out-of-band rather than in a blob does not change what it learns |
| nobody | the card is built from the URL alone - host and path, no title, no image. Keeps every property and is a much weaker card |

Keep takes the second route through Google's infrastructure. This project
cannot, without amending its founding decision.

# Goal

A single tap on a link answers with what it points at and what can be done
about it, and a note that holds a link shows a preview of it - under the
body in the editor, and on the note's card in the list.

# Acceptance Criteria

- A single tap on a link in an editable note opens `<link> [Open] [Edit]`
  rather than placing the caret. `Open` launches it; `Edit` changes the
  address and the text.
- The double-tap and modifier-click routes stop being the only way in. What
  happens to them otherwise is preparation's to decide.
- A note holding a link renders a preview card under its body in the editor.
- The same note's card in the list renders the same preview, within the
  bounds `F057` set for a card.
- **The preview costs nothing the server can read.** Whatever route
  preparation picks, ADR-0001 holds or the ADR is amended by name and on
  purpose.
- A note with no link is unchanged, and a note opened offline still renders
  whatever preview it already had.

# Evidence

- User request, 2026-08-21: the tap dialog, and a preview card at the
  bottom of the note in the editor and on the note card
- `appflowy_editor-6.2.0/.../default_text_span_decorator_for_attribute.dart:30-45`
  - the double-tap, modifier-click and read-only-tap rules in force today
- `appflowy_editor-6.2.0/.../editor_style.dart:127,171` - the desktop
  decorator is the default this app takes on every platform, the mobile one
  is what carries a tap sheet
- `appflowy_editor-6.2.0/.../paste_command.dart:132-150` - where a pasted
  URL becomes a link
- `doc/adr/0001-server-never-reads-note-content.md` - what the fetch
  question runs into
- `F062` - keeps link rendering out of its sweep

# Open questions

**1. Who fetches the metadata?** The table above. This is the question the
task turns on, and the answer decides whether the card is rich or bare.

**2. Where does a fetched preview live?** In the document, so it syncs, is
searchable and survives offline - the shape `F018` proposes for Keep's
imported annotations. Or in a local cache keyed by URL, so the note stays
what the user typed. `F018` and `U004` may have decided this from the
import side first; whichever task gets there first decides, and the other
consumes it.

**3. Does the card carry an image?** If it does, the image is a blob, and
`F015` is where blobs live. That would make this depend on `F015` rather
than merely relate to it.

**4. A note with five links - five cards?** Keep shows one card per
annotation. Preparation should say what the editor does with several, and
what the note card does with more than one when it has ten lines of room
in total.

# Affected elsewhere

- **`F018`** carries Keep's imported annotations, which are the same card
  drawn from data the importer already has rather than data this app
  fetched. The two should agree on where a preview lives; see question 2.
- **`F057`** decides what a note card draws and how its height is predicted
  before it is built. A preview card on a note card is new content inside
  that prediction, and this task must fit the bounds it set rather than
  reopen them.
- **`F015`** is the home for a blob, if the preview turns out to carry an
  image.
