package com.skillsim.probes

import com.skillsim.coverage.CoverageResult
import com.skillsim.features.StrokeFeatures
import com.skillsim.tracking.Stroke

/**
 * Decides when to trigger a constraint-probe session and runs the stopping rule.
 *
 * Trigger condition: the same dominant error appears in ≥ 3 of the most recent
 * quality-passing strokes.
 *
 * Full implementation in Phase 4.
 */
class ProbeEngine {
    // TODO Phase 4: implement shouldTrigger(), runProbeSession(), stoppingRule()

    fun shouldTrigger(recentStrokes: List<Pair<StrokeFeatures, CoverageResult>>): Boolean {
        return false // placeholder
    }
}

/**
 * Result of a completed probe session.
 *
 * @param likelyCause  Which variable was most effective: "speed", "angle", "distance",
 *                     or null if no probe won.
 * @param confidencePct Confidence in [0, 100]. Only present if [likelyCause] is non-null.
 * @param explanation  One-sentence plain-language explanation for display.
 */
data class ProbeResult(
    val likelyCause: String?,
    val confidencePct: Int?,
    val explanation: String,
)
