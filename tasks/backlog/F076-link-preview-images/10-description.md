# Show what a link looks like, with its preview image

# Abstract

Keep previews a pasted link; here the fetch would come from the user's own
device

# Context

Keep turns a pasted URL into a card with the page's title and its preview
image. This app can do the same, and the way it would differ matters:
**Keep fetches previews on Google's servers, and this server is blind**
(ADR-0001), so the client would fetch them itself - telling that site,
from the user's own IP, that they pasted its URL.

The maintainer settled this on 2026-09-10: **build it, fetch client-side,
behind a setting that is off by default**, with `doc/security.md` stating
what turning it on reveals. The alternatives - not building it, or building
it always-on - were both rejected: a preview is a convenience rather than
user data, so an import loses nothing without it, but the feature is worth
having for someone who accepts what it costs.

The preview image is a blob like any other, which is why this depends on
the attachment foundation. It also sits beside `F063`, which is what
answers a tap on a link and shows where it points.

Split out of `F015` on 2026-09-10.

# Goal

Give a pasted link the card Keep gives it, without the app deciding on the
user's behalf that the fetch is acceptable.

# Acceptance Criteria

- With the setting off - which is how it ships - pasting a link fetches
  nothing and reveals nothing to that site.
- With the setting on, a pasted link gains a preview showing the page's
  title and image, and the image is stored as an attachment.
- The setting says plainly what turning it on reveals, and
  `doc/security.md` records it in the threat model.
- A fetch that fails, times out, or returns no preview leaves an ordinary
  link rather than an error or an empty card.
- The preview image is reclaimed by `F071` when the note stops referencing
  it, like any other blob.

# Open Questions

- **Where the preview's title and URL live** - in the note's document as
  text, or beside the attachment reference as metadata. The second keeps
  the two halves of one preview together; the first is what a user editing
  the note would expect to be able to change.
- **What the fetch is** - Open Graph tags, and what to do with a page that
  has none.
- **Whether the fetch is refreshed** or a preview is captured once at paste
  time and then fixed.
- **Whether an existing note's links gain previews** when the setting is
  turned on, or only newly pasted ones.

# Evidence

- `doc/adr/0001-server-never-reads-note-content.md` - why the fetch cannot
  be a server call
- `doc/security.md` - the threat model this adds a line to
- `F063` - answering a tap on a link, in the same milestone
- `F015` - the preparation session this was split out of
