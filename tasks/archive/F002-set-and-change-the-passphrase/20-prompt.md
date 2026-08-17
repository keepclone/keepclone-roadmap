# Execution Prompt

Migrated from the legacy roadmap. Read `10-description.md` first: this
prompt assumes its context and evidence and does not repeat them.

---

Build the passphrase flow behind a button on
frontend/lib/auth/presentation/account_screen.dart: set a passphrase, change
it, remove it - each re-wrapping the keyring through
KeyringVault.withPassphrase/withoutPassphrase and uploading with PUT
/account/key-material. Handle the failure the user will actually hit: a
wrong current passphrase must never leave the account with a wrap nobody can
open, so verify before writing and treat the upload as the commit point. Say
in the UI what the passphrase does and does not protect, consistent with
doc/recovery.md. Correct ADR-0020, which lists passphrase change as built.
Run `fvm flutter analyze` and `fvm flutter test`.
