# Tell the person on their device when a purge the server refused brings a note back

# Abstract

A note the person deleted forever, or that the trash purged after its
window, can come back on their phone with no word why: the server
refused the delete because another device changed the note first, and
the core fetches it back. The person expected that content gone, so a
silent return breaks what the app promised them. Decided in `RFC001`
(option B): the core raises an event where the refused note comes
back, and the shell shows a short in-session note with a link to the
note. Temporary failures retry and never bring a note back, so they
show nothing.

# Context

`RFC001`, accepted 2026-10-08, option B, in the maintainer's words:
a purge the server refuses "brought a note back that the person
expected gone, which breaks their privacy assumption if it is silent".
One rule for every refused purge, tap or sweep, raised by the core
where the refusal is known.

What the core has today (`B182`): `DELETE /sync/records/{id}
?applied_seq=n` is refused 409 `record_changed` while the record holds
a live row above `n`. The core then owes a fetch of the record; the
fetch applies what the account holds as a record never held, counted
as received, with no notice (`pass.rs` `record_delete_answered`,
`fetch.rs` `fetched`). A failed request that is not a refusal (no
network, 5xx) leaves the delete owed for a later pass and brings
nothing back.

Corrected in preparation (2026-10-09, read at `f9a6ec26`): the server's
400 `applied_seq_invalid` (the parameter missing, not a number, or
below 0) is never caused by this core, which always names a number of
at least 0 (`store.rs` `delete_names`). A note deleted while it still
owes a fork's refetch names 0, so the server refuses it **409**, and
the note comes back like any other refused delete. Sending the delete
again once that refetch has landed is not safe: the refetch may carry
another device's restore that this device has never shown, and a
delete sent over it is the loss `B182` closed. Both refusals the RFC
named therefore reach the person as one case.

The RFC001 reviews (all four perspectives, under `# Reviews` in the
RFC) add: ADR-0013's revision of 2026-10-07 says the comeback "says
nothing" and argues a notice cannot be predicted; both must be
reworded on this decision. `B182`'s test
`the_note_comes_back_as_a_restore_pulled_would_with_no_notice` splits
into the event's presence after a refusal and its absence after a
retry. The existing stored notice (`NoticeRaised`, kept until
acknowledged) does not fit; this is a new event, so the task takes the
message slot (`core/doc/architecture/bindings.md`), after `B187` and
`B183`. `B187` stops Delete forever over a change this device cannot
read yet, so that case sends no `DELETE` and never reaches this task.

**Against Keep.** Keep shows no message when a note comes back this
way (`RFC001`, option A's reasoning); its form for a short message about
a note is the snackbar at the bottom with one action ("Note archived"
· Undo), which is the form used here.

# Open questions

Held for the maintainer; the plan (`30-plan.md`, "Held for the
maintainer") gives each with an example and a recommendation.

- **H1** — The event's reason, and the 400: the RFC asked for a
  reason that names the 409 and the 400 apart, and a re-queue for the
  400. Only the 409 occurs, and the re-queue is unsafe (Context). The
  recommendation: the event names the notes and carries no reason; the
  fork case raises the same event; a 400 stays handled as `B182` left
  it.
- **H2** — ADR-0013's wording. `RFC001` decides the substance; the
  text that lands in the ADR is proposed in the plan for the
  maintainer to approve.

# Goal

The device whose delete the server refused shows a short in-session
note, with a link to the note, once the note is back; nothing on other
devices, nothing stored, nothing after a retry.

# Acceptance Criteria

- The core raises one event naming the notes a refused delete brought
  back, in the pass step whose fetch applied them; one rule for a
  Delete forever and the trash's sweep. (Its reason field: H1.)
- A note deleted while it owes a fork's refetch, refused and fetched
  back, raises the same event, and its delete is not sent again.
- A temporary failure of a delete raises nothing and leaves the delete
  owed (host test, fake server); an unraced delete that is taken
  raises nothing; no device but the deleting one raises it.
- The shell shows a toast; for one note it carries a link that opens
  the note. Nothing of it is stored (widget test with a fake core).
- The wording says the note was changed on another device and is
  back; it names no internal state.
- ADR-0013 says a note a refused purge brings back is shown on that
  device, in session, in the wording the maintainer approves (H2); r4
  keeps its plain reading. The change in substance is authorised by
  `RFC001`.
- Bindings regenerated (a second run changes 0 lines).

# Evidence

- `RFC001` (`roady rfc show RFC001`): the question, the four agent
  reviews, the maintainer's verdict.
- `B182`'s result, Summary: the refusal and the fetch-back.
- At `f9a6ec26`: `store.rs` `delete_names` (`.max(0)`) and
  `delete_here` (a note owing a fork's refetch names 0);
  `SyncController.appliedSeqOf` (400 only for a missing, non-numeric
  or negative value); `pass.rs` `record_delete_answered` (any refusal
  but `record_changed` forgets the record as taken).
