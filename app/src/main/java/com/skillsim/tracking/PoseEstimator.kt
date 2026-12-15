package com.skillsim.tracking

/**
 * Estimates camera pose from ArUco detections.
 *
 * Uses OpenCV solvePnP with IPPE (Infinitesimal Plane-based Pose Estimation)
 * for single-marker cases (planar target), falling back to iterative PnP
 * when multiple markers are visible.
 *
 * Sheet layout (marker world coordinates) is loaded from assets/sheet_layout.json.
 *
 * Full implementation in Phase 1.
 */
class PoseEstimator(
    /** Camera intrinsics matrix [fx, 0, cx; 0, fy, cy; 0, 0, 1] */
    val intrinsics: CameraIntrinsics,
    /** Fixed offset from camera optical centre to nozzle tip. */
    val mountOffset: MountOffset,
) {
    // TODO Phase 1: loadSheetLayout(), estimatePose(detectionResult)

    data class PoseResult(
        val rotationVec: FloatArray,       // Rodrigues rotation (3 × 1)
        val translationVec: FloatArray,    // mm, camera origin relative to sheet
        val reprojectionErrorPx: Float,
        val markersUsed: Int,
    )
}

data class CameraIntrinsics(
    val fx: Double, val fy: Double,
    val cx: Double, val cy: Double,
    val distCoeffs: DoubleArray,
    /** "lens_intrinsic_calibration" (from device) or "checkerboard" or "charuco" */
    val source: String,
)

data class MountOffset(
    /** Translation from camera origin to nozzle tip, in camera coordinates, mm. */
    val tx: Float, val ty: Float, val tz: Float,
    /** Rotation (Rodrigues) from camera frame to nozzle frame. */
    val rx: Float, val ry: Float, val rz: Float,
)
