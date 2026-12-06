package com.westlake.ops.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

val OpsPurple = Color(0xFF6B5CE7)
val OpsPurpleDark = Color(0xFF5748D6)
val OpsPurpleLight = Color(0xFFEEEBFF)
val OpsBg = Color(0xFFF4F5FA)
val OpsInk = Color(0xFF1F2330)
val OpsMuted = Color(0xFF8A90A2)
val OpsBorder = Color(0xFFEEF0F6)
val OpsGreen = Color(0xFF3BAE82)
val OpsOrange = Color(0xFFE89B3C)
val OpsBlue = Color(0xFF4A90E2)
val OpsRed = Color(0xFFE05353)

private val LightColors = lightColorScheme(
    primary = OpsPurple,
    onPrimary = Color.White,
    primaryContainer = OpsPurpleLight,
    onPrimaryContainer = OpsInk,
    secondary = OpsPurpleDark,
    background = OpsBg,
    onBackground = OpsInk,
    surface = Color.White,
    onSurface = OpsInk,
    surfaceVariant = Color(0xFFF7F7FA),
    onSurfaceVariant = OpsMuted,
    outline = OpsBorder,
    error = OpsRed,
)

private val DarkColors = darkColorScheme(
    primary = Color(0xFFA99DF8),
    onPrimary = Color(0xFF1B1440),
    background = Color(0xFF14131A),
    onBackground = Color(0xFFF0EEF8),
    surface = Color(0xFF1E1C26),
    onSurface = Color(0xFFF0EEF8),
)

@Composable
fun OpsTheme(content: @Composable () -> Unit) {
    // 设计稿是浅色 + 紫色主题；Android 原生版先固定浅色，避免系统深色模式导致配色异常。
    MaterialTheme(
        colorScheme = LightColors,
        typography = Typography(),
        content = content,
    )
}
