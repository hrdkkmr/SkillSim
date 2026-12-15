package com.skillsim.drills

/**
 * Thompson-sampling bandit over (drill × cue type) pairs.
 *
 * The reward is the improvement in the target coverage metric on the next
 * free stroke after the drill.
 *
 * This approach is informed by the bandit-based motor-practice literature
 * (see README for references). It is not an original theoretical contribution.
 *
 * Full implementation in Phase 4.
 */
class DrillBandit {
    // TODO Phase 4: implement select(), update(), reset()
}

enum class CueType {
    VISUAL_GUIDE,
    HAPTIC,
    AUDIO,
    DEMO_ANIMATION,
}

data class Drill(
    val id: String,
    val subSkill: SubSkill,
    val cueType: CueType,
    val titleResId: Int,
    val descriptionResId: Int,
)

enum class SubSkill {
    DISTANCE_CONTROL,
    ANGLE_CONTROL,
    SPEED_CONSISTENCY,
    OVERLAP,
    STEADINESS,
}
