package com.skillsim.tracking

import java.util.UUID

/**
 * A single spray stroke: everything the app measured from spray-on to spray-off.
 *
 * All positions are in millimetres on the sheet plane.
 * All timestamps are elapsedRealtimeNanos.
 */
data class Stroke(
    val id: UUID = UUID.randomUUID(),
    val sessionId: UUID,
    /** Camera-frame observations, one per analysed frame while spraying. */
    val frames: List<StrokeFrame>,
    /** Raw IMU samples captured during the stroke at sensor rate. */
    val imuSamples: List<ImuSample>,
    /** Spray-on intervals as [startNs, endNs] pairs (elapsedRealtimeNanos). */
    val sprayIntervals: List<LongRange>,
    val quality: TrackingQuality,
    val timestampNs: Long,
)

/**
 * Per-camera-frame snapshot of the nozzle pose, derived from ArUco detection
 * + mount offset.
 */
data class StrokeFrame(
    val timestampNs: Long,
    /** Nozzle position projected onto the sheet plane, mm from sheet origin (top-left). */
    val nozzleX: Float,
    val nozzleY: Float,
    /** Perpendicular distance from nozzle tip to sheet plane, mm. */
    val distance: Float,
    /** Angle of the nozzle axis relative to the sheet normal, in the sagittal plane (°). */
    val pitch: Float,
    /** Angle of the nozzle axis relative to the sheet normal, in the transverse plane (°). */
    val yaw: Float,
    val markersVisible: Int,
    val reprojectionErrorPx: Float,
    /** Instantaneous speed, mm/s, estimated from position delta. */
    val speedMmPerS: Float,
)

/**
 * Single IMU sample (gyroscope + accelerometer in sensor frame, plus game-rotation vector).
 */
data class ImuSample(
    val timestampNs: Long,
    val gyroX: Float, val gyroY: Float, val gyroZ: Float,   // rad/s
    val accelX: Float, val accelY: Float, val accelZ: Float, // m/s²
    val rotVecW: Float, val rotVecX: Float,                  // game rotation vector
    val rotVecY: Float, val rotVecZ: Float,
)

/**
 * Summary of tracking reliability for a stroke.
 */
data class TrackingQuality(
    /** 0.0 (worst) – 1.0 (best) overall quality score. */
    val score: Float,
    val avgMarkersVisible: Float,
    val avgReprojectionErrorPx: Float,
    val avgFrameRateFps: Float,
    val imuCameraOrientationAgreement: Float, // 0–1; 1 = perfect agreement
    val wetCaptureDelaySeconds: Float,
    /** If false, the stroke is excluded from model updates and diagnostics. */
    val passes: Boolean,
)
