import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import 'package:provider/provider.dart';

import '../state/log_state.dart';
import '../state/settings_state.dart';

class MiniPanel extends StatefulWidget {
  const MiniPanel({super.key});

  @override
  State<MiniPanel> createState() => _MiniPanelState();
}

class _MiniPanelState extends State<MiniPanel> {
  bool _expanded = false;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final height = _expanded ? 280.0 : 64.0;
    return AnimatedContainer(
      duration: const Duration(milliseconds: 250),
      height: height,
      decoration: BoxDecoration(
        color: theme.colorScheme.surfaceContainerLow,
        borderRadius: const BorderRadius.vertical(top: Radius.circular(22)),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: 0.12),
            blurRadius: 12,
            offset: const Offset(0, -4),
          ),
        ],
      ),
      child: Column(
        children: [
          const SizedBox(height: 8),
          Container(
            width: 44,
            height: 4,
            decoration: BoxDecoration(
              color: theme.colorScheme.onSurfaceVariant.withValues(alpha: 0.35),
              borderRadius: BorderRadius.circular(99),
            ),
          ),
          InkWell(
            onTap: () => setState(() => _expanded = !_expanded),
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
              child: Row(
                children: [
                  Icon(_expanded ? Icons.keyboard_arrow_down : Icons.keyboard_arrow_up),
                  const SizedBox(width: 8),
                  Text('MQTT & Log', style: theme.textTheme.titleMedium),
                  const Spacer(),
                  Text(_expanded ? 'Thu gọn' : 'Mở rộng', style: theme.textTheme.bodySmall),
                ],
              ),
            ),
          ),
          if (_expanded)
            Expanded(
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    _SettingsRow(),
                    const SizedBox(height: 8),
                    Expanded(child: _LogList()),
                  ],
                ),
              ),
            ),
        ],
      ),
    );
  }
}

class _SettingsRow extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final settings = context.watch<SettingsState>();
    final muted = theme.textTheme.bodySmall?.copyWith(
      color: theme.colorScheme.onSurfaceVariant,
    );
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Broker: ${settings.mqttBroker.isEmpty ? 'Chưa cấu hình' : settings.mqttBroker}',
          style: muted,
        ),
        Text('User: ${settings.mqttUser.isEmpty ? '-' : settings.mqttUser}', style: muted),
      ],
    );
  }
}

class _LogList extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    final logState = context.watch<LogState>();
    final entries = logState.entries;
    if (entries.isEmpty) {
      return const Center(child: Text('Chưa có log MQTT/API.'));
    }
    final formatter = DateFormat('HH:mm:ss');
    return ListView.separated(
      itemCount: entries.length,
      separatorBuilder: (_, _) => const Divider(height: 1),
      itemBuilder: (context, index) {
        final entry = entries[index];
        final color = switch (entry.level) {
          LogLevel.info => Colors.blueGrey,
          LogLevel.warning => Colors.orange,
          LogLevel.error => Colors.red,
        };
        return Padding(
          padding: const EdgeInsets.symmetric(vertical: 6),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(formatter.format(entry.time), style: TextStyle(color: color)),
              const SizedBox(width: 8),
              Expanded(child: Text(entry.message, style: TextStyle(color: color))),
            ],
          ),
        );
      },
    );
  }
}
