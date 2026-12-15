package com.skillsim.tracking

/**
 * Complementary filter that fuses camera-derived orientation with gyroscope integration
 * to produce a smooth orientation estimate between camera frames.
 *
 * Position comes from the camera only.  The IMU is NOT double-integrated for position
 * (see NOTES.md for rationale).
 *
 * Also computes jerk (rate of change of angular rate) and steadiness (high-frequency
 * gyroscope energy) for use as stroke features.
 *
 * Full implementation in Phase 1.
 */
class ImuFusion(
    /** Weight of the gyroscope in the complementary filter.  Typically 0.95–0.98. */
    val alpha: Float = 0.96f,
) {
    // TODO Phase 1: update(imuSample, cameraPose?), getOrientation(), getJerk(), getSteadiness()
}
