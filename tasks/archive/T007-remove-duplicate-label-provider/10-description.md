# Remove the duplicate LabelRepository provider

# Deprecated

Absorbed by `T016` on 2026-08-10. Under
[ADR-0022](../../../adr/0022-features-are-modules.md)'s 2026-08-10 revision
a module publishes its service and **no repository is on the widget context
at all**, so neither registration survives and the question of which one is
load-bearing stops being askable. Deleting one of the two first would only
be rewritten by that task.

The acceptance criterion worth keeping — a widget test opening
`NoteEditorScreen` as a pushed route, proving cross-route provider
visibility — is carried into `T016`.

# Abstract

The same instance is provided twice

# Context

Provider<LabelRepository>.value appears in the outer MultiProvider wrapping
MaterialApp (so pushed routes can see it) and again in _SignedInApp's inner
MultiProvider with the identical instance. Nothing is broken, but the next
reader cannot tell which registration is load-bearing and removing the wrong
one breaks NoteEditorScreen.

# Goal

Delete the inner one and extend the existing comment to say cross-route
dependencies belong in the outer provider.

# Acceptance Criteria

- LabelRepository is registered once, in the outer MultiProvider.
- The comment states that cross-route dependencies belong there.
- A widget test opens NoteEditorScreen as a pushed route.

# Evidence

- architecture-and-drift-review.md D2
- app.dart:57-65,191-203
