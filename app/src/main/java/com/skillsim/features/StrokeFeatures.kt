package com.skillsim.features

/**
 * Scalar features extracted from one [com.skillsim.tracking.Stroke].
 *
 * All features are dimensionless or carry explicit units in their names
 * (mm, deg, mm_s).  These are the inputs to the motion-to-coverage model.
 */
data class StrokeFeatures(
    // Speed (mm/s)
    val speedMean: Float,
    val speedStd: Float,
    /** Mean speed in the first third of the stroke. */
    val speedThird1: Float,
    /** Mean speed in the middle third. */
    val speedThird2: Float,
    /** Mean speed in the final third (often elevated — a common beginner habit). */
    val speedThird3: Float,

    // Distance to paper (mm)
    val distanceMean: Float,
    val distanceStd: Float,

    // Spray angle — pitch (°)
    val pitchMean: Float,
    /** Linear slope of pitch over the stroke duration (°/s). Positive = increasing. */
    val pitchDrift: Float,
    val pitchStd: Float,

    // Spray angle — yaw (°)
    val yawMean: Float,
    val yawDrift: Float,
    val yawStd: Float,

    /**
     * Path straightness: ratio of end-to-end displacement to total arc length.
     * 1.0 = perfectly straight.
     */
    val straightness: Float,

    /** Mean absolute jerk (rate of change of speed), mm/s³. */
    val jerk: Float,

    /** High-frequency gyroscope energy during spray-on. Lower = steadier hand. */
    val steadiness: Float,

    /** Smoothness of motion onset (low = jerky start). */
    val startSmoothness: Float,
    /** Smoothness of motion termination. */
    val stopSmoothness: Float,

    /**
     * Fraction of this stroke's bounding box that overlaps the previous stroke's
     * bounding box on the sheet.  -1 if there is no previous stroke.
     */
    val overlapPrev: Float,

    /** Summary of tracking quality [0, 1] for this stroke's frames. */
    val trackingQualitySummary: Float,
)
