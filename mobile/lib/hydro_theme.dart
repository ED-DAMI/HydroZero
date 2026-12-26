import 'package:material_ui/material_ui.dart';

abstract final class HydroColors {
  static const pearlWhite = Color(0xFFF7FCFF);
  static const iceBlue = Color(0xFFEAF7FC);
  static const crystalAqua = Color(0xFFD5EFFA);
  static const lagoonBlue = Color(0xFFB5E4F5);
  static const primaryBlue = Color(0xFF0088D4);
  static const cyanHighlight = Color(0xFF00BCE8);
  static const deepNavy = Color(0xFF09243D);
  static const oceanTeal = Color(0xFF0D9EAF);
  static const aquaBlue = Color(0xFF00BCE8);
  static const softAqua = Color(0xFFEAF7FC);
  static const coral = Color(0xFFE87862);
  static const mintTeal = Color(0xFF75C9B9);
  static const white = Color(0xFFF7FCFF);
  static const inkMuted = Color(0xFF536579);
}

abstract final class HydroTheme {
  static ThemeData light() {
    final scheme = ColorScheme.fromSeed(
      seedColor: HydroColors.primaryBlue,
      brightness: Brightness.light,
      primary: HydroColors.primaryBlue,
      onPrimary: HydroColors.white,
      secondary: HydroColors.lagoonBlue,
      onSecondary: HydroColors.deepNavy,
      surface: HydroColors.white,
      error: HydroColors.coral,
    );
    return ThemeData(
      useMaterial3: true,
      colorScheme: scheme,
      scaffoldBackgroundColor: HydroColors.iceBlue,
      appBarTheme: const AppBarTheme(
        backgroundColor: HydroColors.pearlWhite,
        foregroundColor: HydroColors.deepNavy,
        centerTitle: false,
        elevation: 0,
        scrolledUnderElevation: 0,
      ),
      cardTheme: CardThemeData(
        color: HydroColors.white.withValues(alpha: .88),
        elevation: 2,
        shadowColor: HydroColors.primaryBlue.withValues(alpha: 0.07),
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
          backgroundColor: HydroColors.primaryBlue,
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
        backgroundColor: HydroColors.white.withValues(alpha: .9),
        indicatorColor: HydroColors.crystalAqua,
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
