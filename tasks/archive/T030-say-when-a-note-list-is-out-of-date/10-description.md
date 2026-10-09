# Say so when a note list could not be brought up to date

# Abstract

When the core fails to bring an open note list up to date after a
change, it keeps the old cards, says nothing, and goes on answering the
app from them. The person changes a note, the command succeeds, and the
card does not change; nothing on screen says the list is behind. If the
fault stays — one note's stored row that no longer reads — the open list
stays frozen for as long as it is open, while opening another list says
"Your notes could not be read".

# Context

Checked against the tree at `b2d52235`. The fault still holds; the code
around it has moved.

`T092` replaced the per-view walk with `follow`
(`core/crates/keepclone-core/src/application.rs`, `reproject` →
`follow`). On a failed update `follow` sets the view's `current` to
`None` and returns no event. So since `T092` a view walks every note at
its next update and is whole again at the first one that succeeds — but
nothing tells the shell in between. `ViewCount` and `ViewWindow` read
the kept cards and never touch the account, so they succeed. `T092`'s
test `a_view_whose_update_failed_is_whole_after_the_next_that_succeeds`
(`tests/application_view_follows.rs`) pins the silence: it asserts that
no `ViewChanged` is raised and that the kept cards are read back.

The doc says otherwise. `core/doc/architecture/application-api.md`
("The projection, and how a range is computed") and the doc comment on
`reproject` both say "the next command that reads the account fails in
the caller's hands". No command does.

What the person sees today, in the shell (`OpenNotesView`,
`notes_list_screen.dart`): no event arrives, so the list asks nothing
and draws the old cards. A view that refuses a read is already handled:
the list is replaced by the panel "Your notes could not be read. Try
again." (in the trash: "The trash could not be read. Try again."), and
a later range that reads cleanly brings the list back. `OpenView` over
the same fault already refuses, so a list opened after the fault shows
that panel today.

`F109`'s vocabulary has no slot for this. `NoticeRaised` carries a copy
of a note (`note_id`, `copy_id`, `cause`), and `Status` is the sync
status ADR-0032 governs. A list that could not be rebuilt is a local
read fault, not sync. The report therefore goes through the view's own
vocabulary.

Decided (open to veto, `30-plan.md`): a view whose update failed refuses
its reads until a walk succeeds. It raises one `ViewChanged` naming
every card it held, so the shell reads and meets the refusal. A read of
such a view tries the walk again first, so Try again works and a fault
that has cleared answers normally. The first update that succeeds after
a failure raises a `ViewChanged` over the whole view, so the panel goes
even when no card moved. No new event, reply or failure variant.

Google Keep has no counterpart: it shows no fault of its own local
store to the person. The nearest rule here is the root `CLAUDE.md`:
never fail silently.

# Goal

A shell can tell a list that did not change from a list that could not
be brought up to date, and the person is never shown the second as if
it were the first.

# Acceptance Criteria

- An update that fails an open view raises one `ViewChanged` for that
  view, naming every card it held, in place of nothing.
- `ViewCount` and `ViewWindow` on a view whose last update failed
  answer `Refused` while a walk of every note still fails, and answer
  the whole, current view once one succeeds.
- The first update that succeeds after a failure raises a `ViewChanged`
  over the whole view, whether or not any card moved.
- A view that has not failed raises exactly what it raises today.
- In the app, a list whose update failed shows the list's existing
  "could not be read" panel, and the list comes back on Try again or on
  the next change once the fault has cleared.
- `core/doc/architecture/application-api.md`, the doc comment on
  `reproject`, and the doc comments on `ViewChanged`, `ViewCount` and
  `ViewWindow` say what happens; the sentence about the next command
  failing in the caller's hands is gone.

# Evidence

- `core/crates/keepclone-core/src/application.rs` — `reproject`'s doc
  comment (the overstated sentence), `follow` (`view.current = None;
  return None;`), `view_count` and `view_window` (read the kept cards)
- `core/crates/keepclone-core/tests/application_view_follows.rs` —
  `a_view_whose_update_failed_is_whole_after_the_next_that_succeeds`
- `core/doc/architecture/application-api.md`, "The projection, and how
  a range is computed", the paragraph "A view whose projection will not
  build keeps the cards it last answered and raises nothing"
- `mobile/lib/notes/list/open_notes_view.dart` — `_followed`,
  `_redraw`, `_recoverFrom`, `retry`; `notes_list_screen.dart`
  `_sentenceFor`
- `F109`'s `50-result.md` — the notice and status vocabulary
