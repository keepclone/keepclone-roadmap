// Scratch, never committed: renders the cleartext caution's candidate
// icon and colour under the address field, in light and dark, for the
// maintainer to pick from (B064, the caution criterion).
//
// Copy to mobile/test/ in a throwaway tree, then from mobile/:
//   fvm flutter test --update-goldens test/B064-caution_test.dart
// The PNGs land in mobile/test/: B064-caution-light.png, -dark.png.
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:keepclone/app_theme.dart';

const _fonts = '~/fvm/versions/3.41.9/bin/cache/artifacts/material_fonts';

Future<void> _load(String family, String file) async {
  final bytes = File('$_fonts/$file').readAsBytesSync();
  final loader = FontLoader(family)
    ..addFont(Future.value(ByteData.sublistView(bytes)));
  await loader.load();
}

typedef _Candidate = (String, IconData, Color Function(ColorScheme));

final _candidates = <_Candidate>[
  ('A  today: open padlock, tertiary', Icons.lock_open_outlined,
      (s) => s.tertiary),
  ('B  open padlock, error', Icons.lock_open_outlined, (s) => s.error),
  ('C  struck padlock, error', Icons.no_encryption_outlined,
      (s) => s.error),
  ('D  triangle, error', Icons.warning_amber_outlined, (s) => s.error),
  ('E  triangle, onSurfaceVariant', Icons.warning_amber_outlined,
      (s) => s.onSurfaceVariant),
];

const _caution =
    'This address is not encrypted. Someone on the same network '
    'can see that this device is syncing, and could use what they '
    'capture to act as it. They cannot read your notes — those are '
    'encrypted before they leave. For a server of your own, '
    'https:// with your own certificate authority is the fix.';

class _Block extends StatelessWidget {
  const _Block(this.candidate);

  final _Candidate candidate;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final (name, icon, colour) = candidate;
    return Padding(
      padding: const EdgeInsets.only(bottom: 20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(name, style: theme.textTheme.labelLarge),
          const SizedBox(height: 4),
          TextField(
            controller: TextEditingController(
              text: 'http://notes.example.com',
            ),
            decoration: const InputDecoration(labelText: 'Server address'),
          ),
          const SizedBox(height: 12),
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Icon(icon, color: colour(theme.colorScheme)),
              const SizedBox(width: 8),
              Expanded(
                child: Text(_caution, style: theme.textTheme.bodySmall),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

void main() {
  for (final dark in [false, true]) {
    final shade = dark ? 'dark' : 'light';
    testWidgets('caution candidates $shade', (tester) async {
      await _load('Roboto', 'Roboto-Regular.ttf');
      await _load('MaterialIcons', 'MaterialIcons-Regular.otf');
      tester.view.physicalSize = const Size(1080, 3400);
      tester.view.devicePixelRatio = 2.625;
      addTearDown(tester.view.reset);
      await tester.pumpWidget(
        MaterialApp(
          debugShowCheckedModeBanner: false,
          theme: AppTheme.light,
          darkTheme: AppTheme.dark,
          themeMode: dark ? ThemeMode.dark : ThemeMode.light,
          home: Scaffold(
            body: SafeArea(
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [for (final c in _candidates) _Block(c)],
                ),
              ),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      await expectLater(
        find.byType(MaterialApp),
        matchesGoldenFile('B064-caution-$shade.png'),
      );
    });
  }
}
