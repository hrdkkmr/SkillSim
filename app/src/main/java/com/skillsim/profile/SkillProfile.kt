package com.skillsim.profile

import com.skillsim.drills.SubSkill
import java.util.UUID

/**
 * Per-trainee skill profile: mastery estimates for each sub-skill.
 *
 * Each sub-skill is modelled as a Beta posterior (for binomial success/failure)
 * or a Gaussian posterior (for continuous improvement metrics).  Both are stored
 * as (alpha, beta) for Beta, or (mean, variance) for Gaussian.
 *
 * Full Room persistence and update logic in Phase 4.
 */
data class SkillProfile(
    val traineeId: UUID,
    val subSkillMastery: Map<SubSkill, MasteryEstimate>,
    val lastUpdatedMs: Long,
)

/**
 * Uncertainty-aware mastery estimate for one sub-skill.
 *
 * @param mean     Point estimate of mastery, [0, 1].
 * @param variance Posterior variance — high means we have seen few strokes.
 */
data class MasteryEstimate(
    val mean: Float,
    val variance: Float,
    val nObservations: Int,
)
