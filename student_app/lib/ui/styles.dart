import 'package:flutter/material.dart';

// Central design tokens and helpers.
class AppColors {
  static const primary = Color(0xFF3F51B5); // Indigo base
  static const primaryDark = Color(0xFF2C387E);
  static const background = Color(0xFFF5F6FA);
  static const surface = Colors.white;
  static const errorBg = Color(0xFFFFEBEE);
  static const errorBorder = Color(0xFFEF5350);
  static const success = Color(0xFF2E7D32);
  static const warning = Color(0xFFFFA000);
}

class AppSpacing {
  static const xs = 4.0;
  static const sm = 8.0;
  static const md = 16.0;
  static const lg = 24.0;
  static const xl = 32.0;
}

class AppTextStyles {
  static const title = TextStyle(fontSize: 20, fontWeight: FontWeight.w600);
  static const subtitle = TextStyle(fontSize: 16, fontWeight: FontWeight.w500);
  static const body = TextStyle(fontSize: 14, height: 1.35);
  static const caption = TextStyle(fontSize: 12, color: Colors.black54);
}

CardThemeData buildCardTheme() => const CardThemeData(
      elevation: 2,
      margin: EdgeInsets.symmetric(
          vertical: AppSpacing.sm, horizontal: AppSpacing.md),
      shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.all(Radius.circular(10))),
    );

ButtonStyle primaryButtonStyle(BuildContext context) =>
    ElevatedButton.styleFrom(
      minimumSize: const Size.fromHeight(48),
      backgroundColor: AppColors.primary,
      foregroundColor: Colors.white,
      textStyle: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
    );

ButtonStyle secondaryButtonStyle(BuildContext context) =>
    OutlinedButton.styleFrom(
      minimumSize: const Size.fromHeight(44),
      foregroundColor: AppColors.primary,
      side: const BorderSide(color: AppColors.primary),
      textStyle: const TextStyle(fontSize: 14, fontWeight: FontWeight.w500),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
    );

class ErrorBanner extends StatelessWidget {
  final String message;
  const ErrorBanner(this.message, {super.key});
  @override
  Widget build(BuildContext context) => Container(
        width: double.infinity,
        padding: const EdgeInsets.all(AppSpacing.sm),
        decoration: BoxDecoration(
          color: AppColors.errorBg,
          border: Border.all(color: AppColors.errorBorder),
          borderRadius: BorderRadius.circular(8),
        ),
        child: Text(message,
            style: const TextStyle(color: AppColors.errorBorder, fontSize: 12)),
      );
}

class SectionTitle extends StatelessWidget {
  final String text;
  final IconData icon;
  const SectionTitle(this.text, {super.key, this.icon = Icons.info_outline});
  @override
  Widget build(BuildContext context) => Row(
        children: [
          Icon(icon, color: AppColors.primary, size: 18),
          const SizedBox(width: AppSpacing.sm),
          Text(text,
              style: AppTextStyles.subtitle
                  .copyWith(color: AppColors.primaryDark)),
        ],
      );
}
