import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'screens/login_screen.dart';
import 'services/api_client.dart';
import 'state/devices_state.dart';
import 'state/hubs_state.dart';
import 'state/log_state.dart';
import 'state/presets_state.dart';
import 'state/settings_state.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final prefs = await SharedPreferences.getInstance();
  runApp(SmartIrApp(prefs: prefs));
}

class SmartIrApp extends StatelessWidget {
  final SharedPreferences prefs;

  const SmartIrApp({super.key, required this.prefs});

  @override
  Widget build(BuildContext context) {
    return MultiProvider(
      providers: [
        ChangeNotifierProvider(create: (_) => LogState()),
        ChangeNotifierProvider(create: (_) => SettingsState(prefs)),
        ProxyProvider2<SettingsState, LogState, ApiClient>(
          update: (_, settings, logState, _) => ApiClient(settings, logState),
        ),
        ChangeNotifierProxyProvider<ApiClient, HubsState>(
          create: (_) => HubsState(),
          update: (_, api, state) {
            state ??= HubsState();
            state.updateApi(api);
            return state;
          },
        ),
        ChangeNotifierProxyProvider<ApiClient, DevicesState>(
          create: (_) => DevicesState(),
          update: (_, api, state) {
            state ??= DevicesState();
            state.updateApi(api);
            return state;
          },
        ),
        ChangeNotifierProxyProvider<ApiClient, PresetsState>(
          create: (_) => PresetsState(),
          update: (_, api, state) {
            state ??= PresetsState();
            state.updateApi(api);
            return state;
          },
        ),
      ],
      child: MaterialApp(
        title: 'Smart IR',
        theme: ThemeData(
          colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF2E7D32)),
          useMaterial3: true,
        ),
        home: const LoginScreen(),
      ),
    );
  }
}
