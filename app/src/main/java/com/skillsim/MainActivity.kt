package com.skillsim

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import com.skillsim.ui.SkillSimApp
import com.skillsim.ui.theme.SkillSimTheme

/**
 * Single activity entry point. All navigation is handled by Compose NavHost inside [SkillSimApp].
 */
class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            SkillSimTheme {
                SkillSimApp()
            }
        }
    }
}
