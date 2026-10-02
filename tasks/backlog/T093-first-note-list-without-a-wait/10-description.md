# Show the note list without a long wait the first time after sign-in

# Abstract

The first time the note list opens after signing in, after rejoining an
account, or after the update that adds the note index (a list of notes
this device keeps for fast note lists), the core decodes every note in
one go before showing anything. With 10,000 notes that takes 1.5-1.6 s
on a development computer, and 140-150 ms with 1,000; the list stays
empty and every other action waits until it ends.

# Context

## The measurement, T027 at 54c2b35 (release, host, ms median of 5)

```yaml
N = 1,000:   first OpenView 140.3-151.5 (1,000 decodes)
             second OpenView 3.3-4.0 (0)
N = 10,000:  first OpenView 1505.9-1616.9 (10,000 decodes)
             second OpenView 44-48 (0)
test:        what_a_view_costs_at_scale
```

When it is paid: the first view after enrolment, a rejoin, a sign-in on
a device that already holds the account, and once after the migration
that adds the index (every device, on the first launch of the version
that ships it). Phones are slower than the host (`U017` estimates 3-5x),
so 1,000 notes may already cross half a second there; `T094` measures
it.

## Shapes (not decided)

```yaml
pages:
  fill N entries per transaction, and let a view project from what is
  filled so far plus a decode of the rest, or answer the first window
  from the page that holds it; cost: a view over a part-filled index
  needs a rule, and the index's invalidation triggers must hold across
  pages
off_the_command_path:
  once F150 parks the pass at the network, the fill can run as the
  actor's background work between commands; cost: depends on F150
```

## Placement: v2.1

A one-time pause per device and version, under a second at 1,000 notes
on the host; `T094` says whether a phone at 1,000 needs it sooner.

## Neighbours

- `T027` (review): the index; a dependency.
- `T092`: the steady keystroke at 10,000; independent.
- `F150`: the async actor a background fill could ride on.
- `U017`: the per-note decode cost this fill multiplies.

## Open questions

- Pages inside the command, or a fill off the command path?
- What a view answers before the fill is complete.

# Goal

No single command pays the whole fill: the first view after sign-in or
migration draws its first window within a frame budget the maintainer
sets (at most a second at 10,000 on the host), and the rest of the index
fills without holding the person's commands.

# Acceptance Criteria

- `what_a_view_costs_at_scale` at 10,000 prints a first `OpenView`
  under the agreed budget, and the second as before.
- A view over a part-filled index answers the same cards as over a full
  one (a test).
- An interrupted fill (the process ending between pages) resumes and
  ends with the index a full fill makes (a test).
- The core gate in `core/CLAUDE.md` is clean; `storage.md` says how the
  fill runs.

# Evidence

- `T027`'s `40-log.md`, the release measurement (at 54c2b35), and its
  `50-result.md` Follow-up: "The cold fill at 10,000 is 1.5-1.6 s"
