import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../models/ir_hub.dart';
import '../services/api_client.dart';
import '../state/hubs_state.dart';
import '../widgets/app_scaffold.dart';
import 'add_device_screen.dart';

class AddHubScreen extends StatefulWidget {
  const AddHubScreen({super.key});

  @override
  State<AddHubScreen> createState() => _AddHubScreenState();
}

class _AddHubScreenState extends State<AddHubScreen> with SingleTickerProviderStateMixin {
  final _hubIdController = TextEditingController();
  final _topicController = TextEditingController();
  final _nameController = TextEditingController();

  bool _scanning = false;
  String? _scanError;
  List<IrHub> _scanResults = [];

  @override
  void dispose() {
    _hubIdController.dispose();
    _topicController.dispose();
    _nameController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return DefaultTabController(
      length: 2,
      child: AppScaffold(
        title: 'Thêm Smart IR',
        bottom: const TabBar(
          tabs: [
            Tab(text: 'Quét'),
            Tab(text: 'Nhập tay'),
          ],
        ),
        body: TabBarView(
          children: [
            _buildScanTab(context),
            _buildManualTab(context),
          ],
        ),
      ),
    );
  }

  Widget _buildScanTab(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          ElevatedButton.icon(
            onPressed: _scanning ? null : () => _scanHubs(context),
            icon: const Icon(Icons.search),
            label: const Text('Quét MQTT broker'),
          ),
          const SizedBox(height: 12),
          if (_scanning) const LinearProgressIndicator(),
          if (_scanError != null)
            Padding(
              padding: const EdgeInsets.only(top: 8),
              child: Text('Lỗi: $_scanError', style: const TextStyle(color: Colors.red)),
            ),
          const SizedBox(height: 8),
          Expanded(
            child: _scanResults.isEmpty
                ? const Center(child: Text('Chưa có kết quả quét.'))
                : ListView.builder(
                    itemCount: _scanResults.length,
                    itemBuilder: (context, index) {
                      final hub = _scanResults[index];
                      return Card(
                        child: ListTile(
                          title: Text(hub.hubId),
                          subtitle: Text('Topic: ${hub.mqttTopic.isEmpty ? '-' : hub.mqttTopic}'),
                          trailing: TextButton(
                            onPressed: () => _addHub(
                              context,
                              hub.hubId,
                              hub.mqttTopic,
                              hub.name == 'Smart IR' ? '' : hub.name,
                            ),
                            child: const Text('Thêm'),
                          ),
                        ),
                      );
                    },
                  ),
          ),
        ],
      ),
    );
  }

  Widget _buildManualTab(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.all(16),
      child: ListView(
        children: [
          TextField(
            controller: _hubIdController,
            decoration: const InputDecoration(labelText: 'Hub ID'),
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _topicController,
            decoration: const InputDecoration(labelText: 'MQTT Topic (optional)'),
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _nameController,
            decoration: const InputDecoration(labelText: 'Tên (tùy chọn)'),
          ),
          const SizedBox(height: 16),
          ElevatedButton.icon(
            onPressed: () => _addHub(
              context,
              _hubIdController.text.trim(),
              _topicController.text.trim(),
              _nameController.text.trim(),
            ),
            icon: const Icon(Icons.add),
            label: const Text('Thêm Smart IR'),
          ),
        ],
      ),
    );
  }

  Future<void> _scanHubs(BuildContext context) async {
    setState(() {
      _scanning = true;
      _scanError = null;
      _scanResults = [];
    });
    try {
      final api = context.read<ApiClient>();
      final results = await api.scanHubs();
      setState(() {
        _scanResults = results;
      });
    } catch (e) {
      setState(() {
        _scanError = e.toString();
      });
    } finally {
      setState(() {
        _scanning = false;
      });
    }
  }

  Future<void> _addHub(BuildContext context, String hubId, String topic, String name) async {
    if (hubId.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Vui lòng nhập Hub ID.')),
      );
      return;
    }
    final hubsState = context.read<HubsState>();
    final hub = await hubsState.createHub(hubId: hubId, mqttTopic: topic, name: name.isEmpty ? null : name);
    if (!context.mounted) return;
    if (hub == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Không thể thêm hub: ${hubsState.error ?? 'Lỗi'}')),
      );
      return;
    }
    Navigator.of(context).pushReplacement(
      MaterialPageRoute(builder: (_) => AddDeviceScreen(hubId: hub.hubId)),
    );
  }
}
