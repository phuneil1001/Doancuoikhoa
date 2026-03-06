import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../models/ota_models.dart';
import '../services/api_client.dart';
import '../state/settings_state.dart';
import '../widgets/app_scaffold.dart';

class OtaSettingsScreen extends StatefulWidget {
  final String hubId;
  final String hubName;

  const OtaSettingsScreen({
    super.key,
    required this.hubId,
    required this.hubName,
  });

  @override
  State<OtaSettingsScreen> createState() => _OtaSettingsScreenState();
}

class _OtaSettingsScreenState extends State<OtaSettingsScreen> {
  List<FirmwareInfo> _firmwareList = [];
  bool _loading = true;
  bool _updating = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _loadFirmware();
  }

  Future<void> _loadFirmware() async {
    setState(() {
      _loading = true;
      _error = null;
    });

    try {
      final api = context.read<ApiClient>();
      final list = await api.fetchFirmwareList();
      if (mounted) {
        setState(() {
          _firmwareList = list;
          _loading = false;
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _error = e.toString();
          _loading = false;
        });
      }
    }
  }

  /// Lấy IP từ apiBaseUrl trong Settings
  String _extractServerIp() {
    final settings = context.read<SettingsState>();
    var baseUrl = settings.apiBaseUrl.trim();

    // Loại bỏ http:// hoặc https://
    if (baseUrl.startsWith('http://')) {
      baseUrl = baseUrl.substring(7);
    } else if (baseUrl.startsWith('https://')) {
      baseUrl = baseUrl.substring(8);
    }

    // Loại bỏ port và path (lấy phần trước : hoặc /)
    final colonIndex = baseUrl.indexOf(':');
    final slashIndex = baseUrl.indexOf('/');

    if (colonIndex > 0) {
      baseUrl = baseUrl.substring(0, colonIndex);
    } else if (slashIndex > 0) {
      baseUrl = baseUrl.substring(0, slashIndex);
    }

    return baseUrl;
  }

  Future<void> _confirmAndTriggerOta(FirmwareInfo? firmware) async {
    final serverIp = _extractServerIp();

    if (serverIp.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Chưa cấu hình IP server trong Settings'),
          backgroundColor: Colors.red,
        ),
      );
      return;
    }

    final confirm = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Xác nhận cập nhật'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            if (firmware != null) Text('Firmware: ${firmware.filename}'),
            const SizedBox(height: 8),
            Text('Server IP: $serverIp'),
            const SizedBox(height: 12),
            const Text(
              'Hub sẽ tải firmware và tự động restart sau khi cập nhật.',
              style: TextStyle(fontSize: 12, color: Colors.grey),
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Hủy'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Cập nhật'),
          ),
        ],
      ),
    );

    if (confirm == true) {
      _triggerOta(serverIp, firmware?.version);
    }
  }

  Future<void> _triggerOta(String serverIp, String? version) async {
    setState(() => _updating = true);

    try {
      final api = context.read<ApiClient>();
      final result = await api.triggerOta(
        hubId: widget.hubId,
        serverIp: serverIp,
        version: version,
      );

      if (!mounted) return;

      if (result.success) {
        showDialog(
          context: context,
          builder: (context) => AlertDialog(
            icon: const Icon(Icons.check_circle, color: Colors.green, size: 48),
            title: const Text('Đã gửi lệnh OTA'),
            content: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('Hub: ${widget.hubName}'),
                Text('Request ID: ${result.requestId}'),
                const SizedBox(height: 12),
                const Text(
                  'Hub sẽ tự động tải firmware và restart sau khi cập nhật xong.',
                  style: TextStyle(fontSize: 12, color: Colors.grey),
                ),
              ],
            ),
            actions: [
              FilledButton(
                onPressed: () => Navigator.pop(context),
                child: const Text('OK'),
              ),
            ],
          ),
        );
      } else {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Lỗi: ${result.error ?? "Không thể gửi lệnh OTA"}'),
            backgroundColor: Colors.red,
          ),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Lỗi: $e'), backgroundColor: Colors.red),
        );
      }
    } finally {
      if (mounted) {
        setState(() => _updating = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return AppScaffold(
      title: 'Cập nhật Firmware',
      body: Column(
        children: [
          // Header info
          Container(
            padding: const EdgeInsets.all(16),
            color: Theme.of(context).colorScheme.surfaceContainerHighest,
            child: Row(
              children: [
                Icon(
                  Icons.memory,
                  size: 32,
                  color: Theme.of(context).colorScheme.primary,
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        widget.hubName,
                        style: Theme.of(context).textTheme.titleMedium,
                      ),
                      Text(
                        widget.hubId,
                        style: Theme.of(context).textTheme.bodySmall,
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),

          // Update latest button
          Padding(
            padding: const EdgeInsets.all(16),
            child: SizedBox(
              width: double.infinity,
              child: FilledButton.icon(
                onPressed: _updating || _firmwareList.isEmpty
                    ? null
                    : () => _confirmAndTriggerOta(
                        _firmwareList.isNotEmpty ? _firmwareList.first : null,
                      ),
                icon: _updating
                    ? const SizedBox(
                        width: 20,
                        height: 20,
                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                          color: Colors.white,
                        ),
                      )
                    : const Icon(Icons.cloud_download),
                label: Text(
                  _updating ? 'Đang gửi lệnh...' : 'Cập nhật firmware mới nhất',
                ),
              ),
            ),
          ),

          // Section title
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: Row(
              children: [
                Text(
                  'Firmware có sẵn',
                  style: Theme.of(context).textTheme.titleSmall,
                ),
                const Spacer(),
                IconButton(
                  icon: const Icon(Icons.refresh),
                  onPressed: _loading ? null : _loadFirmware,
                  tooltip: 'Tải lại',
                ),
              ],
            ),
          ),

          // Content
          Expanded(child: _buildContent()),
        ],
      ),
    );
  }

  Widget _buildContent() {
    if (_loading) {
      return const Center(child: CircularProgressIndicator());
    }

    if (_error != null) {
      return Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            const Icon(Icons.error_outline, size: 48, color: Colors.red),
            const SizedBox(height: 8),
            Text('Lỗi: $_error'),
            const SizedBox(height: 16),
            FilledButton(
              onPressed: _loadFirmware,
              child: const Text('Thử lại'),
            ),
          ],
        ),
      );
    }

    if (_firmwareList.isEmpty) {
      return Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(Icons.folder_open, size: 64, color: Colors.grey[400]),
            const SizedBox(height: 12),
            Text(
              'Chưa có firmware nào',
              style: TextStyle(fontSize: 16, color: Colors.grey[600]),
            ),
            const SizedBox(height: 4),
            Text(
              'Upload firmware từ máy tính để bắt đầu',
              style: TextStyle(fontSize: 12, color: Colors.grey[500]),
            ),
          ],
        ),
      );
    }

    return RefreshIndicator(
      onRefresh: _loadFirmware,
      child: ListView.builder(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
        itemCount: _firmwareList.length,
        itemBuilder: (context, index) {
          final firmware = _firmwareList[index];
          final isLatest = index == 0;

          return Card(
            margin: const EdgeInsets.only(bottom: 8),
            child: InkWell(
              onTap: () => _confirmAndTriggerOta(firmware),
              borderRadius: BorderRadius.circular(12),
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Row(
                  children: [
                    Icon(
                      isLatest ? Icons.star : Icons.description_outlined,
                      color: isLatest ? Colors.amber : Colors.grey,
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            children: [
                              Text(
                                'v${firmware.version}',
                                style: const TextStyle(
                                  fontWeight: FontWeight.bold,
                                  fontSize: 16,
                                ),
                              ),
                              if (isLatest)
                                Container(
                                  margin: const EdgeInsets.only(left: 8),
                                  padding: const EdgeInsets.symmetric(
                                    horizontal: 6,
                                    vertical: 2,
                                  ),
                                  decoration: BoxDecoration(
                                    color: Colors.green,
                                    borderRadius: BorderRadius.circular(4),
                                  ),
                                  child: const Text(
                                    'Mới nhất',
                                    style: TextStyle(
                                      color: Colors.white,
                                      fontSize: 10,
                                    ),
                                  ),
                                ),
                            ],
                          ),
                          const SizedBox(height: 4),
                          Text(
                            firmware.filename,
                            style: TextStyle(
                              fontSize: 12,
                              color: Colors.grey[600],
                            ),
                          ),
                          const SizedBox(height: 4),
                          Row(
                            children: [
                              Icon(
                                Icons.schedule,
                                size: 12,
                                color: Colors.grey[500],
                              ),
                              const SizedBox(width: 4),
                              Text(
                                firmware.formattedDate,
                                style: TextStyle(
                                  fontSize: 11,
                                  color: Colors.grey[500],
                                ),
                              ),
                              const SizedBox(width: 12),
                              Icon(
                                Icons.storage,
                                size: 12,
                                color: Colors.grey[500],
                              ),
                              const SizedBox(width: 4),
                              Text(
                                firmware.formattedSize,
                                style: TextStyle(
                                  fontSize: 11,
                                  color: Colors.grey[500],
                                ),
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                    IconButton(
                      icon: const Icon(Icons.download, color: Colors.blue),
                      onPressed: () => _confirmAndTriggerOta(firmware),
                      tooltip: 'Cập nhật',
                    ),
                  ],
                ),
              ),
            ),
          );
        },
      ),
    );
  }
}
