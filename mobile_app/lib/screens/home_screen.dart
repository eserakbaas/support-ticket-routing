import 'package:material_ui/material_ui.dart';

import '../models/ticket.dart';
import '../services/api_service.dart';
import 'history_screen.dart';
import 'settings_screen.dart';

/// Home screen: enter a support request and see the automatic routing
/// result. Ticket history is reachable from the app bar.
class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  final _formKey = GlobalKey<FormState>();
  final _nameController = TextEditingController();
  final _messageController = TextEditingController();
  final _api = ApiService();

  bool _isLoading = false;
  String _selectedModel = 'logistic_regression';
  Ticket? _result;

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;

    setState(() {
      _isLoading = true;
      _result = null;
    });
    try {
      final ticket = await _api.createTicket(
        message: _messageController.text.trim(),
        modelName: _selectedModel,
        customerName: _nameController.text.trim(),
      );
      if (!mounted) return;
      setState(() => _result = ticket);
    } catch (error) {
      if (!mounted) return;
      final message = error is Exception
          ? error.toString().replaceFirst('Exception: ', '')
          : 'Beklenmeyen bir hata oluştu.';
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text('Hata: $message')));
    } finally {
      if (mounted) setState(() => _isLoading = false);
    }
  }

  void _reset() {
    _nameController.clear();
    _messageController.clear();
    setState(() => _result = null);
  }

  @override
  void dispose() {
    _nameController.dispose();
    _messageController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Müşteri Destek Yönlendirme'),
        actions: [
          IconButton(
            icon: const Icon(Icons.settings_outlined),
            tooltip: 'Ayarlar',
            onPressed: () => Navigator.of(
              context,
            ).push(MaterialPageRoute(builder: (_) => const SettingsScreen())),
          ),
          IconButton(
            icon: const Icon(Icons.history),
            tooltip: 'Talep Geçmişi',
            onPressed: () => Navigator.of(context)
                .push(MaterialPageRoute(builder: (_) => const HistoryScreen())),
          ),
        ],
      ),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(16),
          child: Form(
            key: _formKey,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const Icon(Icons.support_agent, size: 64),
                const SizedBox(height: 8),
                Text(
                  'Yeni Destek Talebi',
                  textAlign: TextAlign.center,
                  style: Theme.of(context).textTheme.headlineSmall,
                ),
                const SizedBox(height: 16),
                TextFormField(
                  controller: _nameController,
                  // Full keyboard + word capitalization so Turkish
                  // characters can be typed directly from the system keyboard.
                  keyboardType: TextInputType.text,
                  textCapitalization: TextCapitalization.words,
                  textInputAction: TextInputAction.next,
                  decoration: const InputDecoration(
                    labelText: 'Ad Soyad (opsiyonel)',
                    prefixIcon: Icon(Icons.person_outline),
                  ),
                ),
                const SizedBox(height: 12),
                DropdownButtonFormField<String>(
                  initialValue: _selectedModel,
                  decoration: const InputDecoration(
                    labelText: 'Sınıflandırma modeli',
                    prefixIcon: Icon(Icons.psychology_outlined),
                  ),
                  items: const [
                    DropdownMenuItem(
                      value: 'logistic_regression',
                      child: Text('Logistic Regression'),
                    ),
                    DropdownMenuItem(
                      value: 'random_forest',
                      child: Text('Random Forest'),
                    ),
                  ],
                  onChanged: _isLoading
                      ? null
                      : (value) {
                          if (value != null) {
                            setState(() => _selectedModel = value);
                          }
                        },
                ),
                const SizedBox(height: 12),
                TextFormField(
                  controller: _messageController,
                  maxLines: 4,
                  maxLength: 1000,
                  decoration: const InputDecoration(
                    labelText: 'Müşteri mesajı',
                    hintText: 'Örn. I lost my card and need a replacement.',
                    prefixIcon: Icon(Icons.chat_bubble_outline),
                  ),
                  validator: (value) => (value == null || value.trim().isEmpty)
                      ? 'Lütfen bir mesaj girin.'
                      : null,
                ),
                const Padding(
                  padding: EdgeInsets.only(top: 6),
                  child: Text(
                    'Sınıflandırma modeli İngilizce mesajlarla eğitilmiştir. '
                    'Lütfen talebinizi İngilizce yazın.',
                  ),
                ),
                const SizedBox(height: 16),
                FilledButton.icon(
                  onPressed: _isLoading ? null : _submit,
                  icon: _isLoading
                      ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.send),
                  label: Text(_isLoading ? 'Yönlendiriliyor...' : 'Yönlendir'),
                ),
                if (_result != null) ...[
                  const SizedBox(height: 24),
                  _ResultCard(ticket: _result!, onReset: _reset),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// Result card showing the routing outcome: department, intent and confidence.
class _ResultCard extends StatelessWidget {
  const _ResultCard({required this.ticket, required this.onReset});

  final Ticket ticket;
  final VoidCallback onReset;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              'Otomatik Yönlendirme Sonucu',
              style: theme.textTheme.titleMedium,
            ),
            const SizedBox(height: 12),
            Row(
              children: [
                const Icon(Icons.arrow_forward),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    ticket.department,
                    style: theme.textTheme.titleLarge?.copyWith(
                      color: theme.colorScheme.primary,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            Wrap(
              spacing: 8,
              runSpacing: 4,
              children: [
                Chip(label: Text('Model: ${ticket.modelName}')),
                Chip(label: Text('Sınıf: ${ticket.className}')),
                Chip(
                  label: Text(
                    '%${(ticket.confidence * 100).toStringAsFixed(1)} güven',
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            LinearProgressIndicator(value: ticket.confidence),
            const SizedBox(height: 12),
            Text(
              'Talep No: ${ticket.id}  •  Durum: ${ticket.status}',
              style: theme.textTheme.bodySmall,
            ),
            const SizedBox(height: 12),
            OutlinedButton.icon(
              onPressed: onReset,
              icon: const Icon(Icons.refresh),
              label: const Text('Yeni Talep'),
            ),
          ],
        ),
      ),
    );
  }
}
