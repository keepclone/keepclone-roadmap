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
lines the card shows and see how the cut ends. The answer goes into
B056's Context and replaces the plan's number and ending where they
differ; ADR-0031 r1 is then reworded in place with a revised date, on
the maintainer's word. If Keep wraps the whole title, B056 is
cancelled and nothing changes.

Options b and c each decide the fact without looking, in opposite
directions.


# Reviews
