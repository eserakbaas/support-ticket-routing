import 'package:material_ui/material_ui.dart';

import '../models/ticket.dart';
import '../services/api_service.dart';

/// Ticket history screen: lists every ticket stored on the server.
class HistoryScreen extends StatefulWidget {
  const HistoryScreen({super.key});

  @override
  State<HistoryScreen> createState() => _HistoryScreenState();
}

class _HistoryScreenState extends State<HistoryScreen> {
  final _api = ApiService();
  late Future<List<Ticket>> _future;

  @override
  void initState() {
    super.initState();
    _future = _api.getTickets();
  }

  Future<void> _refresh() async {
    final request = _api.getTickets();
    setState(() => _future = request);
    try {
      await request;
    } catch (_) {
      // FutureBuilder displays the error; the refresh indicator only needs completion.
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Talep Geçmişi')),
      body: FutureBuilder<List<Ticket>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            final error = snapshot.error;
            final message = error is Exception
                ? error.toString().replaceFirst('Exception: ', '')
                : '$error';
            return Center(
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Text(
                  'Talepler yüklenemedi.\n$message\n\n'
                  'Sunucu çalışıyor mu ve adres doğru mu kontrol edin.',
                  textAlign: TextAlign.center,
                ),
              ),
            );
          }
          final tickets = snapshot.data ?? [];
          if (tickets.isEmpty) {
            return const Center(child: Text('Henüz talep yok.'));
          }
          return RefreshIndicator(
            onRefresh: _refresh,
            child: ListView.separated(
              padding: const EdgeInsets.all(12),
              itemCount: tickets.length,
              separatorBuilder: (_, _) => const SizedBox(height: 8),
              itemBuilder: (context, index) {
                final ticket = tickets[index];
                return Card(
                  child: ListTile(
                    leading: const Icon(Icons.receipt_long),
                    title: Text(ticket.department),
                    subtitle: Text(
                      '${ticket.message}\n'
                      'Model: ${ticket.modelName} • Sınıf: ${ticket.className} • '
                      '%${(ticket.confidence * 100).toStringAsFixed(0)} güven',
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                    ),
                    trailing: Text(
                      ticket.id,
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                    isThreeLine: true,
                  ),
                );
              },
            ),
          );
        },
      ),
    );
  }
}
