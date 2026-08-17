# Internationalisation with English and German

# Abstract

Every string is hardcoded English

# Context



# Goal

Wire flutter_localizations and intl, extract all user-facing strings into
ARB files, and ship English and German. Best done after the v1 to v3 screens
exist so the extraction happens once; done before the UX work in this
milestone adds more strings.

# Acceptance Criteria

- flutter_localizations and intl are wired and every user-facing string
  lives in an ARB file.
- English and German both ship.
- The extraction happens once: after the earlier screens exist, before this
  milestone's UX work adds more strings.

# Evidence

- frontend/pubspec.yaml declares neither flutter_localizations nor intl,
  and there is no lib/l10n: every string in the client is a literal.
