# Lay the notes out for a wide screen, the way Keep does

# Abstract

**Deprecated 2026-09-16.** ADR-0038 makes the browser and the desktop a
DOM client, so the wide-screen layout this task gathered from Keep is the
web client's, and `F099` carries it. The Flutter shell ships phones only.


Two columns of huge cards on a wide window is a phone layout stretched

# Context

The notes list has a masonry (ADR-0031), but its column count is a user
toggle of one or two (`notes_list_screen.dart:394`), not a function of
width. On Linux desktop today, and on web once `F090` runs, a wide window
shows two enormous columns, a drawer behind a hamburger, a floating
action button and a full-screen editor. That is the phone layout
stretched, and ADR-0037 deliberately left it out of the web record
because Linux desktop has the same gap.

How Google Keep behaves on a wide screen, which is the reference:

- the grid fills the width with fixed-width columns, as many as fit,
  and a **list view** toggle collapses it to one centred column
- a **rail** on the left (Notes, Reminders, labels, Archive, Trash) that
  stays open on a wide window and collapses to icons or a hamburger
- **search** in the top bar, not in a screen of its own
- an inline **"Take a note…"** composer at the top of the grid
- a note opens as a **centred dialog over the grid**, with the grid
  dimmed behind it, and closes back into its card

`frontend/CLAUDE.md` already says "responsive by construction", with
`LayoutBuilder` or `MediaQuery` rather than a phone assumption.

## Open questions

- Which of the five surfaces above are in scope, and in what order. The
  column count from width is the smallest and the most visible; the
  editor over the grid is the largest and touches ADR-0009's no-router
  position, since it changes what "open a note" navigates to.
- Whether the one-or-two toggle survives on a phone as Keep's own
  list/grid toggle, which it resembles.
- Keyboard behaviour on a wide screen: Escape to close, and what focus
  does, which `editor-screen.md` already covers in part.

# Goal

On a wide window the notes list looks and behaves like Keep's: columns
that fit the width, a rail, and a note that opens over the grid.

# Acceptance Criteria

- The column count follows the width, with Keep's fixed column width,
  and the phone keeps its list/grid toggle.
- The remaining surfaces are those the maintainer picks when this task
  is prepared; each one picked is checked against Keep on a desktop
  browser and named in the result.
- Widget tests cover the layout at a phone width and a desktop width.
- `frontend/doc/architecture/` describes the wide layout where it
  describes the list and the editor.

# Evidence

- `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart:394`
  — the one-or-two toggle
- `frontend/lib/notes/presentation/notes_list/layout/masonry_layout.dart`
  — columns are an input, not a function of width
- ADR-0031, ADR-0037 "What supported does not mean"
- `frontend/CLAUDE.md` "Layout"
