/// Support ticket model returned by the FastAPI service.
class Ticket {
  const Ticket({
    required this.id,
    required this.customerName,
    required this.message,
    required this.modelName,
    required this.className,
    required this.department,
    required this.confidence,
    required this.status,
    required this.createdAt,
  });

  final String id;
  final String customerName;
  final String message;
  final String modelName;
  final String className;
  final String department;
  final double confidence;
  final String status;
  final DateTime createdAt;

  /// JSON -> Ticket conversion.
  factory Ticket.fromJson(Map<String, dynamic> json) {
    return Ticket(
      id: json['id'] as String? ?? '',
      customerName: json['customer_name'] as String? ?? '',
      message: json['message'] as String? ?? '',
      modelName: json['model_name'] as String? ?? 'unknown',
      className: json['class_name'] as String? ?? '',
      department: json['department'] as String? ?? '',
      confidence: (json['confidence'] as num?)?.toDouble() ?? 0,
      status: json['status'] as String? ?? '',
      createdAt:
          DateTime.tryParse(json['created_at'] as String? ?? '') ??
          DateTime.now(),
    );
  }
}
