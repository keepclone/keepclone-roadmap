# Execution Prompt

Migrated from the legacy roadmap. Read `10-description.md` first: this
prompt assumes its context and evidence and does not repeat them.

---

Apply the ADR corrections in this row, following the ADR rules in CLAUDE.md:
never edit one in isolation, name every ADR whose reasoning the change
affects, update doc/architecture.md in the same pass. Specifically: remove
the BCrypt sentence from ADR-0003 (ADR-0019 removed passwords), correct
ADR-0018's body to HKDF(id_key, ...), un-strike ADR-0017's status in
doc/adr/README.md, reconcile ADR-0013's 7-day trash window with
doc/prototype.md's 30-day bin, and stop doc/architecture.md calling the
trash window a client setting until F025 makes it one.
