# Execution Prompt

Migrated from the legacy roadmap. Read `10-description.md` first: this
prompt assumes its context and evidence and does not repeat them.

---

Rename accounts.next_seq to last_seq. Edit V1__init.sql in place - it is the
only migration, so a container started against the old schema needs
`docker compose down -v` first or Flyway refuses on a checksum mismatch.
Update ChangeLogStore.nextSeq/maxSeq and their KDoc, and grep for
any other reference. The method name nextSeq() can stay if it still reads
well - the column is what is being corrected, because it holds the highest
allocated sequence rather than the next free one. Run `./gradlew test`, then
bring the container up fresh to prove Flyway is happy.
