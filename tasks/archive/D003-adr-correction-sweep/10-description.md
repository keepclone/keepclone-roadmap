# ADR correction sweep

# Abstract

Four ADR statements no longer hold

# Context

ADR-0003 still says passwords use BCrypt although no password or
PasswordEncoder has existed since ADR-0019. ADR-0018's body still specifies
HKDF(master_key, settings) where encryption.md and ADR-0020 settled on
HKDF(id_key, ...). The index renders ADR-0017's status struck through, which
reads as the supersession being retracted. ADR-0013's 7-day trash window
contradicts prototype.md's 30-day bin, and architecture.md calls the window
a client setting when it is a constructor argument.

# Goal

Fix each in one pass, following the ADR rules in CLAUDE.md.

# Acceptance Criteria

- ADR-0003 no longer claims passwords use BCrypt.
- ADR-0018's body specifies HKDF(id_key, ...).
- ADR-0017's status renders in the index as a plain supersession.
- The trash window is one number across ADR-0013 and prototype.md.
- doc/architecture.md stops calling the trash window a client setting until
  it becomes one.
- Every ADR whose reasoning the changes affect is named and updated in the
  same pass, per the ADR rules in CLAUDE.md.

# Evidence

- inventory.md D5/D13/D14/D19/D22
- ADR-0003:20-22
- ADR-0018:91
- adr/README.md:30
