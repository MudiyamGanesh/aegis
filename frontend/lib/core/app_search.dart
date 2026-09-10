class AppSearch {
  static final Map<String, List<String>> _commonAliases = {
    'visual studio code': ['vs code', 'vscode', 'code'],
    'google chrome': ['chrome'],
    'microsoft edge': ['edge'],
    'android studio': ['android'],
    'microsoft visual studio': ['visual studio', 'vs'],
    'antigravity ide': ['antigravity', 'ag'],
  };

  static String _normalize(String input) {
    return input
        .toLowerCase()
        .replaceAll(RegExp(r'[-_]'), ' ')
        .replaceAll(RegExp(r'[^\w\s]'), '')
        .trim()
        .replaceAll(RegExp(r'\s+'), ' ');
  }
  
  static List<String> _getTokens(String normalized) {
    return normalized.split(' ').where((s) => s.isNotEmpty).toList();
  }

  static List<Map<String, dynamic>> search(List<Map<String, dynamic>> inventory, String query) {
    if (query.trim().isEmpty) {
      return List.from(inventory);
    }
    
    final normQuery = _normalize(query);
    if (normQuery.isEmpty) {
      return List.from(inventory);
    }

    final queryTokens = _getTokens(normQuery);
    
    List<Map<String, dynamic>> results = [];
    Map<Map<String, dynamic>, int> scores = {};
    
    for (var app in inventory) {
      final displayName = app['display_name']?.toString() ?? '';
      final publisher = app['publisher']?.toString() ?? '';
      
      final normName = _normalize(displayName);
      final normPublisher = _normalize(publisher);
      
      // Look up aliases based on exact normalized name
      final aliases = _commonAliases[normName] ?? [];
      
      // Calculate score
      int score = 0;
      
      // 1. Exact display-name match
      if (normName == normQuery) {
        score = 100;
      } 
      // 2. Exact alias match
      else if (aliases.contains(normQuery)) {
        score = 90;
      }
      // 3. Display name starts with query
      else if (normName.startsWith(normQuery)) {
        score = 80;
      }
      // 4. Alias starts with query
      else if (aliases.any((a) => a.startsWith(normQuery))) {
        score = 70;
      }
      // 5. All query tokens occur in the display name
      else if (queryTokens.every((qt) => normName.contains(qt))) {
        score = 60;
      }
      // 6. Query tokens occur across searchable metadata (name + publisher + aliases)
      else if (queryTokens.every((qt) => normName.contains(qt) || normPublisher.contains(qt) || aliases.any((a) => a.contains(qt)))) {
        score = 50;
      }
      // 7. Partial substring match (just contains)
      else if (normName.contains(normQuery) || aliases.any((a) => a.contains(normQuery))) {
        score = 40;
      }
      
      if (score > 0) {
        results.add(app);
        scores[app] = score;
      }
    }
    
    // Sort primarily by score (descending), then alphabetically by display name
    results.sort((a, b) {
      final scoreA = scores[a]!;
      final scoreB = scores[b]!;
      if (scoreA != scoreB) {
        return scoreB.compareTo(scoreA); // higher score first
      }
      final nameA = a['display_name']?.toString() ?? '';
      final nameB = b['display_name']?.toString() ?? '';
      return nameA.compareTo(nameB);
    });
    
    return results;
  }
}
