# Labels under the note body and the # inline picker

# Abstract

Labels are reachable only through an app-bar action

# Context

Labels are reachable only through an app-bar action, and there is no way to
attach one while writing.

# Goal

Render the note's labels at the bottom of the editor's scroll container,
below the body, with tapping one opening the label-selection page - the same
route the more menu uses. There is no add-label field by default: typing #
opens an in-place card listing existing labels, filtered case-insensitively
as the user keeps typing, and tapping one completes the text and attaches
the label. When the typed text matches nothing, the first row is a create
entry carrying the text as typed.

# Acceptance Criteria

- The note's labels render at the bottom of the editor's scroll container,
  below the body; tapping one opens the label-selection screen.
- There is no add-label field by default.
- Typing # opens an in-place card listing existing labels, filtered as the
  user types, using the shared name-matching rule.
- When nothing matches, the first row creates a label carrying the typed
  text verbatim.
- # mid-word and dismissal both behave sensibly.

# Evidence

- label_index.dart
