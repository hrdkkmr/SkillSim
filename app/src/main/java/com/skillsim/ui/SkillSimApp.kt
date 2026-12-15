package com.skillsim.ui

import androidx.compose.runtime.Composable
import androidx.compose.ui.tooling.preview.Preview
import com.skillsim.ui.theme.SkillSimTheme

/**
 * Root composable. Navigation will be wired here in Phase 1.
 *
 * Screens (Phase 0 stubs):
 *  - Onboarding / permissions
 *  - Setup (trainee profile, sprayer profile, mount calibration, intrinsics, sheet check)
 *  - Practice (live camera + readouts)
 *  - Stroke result
 *  - Probe session
 *  - Drill
 *  - Transfer test
 *  - Progress
 *  - Instructor view
 *  - Debug / data export
 */
@Composable
fun SkillSimApp() {
    // TODO Phase 1: replace with NavHost
    PlaceholderScreen(text = "SkillSim — Phase 0 scaffold\nPhase 1 coming next.")
}

@Preview(showBackground = true)
@Composable
private fun Preview() {
    SkillSimTheme {
        SkillSimApp()
    }
}
