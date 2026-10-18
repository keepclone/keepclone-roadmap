# Let the core hand a picture upload to the shell and read its answer

# Abstract

The core sends every picture upload itself, through its own HTTP
client, so a shell that can keep an upload running after the app is
left (Android's job, later iOS's background session) has nothing to
take it from. The core needs a port that hands an upload out as an
order and reads the answer the shell brings back, by today's rules. The
app does not change yet: it stays on the core's own sender.

# Context

Part A of `F155`, split on 2026-10-18. `F155` keeps the map and the
prepared plan; this part carries the core half of RFC011 d, which
`F157` (Android) and `F158` (the restart) build on.

The design started in `F155`'s `30-plan.md`: rows V1 (two movers, one
protocol), V2 (the port is messages), V5 (an attach makes a transfer
due now) and V11 (where file copies live and when they go); "The port"
and "The core, under the shell's mover" in its Implementation Strategy;
the core's files under "Files to Modify"; items 1-10 of its Task
Checklist; the claims under "core"; and its Boundaries, Definition of
done and assumptions as they concern the core. Its Analysis lists the
code paths at `23fdf916`; this task's `30-plan.md` re-checks them at
`89a03e26` and says what moved.

Decided:

```yaml
RFC028 h1: trust (user CAs, plain http) is the shell's config. For the
           core it means one thing: a mover follows no redirect, and a
           redirect's status is read as today's blob answer reads it
RFC029 c:  a start with no screen orders every owed picture, so the
           start report hands out whatever the lifecycle; the token
           rides in the order in memory, typed as a secret
```

The defaults taken in preparation are the "Open to veto" table at the
top of `30-plan.md`.

# Goal

The core can run with either mover. Under its own, nothing changes.
Under the shell's, it hands each owed picture out as an order carrying
today's request, reads each answer by today's rules, and keeps every
decision about retries, marks and cancels, so a shell only carries
bytes.

# Acceptance Criteria

- With the shell moving the bytes, every answer to an order (201, 200,
  410, both 413s, 400, a redirect, 507, 5xx, 429, 401, 426, each kind
  of no answer)
  leaves the picture's row, its mark, the account's state and the sync
  status as the same answer leaves them when the core sends the upload
  itself; downloads go on while orders are out.
- At start, an order the shell still holds is not handed out again, an
  owed picture it does not hold is, an answer it kept is taken, and an
  order for a picture no longer owed is cancelled. No order is handed
  out before the shell's report; the report hands out whether or not
  the app is in front, and its orders reach the shell before its
  reply. A start with no open account cancels every order.
- A picture taken off its note, a sign-out and the server's drop each
  cancel the orders they concern and remove their file copies; a
  sign-out does so before the tables are emptied.
- An order carries the request as the core builds it today (URL,
  headers, bounds) and the path of its file copy.
- Under the core's own mover every existing transfer test and B167's
  kept call stay green, and so do the live tests against a stack of the
  task's own.
- `ADR-0014` (§7, §8) and `ADR-0038` (its port list and the narrowed
  alternative) carry the revisions with their reasoning; the core's
  attachments, sync, application-api and bindings pages describe the
  port and the two movers.
- The bindings are regenerated, the core gate in `core/CLAUDE.md` is
  clean, and the mobile gate is clean with the app still on the core's
  own mover.

# Evidence

- `RFC011` (accepted, option d), its Background and "d against e"
- `RFC028` (accepted, h1, and its engineering review's two
  corrections) and `RFC029` (accepted, c)
- `F155`'s `30-plan.md`, Analysis: the code paths at `23fdf916`
- `doc/architecture/wire-contract.md`: a PUT of stored bytes answers
  200 and writes nothing
