# Whether a checked item on a coloured note keeps its grey or reads at 4.5:1

# Background

A ticked checklist item draws its words in the note's text colour at
0.65 opacity, struck through: the grey Google Keep gives a checked item.
B197 (landed) moves an imported fill until text and buttons read at
4.5:1; B198 and B199 (landed) draw the editor's button icons and the
card's play mark in the text colour. T108 was filed to check the
contrast of checked items and the faint icons on coloured notes. Its
preparer measured the checked words on paper and a renderer then drew
them: 3.16:1 on Fog in dark and 3.91:1 on Peach in light at today's
0.65. The frames with the measured ratio under each panel are under the
task's directory, `artifacts-24386b0e/options/`.

# Discussion

The criterion that decides it: is a checked item still text that must
read (then 4.5:1 holds, options a or b), or is it de-emphasised text
whose job is to look done (then Keep's grey may stay below 4.5:1,
option c)?

If it must read, b keeps as much of Keep's grey as each fill allows and
a drops it everywhere. b costs a search per fill and a dim that differs
from fill to fill; on dark Fog it is nearly gone (0.898), so on that
fill b and a look the same.

The checkbox beside a checked item keeps its own grey under every
option; the frames show it dimmed with the words as today. The faint
icons T108 also covers (3:1, WCAG 1.4.11) are not in question here and
follow T108's plan whatever the answer.

Corrections from the user review, which the options above do not carry:
Peach in dark at today's 0.65 reads at 4.43:1, a third pair below 4.5:1
(b fixes it with an opacity of 0.659, which looks the same). "Most
fills keep a visible dim" rests on four fill and theme pairs; T108's
table puts the full text colour at about 5.1 to 5.6:1 on Fog, Sage and
a moved yellow in dark and on a moved blue in light, so under b the dim
is nearly gone on several fills and in dark b may look like a on most
coloured notes. The checkbox dims with the words in the frames, so under
a it draws at full strength too. Checked items show only in the editor,
one note at a time, so a dim that differs between notes is noticed only
when switching notes.

# Reviews

### user (agent) 2026-10-18

Numbers checked against `ratios.txt` and the four frames: c 3.16:1 on
Fog dark and 3.91:1 on Peach light (pixels; 3.85 computed), a 5.19:1
and 8.19:1 up, b's dims 0.898, 0.718, 0.631 and 0.659, Fog light c
4.88:1. All match.

1. What the person sees. a: on a coloured note a ticked line looks
   like an unticked one with a line through it; the box is full
   strength too (Fog light a shows a dark solid box), so the only
   difference left is the strike and the section. b: on Fog light and
   Peach dark the frames are indistinguishable from today (0.631,
   0.659 against 0.65); on Peach light slightly darker; on Fog dark
   near white, the same as a. c: today's look; on Fog dark and Peach
   light the ticked words are hard to make out. The app says nothing
   in any option; none needs a message.
2. Not relevant to any option: they change the opacity a ticked line
   is drawn at, and nothing a note stores, syncs or orders.
3. Under b the state "this item is done" stays visible on every fill
   through the tick, the strike and the "N checked items" section,
   even where the grey is gone. Nothing fails; no message is involved.
4. None of a, b or c asks the person to decide anything. b changes the
   grey from note to note without saying so; the ticked items sit only
   in the editor (the card shows no ticked rows, T108's V8), so a
   person sees one note at a time and would notice only by switching,
   in dark, from a Peach note (grey) to a Fog note (near white). The
   strike stays the same everywhere, so "done" reads the same.
5. Keep shows a ticked item grey and struck through, in a collapsible
   "Checked items" section. A person still reads those lines: to untick
   a shopping item for next week, or to check which step was ticked.
   So they must read, and 4.5:1 holds; c fails it. b differs from Keep
   only where Keep's grey would be hard to read, and keeps the grey
   wherever it can; a drops it on every coloured note. b is the
   difference a person would want.

What the RFC overclaims or omits:

- Peach dark at 0.65 is 4.43:1 (4.44 computed), a third pair below
  4.5:1 that the RFC does not name. b fixes it at 0.659, invisibly.
- "Most fills keep a visible dim" is measured on four pairs only.
  T108's paper table puts `onSurface` at about 5.1 to 5.6:1 on Fog,
  Sage and a moved yellow in dark and a moved blue in light, so the
  dim is nearly gone on several fills, not only on dark Fog. In dark
  mode b may look like a on most coloured notes.
- "The checkbox keeps its own grey under every option" does not match
  the frames: the box is dimmed with the words, so under a it draws at
  full strength and under b it is nearly full on dark Fog.
