import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../models/device.dart';
import '../models/ir_hub.dart';
import '../services/api_client.dart';
import '../state/devices_state.dart';
import '../state/hubs_state.dart';
import '../widgets/app_scaffold.dart';
import 'add_device_screen.dart';
import 'control_ac_screen.dart';
import 'control_fan_screen.dart';
import 'control_tv_screen.dart';
import 'ota_settings_screen.dart';

class HubDetailScreen extends StatefulWidget {
  final String hubId;

  const HubDetailScreen({super.key, required this.hubId});

  @override
  State<HubDetailScreen> createState() => _HubDetailScreenState();
}

class _HubDetailScreenState extends State<HubDetailScreen> {
  @override
  void initState() {
    super.initState();
    final devicesState = context.read<DevicesState>();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      devicesState.loadDevices(widget.hubId);
    });
  }

  @override
  Widget build(BuildContext context) {
    final hubsState = context.watch<HubsState>();
    final devicesState = context.watch<DevicesState>();
    final hub = hubsState.findHub(widget.hubId);
    final devices = devicesState.devicesForHub(widget.hubId);
    final loading = devicesState.isLoading(widget.hubId);

    return AppScaffold(
      title: hub?.name ?? 'Hub',
      actions: [
        IconButton(
          icon: const Icon(Icons.system_update),
          tooltip: 'Cập nhật firmware',
          onPressed: hub == null
              ? null
              : () {
                  Navigator.of(context).push(
                    MaterialPageRoute(
                      builder: (_) => OtaSettingsScreen(
                        hubId: hub.hubId,
                        hubName: hub.name,
                      ),
                    ),
                  );
                },
        ),
        IconButton(
          icon: const Icon(Icons.edit),
          tooltip: 'Đổi tên',
          onPressed: hub == null
              ? null
              : () => _renameHub(context, hub.hubId, hub.name),
        ),
        IconButton(
          icon: const Icon(Icons.delete_outline),
          tooltip: 'Xóa hub',
          onPressed: hub == null
              ? null
              : () => _deleteHub(context, hub, deviceCount: devices.length),
        ),
      ],
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if (hub != null) _HubInfoCard(hub: hub),
          const SizedBox(height: 14),
          Row(
            children: [
              Text('Thiết bị', style: Theme.of(context).textTheme.titleLarge),
              const Spacer(),
              FilledButton.tonalIcon(
                onPressed: () {
                  Navigator.of(context).push(
                    MaterialPageRoute(
                      builder: (_) => AddDeviceScreen(hubId: widget.hubId),
                    ),
                  );
                },
                icon: const Icon(Icons.add),
                label: const Text('Thêm thiết bị'),
              ),
            ],
          ),
          const SizedBox(height: 10),
          if (loading)
            const Padding(
              padding: EdgeInsets.all(16),
              child: Center(child: CircularProgressIndicator()),
            ),
          if (!loading && devices.isEmpty)
            const Padding(
              padding: EdgeInsets.all(8),
              child: Text('Chưa có thiết bị nào.'),
            ),
          ...devices.map(
            (device) => _DeviceTile(
              device: device,
              onDelete: () => _deleteDevice(context, device),
            ),
          ),
        ],
      ),
    );
  }

  Future<void> _renameHub(
    BuildContext context,
    String hubId,
    String currentName,
  ) async {
    final controller = TextEditingController(text: currentName);
    final result = await showDialog<String>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Đổi tên hub'),
        content: TextField(
          controller: controller,
          decoration: const InputDecoration(labelText: 'Tên hub'),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Hủy'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, controller.text.trim()),
            child: const Text('Lưu'),
          ),
        ],
      ),
    );
    if (result == null || result.isEmpty) return;
    if (!context.mounted) return;
    final hubsState = context.read<HubsState>();
    final existing = hubsState.findHub(hubId);
    final hub = await hubsState.createHub(
      hubId: hubId,
      mqttTopic: existing?.mqttTopic ?? '',
      name: result,
    );
    if (!context.mounted) return;
    if (hub == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Không thể đổi tên: ${hubsState.error ?? 'Lỗi'}'),
        ),
      );
    }
  }

  Future<void> _deleteDevice(BuildContext context, Device device) async {
    final api = context.read<ApiClient>();
    final devicesState = context.read<DevicesState>();
    final confirm = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Xóa thiết bị'),
        content: Text('Bạn có chắc muốn xóa "${device.name}"?'),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Hủy'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Xóa'),
          ),
        ],
      ),
    );
    if (confirm != true) return;
    try {
      await api.deleteDevice(device.deviceId);
      devicesState.removeDevice(device.hubId, device.deviceId);
      if (!context.mounted) return;
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(const SnackBar(content: Text('Đã xóa thiết bị.')));
    } catch (e) {
      if (!context.mounted) return;
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text('Xóa thất bại: $e')));
    }
  }

  Future<void> _deleteHub(
    BuildContext context,
    IrHub hub, {
    required int deviceCount,
  }) async {
    final content = deviceCount > 0
        ? 'Bạn có chắc muốn xóa "${hub.name}"? Tất cả $deviceCount thiết bị trong hub này sẽ bị xóa.'
        : 'Bạn có chắc muốn xóa "${hub.name}"?';
    final confirm = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Xóa hub'),
        content: Text(content),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Hủy'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Xóa'),
          ),
        ],
      ),
    );
    if (confirm != true || !context.mounted) return;

    final hubsState = context.read<HubsState>();
    final devicesState = context.read<DevicesState>();
    final deleted = await hubsState.deleteHub(hub.hubId);
    if (!context.mounted) return;

    if (!deleted) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Xóa hub thất bại: ${hubsState.error ?? 'Lỗi'}'),
        ),
      );
      return;
    }

    devicesState.clearHub(hub.hubId);
    ScaffoldMessenger.of(
      context,
    ).showSnackBar(const SnackBar(content: Text('Đã xóa hub.')));
    Navigator.of(context).pop();
  }
}

class _DeviceTile extends StatelessWidget {
  final Device device;
  final VoidCallback onDelete;

  const _DeviceTile({required this.device, required this.onDelete});

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final cs = theme.colorScheme;
    final icon = _iconFor(device.type);
    final accent = switch (device.type) {
      DeviceType.fan => cs.tertiary,
      DeviceType.ac => cs.primary,
      DeviceType.tv => cs.secondary,
    };

    return Card(
      child: ListTile(
        leading: Container(
          width: 42,
          height: 42,
          decoration: BoxDecoration(
            color: accent.withValues(alpha: 0.12),
            shape: BoxShape.circle,
            border: Border.all(color: cs.outlineVariant),
          ),
          child: Icon(icon, color: accent),
        ),
        title: Text(
          device.name,
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
          style: theme.textTheme.titleMedium?.copyWith(
            fontWeight: FontWeight.w900,
          ),
        ),
        subtitle: Padding(
          padding: const EdgeInsets.only(top: 6),
          child: Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              Chip(
                avatar: Icon(icon, size: 16),
                label: Text(device.typeLabel),
              ),
              Chip(
                avatar: Icon(
                  device.isPreset ? Icons.auto_awesome : Icons.edit,
                  size: 16,
                ),
                label: Text(device.isPreset ? 'Preset' : 'Custom'),
              ),
            ],
          ),
        ),
        trailing: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            IconButton(
              onPressed: onDelete,
              icon: const Icon(Icons.delete_outline),
              tooltip: 'Xóa',
            ),
            const Icon(Icons.chevron_right),
          ],
        ),
        onTap: () {
          switch (device.type) {
            case DeviceType.fan:
              Navigator.of(context).push(
                MaterialPageRoute(
                  builder: (_) => ControlFanScreen(device: device),
                ),
              );
              break;
            case DeviceType.ac:
              Navigator.of(context).push(
                MaterialPageRoute(
                  builder: (_) => ControlAcScreen(device: device),
                ),
              );
              break;
            case DeviceType.tv:
              Navigator.of(context).push(
                MaterialPageRoute(
                  builder: (_) => ControlTvScreen(device: device),
                ),
              );
              break;
          }
        },
      ),
    );
  }

  IconData _iconFor(DeviceType type) {
    switch (type) {
      case DeviceType.fan:
        return Icons.air;
      case DeviceType.ac:
        return Icons.ac_unit;
      case DeviceType.tv:
        return Icons.tv;
    }
  }
}

class _HubInfoCard extends StatelessWidget {
  const _HubInfoCard({required this.hub});

  final IrHub hub;

  String _lastSeenLabel(IrHub hub) {
    final lastSeen = hub.lastSeen;
    if (lastSeen == null) return '-';
    final diff = DateTime.now().difference(lastSeen);
    if (diff.inSeconds < 10) return 'vừa xong';
    if (diff.inMinutes < 1) return '${diff.inSeconds}s trước';
    if (diff.inHours < 1) return '${diff.inMinutes} phút trước';
    if (diff.inDays < 1) return '${diff.inHours} giờ trước';
    return '${diff.inDays} ngày trước';
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final cs = theme.colorScheme;
    final online = hub.isOnline();

    final statusBg = online ? cs.primaryContainer : cs.surfaceContainerHigh;
    final statusFg =
        online ? cs.onPrimaryContainer : cs.onSurfaceVariant;

    return Container(
      decoration: BoxDecoration(
        gradient: LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [
            cs.surfaceContainerHighest,
            cs.surfaceContainerHigh,
          ],
        ),
        borderRadius: BorderRadius.circular(22),
        border: Border.all(color: cs.outlineVariant),
      ),
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                width: 44,
                height: 44,
                decoration: BoxDecoration(
                  color: online
                      ? cs.primary.withValues(alpha: 0.14)
                      : cs.surfaceContainerHighest,
                  shape: BoxShape.circle,
                  border: Border.all(color: cs.outlineVariant),
                ),
                child: Icon(
                  online ? Icons.wifi : Icons.wifi_off,
                  color: online ? cs.primary : cs.onSurfaceVariant,
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      hub.name.isEmpty ? 'Smart IR' : hub.name,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: theme.textTheme.titleLarge?.copyWith(
                        fontWeight: FontWeight.w900,
                      ),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      'Hub ID: ${hub.hubId}',
                      style: theme.textTheme.bodySmall?.copyWith(
                        color: cs.onSurfaceVariant,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 10),
              Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 10,
                  vertical: 6,
                ),
                decoration: BoxDecoration(
                  color: statusBg,
                  borderRadius: BorderRadius.circular(999),
                  border: Border.all(color: cs.outlineVariant),
                ),
                child: Text(
                  online ? 'Online' : 'Offline',
                  style: theme.textTheme.labelSmall?.copyWith(
                    color: statusFg,
                    fontWeight: FontWeight.w900,
                    letterSpacing: 0.1,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          _InfoRow(
            icon: Icons.topic,
            label: 'Topic',
            value: hub.mqttTopic.isEmpty ? '-' : hub.mqttTopic,
          ),
          const SizedBox(height: 6),
          _InfoRow(
            icon: Icons.schedule,
            label: 'Last seen',
            value: _lastSeenLabel(hub),
          ),
        ],
      ),
    );
  }
}

class _InfoRow extends StatelessWidget {
  const _InfoRow({required this.icon, required this.label, required this.value});

  final IconData icon;
  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final cs = theme.colorScheme;
    return Row(
      children: [
        Icon(icon, size: 16, color: cs.onSurfaceVariant),
        const SizedBox(width: 8),
        SizedBox(
          width: 84,
          child: Text(
            label,
            style: theme.textTheme.bodySmall?.copyWith(
              color: cs.onSurfaceVariant,
              fontWeight: FontWeight.w800,
            ),
          ),
        ),
        Expanded(
          child: Text(
            value,
            style: theme.textTheme.bodyMedium?.copyWith(
              fontWeight: FontWeight.w700,
            ),
          ),
        ),
      ],
    );
  }
}
