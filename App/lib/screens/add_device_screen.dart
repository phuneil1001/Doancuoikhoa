import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../data/ac_state_catalog.dart';
import '../data/ac_state_labels.dart';
import '../models/device.dart';
import '../models/preset.dart';
import '../services/api_client.dart';
import '../state/devices_state.dart';
import '../state/log_state.dart';
import '../state/presets_state.dart';
import '../widgets/app_scaffold.dart';
import 'control_ac_screen.dart';
import 'control_fan_screen.dart';
import 'control_tv_screen.dart';
import 'learn_command_screen.dart';

class _AutoMapCandidate {
  const _AutoMapCandidate({
    required this.presetId,
    required this.displayName,
    required this.model,
    required this.protocol,
    required this.score,
    this.bits,
  });

  final String presetId;
  final String displayName;
  final String model;
  final String protocol;
  final int score;
  final int? bits;

  factory _AutoMapCandidate.fromJson(Map<String, dynamic> json) {
    int? parseInt(dynamic value) {
      if (value is int) return value;
      if (value is num) return value.toInt();
      if (value is String) return int.tryParse(value);
      return null;
    }

    final presetId = (json['presetId'] ?? '').toString();
    final displayName =
        (json['displayName'] ??
                json['display_name'] ??
                json['name'] ??
                'Preset AC')
            .toString();
    final model = (json['model'] ?? '').toString();
    final protocol = (json['protocol'] ?? '').toString();
    return _AutoMapCandidate(
      presetId: presetId,
      displayName: displayName,
      model: model,
      protocol: protocol,
      score: parseInt(json['score']) ?? 0,
      bits: parseInt(json['nbits'] ?? json['bits']),
    );
  }
}

enum _FullStateGroup { ac, tv }

class AddDeviceScreen extends StatefulWidget {
  final String hubId;

  const AddDeviceScreen({super.key, required this.hubId});

  @override
  State<AddDeviceScreen> createState() => _AddDeviceScreenState();
}

class _AddDeviceScreenState extends State<AddDeviceScreen>
    with SingleTickerProviderStateMixin {
  late final TabController _fullStateTabController;
  _FullStateGroup _selectedFullStateGroup = _FullStateGroup.ac;

  DeviceType _selectedPresetType = DeviceType.fan;
  DeviceType _selectedCustomType = DeviceType.fan;
  final _customNameController = TextEditingController();
  bool _creatingCustom = false;

  bool _loadingFullStatePresets = false;
  String? _fullStatePresetsError;
  List<Preset> _fullStatePresets = const [];
  String? _selectedFullStatePresetId;
  List<Preset> _tvProtocolPresets = const [];
  bool _loadingTvProtocolPresets = false;
  String? _tvProtocolPresetsError;
  String? _selectedTvProtocolPresetId;
  bool _creatingTvProtocolPreset = false;
  bool _loadingTvPresetProtocolInfo = false;
  String? _tvPresetPrimaryProtocol;
  int? _tvPresetBits;
  List<String> _tvPresetProtocols = const [];

  bool _loadingFullStateCatalog = false;
  String? _fullStateCatalogError;
  AcStateCatalog? _fullStateCatalog;

  String _selectedFullStateMode = 'cool';
  int? _selectedFullStateTemp;
  String? _selectedFullStateFan;
  bool _creatingFullState = false;

  final _autoMapNameController = TextEditingController();
  Timer? _autoMapPollTimer;
  bool _autoMapStarting = false;
  bool _autoMapStopping = false;
  bool _autoMapPolling = false;
  bool _autoMapRunning = false;
  bool _creatingAutoMappedDevice = false;
  String? _autoMapRequestId;
  String _autoMapStatus = 'idle';
  String? _autoMapError;
  String? _autoMapProtocol;
  int? _autoMapBits;
  List<_AutoMapCandidate> _autoMapCandidates = const [];
  String? _selectedAutoMapPresetId;

  final _tvAutoMapNameController = TextEditingController();
  Timer? _tvAutoMapPollTimer;
  bool _tvAutoMapStarting = false;
  bool _tvAutoMapStopping = false;
  bool _tvAutoMapPolling = false;
  bool _tvAutoMapRunning = false;
  bool _creatingTvAutoMappedDevice = false;
  String? _tvAutoMapRequestId;
  String _tvAutoMapStatus = 'idle';
  String? _tvAutoMapError;
  String? _tvAutoMapProtocol;
  int? _tvAutoMapBits;
  List<_AutoMapCandidate> _tvAutoMapCandidates = const [];
  String? _selectedTvAutoMapPresetId;

  @override
  void initState() {
    super.initState();
    _fullStateTabController = TabController(length: 2, vsync: this);
    final presetsState = context.read<PresetsState>();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      presetsState.loadPresets(_selectedPresetType);
      _loadFullStatePresets();
      _loadTvProtocolPresets();
    });
  }

  @override
  void dispose() {
    _autoMapPollTimer?.cancel();
    _tvAutoMapPollTimer?.cancel();
    _fullStateTabController.dispose();
    _customNameController.dispose();
    _autoMapNameController.dispose();
    _tvAutoMapNameController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return DefaultTabController(
      length: 3,
      child: AppScaffold(
        title: 'Thêm thiết bị',
        bottom: const TabBar(
          tabs: [
            Tab(text: 'Preset'),
            Tab(text: 'Tự học'),
            Tab(text: 'Full state'),
          ],
        ),
        body: TabBarView(
          children: [
            _buildPresetTab(context),
            _buildCustomTab(context),
            _buildFullStateTab(context),
          ],
        ),
      ),
    );
  }

  Widget _buildPresetTab(BuildContext context) {
    final presetsState = context.watch<PresetsState>();
    final presets = presetsState
        .presetsFor(_selectedPresetType)
        .where((preset) => !_isFullStatePreset(preset))
        .toList();
    final loading = presetsState.isLoading(_selectedPresetType);
    return Padding(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          _TypeSelector(
            selected: _selectedPresetType,
            onChanged: (type) {
              setState(() => _selectedPresetType = type);
              presetsState.loadPresets(type);
            },
          ),
          const SizedBox(height: 12),
          if (loading) const LinearProgressIndicator(),
          if (!loading && presets.isEmpty)
            const Padding(
              padding: EdgeInsets.all(12),
              child: Text('Chưa có preset cho loại này.'),
            ),
          Expanded(
            child: ListView.builder(
              itemCount: presets.length,
              itemBuilder: (context, index) {
                final preset = presets[index];
                return Card(
                  child: ListTile(
                    title: Text(preset.name),
                    subtitle: Text(_typeLabel(preset.type)),
                    trailing: const Icon(Icons.chevron_right),
                    onTap: () => _createFromPreset(context, preset),
                  ),
                );
              },
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildCustomTab(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.all(16),
      child: ListView(
        children: [
          _TypeSelector(
            selected: _selectedCustomType,
            onChanged: (type) => setState(() => _selectedCustomType = type),
          ),
          const SizedBox(height: 12),
          const Text('Nhập tên và bấm Enter để tạo thiết bị và học lệnh.'),
          const SizedBox(height: 8),
          TextField(
            controller: _customNameController,
            decoration: const InputDecoration(labelText: 'Tên thiết bị'),
            enabled: !_creatingCustom,
            textInputAction: TextInputAction.done,
            onSubmitted: (_) => _createCustom(context),
          ),
        ],
      ),
    );
  }

  Widget _buildFullStateTab(BuildContext context) {
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 16, 16, 4),
          child: SegmentedButton<_FullStateGroup>(
            segments: const [
              ButtonSegment<_FullStateGroup>(
                value: _FullStateGroup.ac,
                icon: Icon(Icons.ac_unit),
                label: Text('Điều hòa'),
              ),
              ButtonSegment<_FullStateGroup>(
                value: _FullStateGroup.tv,
                icon: Icon(Icons.tv),
                label: Text('TV'),
              ),
            ],
            selected: <_FullStateGroup>{_selectedFullStateGroup},
            onSelectionChanged: (values) {
              if (values.isEmpty) return;
              setState(() {
                _selectedFullStateGroup = values.first;
              });
            },
          ),
        ),
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 8),
          child: TabBar(
            controller: _fullStateTabController,
            tabs: [
              Tab(
                text: _selectedFullStateGroup == _FullStateGroup.ac
                    ? 'Tùy chọn'
                    : 'Tùy chọn giao thức',
              ),
              Tab(text: 'Tự động mapping'),
            ],
          ),
        ),
        Expanded(
          child: TabBarView(
            controller: _fullStateTabController,
            children: [
              _selectedFullStateGroup == _FullStateGroup.ac
                  ? _buildFullStateOptionsTab(context)
                  : _buildTvProtocolOptionsTab(context),
              _selectedFullStateGroup == _FullStateGroup.ac
                  ? _buildFullStateAutoMapTab(context)
                  : _buildTvAutoMapTab(context),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildFullStateOptionsTab(BuildContext context) {
    final preset = _currentFullStatePreset;
    final catalog = _fullStateCatalog;
    final commandKey = catalog?.keyFor(
      mode: _selectedFullStateMode,
      temp: _selectedFullStateTemp,
      fan: _selectedFullStateFan,
    );
    final modeTemps =
        catalog?.tempsForMode(_selectedFullStateMode) ?? const <int>[];
    final modeFans =
        catalog?.fansForMode(_selectedFullStateMode) ?? const <String>[];

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Text(
          'Preset AC Full state',
          style: Theme.of(context).textTheme.titleLarge,
        ),
        const SizedBox(height: 6),
        const Text(
          'Tab này dùng cho các preset AC full-state. Sau khi tạo thiết bị, màn hình điều khiển AC sẽ gửi được đầy đủ state.',
        ),
        const SizedBox(height: 12),
        if (_loadingFullStatePresets) const LinearProgressIndicator(),
        if (_fullStatePresetsError != null) ...[
          Card(
            child: Padding(
              padding: const EdgeInsets.all(12),
              child: Text(
                'Không tải được preset full-state: $_fullStatePresetsError',
              ),
            ),
          ),
          const SizedBox(height: 8),
        ],
        if (!_loadingFullStatePresets && _fullStatePresets.isEmpty)
          const Card(
            child: Padding(
              padding: EdgeInsets.all(12),
              child: Text('Chưa có preset full-state trong server.'),
            ),
          ),
        if (_fullStatePresets.isNotEmpty) ...[
          DropdownButtonFormField<String>(
            initialValue: _selectedFullStatePresetId,
            decoration: const InputDecoration(
              labelText: 'Chọn preset full-state',
              border: OutlineInputBorder(),
            ),
            items: _fullStatePresets
                .map(
                  (item) => DropdownMenuItem(
                    value: item.presetId,
                    child: Text(item.name),
                  ),
                )
                .toList(),
            onChanged: _creatingFullState
                ? null
                : (value) {
                    if (value == null) return;
                    _selectFullStatePreset(value);
                  },
          ),
          const SizedBox(height: 8),
          if (preset != null)
            Text(
              'Model: ${preset.model ?? '-'} | Brand: ${preset.brand ?? '-'}',
              style: Theme.of(context).textTheme.bodySmall,
            ),
          const SizedBox(height: 12),
          if (_loadingFullStateCatalog) const LinearProgressIndicator(),
          if (_fullStateCatalogError != null) ...[
            Card(
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Text(
                  'Không tải được state catalog: $_fullStateCatalogError',
                ),
              ),
            ),
            const SizedBox(height: 8),
          ],
          if (catalog != null)
            Card(
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      _fullStateSummary(),
                      style: Theme.of(context).textTheme.titleMedium,
                    ),
                    const SizedBox(height: 8),
                    Text('Tổng state: ${catalog.frameKeys.length}'),
                    const SizedBox(height: 12),
                    const Text('Mode'),
                    const SizedBox(height: 6),
                    Wrap(
                      spacing: 8,
                      runSpacing: 8,
                      children: [
                        for (final mode in catalog.modes)
                          ChoiceChip(
                            label: Text(_modeLabel(mode)),
                            selected: _selectedFullStateMode == mode,
                            onSelected: (selected) {
                              if (!selected) return;
                              _applyFullStateSelection(catalog, mode: mode);
                            },
                          ),
                      ],
                    ),
                    const SizedBox(height: 12),
                    if (modeTemps.isNotEmpty) ...[
                      const Text('Nhiệt độ'),
                      const SizedBox(height: 4),
                      Row(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          IconButton(
                            onPressed: () {
                              final prev = _neighborTemp(
                                modeTemps,
                                _selectedFullStateTemp,
                                next: false,
                              );
                              if (prev != null) {
                                _applyFullStateSelection(catalog, temp: prev);
                              }
                            },
                            icon: const Icon(Icons.remove_circle_outline),
                          ),
                          Text(
                            _selectedFullStateTemp == null
                                ? '--'
                                : '${_selectedFullStateTemp}C',
                            style: Theme.of(context).textTheme.headlineSmall,
                          ),
                          IconButton(
                            onPressed: () {
                              final next = _neighborTemp(
                                modeTemps,
                                _selectedFullStateTemp,
                                next: true,
                              );
                              if (next != null) {
                                _applyFullStateSelection(catalog, temp: next);
                              }
                            },
                            icon: const Icon(Icons.add_circle_outline),
                          ),
                        ],
                      ),
                      const SizedBox(height: 8),
                      DropdownButtonFormField<int>(
                        initialValue: modeTemps.contains(_selectedFullStateTemp)
                            ? _selectedFullStateTemp
                            : modeTemps.first,
                        decoration: const InputDecoration(
                          border: OutlineInputBorder(),
                          labelText: 'Chọn nhiệt độ',
                        ),
                        items: modeTemps
                            .map(
                              (temp) => DropdownMenuItem<int>(
                                value: temp,
                                child: Text('$temp C'),
                              ),
                            )
                            .toList(),
                        onChanged: (value) {
                          if (value == null) return;
                          _applyFullStateSelection(catalog, temp: value);
                        },
                      ),
                      const SizedBox(height: 8),
                    ],
                    if (modeFans.isNotEmpty) ...[
                      const Text('Quạt'),
                      const SizedBox(height: 6),
                      Wrap(
                        spacing: 8,
                        runSpacing: 8,
                        children: [
                          for (final fan in modeFans)
                            ChoiceChip(
                              label: Text(_fanLabel(fan)),
                              selected: _selectedFullStateFan == fan,
                              onSelected: (selected) {
                                if (!selected) return;
                                _applyFullStateSelection(catalog, fan: fan);
                              },
                            ),
                        ],
                      ),
                      const SizedBox(height: 12),
                    ],
                    if (commandKey != null) Text('Command key: $commandKey'),
                  ],
                ),
              ),
            ),
          const SizedBox(height: 12),
          FilledButton.icon(
            onPressed: _creatingFullState
                ? null
                : () => _createFromSelectedFullStatePreset(context),
            icon: _creatingFullState
                ? const SizedBox(
                    width: 16,
                    height: 16,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : const Icon(Icons.ac_unit),
            label: const Text('Tạo thiết bị Full state'),
          ),
        ],
      ],
    );
  }

  Widget _buildFullStateAutoMapTab(BuildContext context) {
    final selectedCandidate = _selectedAutoMapCandidate;
    final statusLabel = _autoMapStatusLabel(_autoMapStatus);
    final statusColor = _autoMapStatusColor(_autoMapStatus, context);
    final canCreate =
        selectedCandidate != null &&
        !_autoMapRunning &&
        !_creatingAutoMappedDevice;

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Text(
          'Tự động mapping với điều khiển',
          style: Theme.of(context).textTheme.titleLarge,
        ),
        const SizedBox(height: 6),
        const Text(
          'Bấm bắt đầu, hướng remote điều hòa vào mắt thu IR và nhấn 1 nút. Hệ thống sẽ nhận protocol và gợi ý preset full-state phù hợp.',
        ),
        const SizedBox(height: 12),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            FilledButton.icon(
              onPressed: (_autoMapStarting || _autoMapRunning)
                  ? null
                  : () => _startAutoMap(context),
              icon: _autoMapStarting
                  ? const SizedBox(
                      width: 16,
                      height: 16,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.radar),
              label: Text(
                _autoMapRunning
                    ? 'Đang đợi tín hiệu IR...'
                    : 'Bắt đầu tự động mapping',
              ),
            ),
            OutlinedButton.icon(
              onPressed: (!_autoMapRunning || _autoMapStopping)
                  ? null
                  : () => _stopAutoMap(context),
              icon: _autoMapStopping
                  ? const SizedBox(
                      width: 16,
                      height: 16,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.stop),
              label: const Text('Dừng thử'),
            ),
          ],
        ),
        if (_autoMapRunning || _autoMapPolling) ...[
          const SizedBox(height: 12),
          const LinearProgressIndicator(),
        ],
        const SizedBox(height: 12),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(12),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const Text('Trạng thái: '),
                    Text(
                      statusLabel,
                      style: Theme.of(
                        context,
                      ).textTheme.titleSmall?.copyWith(color: statusColor),
                    ),
                  ],
                ),
                if (_autoMapRequestId != null) ...[
                  const SizedBox(height: 4),
                  Text(
                    'Request: $_autoMapRequestId',
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                ],
                if (_autoMapProtocol != null &&
                    _autoMapProtocol!.isNotEmpty) ...[
                  const SizedBox(height: 4),
                  Text(
                    'Protocol nhận được: $_autoMapProtocol'
                    '${_autoMapBits != null ? ' ($_autoMapBits bits)' : ''}',
                  ),
                ],
                if (_autoMapError != null && _autoMapError!.isNotEmpty) ...[
                  const SizedBox(height: 6),
                  Text(
                    _autoMapError!,
                    style: TextStyle(
                      color: Theme.of(context).colorScheme.error,
                    ),
                  ),
                ],
              ],
            ),
          ),
        ),
        if (_autoMapCandidates.isNotEmpty) ...[
          const SizedBox(height: 12),
          DropdownButtonFormField<String>(
            initialValue: _selectedAutoMapPresetId,
            decoration: const InputDecoration(
              labelText: 'Preset full-state được gợi ý',
              border: OutlineInputBorder(),
            ),
            items: _autoMapCandidates
                .map(
                  (candidate) => DropdownMenuItem<String>(
                    value: candidate.presetId,
                    child: Text(
                      '${candidate.displayName} (${candidate.protocol}'
                      '${candidate.bits != null ? '/${candidate.bits}' : ''})',
                    ),
                  ),
                )
                .toList(),
            onChanged: (_autoMapRunning || _creatingAutoMappedDevice)
                ? null
                : (value) {
                    if (value == null) return;
                    setState(() {
                      _selectedAutoMapPresetId = value;
                    });
                    if (_autoMapNameController.text.trim().isEmpty) {
                      final selected = _selectedAutoMapCandidate;
                      if (selected != null) {
                        _autoMapNameController.text = selected.displayName;
                      }
                    }
                  },
          ),
          const SizedBox(height: 8),
          if (selectedCandidate != null)
            Text(
              'Model: ${selectedCandidate.model} | Score: ${selectedCandidate.score}',
              style: Theme.of(context).textTheme.bodySmall,
            ),
          const SizedBox(height: 12),
          TextField(
            controller: _autoMapNameController,
            enabled: !_creatingAutoMappedDevice,
            decoration: const InputDecoration(
              labelText: 'Tên thiết bị',
              border: OutlineInputBorder(),
            ),
          ),
          const SizedBox(height: 12),
          FilledButton.icon(
            onPressed: canCreate
                ? () => _createFromAutoMappedPreset(context)
                : null,
            icon: _creatingAutoMappedDevice
                ? const SizedBox(
                    width: 16,
                    height: 16,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : const Icon(Icons.link),
            label: const Text('Tạo thiết bị tự động'),
          ),
        ],
      ],
    );
  }

  Widget _buildTvProtocolOptionsTab(BuildContext context) {
    final preset = _currentTvProtocolPreset;
    final protocolSummary = _tvPresetProtocols.isEmpty
        ? (_tvPresetPrimaryProtocol == null || _tvPresetPrimaryProtocol!.isEmpty
              ? '-'
              : _tvPresetPrimaryProtocol!)
        : _tvPresetProtocols.join(', ');

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Text(
          'Preset TV theo giao thức',
          style: Theme.of(context).textTheme.titleLarge,
        ),
        const SizedBox(height: 6),
        const Text(
          'Chọn preset TV và tạo thiết bị. Mỗi nút remote TV là một lệnh riêng.',
        ),
        const SizedBox(height: 12),
        if (_loadingTvProtocolPresets) const LinearProgressIndicator(),
        if (_tvProtocolPresetsError != null) ...[
          Card(
            child: Padding(
              padding: const EdgeInsets.all(12),
              child: Text('Không tải được preset TV: $_tvProtocolPresetsError'),
            ),
          ),
          const SizedBox(height: 8),
        ],
        if (!_loadingTvProtocolPresets && _tvProtocolPresets.isEmpty)
          const Card(
            child: Padding(
              padding: EdgeInsets.all(12),
              child: Text('Chưa có preset TV trong server.'),
            ),
          ),
        if (_tvProtocolPresets.isNotEmpty) ...[
          DropdownButtonFormField<String>(
            initialValue: _selectedTvProtocolPresetId,
            decoration: const InputDecoration(
              labelText: 'Chọn preset TV',
              border: OutlineInputBorder(),
            ),
            items: _tvProtocolPresets
                .map(
                  (item) => DropdownMenuItem<String>(
                    value: item.presetId,
                    child: Text(item.name),
                  ),
                )
                .toList(),
            onChanged: _creatingTvProtocolPreset
                ? null
                : (value) {
                    if (value == null) return;
                    _selectTvProtocolPreset(value);
                  },
          ),
          const SizedBox(height: 8),
          if (preset != null)
            Text(
              'Model: ${preset.model ?? '-'} | Brand: ${preset.brand ?? '-'}',
              style: Theme.of(context).textTheme.bodySmall,
            ),
          const SizedBox(height: 8),
          if (_loadingTvPresetProtocolInfo) const LinearProgressIndicator(),
          if (preset != null)
            Card(
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Giao thức: $protocolSummary'
                      '${_tvPresetBits != null ? ' ($_tvPresetBits bits)' : ''}',
                    ),
                    if (_tvPresetPrimaryProtocol != null &&
                        _tvPresetPrimaryProtocol!.isNotEmpty)
                      Text(
                        'Protocol chính: $_tvPresetPrimaryProtocol',
                        style: Theme.of(context).textTheme.bodySmall,
                      ),
                  ],
                ),
              ),
            ),
          const SizedBox(height: 12),
          FilledButton.icon(
            onPressed: _creatingTvProtocolPreset
                ? null
                : () => _createFromSelectedTvProtocolPreset(context),
            icon: _creatingTvProtocolPreset
                ? const SizedBox(
                    width: 16,
                    height: 16,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : const Icon(Icons.tv),
            label: const Text('Tạo thiết bị TV'),
          ),
        ],
      ],
    );
  }

  Widget _buildTvAutoMapTab(BuildContext context) {
    final selectedCandidate = _selectedTvAutoMapCandidate;
    final statusLabel = _autoMapStatusLabel(_tvAutoMapStatus);
    final statusColor = _autoMapStatusColor(_tvAutoMapStatus, context);
    final canCreate =
        selectedCandidate != null &&
        !_tvAutoMapRunning &&
        !_creatingTvAutoMappedDevice;

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Text(
          'Tự động mapping với remote TV',
          style: Theme.of(context).textTheme.titleLarge,
        ),
        const SizedBox(height: 6),
        const Text(
          'Bấm bắt đầu, hướng remote TV vào mắt thu IR và nhấn 1 nút (nên dùng nút Power). Hệ thống sẽ nhận protocol và gợi ý preset TV phù hợp.',
        ),
        const SizedBox(height: 12),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            FilledButton.icon(
              onPressed: (_tvAutoMapStarting || _tvAutoMapRunning)
                  ? null
                  : () => _startTvAutoMap(context),
              icon: _tvAutoMapStarting
                  ? const SizedBox(
                      width: 16,
                      height: 16,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.radar),
              label: Text(
                _tvAutoMapRunning
                    ? 'Đang đợi tín hiệu IR...'
                    : 'Bắt đầu tự động mapping',
              ),
            ),
            OutlinedButton.icon(
              onPressed: (!_tvAutoMapRunning || _tvAutoMapStopping)
                  ? null
                  : () => _stopTvAutoMap(context),
              icon: _tvAutoMapStopping
                  ? const SizedBox(
                      width: 16,
                      height: 16,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.stop),
              label: const Text('Dừng thử'),
            ),
          ],
        ),
        if (_tvAutoMapRunning || _tvAutoMapPolling) ...[
          const SizedBox(height: 12),
          const LinearProgressIndicator(),
        ],
        const SizedBox(height: 12),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(12),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const Text('Trạng thái: '),
                    Text(
                      statusLabel,
                      style: Theme.of(
                        context,
                      ).textTheme.titleSmall?.copyWith(color: statusColor),
                    ),
                  ],
                ),
                if (_tvAutoMapRequestId != null) ...[
                  const SizedBox(height: 4),
                  Text(
                    'Request: $_tvAutoMapRequestId',
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                ],
                if (_tvAutoMapProtocol != null &&
                    _tvAutoMapProtocol!.isNotEmpty) ...[
                  const SizedBox(height: 4),
                  Text(
                    'Protocol nhận được: $_tvAutoMapProtocol'
                    '${_tvAutoMapBits != null ? ' ($_tvAutoMapBits bits)' : ''}',
                  ),
                ],
                if (_tvAutoMapError != null && _tvAutoMapError!.isNotEmpty) ...[
                  const SizedBox(height: 6),
                  Text(
                    _tvAutoMapError!,
                    style: TextStyle(
                      color: Theme.of(context).colorScheme.error,
                    ),
                  ),
                ],
              ],
            ),
          ),
        ),
        if (_tvAutoMapCandidates.isNotEmpty) ...[
          const SizedBox(height: 12),
          DropdownButtonFormField<String>(
            initialValue: _selectedTvAutoMapPresetId,
            decoration: const InputDecoration(
              labelText: 'Preset TV được gợi ý',
              border: OutlineInputBorder(),
            ),
            items: _tvAutoMapCandidates
                .map(
                  (candidate) => DropdownMenuItem<String>(
                    value: candidate.presetId,
                    child: Text(
                      '${candidate.displayName} (${candidate.protocol}'
                      '${candidate.bits != null ? '/${candidate.bits}' : ''})',
                    ),
                  ),
                )
                .toList(),
            onChanged: (_tvAutoMapRunning || _creatingTvAutoMappedDevice)
                ? null
                : (value) {
                    if (value == null) return;
                    setState(() {
                      _selectedTvAutoMapPresetId = value;
                    });
                    if (_tvAutoMapNameController.text.trim().isEmpty) {
                      final selected = _selectedTvAutoMapCandidate;
                      if (selected != null) {
                        _tvAutoMapNameController.text = selected.displayName;
                      }
                    }
                  },
          ),
          const SizedBox(height: 8),
          if (selectedCandidate != null)
            Text(
              'Model: ${selectedCandidate.model} | Score: ${selectedCandidate.score}',
              style: Theme.of(context).textTheme.bodySmall,
            ),
          const SizedBox(height: 12),
          TextField(
            controller: _tvAutoMapNameController,
            enabled: !_creatingTvAutoMappedDevice,
            decoration: const InputDecoration(
              labelText: 'Tên thiết bị',
              border: OutlineInputBorder(),
            ),
          ),
          const SizedBox(height: 12),
          FilledButton.icon(
            onPressed: canCreate
                ? () => _createFromTvAutoMappedPreset(context)
                : null,
            icon: _creatingTvAutoMappedDevice
                ? const SizedBox(
                    width: 16,
                    height: 16,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : const Icon(Icons.link),
            label: const Text('Tạo thiết bị TV tự động'),
          ),
        ],
      ],
    );
  }

  _AutoMapCandidate? get _selectedAutoMapCandidate {
    final selectedId = _selectedAutoMapPresetId;
    if (selectedId == null || selectedId.isEmpty) return null;
    for (final candidate in _autoMapCandidates) {
      if (candidate.presetId == selectedId) return candidate;
    }
    return null;
  }

  _AutoMapCandidate? get _selectedTvAutoMapCandidate {
    final selectedId = _selectedTvAutoMapPresetId;
    if (selectedId == null || selectedId.isEmpty) return null;
    for (final candidate in _tvAutoMapCandidates) {
      if (candidate.presetId == selectedId) return candidate;
    }
    return null;
  }

  int? _parseOptionalInt(dynamic value) {
    if (value is int) return value;
    if (value is num) return value.toInt();
    if (value is String) return int.tryParse(value.trim());
    return null;
  }

  List<_AutoMapCandidate> _parseAutoMapCandidates(dynamic raw) {
    if (raw is! List) return const [];
    final result = <_AutoMapCandidate>[];
    for (final item in raw) {
      if (item is Map<String, dynamic>) {
        final parsed = _AutoMapCandidate.fromJson(item);
        if (parsed.presetId.isNotEmpty) {
          result.add(parsed);
        }
      } else if (item is Map) {
        final parsed = _AutoMapCandidate.fromJson(
          Map<String, dynamic>.from(item),
        );
        if (parsed.presetId.isNotEmpty) {
          result.add(parsed);
        }
      }
    }
    return result;
  }

  String _autoMapStatusLabel(String status) {
    switch (status) {
      case 'waiting':
        return 'Đang đợi tín hiệu';
      case 'matched':
        return 'Đã tìm thấy preset';
      case 'not_found':
        return 'Không tìm thấy preset';
      case 'cancelled':
        return 'Đã dừng';
      case 'error':
        return 'Lỗi';
      default:
        return 'Chưa bắt đầu';
    }
  }

  Color _autoMapStatusColor(String status, BuildContext context) {
    switch (status) {
      case 'matched':
        return Colors.green.shade700;
      case 'not_found':
        return Colors.orange.shade800;
      case 'error':
        return Theme.of(context).colorScheme.error;
      case 'waiting':
        return Theme.of(context).colorScheme.primary;
      default:
        return Theme.of(context).colorScheme.onSurfaceVariant;
    }
  }

  void _stopAutoMapPolling() {
    _autoMapPollTimer?.cancel();
    _autoMapPollTimer = null;
  }

  Future<void> _startAutoMap(BuildContext context) async {
    if (_autoMapStarting || _autoMapRunning) return;
    _autoMapNameController.clear();

    setState(() {
      _autoMapStarting = true;
      _autoMapError = null;
      _autoMapStatus = 'waiting';
      _autoMapProtocol = null;
      _autoMapBits = null;
      _autoMapCandidates = const [];
      _selectedAutoMapPresetId = null;
    });

    try {
      final api = context.read<ApiClient>();
      final data = await api.fullStateAutoMapStart(
        hubId: widget.hubId,
        mapType: 'ac',
      );
      final requestId = (data['requestId'] ?? '').toString();
      if (!mounted) return;
      setState(() {
        _autoMapStarting = false;
        _autoMapRunning = true;
        _autoMapRequestId = requestId.isEmpty ? null : requestId;
      });

      _stopAutoMapPolling();
      _autoMapPollTimer = Timer.periodic(
        const Duration(seconds: 2),
        (_) => _pollAutoMapResult(),
      );
      await _pollAutoMapResult();
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _autoMapStarting = false;
        _autoMapRunning = false;
        _autoMapStatus = 'error';
        _autoMapError = 'Không bắt đầu được auto mapping: $e';
      });
    }
  }

  Future<void> _pollAutoMapResult() async {
    if (!mounted) return;
    final requestId = _autoMapRequestId;
    if (_autoMapPolling || !_autoMapRunning) return;
    if (requestId == null || requestId.isEmpty) return;

    _autoMapPolling = true;
    if (mounted) setState(() {});
    try {
      final api = context.read<ApiClient>();
      final data = await api.fullStateAutoMapResult(
        hubId: widget.hubId,
        requestId: requestId,
        mapType: 'ac',
      );
      if (!mounted || data == null) return;
      _applyAutoMapResult(data);
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _autoMapError = 'Poll auto mapping thất bại: $e';
      });
    } finally {
      _autoMapPolling = false;
      if (mounted) setState(() {});
    }
  }

  void _applyAutoMapResult(Map<String, dynamic> data) {
    final status = (data['status'] ?? '').toString().toLowerCase().trim();
    final protocol = (data['protocol'] ?? '').toString().trim().toUpperCase();
    final bits = _parseOptionalInt(data['bits']);
    final errorText = (data['error'] ?? '').toString().trim();
    final candidates = _parseAutoMapCandidates(data['candidates']);

    String? matchedPresetId;
    final matchedRaw = data['matchedPreset'];
    if (matchedRaw is Map<String, dynamic>) {
      matchedPresetId = (matchedRaw['presetId'] ?? '').toString();
    } else if (matchedRaw is Map) {
      matchedPresetId =
          (Map<String, dynamic>.from(matchedRaw)['presetId'] ?? '').toString();
    }

    String? selectedId = _selectedAutoMapPresetId;
    if (matchedPresetId != null &&
        matchedPresetId.isNotEmpty &&
        candidates.any((item) => item.presetId == matchedPresetId)) {
      selectedId = matchedPresetId;
    } else if (selectedId == null ||
        !candidates.any((item) => item.presetId == selectedId)) {
      selectedId = candidates.isNotEmpty ? candidates.first.presetId : null;
    }

    final completed = status.isNotEmpty && status != 'waiting';
    setState(() {
      if (status.isNotEmpty) {
        _autoMapStatus = status;
      }
      if (protocol.isNotEmpty) {
        _autoMapProtocol = protocol;
      }
      if (bits != null) {
        _autoMapBits = bits;
      }
      _autoMapCandidates = candidates;
      _selectedAutoMapPresetId = selectedId;
      _autoMapError = errorText.isEmpty ? null : errorText;
      if (completed) {
        _autoMapRunning = false;
      }
    });

    if (completed) {
      _stopAutoMapPolling();
    }
    final selectedCandidate = _selectedAutoMapCandidate;
    if (selectedCandidate != null &&
        _autoMapNameController.text.trim().isEmpty) {
      _autoMapNameController.text = selectedCandidate.displayName;
    }
  }

  Future<void> _stopAutoMap(BuildContext context) async {
    if (_autoMapStopping || !_autoMapRunning) return;
    setState(() => _autoMapStopping = true);
    try {
      final api = context.read<ApiClient>();
      await api.fullStateAutoMapStop(
        hubId: widget.hubId,
        requestId: _autoMapRequestId,
        mapType: 'ac',
      );
      if (!mounted) return;
      setState(() {
        _autoMapRunning = false;
        _autoMapStatus = 'cancelled';
      });
      _stopAutoMapPolling();
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _autoMapError = 'Không dùng được auto mapping: $e';
      });
    } finally {
      if (mounted) setState(() => _autoMapStopping = false);
    }
  }

  Future<void> _createFromAutoMappedPreset(BuildContext context) async {
    if (_creatingAutoMappedDevice) return;
    final presetId = _selectedAutoMapPresetId;
    if (presetId == null || presetId.isEmpty) return;

    final api = context.read<ApiClient>();
    final devicesState = context.read<DevicesState>();
    final selectedCandidate = _selectedAutoMapCandidate;
    final fallbackName = selectedCandidate?.displayName ?? 'Điều hòa';
    final customName = _autoMapNameController.text.trim();
    final deviceName = customName.isEmpty ? fallbackName : customName;

    setState(() => _creatingAutoMappedDevice = true);
    try {
      final deviceId =
          '${widget.hubId}_${DateTime.now().millisecondsSinceEpoch}';
      final device = await api.createDeviceFromPreset(
        hubId: widget.hubId,
        deviceId: deviceId,
        presetId: presetId,
        type: DeviceType.ac,
        name: deviceName,
      );
      devicesState.upsertDevice(device);
      if (!context.mounted) return;
      _openControl(context, device);
    } catch (e) {
      if (!context.mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Không thể tạo thiết bị từ auto mapping: $e')),
      );
    } finally {
      if (mounted) {
        setState(() => _creatingAutoMappedDevice = false);
      }
    }
  }

  void _stopTvAutoMapPolling() {
    _tvAutoMapPollTimer?.cancel();
    _tvAutoMapPollTimer = null;
  }

  Future<void> _startTvAutoMap(BuildContext context) async {
    if (_tvAutoMapStarting || _tvAutoMapRunning) return;
    _tvAutoMapNameController.clear();

    setState(() {
      _tvAutoMapStarting = true;
      _tvAutoMapError = null;
      _tvAutoMapStatus = 'waiting';
      _tvAutoMapProtocol = null;
      _tvAutoMapBits = null;
      _tvAutoMapCandidates = const [];
      _selectedTvAutoMapPresetId = null;
    });

    try {
      final api = context.read<ApiClient>();
      final data = await api.fullStateAutoMapStart(
        hubId: widget.hubId,
        mapType: 'tv',
      );
      final requestId = (data['requestId'] ?? '').toString();
      if (!mounted) return;
      setState(() {
        _tvAutoMapStarting = false;
        _tvAutoMapRunning = true;
        _tvAutoMapRequestId = requestId.isEmpty ? null : requestId;
      });

      _stopTvAutoMapPolling();
      _tvAutoMapPollTimer = Timer.periodic(
        const Duration(seconds: 2),
        (_) => _pollTvAutoMapResult(),
      );
      await _pollTvAutoMapResult();
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _tvAutoMapStarting = false;
        _tvAutoMapRunning = false;
        _tvAutoMapStatus = 'error';
        _tvAutoMapError = 'Không bắt đầu được auto mapping TV: $e';
      });
    }
  }

  Future<void> _pollTvAutoMapResult() async {
    if (!mounted) return;
    final requestId = _tvAutoMapRequestId;
    if (_tvAutoMapPolling || !_tvAutoMapRunning) return;
    if (requestId == null || requestId.isEmpty) return;

    _tvAutoMapPolling = true;
    if (mounted) setState(() {});
    try {
      final api = context.read<ApiClient>();
      final data = await api.fullStateAutoMapResult(
        hubId: widget.hubId,
        requestId: requestId,
        mapType: 'tv',
      );
      if (!mounted || data == null) return;
      _applyTvAutoMapResult(data);
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _tvAutoMapError = 'Poll auto mapping TV thất bại: $e';
      });
    } finally {
      _tvAutoMapPolling = false;
      if (mounted) setState(() {});
    }
  }

  void _applyTvAutoMapResult(Map<String, dynamic> data) {
    final status = (data['status'] ?? '').toString().toLowerCase().trim();
    final protocol = (data['protocol'] ?? '').toString().trim().toUpperCase();
    final bits = _parseOptionalInt(data['bits']);
    final errorText = (data['error'] ?? '').toString().trim();
    final candidates = _parseAutoMapCandidates(data['candidates']);

    String? matchedPresetId;
    final matchedRaw = data['matchedPreset'];
    if (matchedRaw is Map<String, dynamic>) {
      matchedPresetId = (matchedRaw['presetId'] ?? '').toString();
    } else if (matchedRaw is Map) {
      matchedPresetId =
          (Map<String, dynamic>.from(matchedRaw)['presetId'] ?? '').toString();
    }

    String? selectedId = _selectedTvAutoMapPresetId;
    if (matchedPresetId != null &&
        matchedPresetId.isNotEmpty &&
        candidates.any((item) => item.presetId == matchedPresetId)) {
      selectedId = matchedPresetId;
    } else if (selectedId == null ||
        !candidates.any((item) => item.presetId == selectedId)) {
      selectedId = candidates.isNotEmpty ? candidates.first.presetId : null;
    }

    final completed = status.isNotEmpty && status != 'waiting';
    setState(() {
      if (status.isNotEmpty) {
        _tvAutoMapStatus = status;
      }
      if (protocol.isNotEmpty) {
        _tvAutoMapProtocol = protocol;
      }
      if (bits != null) {
        _tvAutoMapBits = bits;
      }
      _tvAutoMapCandidates = candidates;
      _selectedTvAutoMapPresetId = selectedId;
      _tvAutoMapError = errorText.isEmpty ? null : errorText;
      if (completed) {
        _tvAutoMapRunning = false;
      }
    });

    if (completed) {
      _stopTvAutoMapPolling();
    }
    final selectedCandidate = _selectedTvAutoMapCandidate;
    if (selectedCandidate != null &&
        _tvAutoMapNameController.text.trim().isEmpty) {
      _tvAutoMapNameController.text = selectedCandidate.displayName;
    }
  }

  Future<void> _stopTvAutoMap(BuildContext context) async {
    if (_tvAutoMapStopping || !_tvAutoMapRunning) return;
    setState(() => _tvAutoMapStopping = true);
    try {
      final api = context.read<ApiClient>();
      await api.fullStateAutoMapStop(
        hubId: widget.hubId,
        requestId: _tvAutoMapRequestId,
        mapType: 'tv',
      );
      if (!mounted) return;
      setState(() {
        _tvAutoMapRunning = false;
        _tvAutoMapStatus = 'cancelled';
      });
      _stopTvAutoMapPolling();
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _tvAutoMapError = 'Không dùng được auto mapping TV: $e';
      });
    } finally {
      if (mounted) setState(() => _tvAutoMapStopping = false);
    }
  }

  Future<void> _createFromTvAutoMappedPreset(BuildContext context) async {
    if (_creatingTvAutoMappedDevice) return;
    final presetId = _selectedTvAutoMapPresetId;
    if (presetId == null || presetId.isEmpty) return;

    final api = context.read<ApiClient>();
    final devicesState = context.read<DevicesState>();
    final selectedCandidate = _selectedTvAutoMapCandidate;
    final fallbackName = selectedCandidate?.displayName ?? 'TV';
    final customName = _tvAutoMapNameController.text.trim();
    final deviceName = customName.isEmpty ? fallbackName : customName;

    setState(() => _creatingTvAutoMappedDevice = true);
    try {
      final deviceId =
          '${widget.hubId}_${DateTime.now().millisecondsSinceEpoch}';
      final device = await api.createDeviceFromPreset(
        hubId: widget.hubId,
        deviceId: deviceId,
        presetId: presetId,
        type: DeviceType.tv,
        name: deviceName,
      );
      devicesState.upsertDevice(device);
      if (!context.mounted) return;
      _openControl(context, device);
    } catch (e) {
      if (!context.mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Không thể tạo thiết bị TV từ auto mapping: $e'),
        ),
      );
    } finally {
      if (mounted) {
        setState(() => _creatingTvAutoMappedDevice = false);
      }
    }
  }

  Future<void> _createFromPreset(BuildContext context, Preset preset) async {
    final api = context.read<ApiClient>();
    final devicesState = context.read<DevicesState>();
    final name = await _askDeviceName(context, preset.name);
    if (name == null) return;
    try {
      final deviceId =
          '${widget.hubId}_${DateTime.now().millisecondsSinceEpoch}';
      final device = await api.createDeviceFromPreset(
        hubId: widget.hubId,
        deviceId: deviceId,
        presetId: preset.presetId,
        type: preset.type,
        name: name,
      );
      devicesState.upsertDevice(device);
      if (!context.mounted) return;
      _openControl(context, device);
    } catch (e) {
      if (!context.mounted) return;
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text('Không thể tạo thiết bị: $e')));
    }
  }

  Future<void> _createCustom(BuildContext context) async {
    if (_creatingCustom) return;
    final name = _customNameController.text.trim();
    if (name.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Vui lòng nhập tên thiết bị.')),
      );
      return;
    }
    final devicesState = context.read<DevicesState>();
    final deviceId = '${widget.hubId}_${DateTime.now().millisecondsSinceEpoch}';
    final device = Device(
      deviceId: deviceId,
      name: name,
      type: _selectedCustomType,
      hubId: widget.hubId,
      presetId: null,
      origin: DeviceOrigin.custom,
      commands: const {},
    );
    devicesState.upsertDevice(device);
    _customNameController.clear();
    setState(() => _creatingCustom = true);
    if (!context.mounted) return;
    Navigator.of(context).push(
      MaterialPageRoute(builder: (_) => LearnCommandScreen(device: device)),
    );
    final api = context.read<ApiClient>();
    final logState = context.read<LogState>();
    Future<void>(() async {
      try {
        await api.createCustomDevice(
          hubId: widget.hubId,
          deviceId: deviceId,
          name: name,
          type: _selectedCustomType,
        );
      } catch (e) {
        logState.addError('Tạo device custom thất bại: $e');
      }
    }).whenComplete(() {
      if (!mounted) return;
      setState(() => _creatingCustom = false);
    });
  }

  Future<void> _loadFullStatePresets() async {
    setState(() {
      _loadingFullStatePresets = true;
      _fullStatePresetsError = null;
    });
    try {
      final api = context.read<ApiClient>();
      final allAc = await api.fetchPresets(DeviceType.ac);
      final filtered = allAc.where(_isFullStatePreset).toList();
      filtered.sort((a, b) => a.name.compareTo(b.name));

      String? selectedId = _selectedFullStatePresetId;
      if (filtered.isEmpty) {
        selectedId = null;
      } else if (selectedId == null ||
          !filtered.any((item) => item.presetId == selectedId)) {
        selectedId = filtered.first.presetId;
      }

      if (!mounted) return;
      setState(() {
        _fullStatePresets = filtered;
        _selectedFullStatePresetId = selectedId;
        _loadingFullStatePresets = false;
      });

      if (selectedId != null) {
        await _loadFullStateCatalog(selectedId);
      }
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loadingFullStatePresets = false;
        _fullStatePresetsError = e.toString();
      });
    }
  }

  Future<void> _loadTvProtocolPresets() async {
    setState(() {
      _loadingTvProtocolPresets = true;
      _tvProtocolPresetsError = null;
    });
    try {
      final api = context.read<ApiClient>();
      final allTv = await api.fetchPresets(DeviceType.tv);
      allTv.sort((a, b) => a.name.compareTo(b.name));

      String? selectedId = _selectedTvProtocolPresetId;
      if (allTv.isEmpty) {
        selectedId = null;
      } else if (selectedId == null ||
          !allTv.any((item) => item.presetId == selectedId)) {
        selectedId = allTv.first.presetId;
      }

      if (!mounted) return;
      setState(() {
        _tvProtocolPresets = allTv;
        _selectedTvProtocolPresetId = selectedId;
        _loadingTvProtocolPresets = false;
      });

      if (selectedId != null) {
        await _loadTvPresetProtocolInfo(selectedId);
      }
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loadingTvProtocolPresets = false;
        _tvProtocolPresetsError = e.toString();
      });
    }
  }

  Future<void> _selectFullStatePreset(String presetId) async {
    if (_selectedFullStatePresetId == presetId) return;
    setState(() {
      _selectedFullStatePresetId = presetId;
      _fullStateCatalog = null;
      _fullStateCatalogError = null;
    });
    await _loadFullStateCatalog(presetId);
  }

  Future<void> _selectTvProtocolPreset(String presetId) async {
    if (_selectedTvProtocolPresetId == presetId) return;
    setState(() {
      _selectedTvProtocolPresetId = presetId;
      _tvPresetPrimaryProtocol = null;
      _tvPresetBits = null;
      _tvPresetProtocols = const [];
    });
    await _loadTvPresetProtocolInfo(presetId);
  }

  Future<void> _loadTvPresetProtocolInfo(String presetId) async {
    setState(() {
      _loadingTvPresetProtocolInfo = true;
      _tvPresetPrimaryProtocol = null;
      _tvPresetBits = null;
      _tvPresetProtocols = const [];
    });
    try {
      final api = context.read<ApiClient>();
      final info = await api.fetchPresetProtocolMeta(presetId);
      if (!mounted) return;
      final protocolsRaw = info?['protocols'];
      final protocols = <String>[];
      if (protocolsRaw is List) {
        for (final item in protocolsRaw) {
          final token = item.toString().trim().toUpperCase();
          if (token.isNotEmpty && !protocols.contains(token)) {
            protocols.add(token);
          }
        }
      }
      setState(() {
        _loadingTvPresetProtocolInfo = false;
        _tvPresetPrimaryProtocol = (info?['primaryProtocol'] ?? '')
            .toString()
            .trim()
            .toUpperCase();
        _tvPresetBits = _parseOptionalInt(info?['bits']);
        _tvPresetProtocols = protocols;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _loadingTvPresetProtocolInfo = false;
      });
    }
  }

  Future<void> _loadFullStateCatalog(String presetId) async {
    setState(() {
      _loadingFullStateCatalog = true;
      _fullStateCatalogError = null;
    });
    try {
      final api = context.read<ApiClient>();
      final keys = await api.fetchPresetCommandKeys(presetId);
      final catalog = AcStateCatalog.fromKeys(keys.toSet());
      if (catalog == null) {
        if (!mounted) return;
        setState(() {
          _loadingFullStateCatalog = false;
          _fullStateCatalog = null;
          _fullStateCatalogError =
              'Preset không có đủ command full-state hợp lệ.';
        });
        return;
      }
      final normalized = catalog.normalize(
        mode: catalog.preferredMode,
        temp: catalog.preferredTempForMode(catalog.preferredMode),
        fan: catalog.preferredFanForMode(catalog.preferredMode),
      );
      if (!mounted) return;
      setState(() {
        _fullStateCatalog = catalog;
        _selectedFullStateMode = normalized.mode;
        _selectedFullStateTemp = normalized.temp;
        _selectedFullStateFan = normalized.fan;
        _loadingFullStateCatalog = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _loadingFullStateCatalog = false;
        _fullStateCatalogError = e.toString();
      });
    }
  }

  Preset? get _currentFullStatePreset {
    final selected = _selectedFullStatePresetId;
    if (selected == null || selected.isEmpty) return null;
    for (final preset in _fullStatePresets) {
      if (preset.presetId == selected) return preset;
    }
    return null;
  }

  Preset? get _currentTvProtocolPreset {
    final selected = _selectedTvProtocolPresetId;
    if (selected == null || selected.isEmpty) return null;
    for (final preset in _tvProtocolPresets) {
      if (preset.presetId == selected) return preset;
    }
    return null;
  }

  bool _isFullStatePreset(Preset preset) {
    final text = [
      preset.name,
      preset.model ?? '',
      preset.layoutVersion ?? '',
    ].join(' ').toLowerCase();
    return text.contains('full_state') ||
        text.contains('full state') ||
        text.contains('fullstate');
  }

  void _applyFullStateSelection(
    AcStateCatalog catalog, {
    String? mode,
    int? temp,
    String? fan,
  }) {
    final normalized = catalog.normalize(
      mode: mode ?? _selectedFullStateMode,
      temp: temp ?? _selectedFullStateTemp,
      fan: fan ?? _selectedFullStateFan,
    );
    setState(() {
      _selectedFullStateMode = normalized.mode;
      _selectedFullStateTemp = normalized.temp;
      _selectedFullStateFan = normalized.fan;
    });
  }

  int? _neighborTemp(List<int> temps, int? current, {required bool next}) {
    if (temps.isEmpty) return null;
    if (current == null) return temps.first;
    final sorted = [...temps]..sort();
    final index = sorted.indexOf(current);
    if (index < 0) return sorted.first;
    final target = next ? index + 1 : index - 1;
    if (target < 0 || target >= sorted.length) return null;
    return sorted[target];
  }

  String _modeLabel(String mode) {
    return acModeLabel(mode);
  }

  String _fanLabel(String? fan) {
    return acFanLabel(fan);
  }

  String _fullStateSummary() {
    final parts = <String>[_modeLabel(_selectedFullStateMode)];
    if (_selectedFullStateTemp != null) {
      parts.add('${_selectedFullStateTemp}C');
    }
    if (_selectedFullStateFan != null && _selectedFullStateFan!.isNotEmpty) {
      parts.add(_fanLabel(_selectedFullStateFan));
    }
    return parts.join(' - ');
  }

  Future<void> _createFromSelectedFullStatePreset(BuildContext context) async {
    if (_creatingFullState) return;
    final preset = _currentFullStatePreset;
    if (preset == null) return;

    setState(() => _creatingFullState = true);
    try {
      await _createFromPreset(context, preset);
    } finally {
      if (mounted) {
        setState(() => _creatingFullState = false);
      }
    }
  }

  Future<void> _createFromSelectedTvProtocolPreset(BuildContext context) async {
    if (_creatingTvProtocolPreset) return;
    final preset = _currentTvProtocolPreset;
    if (preset == null) return;

    setState(() => _creatingTvProtocolPreset = true);
    try {
      await _createFromPreset(context, preset);
    } finally {
      if (mounted) {
        setState(() => _creatingTvProtocolPreset = false);
      }
    }
  }

  Future<String?> _askDeviceName(
    BuildContext context,
    String defaultName,
  ) async {
    final controller = TextEditingController(text: defaultName);
    return showDialog<String>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Tên thiết bị'),
        content: TextField(controller: controller),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Huy'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, controller.text.trim()),
            child: const Text('Tạo'),
          ),
        ],
      ),
    );
  }

  void _openControl(BuildContext context, Device device) {
    switch (device.type) {
      case DeviceType.fan:
        Navigator.of(context).push(
          MaterialPageRoute(builder: (_) => ControlFanScreen(device: device)),
        );
        break;
      case DeviceType.ac:
        Navigator.of(context).push(
          MaterialPageRoute(builder: (_) => ControlAcScreen(device: device)),
        );
        break;
      case DeviceType.tv:
        Navigator.of(context).push(
          MaterialPageRoute(builder: (_) => ControlTvScreen(device: device)),
        );
        break;
    }
  }

  String _typeLabel(DeviceType type) {
    switch (type) {
      case DeviceType.fan:
        return 'Quạt';
      case DeviceType.ac:
        return 'Điều hòa';
      case DeviceType.tv:
        return 'TV';
    }
  }
}

class _TypeSelector extends StatelessWidget {
  final DeviceType selected;
  final ValueChanged<DeviceType> onChanged;

  const _TypeSelector({required this.selected, required this.onChanged});

  @override
  Widget build(BuildContext context) {
    return SegmentedButton<DeviceType>(
      segments: const [
        ButtonSegment(
          value: DeviceType.fan,
          label: Text('Quạt'),
          icon: Icon(Icons.air),
        ),
        ButtonSegment(
          value: DeviceType.ac,
          label: Text('AC'),
          icon: Icon(Icons.ac_unit),
        ),
        ButtonSegment(
          value: DeviceType.tv,
          label: Text('TV'),
          icon: Icon(Icons.tv),
        ),
      ],
      selected: <DeviceType>{selected},
      onSelectionChanged: (values) {
        if (values.isNotEmpty) onChanged(values.first);
      },
    );
  }
}
