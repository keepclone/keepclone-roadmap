# Execution Prompt

Migrated from the legacy roadmap. Read `10-description.md` first: this
prompt assumes its context and evidence and does not repeat them.

---

Rewrite doc/security.md's encryption sections against what shipped: key
management is built, records travel as aead-1, record ids derive from
id_key, PlaintextSyncCodec is test-only. Remove the still-to-build entry for
key management and the advice to tell hosted users you can read their notes.
Fix frontend/doc/architecture.md's enc:none envelope description. Keep every
threat-model claim that is still true - the goal is accuracy, not optimism -
and leave the on-device section saying plainly what is still not defended
(F036, U005).
