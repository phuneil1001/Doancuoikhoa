import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../models/device.dart';
import '../services/api_client.dart';
import '../widgets/app_scaffold.dart';
import '../widgets/command_button.dart';
import 'learn_command_screen.dart';

class _TvButtonDefinition {
  final String key;
  final String label;
  final IconData icon;
  final bool primary;

  const _TvButtonDefinition({
    required this.key,
    required this.label,
    required this.icon,
    this.primary = false,
  });
}

const List<_TvButtonDefinition> _tvButtonDefinitions = [
  _TvButtonDefinition(
    key: 'power',
    label: 'Power',
    icon: Icons.power_settings_new,
    primary: true,
  ),
  _TvButtonDefinition(
    key: 'power_on',
    label: 'Power On',
    icon: Icons.power_settings_new,
    primary: true,
  ),
  _TvButtonDefinition(
    key: 'power_off',
    label: 'Power Off',
    icon: Icons.power_settings_new,
  ),
  _TvButtonDefinition(key: 'mute', label: 'Mute', icon: Icons.volume_off),
  _TvButtonDefinition(key: 'source', label: 'Source', icon: Icons.input),
  _TvButtonDefinition(key: 'up', label: 'Up', icon: Icons.keyboard_arrow_up),
  _TvButtonDefinition(
    key: 'down',
    label: 'Down',
    icon: Icons.keyboard_arrow_down,
  ),
  _TvButtonDefinition(
    key: 'left',
    label: 'Left',
    icon: Icons.keyboard_arrow_left,
  ),
  _TvButtonDefinition(
    key: 'right',
    label: 'Right',
    icon: Icons.keyboard_arrow_right,
  ),
  _TvButtonDefinition(
    key: 'ok',
    label: 'OK',
    icon: Icons.check_circle_outline,
    primary: true,
  ),
  _TvButtonDefinition(key: 'vol_up', label: 'Vol +', icon: Icons.volume_up),
  _TvButtonDefinition(key: 'vol_down', label: 'Vol -', icon: Icons.volume_down),
  _TvButtonDefinition(
    key: 'ch_up',
    label: 'CH +',
    icon: Icons.keyboard_double_arrow_up,
  ),
  _TvButtonDefinition(
    key: 'ch_down',
    label: 'CH -',
    icon: Icons.keyboard_double_arrow_down,
  ),
  _TvButtonDefinition(key: 'menu', label: 'Menu', icon: Icons.menu),
  _TvButtonDefinition(key: 'home', label: 'Home', icon: Icons.home),
  _TvButtonDefinition(key: 'back', label: 'Back', icon: Icons.arrow_back),
  _TvButtonDefinition(key: 'keyboard', label: 'Keyboard', icon: Icons.keyboard),
  _TvButtonDefinition(key: 'apps', label: 'Apps', icon: Icons.apps),
  _TvButtonDefinition(key: 'guide', label: 'Guide', icon: Icons.tv),
  _TvButtonDefinition(key: 'info', label: 'Info', icon: Icons.info_outline),
  _TvButtonDefinition(key: 'exit', label: 'Exit', icon: Icons.logout),
  _TvButtonDefinition(key: 'settings', label: 'Settings', icon: Icons.settings),
  _TvButtonDefinition(key: 'num_0', label: '0', icon: Icons.looks_3),
  _TvButtonDefinition(key: 'num_1', label: '1', icon: Icons.looks_one),
  _TvButtonDefinition(key: 'num_2', label: '2', icon: Icons.looks_two),
  _TvButtonDefinition(key: 'num_3', label: '3', icon: Icons.looks_3),
  _TvButtonDefinition(key: 'num_4', label: '4', icon: Icons.looks_4),
  _TvButtonDefinition(key: 'num_5', label: '5', icon: Icons.looks_5),
  _TvButtonDefinition(key: 'num_6', label: '6', icon: Icons.filter_6),
  _TvButtonDefinition(key: 'num_7', label: '7', icon: Icons.filter_7),
  _TvButtonDefinition(key: 'num_8', label: '8', icon: Icons.filter_8),
  _TvButtonDefinition(key: 'num_9', label: '9', icon: Icons.filter_9),
];

final Map<String, _TvButtonDefinition> _tvButtonByKey = {
  for (final item in _tvButtonDefinitions) item.key: item,
};

const Set<String> _defaultVisibleTvCommands = {
  'power',
  'mute',
  'up',
  'down',
  'left',
  'right',
  'ok',
  'vol_up',
  'vol_down',
  'ch_up',
  'ch_down',
  'menu',
  'home',
  'back',
  'keyboard',
  'apps',
};

const List<String> _numberOrder = [
  'num_1',
  'num_2',
  'num_3',
  'num_4',
  'num_5',
  'num_6',
  'num_7',
  'num_8',
  'num_9',
  'num_0',
];

class ControlTvScreen extends StatefulWidget {
  final Device device;

  const ControlTvScreen({super.key, required this.device});

  @override
  State<ControlTvScreen> createState() => _ControlTvScreenState();
}

class _ControlTvScreenState extends State<ControlTvScreen> {
  Set<String> _commandKeys = const {};
  bool _commandsLoaded = false;
  bool _loadingCommands = false;
  String? _loadError;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _loadCommandKeys();
    });
  }

  @override
  Widget build(BuildContext context) {
    final available = _resolvedCommandKeys;
    final hasDpad = _containsAny(available, const [
      'up',
      'down',
      'left',
      'right',
      'ok',
    ]);
    final hasNumbers = _containsAny(available, _numberOrder);
    final extraKeys = _extraKeys(available);

    return AppScaffold(
      title: widget.device.name,
      actions: [
        IconButton(
          icon: _loadingCommands
              ? const SizedBox(
                  width: 18,
                  height: 18,
                  child: CircularProgressIndicator(strokeWidth: 2),
                )
              : const Icon(Icons.refresh),
          onPressed: _loadingCommands ? null : _loadCommandKeys,
        ),
        IconButton(
          icon: const Icon(Icons.school),
          onPressed: widget.device.isPreset
              ? null
              : () {
                  Navigator.of(context).push(
                    MaterialPageRoute(
                      builder: (_) => LearnCommandScreen(device: widget.device),
                    ),
                  );
                },
        ),
      ],
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: ListView(
          children: [
            if (_loadingCommands) const LinearProgressIndicator(),
            if (_loadError != null) ...[
              const SizedBox(height: 8),
              Card(
                  child: Padding(
                    padding: const EdgeInsets.all(12),
                    child: Text('Không tải được danh sách lệnh: $_loadError'),
                  ),
                ),
              ],
            if (_commandsLoaded && available.isEmpty) ...[
              const SizedBox(height: 8),
              const Card(
                child: Padding(
                  padding: EdgeInsets.all(12),
                  child: Text(
                    'Thiết bị TV này chưa có lệnh. Vui lòng vào Học lệnh để gán nút.',
                  ),
                ),
              ),
            ],
            _buildButtonGroup(context, available, const [
              'power',
              'power_on',
              'power_off',
              'mute',
              'source',
            ]),
            if (hasDpad) ...[
              const SizedBox(height: 16),
              _buildDpad(context, available),
            ],
            const SizedBox(height: 16),
            _buildButtonGroup(context, available, const [
              'vol_up',
              'vol_down',
              'ch_up',
              'ch_down',
            ]),
            const SizedBox(height: 16),
            _buildButtonGroup(context, available, const [
              'menu',
              'home',
              'back',
              'guide',
              'info',
              'settings',
              'keyboard',
              'apps',
              'exit',
            ]),
            if (hasNumbers) ...[
              const SizedBox(height: 16),
              Text('Phím số', style: Theme.of(context).textTheme.titleMedium),
              const SizedBox(height: 8),
              _buildNumberPad(context, available),
            ],
            if (extraKeys.isNotEmpty) ...[
              const SizedBox(height: 16),
              Text('Lệnh khác', style: Theme.of(context).textTheme.titleMedium),
              const SizedBox(height: 8),
              _buildButtonGroup(context, available, extraKeys),
            ],
          ],
        ),
      ),
    );
  }

  Set<String> get _resolvedCommandKeys {
    if (_commandsLoaded) return _commandKeys;
    return _defaultVisibleTvCommands;
  }

  Future<void> _loadCommandKeys() async {
    if (_loadingCommands) return;
    setState(() {
      _loadingCommands = true;
      _loadError = null;
    });
    try {
      final api = context.read<ApiClient>();
      final keys = await api.fetchCommandKeys(widget.device.deviceId);
      if (!mounted) return;
      setState(() {
        _commandKeys = keys
            .map((item) => item.trim())
            .where((item) => item.isNotEmpty)
            .toSet();
        _commandsLoaded = true;
        _loadingCommands = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _commandsLoaded = true;
        _loadingCommands = false;
        _loadError = e.toString();
      });
    }
  }

  Widget _buildDpad(BuildContext context, Set<String> available) {
    return Center(
      child: Column(
        children: [
          if (available.contains('up'))
            _buildCommandButton(context, 'up')
          else
            const SizedBox(height: 4),
          const SizedBox(height: 8),
          Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              if (available.contains('left'))
                _buildCommandButton(context, 'left'),
              if (available.contains('left') &&
                  (available.contains('ok') || available.contains('right')))
                const SizedBox(width: 12),
              if (available.contains('ok')) _buildCommandButton(context, 'ok'),
              if (available.contains('ok') && available.contains('right'))
                const SizedBox(width: 12),
              if (available.contains('right'))
                _buildCommandButton(context, 'right'),
            ],
          ),
          const SizedBox(height: 8),
          if (available.contains('down'))
            _buildCommandButton(context, 'down')
          else
            const SizedBox(height: 4),
        ],
      ),
    );
  }

  Widget _buildButtonGroup(
    BuildContext context,
    Set<String> available,
    List<String> orderedKeys,
  ) {
    final visible = orderedKeys.where(available.contains).toList();
    if (visible.isEmpty) return const SizedBox.shrink();
    return Wrap(
      spacing: 12,
      runSpacing: 12,
      alignment: WrapAlignment.center,
      children: [for (final key in visible) _buildCommandButton(context, key)],
    );
  }

  Widget _buildNumberPad(BuildContext context, Set<String> available) {
    final keys = _numberOrder.where(available.contains).toList();
    return GridView.builder(
      shrinkWrap: true,
      physics: const NeverScrollableScrollPhysics(),
      itemCount: keys.length,
      gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
        crossAxisCount: 3,
        crossAxisSpacing: 12,
        mainAxisSpacing: 12,
        childAspectRatio: 1.1,
      ),
      itemBuilder: (context, index) {
        return _buildCommandButton(context, keys[index]);
      },
    );
  }

  CommandButton _buildCommandButton(BuildContext context, String key) {
    final definition = _tvButtonByKey[key];
    final label = definition?.label ?? _humanizeKey(key);
    final icon = definition?.icon ?? Icons.tune;
    return CommandButton(
      label: label,
      icon: icon,
      primary: definition?.primary ?? false,
      onTap: () => _send(context, key),
    );
  }

  List<String> _extraKeys(Set<String> available) {
    final known = _tvButtonByKey.keys.toSet();
    final extras = available.where((key) => !known.contains(key)).toList();
    extras.sort();
    return extras;
  }

  bool _containsAny(Set<String> keys, List<String> candidates) {
    for (final candidate in candidates) {
      if (keys.contains(candidate)) return true;
    }
    return false;
  }

  String _humanizeKey(String key) {
    final words = key
        .split('_')
        .where((token) => token.isNotEmpty)
        .map((token) => '${token[0].toUpperCase()}${token.substring(1)}')
        .toList();
    if (words.isEmpty) return key;
    return words.join(' ');
  }

  Future<void> _send(BuildContext context, String commandKey) async {
    final api = context.read<ApiClient>();
    try {
      if (widget.device.isPreset) {
        await api.send(
          deviceId: widget.device.deviceId,
          commandKey: commandKey,
        );
      } else {
        await api.sendLearned(
          deviceId: widget.device.deviceId,
          commandKey: commandKey,
        );
      }
      if (!context.mounted) return;
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text('Da gui lenh $commandKey')));
    } catch (e) {
      if (!context.mounted) return;
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text('Gui lenh that bai: $e')));
    }
  }
}
