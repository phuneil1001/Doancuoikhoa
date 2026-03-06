import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../models/device.dart';
import '../services/api_client.dart';
import '../widgets/app_scaffold.dart';

class VoiceMappingScreen extends StatefulWidget {
  const VoiceMappingScreen({super.key, required this.device});

  final Device device;

  @override
  State<VoiceMappingScreen> createState() => _VoiceMappingScreenState();
}

class _VoiceMappingScreenState extends State<VoiceMappingScreen> {
  bool _loading = true;
  bool _saving = false;
  List<String> _candidates = const [];
  String? _voiceOnKey;
  String? _voiceOffKey;

  @override
  void initState() {
    super.initState();
    _load();
  }

  String? _pickPreferredCandidate(
    List<String> candidates, {
    required bool voiceOn,
    String? exclude,
  }) {
    if (candidates.isEmpty) return null;
    final excluded = exclude?.trim().toLowerCase() ?? '';
    final preferred = voiceOn
        ? const ['power_on', 'turn_on', 'on', 'power']
        : const ['power_off', 'turn_off', 'off', 'power'];
    for (final key in preferred) {
      for (final candidate in candidates) {
        if (candidate.toLowerCase() != key) continue;
        if (excluded.isNotEmpty && candidate.toLowerCase() == excluded) {
          continue;
        }
        return candidate;
      }
    }

    for (final candidate in candidates) {
      if (excluded.isNotEmpty && candidate.toLowerCase() == excluded) continue;
      return candidate;
    }
    return null;
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final api = context.read<ApiClient>();
      final candidates = await api.fetchVoiceCandidates(widget.device.deviceId);
      final map = await api.fetchVoiceMap(widget.device.hubId);
      var selectedOn = map?['voiceOnCommandKey']?.toString();
      var selectedOff = map?['voiceOffCommandKey']?.toString();

      final ordered = <String>[...candidates];
      if (selectedOn != null &&
          selectedOn.isNotEmpty &&
          !ordered.contains(selectedOn)) {
        ordered.add(selectedOn);
      }
      if (selectedOff != null &&
          selectedOff.isNotEmpty &&
          !ordered.contains(selectedOff)) {
        ordered.add(selectedOff);
      }
      if (selectedOn != null && !ordered.contains(selectedOn)) {
        selectedOn = null;
      }
      if (selectedOff != null && !ordered.contains(selectedOff)) {
        selectedOff = null;
      }

      selectedOn ??= _pickPreferredCandidate(ordered, voiceOn: true);
      selectedOff ??= _pickPreferredCandidate(
        ordered,
        voiceOn: false,
        exclude: selectedOn,
      );

      if (!mounted) return;
      setState(() {
        _candidates = ordered;
        _voiceOnKey = selectedOn;
        _voiceOffKey = selectedOff;
      });
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text('Không thể tải dữ liệu: $e')));
    } finally {
      if (mounted) {
        setState(() => _loading = false);
      }
    }
  }

  Future<void> _save() async {
    if (_voiceOnKey == null || _voiceOffKey == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Vui lòng chọn đủ 2 lệnh bật/tắt điều hòa.'),
        ),
      );
      return;
    }

    setState(() => _saving = true);
    try {
      final api = context.read<ApiClient>();
      final response = await api.saveVoiceMap(
        deviceId: widget.device.deviceId,
        voiceOnCommandKey: _voiceOnKey!,
        voiceOffCommandKey: _voiceOffKey!,
      );
      final hubId = (response['hubId'] ?? widget.device.hubId).toString();
      final requestId = (response['requestId'] ?? '').toString();
      if (requestId.isEmpty) {
        throw Exception('Thiếu requestId từ server');
      }

      const timeout = Duration(seconds: 20);
      const pollEvery = Duration(seconds: 1);
      final started = DateTime.now();
      Map<String, dynamic>? ack;
      while (DateTime.now().difference(started) < timeout) {
        ack = await api.fetchAckByRequest(
          deviceId: hubId,
          requestId: requestId,
        );
        if (ack != null) {
          break;
        }
        await Future<void>.delayed(pollEvery);
      }

      if (!mounted) return;
      if (ack == null) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text(
              'Đã gửi cấu hình, chưa nhận ACK từ hub. Hãy thử lại sau.',
            ),
          ),
        );
        return;
      }

      final ok = ack['ok'] == true;
      if (ok) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Lưu voice mapping thành công.')),
        );
      } else {
        final error = ack['error']?.toString();
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Hub từ chối mapping: ${error ?? 'Unknown error'}'),
          ),
        );
      }
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text('Lưu voice mapping thất bại: $e')));
    } finally {
      if (mounted) {
        setState(() => _saving = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return AppScaffold(
      title: 'Voice mapping',
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Text(
            widget.device.name,
            style: Theme.of(context).textTheme.titleLarge,
          ),
          const SizedBox(height: 6),
          const Text(
            'Map 2 câu lệnh voice "bật điều hòa" và "tắt điều hòa" '
            'tới command đã học (raw/protocol) để ESP32 lưu flash và dùng được khi offline.',
          ),
          const SizedBox(height: 16),
          if (_loading)
            const Center(
              child: Padding(
                padding: EdgeInsets.all(16),
                child: CircularProgressIndicator(),
              ),
            )
          else ...[
            if (_candidates.isEmpty)
              const Card(
                child: Padding(
                  padding: EdgeInsets.all(16),
                  child: Text(
                    'Chưa có lệnh raw/protocol để map. Hãy vào màn hình học lệnh trước.',
                  ),
                ),
              )
            else ...[
              DropdownButtonFormField<String>(
                initialValue: _voiceOnKey,
                decoration: const InputDecoration(
                  labelText: 'Voice: bật điều hòa',
                ),
                items: _candidates
                    .map(
                      (key) => DropdownMenuItem<String>(
                        value: key,
                        child: Text(key),
                      ),
                    )
                    .toList(),
                onChanged: _saving
                    ? null
                    : (value) => setState(() => _voiceOnKey = value),
              ),
              const SizedBox(height: 12),
              DropdownButtonFormField<String>(
                initialValue: _voiceOffKey,
                decoration: const InputDecoration(
                  labelText: 'Voice: tắt điều hòa',
                ),
                items: _candidates
                    .map(
                      (key) => DropdownMenuItem<String>(
                        value: key,
                        child: Text(key),
                      ),
                    )
                    .toList(),
                onChanged: _saving
                    ? null
                    : (value) => setState(() => _voiceOffKey = value),
              ),
              const SizedBox(height: 16),
              FilledButton.icon(
                onPressed: _saving ? null : _save,
                icon: _saving
                    ? const SizedBox(
                        width: 16,
                        height: 16,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(Icons.save),
                label: Text(_saving ? 'Đang lưu...' : 'Lưu mapping'),
              ),
            ],
            const SizedBox(height: 8),
            TextButton.icon(
              onPressed: _saving ? null : _load,
              icon: const Icon(Icons.refresh),
              label: const Text('Tải lại'),
            ),
          ],
        ],
      ),
    );
  }
}
