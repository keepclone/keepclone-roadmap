# Tell the person on their device when a purge the server refused brings a note back

# Abstract

A note the person deleted forever, or that the trash purged after its
window, can come back on their phone with no word why: the server
refused the delete because another device changed the note first, and
the core fetches it back. The person expected that content gone, so a
silent return breaks what the app promised them. Decided in `RFC001`
(option B): the core raises an event where it maps the refusal, and
the shell shows a short in-session note with a link to the note.
Temporary failures retry and never bring a note back, so they show
nothing.

# Context

`RFC001`, accepted 2026-10-08, option B, in the maintainer's words:
a purge the server refuses "brought a note back that the person
expected gone, which breaks their privacy assumption if it is silent".
One rule for every refused purge, tap or sweep, raised by the core
where the refusal is known.

What the core has today (`B182`): `DELETE /sync/records/{id}
?applied_seq=n` is refused 409 `record_changed` while the record holds
a live row above `n`, and 400 `applied_seq_invalid` when `n` is
missing, which happens when a note is deleted while it still owes a
fork's refetch. Both refusals fetch the record back and apply it as one
never held, counted as received, with no notice (`fetch.rs`
`fetched`, `pass.rs` `record_delete_answered`, and the two refusals
`SyncController` maps). A failed request that is not a refusal (no
network, 5xx) leaves the delete row in the outbox for a later pass and
brings nothing back.

The RFC001 reviews (all four perspectives, under `# Reviews` in the
RFC) add: ADR-0013's revision of 2026-10-07 says the comeback "says
nothing" and argues a notice cannot be predicted; both must be
reworded on this decision. `B182`'s test
`the_note_comes_back_as_a_restore_pulled_would_with_no_notice` splits
into the event's presence after a refusal and its absence after a
retry. The existing stored notice (`NoticeRaised`, kept until
acknowledged) does not fit; this is a new event, so the task takes the
message slot (`core/doc/architecture/bindings.md`), after `B187` and
`B183`. `B187` covers what a device says of a note a refused delete
brought back; this task is checked against it.

# Goal

The device whose delete the server refused shows a short in-session
note, with a link to the note, once the note is back; nothing on other
devices, nothing stored, nothing after a retry.

# Acceptance Criteria

- The core raises one event, such as `DeleteRefused { note_id, reason }`,
  exactly where a refused delete's record is fetched back and applied;
  `reason` names the 409 and the 400 apart.
- A temporary failure of a delete raises nothing and leaves the row in
  the outbox (host test, fake server).
- The 400 case: the default is that the core re-queues the delete once
  the owed refetch has landed, so the note does not come back and no
  event is raised; if the preparer finds that unsafe, the event is
  raised with its reason and the shell shows a second wording.
- The shell shows a toast with a link that opens the note; it lives in
  the session only (widget test with a fake core).
- The 409 wording says the note was changed on another device and is
  back; it names no internal state.
- ADR-0013's 2026-10-07 revision is reworded: a note a refused purge
  brings back is shown on that device, in session; r4 keeps its plain
  reading. The ADR change is authorised by `RFC001`.
- Bindings regenerated (a second run changes 0 lines).

# Evidence

- `RFC001` (`roady rfc show RFC001`): the question, the four agent
  reviews, the maintainer's verdict.
- `B182`'s result, Summary: the two refusals and the fetch-back.
