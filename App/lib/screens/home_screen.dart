import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../models/ir_hub.dart';
import '../state/hubs_state.dart';
import '../state/devices_state.dart';
import '../widgets/app_scaffold.dart';
import 'add_hub_screen.dart';
import 'hub_detail_screen.dart';
import 'settings_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  Future<void> _refreshAll() async {
    final hubsState = context.read<HubsState>();
    final devicesState = context.read<DevicesState>();
    await hubsState.refresh();
    final futures = hubsState.hubs.map(
      (hub) => devicesState.loadDevices(hub.hubId),
    );
    await Future.wait(futures);
  }

  Future<void> _deleteHub(
    BuildContext context,
    IrHub hub, {
    required int deviceCount,
  }) async {
    final content = deviceCount > 0
        ? 'Bạn có chắc muốn xóa "${hub.name}"? Tất cả $deviceCount thiết bị trong Smart IR này sẽ bị xóa.'
        : 'Bạn có chắc muốn xóa "${hub.name}"?';
    final confirm = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Xóa Smart IR'),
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
          content: Text('Xóa Smart IR thất bại: ${hubsState.error ?? 'Lỗi'}'),
        ),
      );
      return;
    }

    devicesState.clearHub(hub.hubId);
    ScaffoldMessenger.of(
      context,
    ).showSnackBar(const SnackBar(content: Text('Đã xóa Smart IR.')));
  }

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _refreshAll();
    });
  }

  @override
  Widget build(BuildContext context) {
    final hubsState = context.watch<HubsState>();
    final devicesState = context.watch<DevicesState>();
    final hubs = hubsState.hubs;
    final onlineCount = hubs.where((hub) => hub.isOnline()).length;
    return AppScaffold(
      title: 'Smart IR',
      actions: [
        IconButton(
          icon: const Icon(Icons.settings),
          onPressed: () {
            Navigator.of(
              context,
            ).push(MaterialPageRoute(builder: (_) => const SettingsScreen()));
          },
        ),
      ],
      body: RefreshIndicator(
        onRefresh: _refreshAll,
        child: ListView(
          padding: const EdgeInsets.fromLTRB(16, 12, 16, 16),
          children: [
            _OverviewCard(
              hubCount: hubs.length,
              onlineCount: onlineCount,
              loading: hubsState.isLoading,
              onAdd: () {
                Navigator.of(context).push(
                  MaterialPageRoute(builder: (_) => const AddHubScreen()),
                );
              },
              onRefresh: _refreshAll,
            ),
            const SizedBox(height: 14),
            Row(
              children: [
                Text(
                  'Danh sách Smart IR đã thêm',
                  style: Theme.of(context).textTheme.titleLarge,
                ),
                const Spacer(),
                IconButton(
                  tooltip: 'Làm mới',
                  onPressed: hubsState.isLoading ? null : _refreshAll,
                  icon: const Icon(Icons.refresh),
                ),
              ],
            ),
            const SizedBox(height: 8),
            if (hubsState.error != null)
              Padding(
                padding: const EdgeInsets.only(bottom: 8),
                child: Card(
                  color: Theme.of(context).colorScheme.errorContainer,
                  child: Padding(
                    padding: const EdgeInsets.all(12),
                    child: Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Icon(
                          Icons.error_outline,
                          color: Theme.of(context).colorScheme.onErrorContainer,
                        ),
                        const SizedBox(width: 10),
                        Expanded(
                          child: Text(
                            'Lỗi: ${hubsState.error}',
                            style: TextStyle(
                              color: Theme.of(context)
                                  .colorScheme
                                  .onErrorContainer,
                              fontWeight: FontWeight.w700,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            if (hubsState.isLoading && hubs.isEmpty)
              const Padding(
                padding: EdgeInsets.all(16),
                child: Center(child: CircularProgressIndicator()),
              )
            else if (hubs.isEmpty)
              _EmptyHubs(
                onAdd: () {
                  Navigator.of(context).push(
                    MaterialPageRoute(builder: (_) => const AddHubScreen()),
                  );
                },
              )
            else ...[
              for (final hub in hubs)
                _HubCard(
                  hub: hub,
                  deviceCount: devicesState.devicesForHub(hub.hubId).length,
                  onOpen: () {
                    Navigator.of(context).push(
                      MaterialPageRoute(
                        builder: (_) => HubDetailScreen(hubId: hub.hubId),
                      ),
                    );
                  },
                  onDelete: () => _deleteHub(
                    context,
                    hub,
                    deviceCount: devicesState.devicesForHub(hub.hubId).length,
                  ),
                ),
              const SizedBox(height: 12),
            ],
          ],
        ),
      ),
    );
  }
}

class _OverviewCard extends StatelessWidget {
  const _OverviewCard({
    required this.hubCount,
    required this.onlineCount,
    required this.loading,
    required this.onAdd,
    required this.onRefresh,
  });

  final int hubCount;
  final int onlineCount;
  final bool loading;
  final VoidCallback onAdd;
  final Future<void> Function() onRefresh;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final cs = theme.colorScheme;
    final gradient = LinearGradient(
      begin: Alignment.topLeft,
      end: Alignment.bottomRight,
      colors: [
        cs.primaryContainer,
        cs.tertiaryContainer,
      ],
    );
    final subtitle = hubCount == 0
        ? 'Chưa có Smart IR nào'
        : '$hubCount Smart IR, $onlineCount online';

    return Container(
      decoration: BoxDecoration(
        gradient: gradient,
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
                  color: cs.surface.withValues(alpha: 0.25),
                  shape: BoxShape.circle,
                ),
                child: Icon(Icons.sensors, color: cs.onPrimaryContainer),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Quản lý Smart IR',
                      style: theme.textTheme.titleLarge?.copyWith(
                        fontWeight: FontWeight.w800,
                        color: cs.onPrimaryContainer,
                      ),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      subtitle,
                      style: theme.textTheme.bodyMedium?.copyWith(
                        color: cs.onPrimaryContainer.withValues(alpha: 0.9),
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 8),
              IconButton.filledTonal(
                tooltip: 'Làm mới',
                onPressed: loading ? null : onRefresh,
                icon: const Icon(Icons.refresh),
              ),
            ],
          ),
          const SizedBox(height: 14),
          Row(
            children: [
                FilledButton.icon(
                  onPressed: onAdd,
                  icon: const Icon(Icons.add),
                  label: const Text('Thêm Smart IR'),
                ),
              const SizedBox(width: 10),
              if (loading)
                Expanded(
                  child: ClipRRect(
                    borderRadius: BorderRadius.circular(999),
                    child: LinearProgressIndicator(
                      minHeight: 8,
                      backgroundColor: cs.surface.withValues(alpha: 0.2),
                    ),
                  ),
                )
              else
                Expanded(
                  child: Text(
                    'Kéo xuống để refresh.',
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: cs.onPrimaryContainer.withValues(alpha: 0.9),
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ),
            ],
          ),
        ],
      ),
    );
  }
}

class _EmptyHubs extends StatelessWidget {
  const _EmptyHubs({required this.onAdd});

  final VoidCallback onAdd;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final cs = theme.colorScheme;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          children: [
            Container(
              width: 64,
              height: 64,
              decoration: BoxDecoration(
                color: cs.surfaceContainerHighest,
                shape: BoxShape.circle,
                border: Border.all(color: cs.outlineVariant),
              ),
              child: Icon(Icons.router, color: cs.onSurfaceVariant, size: 32),
            ),
            const SizedBox(height: 12),
            Text(
              'Chưa có Smart IR nào.',
              style: theme.textTheme.titleMedium?.copyWith(
                fontWeight: FontWeight.w800,
              ),
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: 6),
            Text(
              'Hãy thêm Smart IR mới hoặc dùng tab Quét để tìm Smart IR từ MQTT broker.',
              style: theme.textTheme.bodyMedium?.copyWith(
                color: cs.onSurfaceVariant,
              ),
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: 14),
            FilledButton.icon(
              onPressed: onAdd,
              icon: const Icon(Icons.add),
              label: const Text('Thêm Smart IR'),
            ),
          ],
        ),
      ),
    );
  }
}

class _HubCard extends StatelessWidget {
  const _HubCard({
    required this.hub,
    required this.deviceCount,
    required this.onOpen,
    required this.onDelete,
  });

  final IrHub hub;
  final int deviceCount;
  final VoidCallback onOpen;
  final VoidCallback onDelete;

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
    final title = hub.name.isEmpty ? hub.hubId : hub.name;
    final subtitle = deviceCount == 0 ? 'Chưa có thiết bị' : '$deviceCount thiết bị';

    final statusBg = online ? cs.primaryContainer : cs.surfaceContainerHigh;
    final statusFg =
        online ? cs.onPrimaryContainer : cs.onSurfaceVariant;

    return Card(
      child: InkWell(
        onTap: onOpen,
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
          child: Column(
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
                          title,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: theme.textTheme.titleMedium?.copyWith(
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
                  const SizedBox(width: 4),
                  PopupMenuButton<String>(
                    tooltip: 'Tùy chọn',
                    onSelected: (value) {
                      if (value == 'delete') onDelete();
                    },
                    itemBuilder: (context) => const [
                      PopupMenuItem(
                        value: 'delete',
                        child: Row(
                          children: [
                            Icon(Icons.delete_outline),
                            SizedBox(width: 10),
                            Text('Xóa Smart IR'),
                          ],
                        ),
                      ),
                    ],
                  ),
                ],
              ),
              const SizedBox(height: 10),
              Row(
                children: [
                  Icon(
                    Icons.devices_other,
                    size: 16,
                    color: cs.onSurfaceVariant,
                  ),
                  const SizedBox(width: 6),
                  Expanded(
                    child: Text(
                      subtitle,
                      style: theme.textTheme.bodyMedium?.copyWith(
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ),
                  Icon(
                    Icons.schedule,
                    size: 16,
                    color: cs.onSurfaceVariant,
                  ),
                  const SizedBox(width: 6),
                  Text(
                    _lastSeenLabel(hub),
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: cs.onSurfaceVariant,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}
