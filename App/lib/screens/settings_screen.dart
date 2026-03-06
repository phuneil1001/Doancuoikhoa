import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../state/settings_state.dart';
import '../widgets/app_scaffold.dart';

class SettingsScreen extends StatefulWidget {
  const SettingsScreen({super.key});

  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  late TextEditingController _apiController;

  @override
  void initState() {
    super.initState();
    final settings = context.read<SettingsState>();
    _apiController = TextEditingController(text: settings.apiBaseUrl);
  }

  @override
  void dispose() {
    _apiController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AppScaffold(
      title: 'Cài đặt',
      showMiniPanel: false,
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: ListView(
          children: [
            Text('Flask Server', style: Theme.of(context).textTheme.titleLarge),
            const SizedBox(height: 8),
            TextField(
              controller: _apiController,
              decoration: const InputDecoration(
                labelText: 'IP/URL Flask server',
                hintText: '192.168.1.10:5000',
              ),
            ),
            const SizedBox(height: 20),
            FilledButton.icon(
              onPressed: () => _save(context),
              icon: const Icon(Icons.save),
              label: const Text('Lưu cài đặt'),
            ),
          ],
        ),
      ),
    );
  }

  Future<void> _save(BuildContext context) async {
    final settings = context.read<SettingsState>();
    await settings.updateApiBaseUrl(_apiController.text);
    if (!context.mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(content: Text('Đã lưu cài đặt.')),
    );
  }
}
