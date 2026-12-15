package com.skillsim.coverage

import android.graphics.Bitmap
import java.util.UUID

/**
 * Coverage measurement result for one stroke.
 *
 * All areas in mm² unless noted.  Quality note: these metrics are derived
 * from water-on-kraft-paper, a coverage *proxy*, not paint-quality validation.
 */
data class CoverageResult(
    val strokeId: UUID,
    /** Rectified top-down view of the sheet after spraying, at fixed mm/px. */
    val rectifiedWetImage: Bitmap?,
    /** Binary mask: true = wet pixel inside the target band. */
    val wetMask: Bitmap?,
    /** Fraction of target band that is wet. Range: 0–1. */
    val fraction: Float,
    /** Number of dry connected components (gaps) inside the target band. */
    val gapCount: Int,
    /** Fraction of target band that is dry (gaps). */
    val gapFraction: Float,
    /**
     * Uniformity: coefficient of variation of wetness along the stroke direction
     * (computed on column-wise mean wetness). Lower = more uniform.
     */
    val uniformityCV: Float,
    /** Higher = sharper edge between wet and dry regions. */
    val edgeSharpness: Float,
    /** Seconds since spray-off when wet photo was taken. Affects wetness fading. */
    val captureDelaySeconds: Float,
    /** 0–1 quality of this coverage measurement. */
    val qualityScore: Float,
    /** Pixels per mm in the rectified image. */
    val mmPerPx: Float,
)
