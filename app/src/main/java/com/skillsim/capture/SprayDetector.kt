package com.skillsim.capture

/**
 * Detects spray-on and spray-off events from the microphone.
 *
 * Strategy: compute band-limited energy in 4–12 kHz from short PCM windows.
 * Compare against an adaptive per-session threshold (rolling percentile of
 * quiet-period energy).
 *
 * Manual overrides:
 *   - Volume-down key held → spray on (registered in MainActivity)
 *   - On-screen button held → spray on
 *
 * Full implementation in Phase 1.
 */
class SprayDetector(
    /** Fraction above the quiet-energy baseline to trigger spray-on. */
    val thresholdMultiplier: Float = 3.0f,
) {
    // TODO Phase 1: AudioRecord setup, band-energy computation, adaptive threshold
    // TODO Phase 1: expose sprayStateFlow: StateFlow<Boolean>
}
