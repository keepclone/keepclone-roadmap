# Execution Prompt

Migrated from the legacy roadmap. Read `10-description.md` first: this
prompt assumes its context and evidence and does not repeat them.

---

In AuthService.enrol, reset the sync_cursor row in key_value and re-pull
when enrolling into the same account after a session was lost to revocation
or inactivity - bootstrap is already idempotent, and keeping the cursor
makes the device keep notes the account deleted, because the server no
longer counts its cursor in collectTombstones. Distinguish a first enrolment
from a re-enrolment after loss; do not clobber the cursor on an ordinary
restart. Record the mechanism in ADR-0003's revisions. Exercise it in
test/integration/live_backend_sync_test.dart. Run `fvm flutter analyze` and
`fvm flutter test`.
