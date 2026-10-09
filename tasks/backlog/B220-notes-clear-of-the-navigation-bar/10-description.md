# Let the last note and the editor's text come clear of the navigation bar

# Abstract

On Android 15 and later the app is drawn under the phone's navigation
bar, and the notes list and the trash end there: scrolled to the
bottom, the last cards stay under the bar, and in the list under the
new-note button too. Turned sideways, the cards and the editor's text
run under the bar on the side. Google Keep lets its notes scroll under
the bar, but the last card comes to rest above the bar and the button,
where it can be read and tapped.

# Context

Read at `3d04d23a`, not seen on a phone. `B061` found the same cause on
the account and sync screens, seen there on a Galaxy S23 (Android 16,
three-button navigation).

**The cause** (`B061`'s description has the full table). Since Android
15 an app is drawn edge to edge; Flutter reports the bars' area as
padding, and a `CustomScrollView` or `SingleChildScrollView` never pads
by it. A `Scaffold` with a `bottomNavigationBar` takes the bottom away
from its body; one with only a floating button does not, and places the
button above the bar.

```yaml
the notes list (Notes, Archive, a label):
  mobile/lib/notes/list/notes_list_screen.dart
    :871-899   Scaffold: no bottom bar; the new-note button outside
               Trash and selection
    :1128, :1165  _NotesScrollView, a CustomScrollView with no end
               padding: the last row of cards stops at the screen's
               bottom, under the bar and under the button
  mobile/lib/notes/list/masonry_section.dart:137-157
               the cards' SliverGrid, no side inset: sideways the cards
               on the bar's side run under it
the trash:
  mobile/lib/notes/list/trash_view.dart:52
               CustomScrollView, no end padding; the trash has no
               new-note button, so only the bar covers its last cards
the editor (also the read-only view of a trashed note):
  mobile/lib/notes/editor/note_editor_screen.dart
    :655-689   Scaffold with a bottomNavigationBar (the editor's strip,
               a SafeArea, editor_bottom_bar.dart:320), so the body's
               bottom is already clear
    :699-713   the body, a SingleChildScrollView; the text's 16 dp
               margin ignores a side bar, so sideways the title, the
               body and the checklist run under it; the picture collage
               above them is drawn to the edges and does the same
```

**Keep.** Google Keep on Android 15 and later is edge to edge: its note
list scrolls under a transparent navigation bar, and its last card and
its buttons come to rest above the bar and clear of the floating
button. No control or line of Keep's rests under the bar.

**Why not `B061`'s fix.** `B061` puts each account and sync screen's
body in a `SafeArea`, so the page stops at the bar's edge. Here that
would stop the notes from scrolling under the bar, which Keep does. The
fix is padding at the end of each scroll view (and at its sides), so
content passes under the bar and comes to rest clear of it. These are
also other slices than `B061`'s. `B061` writes a trap on
`mobile/doc/architecture.md` about why a scroll view can end under the
bar; if it has landed, this task names these files in it, otherwise it
writes it.

**Milestone.** Proposed: `v4`, whose goal is finishing the surfaces
that make the app pleasant to live in. It does not go to `v2.1`: no
data is lost and no task there is blocked; a card under the bar can
still be reached by its visible part. If the phone check shows a card
that cannot be scrolled into reach at all, that changes the case.

# Open questions

1. How far does the list's end clear: the bar alone, or the bar and
   the new-note button, as in Keep? A default to put up for veto: the
   bar plus the button's height and margin, wherever the button shows.
2. Sideways in the editor, does the picture collage keep its edge to
   edge look under a side bar, or move in beside it with the text?
   Keep's own landscape editor is the reference to check.

# Goal

In the notes list, the trash and the editor, every card and every line
of a note can be scrolled to rest clear of the system bars and of the
new-note button, in portrait and sideways, while the notes still
scroll under a transparent bar as in Keep.

# Acceptance Criteria

- The notes list (Notes, Archive and a label), scrolled to its end,
  lays out its last cards wholly above the navigation bar and clear of
  the new-note button.
- The trash, scrolled to its end, lays out its last cards wholly above
  the bar.
- Sideways with the bar on a side, no card of the list or the trash,
  and no line of the editor's title, body or checklist, is laid out
  under the bar.
- Before the end, cards still pass under a transparent bar: no strip of
  plain background is added at the bottom of the screen.
- Each claim is held by a widget test with a bottom inset and one with
  a side inset, red on the tree before the change.
- The trap about scroll views and the bar on
  `mobile/doc/architecture.md` covers these three screens.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.
- On a phone with three-button navigation: the list and the trash
  scrolled to their ends in portrait, and a note open sideways, each
  read whole.

# Evidence

- The lines above at `3d04d23a`
- `B061`'s description (the cause table) and its plan, row 3 of "Open
  to veto", which leaves these three screens to this task
- Reported by `B061`'s preparer, from reading the code
