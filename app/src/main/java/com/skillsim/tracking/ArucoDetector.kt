package com.skillsim.tracking

import org.opencv.aruco.DetectorParameters
import org.opencv.aruco.Dictionary
import org.opencv.core.Mat

/**
 * Wraps OpenCV's ArUco marker detection for each camera frame.
 *
 * Uses DICT_4X4_50 to match the printed sheet.  Processes YUV_420_888 frames
 * directly (the Y plane is grayscale and sufficient for detection).
 *
 * Full implementation in Phase 1.
 */
class ArucoDetector {
    // TODO Phase 1: initialise Dictionary and DetectorParameters from DICT_4X4_50
    // TODO Phase 1: fun detect(yuvFrame: ImageProxy): DetectionResult

    data class DetectionResult(
        val markerIds: IntArray,
        val corners: List<FloatArray>, // 4 corners × 2 coords per marker
        val timestampNs: Long,
    )
}
