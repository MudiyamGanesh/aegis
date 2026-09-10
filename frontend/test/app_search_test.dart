import 'package:flutter_test/flutter_test.dart';
import 'package:frontend/core/app_search.dart';

void main() {
  group('AppSearch Tests', () {
    final List<Map<String, dynamic>> mockInventory = [
      {
        'id': 'vscode',
        'display_name': 'Visual Studio Code',
        'publisher': 'Microsoft Corporation',
        'app_type': 'desktop',
      },
      {
        'id': 'vscode_insiders',
        'display_name': 'Visual Studio Code - Insiders',
        'publisher': 'Microsoft Corporation',
        'app_type': 'desktop',
      },
      {
        'id': 'vs',
        'display_name': 'Microsoft Visual Studio',
        'publisher': 'Microsoft Corporation',
        'app_type': 'desktop',
      },
      {
        'id': 'chrome',
        'display_name': 'Google Chrome',
        'publisher': 'Google',
        'app_type': 'desktop',
      },
      {
        'id': 'obsidian',
        'display_name': 'Obsidian',
        'publisher': 'Dynalist Inc.',
        'app_type': 'desktop',
      },
      {
        'id': 'android',
        'display_name': 'Android Studio',
        'publisher': 'Google',
        'app_type': 'desktop',
      },
      {
        'id': 'whatsapp',
        'display_name': 'WhatsApp',
        'publisher': 'WhatsApp LLC',
        'app_type': 'packaged',
      },
      {
        'id': 'calendar',
        'display_name': 'Google Calendar',
        'publisher': 'Google',
        'app_type': 'pwa',
      }
    ];

    test('1. Exact name match', () {
      final results = AppSearch.search(mockInventory, 'Visual Studio Code');
      expect(results.first['display_name'], 'Visual Studio Code');
    });

    test('2. Case-insensitive match', () {
      final results = AppSearch.search(mockInventory, 'visual studio code');
      expect(results.first['display_name'], 'Visual Studio Code');
    });

    test('3. Common alias', () {
      final results = AppSearch.search(mockInventory, 'vs code');
      expect(results.first['display_name'], 'Visual Studio Code');
    });

    test('4. Compact alias', () {
      final results = AppSearch.search(mockInventory, 'vscode');
      expect(results.first['display_name'], 'Visual Studio Code');
    });

    test('5. Partial match', () {
      final results = AppSearch.search(mockInventory, 'visual');
      expect(results.isNotEmpty, true);
      // It matches both VS Code and Microsoft Visual Studio.
      // Microsoft Visual Studio has 'visual studio' alias, VS Code has 'vs code' alias.
      // Actually 'visual' matches both as substring.
      expect(results.any((r) => r['display_name'] == 'Visual Studio Code'), true);
    });

    test('6. Token match', () {
      final results = AppSearch.search(mockInventory, 'studio code');
      expect(results.first['display_name'], 'Visual Studio Code');
    });

    test('7. Another alias', () {
      final results = AppSearch.search(mockInventory, 'chrome');
      expect(results.first['display_name'], 'Google Chrome');
    });

    test('8. Partial (obs)', () {
      final results = AppSearch.search(mockInventory, 'obs');
      expect(results.first['display_name'], 'Obsidian');
    });

    test('9. Android', () {
      final results = AppSearch.search(mockInventory, 'android');
      expect(results.first['display_name'], 'Android Studio');
    });

    test('10. PWA', () {
      final results = AppSearch.search(mockInventory, 'calendar');
      expect(results.first['display_name'], 'Google Calendar');
    });

    test('11. No false application', () {
      final results = AppSearch.search(mockInventory, 'photoshop');
      expect(results.isEmpty, true);
    });

    test('12. Multiple matches (Ranking)', () {
      final results = AppSearch.search(mockInventory, 'vs code');
      // "vs code" should rank 'Visual Studio Code' (alias match, score=90)
      // above 'Microsoft Visual Studio' (no alias for 'vs code', but tokens might match partly)
      expect(results.first['display_name'], 'Visual Studio Code');
    });

    test('13. Publisher matching still works', () {
      final results = AppSearch.search(mockInventory, 'Dynalist');
      expect(results.first['display_name'], 'Obsidian');
    });
    
    test('Empty search returns all', () {
      final results = AppSearch.search(mockInventory, '');
      expect(results.length, mockInventory.length);
    });
  });
}
