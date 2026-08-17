# Carry Keep annotations into note content

# Abstract

Link previews are note data, not chrome

# Context

Keep attaches annotations to a note - web links with a title, url and
description, shown as a card under the body. Nothing in the current model
holds them.

# Goal

Cheapest honest option is appending them to the document as a link block on
import so the url and title survive and are searchable; the alternative is a
first-class field that only the importer would ever write. Decide in U004
and implement here.

# Acceptance Criteria

- Every annotation's url, title and description survives the import and is
  searchable.
- The home for them is the one the import ADR decided, not a second decision
  taken here.

# Evidence

- Google Takeout annotations schema
- U004
