# SkillSim — Architecture

## Overview

SkillSim is a single-process Android application. All computation runs on-device; there is no network permission. The architecture is layered: Android platform code at the top, pure-Kotlin algorithm modules in the middle, Room persistence at the bottom. The pure-Kotlin modules have no Android imports and can be unit-tested on the JVM.

---

## Module diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                         UI layer (Compose)                          │
│  Onboarding · Setup · Practice · StrokeResult · ProbeSession        │
│  Drill · TransferTest · Progress · InstructorView · Debug           │
└───────────────────────────────┬─────────────────────────────────────┘
                                │  ViewModels (StateFlow)
        ┌───────────────────────┼──────────────────────┐
        ▼                       ▼                      ▼
┌───────────────┐   ┌───────────────────┐   ┌──────────────────────┐
│   capture/    │   │   probes/         │   │   profile/ drills/   │
│               │   │                   │   │                      │
│ CameraManager │   │ ProbeEngine       │   │ SkillProfile         │
│ MicDetector   │   │ StoppingRule      │   │ DrillBandit          │
│ StrokeSession │   │ ProbeResult       │   │ TransferTest         │
└───────┬───────┘   └────────┬──────────┘   └──────────────────────┘
        │                    │
        ▼                    │
┌───────────────┐            │
│  tracking/    │            │
│               │            │
│ ArucoDetector │            │
│ PoseEstimator │◄───────────┘ (reads Stroke objects)
│ ImuFusion     │
│ StrokeBuilder │
└───────┬───────┘
        │
        ▼
┌───────────────┐   ┌───────────────────┐
│  coverage/    │   │   features/       │
│               │   │                   │
│ BaselineCapture│  │ StrokeFeatures    │
│ WetCapture    │   │ FeatureExtractor  │
│ Rectifier     │   └─────────┬─────────┘
│ WetMask       │             │
│ CoverageMetrics│            │
└───────┬────────┘            │
        │                     ▼
        └──────────► ┌───────────────────┐
                     │     model/        │
                     │                   │
                     │ RidgeRegression   │
                     │ SprayerCalibrator │
                     │ QualityGate       │
                     │ FeatureContributions│
                     └────────┬──────────┘
                              │
                              ▼
                    ┌──────────────────────┐
                    │      data/           │
                    │                      │
                    │ Room DB              │
                    │  - StrokeEntity      │
                    │  - CoverageEntity    │
                    │  - ProfileEntity     │
                    │  - SessionEntity     │
                    │  - SprayerEntity     │
                    │ ExportManager        │
                    │ (ZIP: CSV+JSON+PNG)  │
                    └──────────────────────┘
```

---

## Data flow: one spray stroke

```
Physical world
     │
     ▼
┌──────────────────────────────────────────────────────────────────────┐
│ 1. CAPTURE                                                           │
│    CameraX ImageAnalysis → 30 fps YUV frames                        │
│    SensorManager → gyro+accel @ fastest rate (~400 Hz on iQOO 16)  │
│    AudioRecord → 44.1 kHz PCM, band energy → spray on/off flag      │
└──────────────────────────┬───────────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────────────┐
│ 2. TRACKING                                                          │
│    ArucoDetector.detectMarkers(frame) → visible marker corners       │
│    PoseEstimator.solvePnP(corners, layout) → camera pose (R, t)     │
│    + mount offset → nozzle pose                                      │
│    ImuFusion.update(gyro, pose) → smoothed orientation              │
│    StrokeBuilder.addFrame(pose, imu, sprayOn) → Stroke (in progress)│
└──────────────────────────┬───────────────────────────────────────────┘
                           │  stroke ends (spray off, or manual stop)
                           ▼
┌──────────────────────────────────────────────────────────────────────┐
│ 3. COVERAGE (async, guided by UI)                                    │
│    ImageCapture → dry baseline (once per session, re-used)          │
│    ImageCapture → wet photo (< 10 s after last spray event)         │
│    Rectifier.homography(markers) → top-down image @ fixed mm/px     │
│    WetMask.compute(dry, wet) → Lab ΔL* mask                         │
│    CoverageMetrics.measure(mask) → fraction, gaps, uniformity, etc. │
└──────────────────────────┬───────────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────────────┐
│ 4. FEATURES + QUALITY                                                │
│    FeatureExtractor.extract(stroke) → StrokeFeatures                │
│    QualityGate.score(stroke, coverage) → quality [0,1], pass/fail   │
└──────────────────────────┬───────────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────────────┐
│ 5. MODEL UPDATE + DIAGNOSIS                                          │
│    SprayerCalibrator.update(features, metrics)                      │
│    RidgeRegression.fit(features, metrics) → updated weights         │
│    FeatureContributions.compute() → top contributing variable       │
│    ProbeEngine.check(recentStrokes) → trigger probe? (3+ same error)│
└──────────────────────────┬───────────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────────────┐
│ 6. LOGGING + UI UPDATE                                               │
│    data/StrokeDao.insert(StrokeEntity)                              │
│    data/CoverageDao.insert(CoverageEntity)                          │
│    UI: StrokeResult screen ← metrics, top variable, quality verdict │
└──────────────────────────────────────────────────────────────────────┘
```

---

## Key interfaces

### `Stroke` (tracking/)
```kotlin
data class Stroke(
    val id: UUID,
    val sessionId: UUID,
    val frames: List<StrokeFrame>,       // per-camera-frame
    val imuSamples: List<ImuSample>,     // raw gyro+accel
    val sprayIntervals: List<LongRange>, // elapsedRealtimeNanos
    val quality: TrackingQuality,
    val timestamp: Long
)

data class StrokeFrame(
    val timestampNs: Long,
    val nozzlePosition: Vec2f,     // mm on the sheet plane
    val distance: Float,           // mm from nozzle to paper
    val pitch: Float,              // degrees from paper normal
    val yaw: Float,
    val markersVisible: Int,
    val reprojectionError: Float
)
```

### `CoverageResult` (coverage/)
```kotlin
data class CoverageResult(
    val strokeId: UUID,
    val rectifiedWetImage: Bitmap,     // stored to Room blob / file
    val wetMask: Bitmap,
    val fraction: Float,               // 0–1
    val gapCount: Int,
    val gapFraction: Float,
    val uniformityCV: Float,           // coeff of variation
    val edgeSharpness: Float,
    val captureDelaySeconds: Float,
    val qualityScore: Float
)
```

### `StrokeFeatures` (features/)
```kotlin
data class StrokeFeatures(
    val speedMean: Float,   val speedStd: Float,
    val speedThird1: Float, val speedThird2: Float, val speedThird3: Float,
    val distanceMean: Float, val distanceStd: Float,
    val pitchMean: Float,   val pitchDrift: Float, val pitchStd: Float,
    val yawMean: Float,     val yawDrift: Float,   val yawStd: Float,
    val straightness: Float,
    val jerk: Float,
    val steadiness: Float,
    val startSmoothness: Float, val stopSmoothness: Float,
    val overlapPrev: Float,
    val trackingQualitySummary: Float
)
```

---

## Probe flow

```
Error pattern detected (≥ 3 strokes, same dominant failure)
         │
         ▼
   Baseline phase (2–3 free strokes) ──► baseline error distribution
         │
         ▼
   Randomised probes:
   ┌──────────────┐  ┌───────────────┐  ┌───────────────────┐
   │ Speed probe  │  │  Angle probe  │  │  Distance probe   │
   │ pacing bar   │  │  haptic band  │  │  audio tone       │
   └──────┬───────┘  └───────┬───────┘  └─────────┬─────────┘
          │                  │                     │
          └──────────────────┴─────────────────────┘
                             │
                        after each round:
                   BayesianComparison.update(probe, improvement)
                   P(best probe) ≥ 0.8?  → stop → result
                   rounds ≥ max?         → stop → "cause uncertain"
                             │
                             ▼
                   Final free stroke (wash-out check)
                             │
                             ▼
                   ProbeResult: likely cause, confidence %, explanation
```

---

## Persistence schema (Room)

```
sessions        (id, traineeId, sprayerProfileId, startTs, endTs)
strokes         (id, sessionId, timestamp, featuresJson, qualityScore, excluded)
coverage        (strokeId, fraction, gapCount, gapFraction, uniformityCV,
                 edgeSharpness, captureDelayS, rectifiedImagePath)
probe_sessions  (id, sessionId, trigger, startTs, endTs, resultJson)
skill_profiles  (traineeId, subSkill, alpha, beta, updatedTs)
sprayer_profiles(id, name, mountOffsetJson, calibStrokes)
camera_intrinsics(deviceId, fx, fy, cx, cy, distCoeffsJson, source)
```

---

## Sensor alignment

Both `SensorEvent.timestamp` and `ImageProxy.imageInfo.timestamp` use `SystemClock.elapsedRealtimeNanos()` on Android 8+ (verified per AOSP source). The pipeline aligns them directly by timestamp. If the debug screen shows IMU–camera lag > 100 ms after accounting for frame latency (~33 ms at 30 fps), the OEM has broken the contract and we switch to interpolation.

---

## Threading model

| Thread | Work |
|---|---|
| `Dispatchers.Main` | Compose recomposition, ViewModel state |
| `CameraX executor` | Frame analysis callbacks |
| `Dispatchers.Default` | ArUco detection, solvePnP, IMU fusion per frame |
| `Dispatchers.IO` | Room writes, bitmap encode, ZIP export |
| `SensorManager` thread | IMU callbacks → lock-free ring buffer |

---

## Offline-only constraint

No `INTERNET` permission in the manifest. All models, data and assets are on-device. Export writes to `MediaStore` (Documents or Downloads) via the `ExportManager`, which does not require any network.
