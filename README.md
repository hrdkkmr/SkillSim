# SkillSim

**Low-cost, phone-based practice engine for motion-intensive ITI trades.**
First trade: spray painting.

---

## The Problem

India trains hundreds of thousands of ITI students in trades like spray painting, welding, and plastering — trades where quality depends on precise, repeatable physical motion. But motion-based practice is hard to teach: a supervisor can watch and correct, but only one student at a time, only while they are present, and only for the motions they can see. Students get limited objective feedback on *why* their coverage was patchy or their bead was uneven.

Professional motion-capture rigs cost lakhs. Augmented reality headsets are fragile. And none of them work in a workshop with no Wi-Fi and no one to maintain them.

**SkillSim turns an ordinary Android phone and a cheap trigger sprayer into a full practice station.**

---

## How It Works

A trainee clamps the phone to a trigger sprayer (rear camera facing the paper). The target is a sheet of kraft paper printed with fiducial markers around the border, with a target band in the centre.

The trainee loads the sprayer with **plain water** and practises on the paper. The phone:

1. **Tracks the spray stroke** — distance to the paper, spray angle, speed, path straightness, and steadiness — using computer vision (ArUco markers + `solvePnP`) fused with the phone's gyroscope.
2. **Photographs the wet pattern** after each stroke. Wet kraft paper turns visibly darker, so the photo is a near-free **coverage proxy**: a 2D picture of where the water landed, normalised against a dry baseline.
3. **Learns** how the trainee's motion relates to their coverage pattern, using an on-device ridge regression model that adapts to the sprayer in use.
4. When the same error repeats, runs **constraint probes**: short rounds that hold one variable (speed / angle / distance) steady using a screen pacing bar, haptic feedback, or an audio tone. This isolates the most likely contributing cause and reports it with a confidence level (e.g., *"Speed is the most likely cause of patchy coverage — 78%"*).
5. Selects **targeted drills** using a Thompson-sampling bandit over (drill × cue type), rewarded by real improvement on the next free stroke.
6. Tracks each sub-skill with an uncertainty-aware mastery estimate and runs a **transfer test** on unpractised conditions.

Everything runs **on-device and offline**. No server. No Wi-Fi. No cloud.

---

## Wording Policy

Diagnosis language in the app always reads as *likely cause*, never *proven cause*. The wet pattern is a *coverage proxy*, not a paint-quality measurement. No accuracy number is ever shown unless it was directly measured.

---

## Tech Stack

| Layer | Technology |
|---|---|
| App | Kotlin · Jetpack Compose · single-activity |
| Camera | CameraX (Preview · ImageAnalysis · ImageCapture) |
| Vision | OpenCV for Android 4.8+ (`objdetect` ArUco, `solvePnP`) |
| IMU | `SensorManager` — gyroscope, accelerometer, game rotation vector |
| Storage | Room (SQLite) · `kotlinx.serialization` (JSON export) |
| Voice cues | Android `TextToSpeech` — English + Hindi |
| Models | Ridge regression, Thompson sampling (plain Kotlin; TFLite only if data supports it) |
| Min SDK | 29 (Android 10) |
| Analysis | Python — numpy · pandas · scikit-learn · matplotlib · opencv-python |

---

## Repository Layout

```
SkillSim/
├── app/
│   └── src/main/java/com/skillsim/
│       ├── capture/       # CameraX setup, mic spray detection
│       ├── tracking/      # ArUco detection, solvePnP, IMU fusion, Stroke
│       ├── coverage/      # Dry baseline, wet capture, rectification, metrics
│       ├── features/      # Per-stroke feature extraction
│       ├── model/         # Ridge regression, sprayer calibration, quality gating
│       ├── probes/        # Constraint-probe engine, stopping rule
│       ├── profile/       # Sub-skill posteriors, session history
│       ├── drills/        # Drill library, Thompson-sampling bandit
│       ├── ui/            # Compose screens, navigation
│       └── data/          # Room entities, DAOs, export logic
├── tools/
│   └── make_marker_sheet.py   # Generates printable PDF + sheet_layout.json
├── analysis/
│   ├── motion_vs_coverage.py  # Cross-validated R² of motion→coverage
│   ├── measurement_accuracy.py # App readings vs manual ground truth
│   └── probe_analysis.py      # Per-probe effect sizes, stopping-rule stats
└── docs/
    └── architecture.md        # Module diagram and design decisions
```

---

## Physical Setup

### Marker Sheet

Print `tools/make_marker_sheet.py` output at **100 % scale** (no "fit to page"). The script produces:
- An A4 or A3 PDF with **ArUco DICT_4X4_50 markers** (≥ 12) around the border at exact physical dimensions.
- `app/src/main/assets/sheet_layout.json` — the app reads this to know each marker's real-world position.

Pose estimation works from **any single visible marker** at spraying distance (15–30 cm), so the trainee does not need to frame the whole sheet.

### Sprayer Mount

Any clamp that holds the phone steady with the rear camera roughly aligned to the nozzle. SkillSim includes a one-time **mount calibration** screen: hold the sprayer at a printed reference distance and angle; the app records the fixed camera-to-nozzle offset.

---

## Getting Started (Development)

```bash
# Clone
git clone <repo-url>
cd SkillSim

# Generate the marker sheet PDF
cd tools
pip install -r requirements.txt
python make_marker_sheet.py --size A4 --out ../app/src/main/assets/

# Open the Android project in Android Studio Hedgehog or newer
# and run on an iQOO 16 (or any Android 10+ device) over adb

# Analysis (after collecting data exports)
cd analysis
pip install -r requirements.txt
python motion_vs_coverage.py --data exports/
```

---

## Phases

| Phase | Milestone |
|---|---|
| **0** (Round 1) | Repo structure · README · marker-sheet generator · architecture doc |
| 1 | Camera preview · marker detection · pose · IMU fusion · spray detection · stroke logging · export |
| 2 | Coverage capture · wet mask · metrics · unit tests |
| 3 | Features · motion-to-coverage model · sprayer calibration · quality gating · analysis scripts |
| 4 | Constraint probes · stopping rule · skill profile · drill bandit · transfer test |
| 5 | Progress & Instructor screens · Hindi strings + voice · performance pass · demo mode |

---

## Research Context

The drill-selection strategy (Thompson sampling over drill × cue-type combinations, rewarded by within-session metric improvement) draws on the bandit-based motor-practice literature, including Schmidt & Lee (2019) *Motor Learning and Performance* and recent work on adaptive practice scheduling. SkillSim applies these ideas to low-resource vocational training; it does not claim original theoretical contributions.

---

## Licence

MIT. See `LICENSE`.

---

## Team

Built for the **iQOO Builders Cup — Smart Education track**.
