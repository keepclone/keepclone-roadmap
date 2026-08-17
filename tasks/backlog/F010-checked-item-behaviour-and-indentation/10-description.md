# Checked-item behaviour and indentation

# Abstract

Keep moves checked items and supports one nesting level

# Context

Keep moves checked items below the unchecked ones and supports one level of
nesting. Indentation matters beyond parity: Keep's export carries it, so the
import cannot round-trip a list without it.

# Goal

Match Keep for the rest of the checklist interaction: checked items sink
below the unchecked ones with a collapsible checked section, and items can
be indented one level under a parent.

# Acceptance Criteria

- Checked items sink below the unchecked ones into a collapsible section.
- An item can be indented one level under a parent, and the nesting survives
  a save and reopen.

# Evidence

- ADR-0007
- Google Keep behaviour
- F017
