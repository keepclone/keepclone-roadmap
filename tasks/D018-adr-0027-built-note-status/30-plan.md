# Plan

## The one change

In `doc/adr/0027-fork-detection-and-resolution.md`, remove the clause
"no shell shows the core's notice yet (F099, F100)" from `built_note`.
`built` stays `partial`: the web shell over the core (F099, backlog) has
no copy notice, so the note names that as the unbuilt part, in the
form sibling records use (ADR-0037 names F093 the same way).

## The rule it follows

The maintainer's ruling of 2026-09-23: an ADR records the target, not
the transition; a status sentence is removed, not reworded, with no
Revisions entry and no new `revised` date. `doc/adr/00-RULES.md`:
`built: partial` always names the missing part in `built_note`.

## Boundaries

Only `built_note` changes. `revised`, the Revisions section and every
other field and paragraph stay as they are.

## Done gate

- `cairn adr check` — no findings (baseline: no findings)
- the pre-commit hook passes on the commit
