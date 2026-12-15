package com.skillsim.model

/**
 * On-device ridge regression: predicts a single coverage metric from stroke features.
 *
 * Plain Kotlin, no Android dependencies — unit-testable on the JVM.
 *
 * Uses incremental updates (Sherman-Morrison formula for rank-1 updates) so the
 * model stays current without storing all past strokes.
 *
 * Full implementation in Phase 3.
 */
class RidgeRegression(
    val nFeatures: Int,
    val lambda: Double = 1.0,
) {
    // TODO Phase 3: implement fit(), predict(), incrementalUpdate(), featureContributions()

    fun predict(features: DoubleArray): Double {
        require(features.size == nFeatures)
        return 0.0 // placeholder
    }

    /** Returns the absolute contribution of each feature to the latest prediction. */
    fun featureContributions(features: DoubleArray): DoubleArray {
        return DoubleArray(nFeatures) { 0.0 } // placeholder
    }
}
