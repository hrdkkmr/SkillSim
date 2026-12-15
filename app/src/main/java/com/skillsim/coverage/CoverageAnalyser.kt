package com.skillsim.coverage

import android.graphics.Bitmap

/**
 * Computes all coverage metrics from a rectified wet image and dry baseline.
 *
 * All processing uses OpenCV (Lab colour space, adaptive thresholding,
 * morphological cleanup, connected-components analysis).
 *
 * No Android dependencies in the metric computation itself — the Bitmap
 * conversion wrapper is in a separate file so algorithms can be unit-tested
 * on the JVM with synthetic images.
 *
 * Full implementation in Phase 2.
 */
class CoverageAnalyser {
    // TODO Phase 2: analyse(dryBaseline, wetImage, targetBandRectPx)
    // TODO Phase 2: unit tests with synthetic band images in src/test/
}
