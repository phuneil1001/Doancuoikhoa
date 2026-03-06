import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../data/command_definitions.dart';
import '../models/device.dart';
import '../services/api_client.dart';
import '../state/devices_state.dart';
import '../widgets/app_scaffold.dart';
import '../widgets/command_button.dart';

enum CommandStatus { unassigned, learning, assigned }

class LearnCommandScreen extends StatefulWidget {
  final Device device;

  const LearnCommandScreen({super.key, required this.device});

  @override
  State<LearnCommandScreen> createState() => _LearnCommandScreenState();
}

class _LearnCommandScreenState extends State<LearnCommandScreen> {
  late Map<String, CommandStatus> _statuses;
  Timer? _pollTimer;
  bool _polling = false;

  @override
  void initState() {
    super.initState();
    _statuses = _buildInitialStatus(widget.device.type);
    WidgetsBinding.instance.addPostFrameCallback((_) => _pollCommands());
    _pollTimer = Timer.periodic(const Duration(seconds: 3), (_) => _pollCommands());
  }

  @override
  void dispose() {
    _pollTimer?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AppScaffold(
      title: 'Học lệnh',
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Text(widget.device.name, style: Theme.of(context).textTheme.titleLarge),
          const SizedBox(height: 4),
          const Text('Chạm nút để học lệnh. Trạng thái: Chưa gán -> Đã gán'),
          const SizedBox(height: 12),
          _buildRemote(context),
          const SizedBox(height: 16),
          Row(
            children: [
              ElevatedButton.icon(
                onPressed: _polling ? null : _pollCommands,
                icon: const Icon(Icons.refresh),
                label: const Text('Làm mới trạng thái'),
              ),
              const SizedBox(width: 12),
              Text(_polling ? 'Đang poll...' : ''),
            ],
          ),
          const SizedBox(height: 12),
          FilledButton.icon(
            onPressed: () => Navigator.of(context).pop(),
            icon: const Icon(Icons.save),
            label: const Text('Lưu'),
          ),
        ],
      ),
    );
  }

  Widget _buildRemote(BuildContext context) {
    switch (widget.device.type) {
      case DeviceType.fan:
        return _buildFanRemote(context);
      case DeviceType.ac:
        return _buildAcRemote(context);
      case DeviceType.tv:
        return _buildTvRemote(context);
    }
  }

  Widget _buildFanRemote(BuildContext context) {
    return GridView.count(
      shrinkWrap: true,
      physics: const NeverScrollableScrollPhysics(),
      crossAxisCount: 3,
      mainAxisSpacing: 12,
      crossAxisSpacing: 12,
      children: [
        _learnButton(context, 'power', primary: true),
        _learnButton(context, 'mode'),
        _learnButton(context, 'speed_up'),
        _learnButton(context, 'speed_down'),
        _learnButton(context, 'timer'),
        _learnButton(context, 'swing'),
        _learnButton(context, 'extra'),
      ],
    );
  }

  Widget _buildAcRemote(BuildContext context) {
    return Column(
      children: [
        Row(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            _learnButton(context, 'power_on', primary: true),
            const SizedBox(width: 12),
            _learnButton(context, 'power_off'),
          ],
        ),
        const SizedBox(height: 12),
        Row(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            _learnButton(context, 'swing'),
            const SizedBox(width: 12),
            _learnButton(context, 'temp_down'),
            const SizedBox(width: 12),
            _learnButton(context, 'temp_up'),
          ],
        ),
        const SizedBox(height: 12),
        Wrap(
          spacing: 12,
          runSpacing: 12,
          children: [
            _learnButton(context, 'mode'),
            _learnButton(context, 'fan_speed'),
            _learnButton(context, 'sleep'),
            _learnButton(context, 'timer'),
            _learnButton(context, 'extra'),
          ],
        ),
      ],
    );
  }

  Widget _buildTvRemote(BuildContext context) {
    return Column(
      children: [
        Row(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            _learnButton(context, 'power', primary: true),
            const SizedBox(width: 16),
            _learnButton(context, 'mute'),
          ],
        ),
        const SizedBox(height: 16),
        _buildDpad(context),
        const SizedBox(height: 16),
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceEvenly,
          children: [
            _learnButton(context, 'vol_up'),
            _learnButton(context, 'vol_down'),
            _learnButton(context, 'ch_up'),
            _learnButton(context, 'ch_down'),
          ],
        ),
        const SizedBox(height: 16),
        Wrap(
          spacing: 12,
          runSpacing: 12,
          children: [
            _learnButton(context, 'menu'),
            _learnButton(context, 'home'),
            _learnButton(context, 'back'),
            _learnButton(context, 'keyboard'),
            _learnButton(context, 'apps'),
          ],
        ),
      ],
    );
  }

  Widget _buildDpad(BuildContext context) {
    return Column(
      children: [
        _learnButton(context, 'up'),
        Row(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            _learnButton(context, 'left'),
            const SizedBox(width: 12),
            _learnButton(context, 'ok', primary: true),
            const SizedBox(width: 12),
            _learnButton(context, 'right'),
          ],
        ),
        _learnButton(context, 'down'),
      ],
    );
  }

  CommandButton _learnButton(BuildContext context, String commandKey, {bool primary = false}) {
    final definition = _definitionFor(commandKey);
    final status = _statuses[commandKey] ?? CommandStatus.unassigned;
    return CommandButton(
      label: definition.label,
      icon: definition.icon,
      onTap: () => _handleLearn(context, commandKey),
      primary: primary,
      backgroundColor: _statusBackground(status),
      statusLabel: _statusLabel(status),
      statusColor: _statusText(status),
    );
  }

  Future<void> _handleLearn(BuildContext context, String commandKey) async {
    final status = _statuses[commandKey] ?? CommandStatus.unassigned;
    final api = context.read<ApiClient>();
    if (status == CommandStatus.learning) return;
    if (status == CommandStatus.assigned) {
      final ok = await _confirmOverwrite(context, commandKey);
      if (!ok) return;
    }
    setState(() => _statuses[commandKey] = CommandStatus.learning);
    try {
      await api.learnStart(deviceId: widget.device.deviceId, commandKey: commandKey);
      if (!context.mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Đang chờ nhận learn_result...')),
      );
      Future.delayed(const Duration(seconds: 1), _pollCommands);
    } catch (e) {
      if (!context.mounted) return;
      setState(() => _statuses[commandKey] = CommandStatus.unassigned);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Không thể học lệnh: $e')),
      );
    }
  }

  Future<bool> _confirmOverwrite(BuildContext context, String commandKey) async {
    final definition = _definitionFor(commandKey);
    return (await showDialog<bool>(
          context: context,
          builder: (context) => AlertDialog(
            title: const Text('Học đè lệnh'),
            content: Text('Bạn muốn học lại lệnh "${definition.label}"?'),
            actions: [
              TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Hủy')),
              FilledButton(onPressed: () => Navigator.pop(context, true), child: const Text('Học đè')),
            ],
          ),
        )) ??
        false;
  }

  Future<void> _pollCommands() async {
    if (_polling) return;
    setState(() => _polling = true);
    try {
      final api = context.read<ApiClient>();
      final devicesState = context.read<DevicesState>();
      final learned = await api.fetchCommandKeys(widget.device.deviceId);
      devicesState.upsertDevice(widget.device);
      setState(() {
        _statuses = _mergeStatuses(_statuses, learned, widget.device.type);
      });
    } catch (_) {
      // ignore polling errors
    } finally {
      if (mounted) setState(() => _polling = false);
    }
  }

  Map<String, CommandStatus> _mergeStatuses(
    Map<String, CommandStatus> current,
    Set<String> learned,
    DeviceType type,
  ) {
    final keys = _commandsFor(type).map((item) => item.key).toList();
    final updated = <String, CommandStatus>{};
    for (final key in keys) {
      if (learned.contains(key)) {
        updated[key] = CommandStatus.assigned;
      } else if (current[key] == CommandStatus.learning) {
        updated[key] = CommandStatus.learning;
      } else {
        updated[key] = CommandStatus.unassigned;
      }
    }
    return updated;
  }

  Map<String, CommandStatus> _buildInitialStatus(DeviceType type) {
    final commands = _commandsFor(type);
    return {for (final command in commands) command.key: CommandStatus.unassigned};
  }

  List<CommandDefinition> _commandsFor(DeviceType type) {
    switch (type) {
      case DeviceType.fan:
        return fanCommands;
      case DeviceType.ac:
        return acCommands;
      case DeviceType.tv:
        return tvCommands;
    }
  }

  CommandDefinition _definitionFor(String key) {
    for (final def in _commandsFor(widget.device.type)) {
      if (def.key == key) return def;
    }
    return CommandDefinition(key: key, label: key, icon: Icons.circle);
  }

  Color _statusBackground(CommandStatus status) {
    switch (status) {
      case CommandStatus.assigned:
        return Colors.green.shade100;
      case CommandStatus.learning:
        return Colors.orange.shade100;
      case CommandStatus.unassigned:
        return Colors.grey.shade200;
    }
  }

  Color _statusText(CommandStatus status) {
    switch (status) {
      case CommandStatus.assigned:
        return Colors.green.shade800;
      case CommandStatus.learning:
        return Colors.orange.shade800;
      case CommandStatus.unassigned:
        return Colors.grey.shade700;
    }
  }

  String _statusLabel(CommandStatus status) {
    switch (status) {
      case CommandStatus.assigned:
        return 'Đã gán';
      case CommandStatus.learning:
        return 'Đang học';
      case CommandStatus.unassigned:
        return 'Chưa gán';
    }
  }
}
