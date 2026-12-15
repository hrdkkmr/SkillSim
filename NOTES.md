# SkillSim — Decisions, Limitations and Measured Numbers

This file is a running log. Add an entry whenever a non-obvious decision is made or a measured number is available. Date entries.

---

## Architecture decisions

### 2026-12-15 — OpenCV delivery method

**Decision:** Use the official OpenCV Maven artifact (`org.opencv:opencv:4.11.0`) rather than the SDK zip + module import.

**Reason:** The Maven artifact has been available since OpenCV 4.9.0 and is the recommended approach for new projects. It avoids keeping a 60+ MB SDK folder in the repo and simplifies CI. The `objdetect` module (ArUco) is included. If the Maven artifact does not resolve at build time, fall back to the SDK module and document here.

**Verify:** `adb shell dumpsys package com.skillsim | grep versionName` after first successful build.

---

### 2026-12-15 — IMU–Camera timestamp alignment

**Decision:** Both `SensorEvent.timestamp` and CameraX `ImageProxy.imageInfo.timestamp` use `SystemClock.elapsedRealtimeNanos()` as their clock base on Android 8+ devices. We rely on this. We will verify at runtime by comparing the lag between the two streams: if the lag is implausibly large (> 100 ms after accounting for frame latency), log a warning and display it on the debug screen.

**Risk:** Some OEM firmware timestamps sensor events with a different clock. If we see drift, switch to `SensorManager.getLatestEventTimestamp` and interpolate.

---

### 2026-12-15 — Position tracking: camera-only, no IMU double integration

**Decision:** Nozzle *position* (projected onto the paper plane) comes exclusively from camera pose (`solvePnP`). The IMU is used only to smooth *orientation* between camera frames (complementary filter, not Kalman) and to compute jerk and steadiness signals.

**Reason:** Double-integrating a consumer accelerometer for position accumulates centimetres of error within seconds, even after removing gravity. At 15–30 cm working distance and frame rates of 30 fps, camera-derived position is far more reliable.

---

### 2026-12-15 — Spray detection: microphone primary, volume-key fallback

**Decision:** Use band-limited energy in the 4–12 kHz range with an adaptive per-session threshold to detect spray-on events. Provide a manual override via the volume-down key (hold = spraying) and an on-screen button, so the app works even if mic detection is unreliable in noisy workshops.

**Risk:** Compressor-based spray guns and workshop noise may overlap with the spray hiss band. The adaptive threshold and manual override mitigate this.

---

### 2026-12-15 — Coverage metric: Lab L-channel difference

**Decision:** Wet detection uses the L* channel of the CIELAB colour space, not raw intensity. L* is more perceptually uniform and less sensitive to small colour shifts in the kraft paper.

**Limitation:** Only valid under consistent lighting. Exposure lock during capture is required. If CameraX does not support Camera2 interop on the target device, fall back to exposure-bias compensation and document the accuracy impact here.

---

### 2026-12-15 — Model: ridge regression for Phase 3

**Decision:** Start with ridge regression (stroke features → coverage metrics). It is interpretable, fast to train on-device, and produces feature contributions without extra computation.

**Upgrade trigger:** If held-out R² for the primary coverage metric (coverage fraction) is below 0.6 after 30+ strokes, consider a small gradient-boosted tree or a two-layer MLP as a TFLite model.

---

### 2026-12-15 — Probe stopping rule: P(best) ≥ 0.8

**Decision:** Stop constraint probes when the posterior probability that the leading probe beats all others exceeds 0.8, estimated by a Dirichlet–Categorical Bayesian model over the per-probe improvement samples. Hard cap at 5 rounds per probe condition.

**Fallback:** If fewer than 2 strokes per condition are available when the cap is reached, report "cause still uncertain" with no confidence number.

---

### 2026-12-15 — Minimum SDK 29 (Android 10)

**Reason:** `ImageCapture.takePicture` with `OutputFileOptions` and reliable Camera2 interop for exposure lock are both solid from API 29. The iQOO 16 runs Android 15 (API 35), so this gives us wide coverage while keeping code simple.

---

## Known limitations (Phase 0)

- **Water fading:** wet kraft paper dries in 30–120 seconds depending on humidity and paper weight. The app records the elapsed time since spraying for every wet capture, but the model is not yet corrected for fade rate. We will measure the fade curve empirically in Phase 2.
- **Single-marker pose accuracy:** pose estimated from a single small marker at 30 cm can have a few millimetres of position error and ~1–2° of angle error. We will quantify this using the printed sheet in Phase 1.
- **No paint validation:** water on paper is a coverage *proxy*. The relationship between water-spray motion and actual paint coverage depends on paint viscosity, air pressure, fan width, and substrate — none of which are measured. The app never claims to predict paint quality.

---

## Measured performance numbers

*(Fill in after device testing in Phase 1 and beyond.)*

| Metric | Target | Measured | Date | Conditions |
|---|---|---|---|---|
| Camera pipeline latency (capture→pose) | < 50 ms | — | — | — |
| Pose frame rate | ≥ 25 fps | — | — | — |
| IMU sample rate | ≥ 400 Hz | — | — | — |
| Cold-start time | < 3 s | — | — | — |
| Session battery draw | < 15 %/hr | — | — | — |
| Peak RAM (practice screen) | < 300 MB | — | — | — |
| Coverage metric error vs. ground truth | < 5 % abs | — | — | — |
