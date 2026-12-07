class RetryPolicy {
  final int maxAttempts;
  final double timeoutSeconds;

  const RetryPolicy({
    required this.maxAttempts,
    required this.timeoutSeconds,
  });

  factory RetryPolicy.fromJson(Map<String, dynamic> json) {
    return RetryPolicy(
      maxAttempts: json['max_attempts'] as int? ?? 3,
      timeoutSeconds: (json['timeout_seconds'] as num?)?.toDouble() ?? 300.0,
    );
  }
}

class Resource {
  final String id;
  final String name;
  final String resourceType;
  final String providerType;
  final String desiredState;
  final bool required;
  final RetryPolicy retryPolicy;
  final Map<String, dynamic> config;

  const Resource({
    required this.id,
    required this.name,
    required this.resourceType,
    required this.providerType,
    required this.desiredState,
    this.required = true,
    required this.retryPolicy,
    this.config = const {},
  });

  factory Resource.fromJson(Map<String, dynamic> json) {
    return Resource(
      id: json['id'] as String,
      name: json['name'] as String,
      resourceType: json['resource_type'] as String,
      providerType: json['provider_type'] as String,
      desiredState: json['desired_state'] as String,
      required: json['required'] as bool? ?? true,
      retryPolicy: json['retry_policy'] != null
          ? RetryPolicy.fromJson(json['retry_policy'] as Map<String, dynamic>)
          : const RetryPolicy(maxAttempts: 3, timeoutSeconds: 300.0),
      config: json['config'] as Map<String, dynamic>? ?? {},
    );
  }
}

class Workspace {
  final String id;
  final String name;
  final String description;
  final int resourceCount;
  final List<Resource> resources;
  final bool isPinned;
  final String? lastUsedAt;

  const Workspace({
    required this.id,
    required this.name,
    required this.description,
    required this.resourceCount,
    this.resources = const [],
    this.isPinned = false,
    this.lastUsedAt,
  });

  factory Workspace.fromJson(Map<String, dynamic> json) {
    List<Resource> parsedResources = [];
    if (json['resources'] != null) {
      final resourcesList = json['resources'] as List;
      parsedResources = resourcesList.map((r) => Resource.fromJson(r as Map<String, dynamic>)).toList();
    }
    
    int count = json['resourceCount'] as int? ?? parsedResources.length;

    String desc = json['description'] as String? ?? '';
    final meta = json['metadata'] as Map<String, dynamic>?;
    if (desc.isEmpty && meta != null) {
      desc = meta['description'] as String? ?? '';
    }
    final pinned = (json['pinned'] as bool?) ?? (meta?['pinned'] as bool?) ?? false;
    final lastUsed = (json['last_used_at'] as String?) ??
        (meta?['last_used_at'] as String?) ??
        (meta?['created_at'] as String?);

    return Workspace(
      id: json['id'] as String,
      name: json['name'] as String,
      description: desc,
      resourceCount: count,
      resources: parsedResources,
      isPinned: pinned,
      lastUsedAt: lastUsed,
    );
  }
}
