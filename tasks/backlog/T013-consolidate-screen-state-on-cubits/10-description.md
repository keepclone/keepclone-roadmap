# Consolidate screen state on cubits

# Abstract

Three state patterns across five screens

# Context

The notes list is a cubit with a freezed state, the editor is a
ChangeNotifier domain object, and the labels, devices and account screens
each hold setState fields with hand-rolled loading and error handling -
labels_screen.dart is the largest file in the client largely because of it.

`T016` does part of the groundwork ahead of this: once each feature has a
service that owns the writes and publishes the streams, a screen or cubit
holds one service rather than several repositories, and what is left here is
genuinely screen state rather than data access wearing a cubit's clothes.

# Goal

Not worth a rewrite on its own: give each new screen in v2 to v4 a cubit,
and move labels_screen's list, filter and selection state into one the next
time something touches it.

# Acceptance Criteria

- Every new screen from here on has a cubit.
- labels_screen's list, filter and selection state move into one the next
  time something touches that file.
- No screen is rewritten purely for the pattern.

# Evidence

- architecture-and-drift-review.md C3
- labels_screen.dart
- frontend/CLAUDE.md state management
