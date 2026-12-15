package com.skillsim.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

// High-contrast dark theme for visibility at arm's length and in workshop lighting.
private val DarkColorScheme = darkColorScheme(
    primary = Color(0xFF4FC3F7),          // bright blue
    onPrimary = Color(0xFF003547),
    primaryContainer = Color(0xFF004D65),
    secondary = Color(0xFFFFB74D),        // amber accent
    onSecondary = Color(0xFF3E2000),
    background = Color(0xFF121212),
    surface = Color(0xFF1E1E1E),
    onBackground = Color(0xFFEEEEEE),
    onSurface = Color(0xFFEEEEEE),
    error = Color(0xFFEF5350),
)

@Composable
fun SkillSimTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = DarkColorScheme,
        typography = Typography,
        content = content,
    )
}
