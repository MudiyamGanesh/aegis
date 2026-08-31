class Workspace {
  final String id;
  final String name;
  final String description;
  final int resourceCount;

  const Workspace({
    required this.id,
    required this.name,
    required this.description,
    required this.resourceCount,
  });

  factory Workspace.fromJson(Map<String, dynamic> json) {
    return Workspace(
      id: json['id'] as String,
      name: json['name'] as String,
      description: json['description'] as String? ?? '',
      resourceCount: json['resourceCount'] as int? ?? 0,
    );
  }
}
