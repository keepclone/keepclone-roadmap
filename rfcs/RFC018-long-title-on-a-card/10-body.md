# Does a card cut a very long title, as the task says, or let it wrap freely, as the decision record says Keep does?

# Background

What the person sees: a note whose title was pasted from somewhere
long, say 2,000 characters, shows in the notes list as one card that
is as tall as the title, often a whole column. The body preview under
it is already capped at ten lines; the title is not.

What the records say: ADR-0031 r1 names "a title that wraps freely" as
one of Keep's own rules, and F054's accepted criterion says "the title
is not bounded ... which is what Keep does". Both came from the old
client. F112's review said Keep cuts the title. None of the three was
checked on a phone.

What the task says: B056, placed in v2.1 by the maintainer, asks that a
very long title stop making a card endlessly tall. Its preparer's
default is three lines ending in an ellipsis, the bound counting lines
so it grows with the text size, the core still sending the whole
title.

The one thing that decides it is what Keep shows, and only the
maintainer with a phone can look.


# Discussion

Option a asks for that look first and follows it. The phone step is
small: paste a long title into a Keep note, open the list, count the
lines the card shows and see how the cut ends (and whether Keep keeps
a 2,000-character title whole at all). The answer goes into
B056's Context and replaces the plan's number and ending where they
differ; ADR-0031 r1 is then reworded in place with a revised date, on
the maintainer's word. If Keep wraps the whole title, B056 is
cancelled and nothing changes.

Options b and c each decide the fact without looking, in opposite
directions.


# Reviews

### user (agent) 2026-10-10

1. **What the person sees.** Under a, nothing changes until the
   maintainer has looked; then a long title is cut at the number of
   lines Keep shows and ends the way Keep's does, or, if Keep shows it
   whole, the card stays as it is. Under b, a title past three lines
   ends in an ellipsis now. Under c, every card shows its whole title,
   and a pasted 2,000-character one keeps taking a column. No option
   needs a message: the cut is drawn, not reported, and the note opens
   with its whole title under all three. Under a and b a screen reader
   still reads the whole title (a criterion of B056).
2. **Loss.** None under any option. The cut is drawing only: the core
   still sends the whole title and the editor's title field is not
   touched (B056's plan, veto row 4 and Boundaries), so nothing is
   lost or changed offline or on a second device. The one risk is
   perception: under a or b a person could think a cut title was
   shortened; an ellipsis says it goes on.
3. **State visible under a.** An ellipsis shows the title continues.
   If Keep's check finds a plain cut or a fade, a copies it, and a
   plain cut gives less sign than an ellipsis; that is Keep's choice
   and the person coming from Keep already reads it. There is no
   failure path, so no error message is involved.
4. **Learning or deciding something Keep never asks.** No option asks
   the person anything. b alone risks showing something Keep does not
   show (a cut where Keep wraps, or three lines where Keep shows
   another number), without the person being told.
5. **What Keep does.** Unknown, and the RFC says so plainly: every
   claim about Keep in it (ADR-0031 r1, F054's criterion, F112's
   review) is marked unchecked. a is the only option that decides by
   what Keep shows, which is the right criterion for this person. If
   Keep wraps freely, a leaves the column-tall card; that matches what
   the person saw in Keep, for a title they pasted themselves, so it
   is a difference they would not miss.

Notes for the maintainer, none blocking:

- The phone step in this RFC (one long title: count the lines, see how
  the cut ends) is smaller than B056's plan, which also asks for a
  title of exactly three or four lines and whether the grid and the
  single-column view differ. One list should be followed; the plan's
  is the one the task uses.
- Worth noting in the same look, unchecked: whether Keep keeps a
  2,000-character paste in the title whole at all.
- F112 is named without saying what it is (a task whose review found
  the same gap). c's gains leave out the one thing the person gets
  from it: the whole title is always on the card.
