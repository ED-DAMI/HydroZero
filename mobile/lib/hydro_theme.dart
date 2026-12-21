import 'package:material_ui/material_ui.dart';

abstract final class HydroColors {
  static const deepNavy = Color(0xFF0A2E3A);
  static const oceanTeal = Color(0xFF0D7C8F);
  static const aquaBlue = Color(0xFF75BFD3);
  static const softAqua = Color(0xFFE2F1F6);
  static const coral = Color(0xFFE87862);
  static const mintTeal = Color(0xFF72D5B5);
  static const white = Color(0xFFFFFFFF);
  static const inkMuted = Color(0xFF587681);
}

abstract final class HydroTheme {
  static ThemeData light() {
    final scheme = ColorScheme.fromSeed(
      seedColor: HydroColors.oceanTeal,
      brightness: Brightness.light,
      primary: HydroColors.oceanTeal,
      onPrimary: HydroColors.white,
      secondary: HydroColors.aquaBlue,
      onSecondary: HydroColors.deepNavy,
      surface: HydroColors.white,
      error: HydroColors.coral,
    );
    return ThemeData(
      useMaterial3: true,
      colorScheme: scheme,
      scaffoldBackgroundColor: HydroColors.softAqua,
      appBarTheme: const AppBarTheme(
        backgroundColor: HydroColors.softAqua,
        foregroundColor: HydroColors.deepNavy,
        centerTitle: false,
        elevation: 0,
        scrolledUnderElevation: 0,
      ),
      cardTheme: CardThemeData(
        color: HydroColors.white,
        elevation: 1,
        shadowColor: HydroColors.deepNavy.withValues(alpha: 0.07),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(22)),
        margin: EdgeInsets.zero,
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: HydroColors.white,
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(16),
          borderSide: const BorderSide(color: HydroColors.aquaBlue),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(16),
          borderSide: const BorderSide(color: HydroColors.softAqua),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(16),
          borderSide: const BorderSide(color: HydroColors.oceanTeal, width: 2),
        ),
        contentPadding: const EdgeInsets.symmetric(
          horizontal: 16,
          vertical: 14,
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          minimumSize: const Size(48, 52),
          backgroundColor: HydroColors.oceanTeal,
          foregroundColor: HydroColors.white,
          textStyle: const TextStyle(fontWeight: FontWeight.w700, fontSize: 16),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(18),
          ),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          minimumSize: const Size(48, 50),
          foregroundColor: HydroColors.deepNavy,
          side: const BorderSide(color: HydroColors.oceanTeal),
          textStyle: const TextStyle(fontWeight: FontWeight.w600, fontSize: 15),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(18),
          ),
        ),
      ),
      navigationBarTheme: NavigationBarThemeData(
        backgroundColor: HydroColors.white,
        indicatorColor: HydroColors.softAqua,
        labelTextStyle: WidgetStateProperty.resolveWith((states) {
          final selected = states.contains(WidgetState.selected);
          return TextStyle(
            color: selected ? HydroColors.oceanTeal : HydroColors.inkMuted,
            fontWeight: selected ? FontWeight.w700 : FontWeight.w500,
            fontSize: 12,
          );
        }),
      ),
      textTheme: const TextTheme(
        headlineMedium: TextStyle(
          color: HydroColors.deepNavy,
          fontWeight: FontWeight.w800,
          letterSpacing: -0.7,
        ),
        headlineSmall: TextStyle(
          color: HydroColors.deepNavy,
          fontWeight: FontWeight.w700,
        ),
        titleLarge: TextStyle(
          color: HydroColors.deepNavy,
          fontWeight: FontWeight.w700,
        ),
        titleMedium: TextStyle(
          color: HydroColors.deepNavy,
          fontWeight: FontWeight.w600,
        ),
        bodyLarge: TextStyle(color: HydroColors.deepNavy, height: 1.4),
        bodyMedium: TextStyle(color: HydroColors.deepNavy, height: 1.35),
        bodySmall: TextStyle(color: HydroColors.inkMuted, height: 1.35),
      ),
      splashFactory: InkRipple.splashFactory,
    );
  }
}
