import 'package:flutter/material.dart';

import 'mini_panel.dart';

class AppScaffold extends StatelessWidget {
  final String title;
  final Widget body;
  final List<Widget>? actions;
  final PreferredSizeWidget? bottom;
  final Widget? floatingActionButton;
  final FloatingActionButtonLocation? floatingActionButtonLocation;
  final bool showMiniPanel;

  const AppScaffold({
    super.key,
    required this.title,
    required this.body,
    this.actions,
    this.bottom,
    this.floatingActionButton,
    this.floatingActionButtonLocation,
    this.showMiniPanel = true,
  });

  @override
  Widget build(BuildContext context) {
    final bottomPadding = showMiniPanel ? 72.0 : 0.0;
    return Scaffold(
      appBar: AppBar(
        title: Text(title),
        actions: actions,
        bottom: bottom,
      ),
      floatingActionButton: floatingActionButton,
      floatingActionButtonLocation: floatingActionButtonLocation,
      body: Stack(
        children: [
          Padding(
            padding: EdgeInsets.only(bottom: bottomPadding),
            child: body,
          ),
          if (showMiniPanel)
            const Align(
              alignment: Alignment.bottomCenter,
              child: MiniPanel(),
            ),
        ],
      ),
    );
  }
}
