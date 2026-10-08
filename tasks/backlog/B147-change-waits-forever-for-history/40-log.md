# B147 log

Lead, 2026-10-07: the preparer reported a signal: "the remedy is the maintainer's call: A, set the note aside and stop it syncing (ADR-0024 as written); B, set it aside and keep the note syncing (recommended); C, leave it." Filed as RFC003, which blocks B147. B147 stays at backlog, prepared for B, until it is answered.

- 2026-10-09 lead: RFC003 accepted, option B, as this plan assumes. The engineering review adds one condition for V8: the ADR-0024 revision names both lifted parts of the freeze, the outbox gate and the inbound order, not the outbound one alone. The vision review asks that the revision say why Delete forever stays refused.
