# 📁 JunctionIQ — Project Structure

```
JunctionIQ/
│
├── main.py                        # Master orchestrator — runs all 4 roads simultaneously
│
├── core/
│   ├── detector.py                # YOLOv8 vehicle detection engine
│   ├── tracker.py                 # DeepSORT individual vehicle tracking
│   ├── optical_flow.py            # Lucas-Kanade speed measurement
│   ├── physics_engine.py          # LWR traffic flow model (queue simulation)
│   └── signal_controller.py      # AI signal decision engine
│
├── utils/
│   ├── vehicle_weights.py         # Weight config: bus=2x, truck=3x, bike=0.5x
│   ├── emergency_detector.py      # Emergency vehicle override logic
│   └── logger.py                  # Logs all signal decisions with timestamps
│
├── dashboard/
│   ├── dashboard.py               # 4-road live display (OpenCV)
│   └── stats_overlay.py           # Queue graphs, speed meters, timers
│
├── config/
│   └── settings.py                # All tunable constants (min/max green time, thresholds)
│
├── videos/
│   ├── road1.mp4                  # North road feed
│   ├── road2.mp4                  # East road feed
│   ├── road3.mp4                  # South road feed
│   └── road4.mp4                  # West road feed
│
├── data/
│   └── session_log.csv            # Runtime data: timestamps, queue sizes, green times
│
├── docs/
│   ├── structure.md               # ← THIS FILE
│   ├── workflow.md                # Step-by-step data flow
│   ├── plan.md                    # Build plan with timeline
│   └── architecture.md            # System architecture deep dive
│
└── requirements.txt               # All Python dependencies
```

---

## 📦 File Responsibilities

| File | What It Does |
|------|--------------|
| `main.py` | Starts 4 video threads, ties all modules, runs the main loop |
| `detector.py` | Runs YOLOv8 on each frame, returns vehicle list with types & positions |
| `tracker.py` | Assigns unique IDs to each vehicle, tracks across frames |
| `optical_flow.py` | Measures pixel movement speed → converts to vehicle speed (km/h) |
| `physics_engine.py` | Maintains virtual queue per road using arrival/departure rates |
| `signal_controller.py` | Reads queue states, calculates priority scores, decides GREEN road |
| `vehicle_weights.py` | Defines how much each vehicle type contributes to congestion score |
| `emergency_detector.py` | If large vehicle + high speed detected → triggers override GREEN |
| `dashboard.py` | Renders 4 video windows with signal overlays, queue counts, timers |
| `settings.py` | Central config: MIN_GREEN=10s, MAX_GREEN=60s, SATURATION_FLOW=1800 |

---

## 🔧 Requirements

```txt
ultralytics>=8.0.0
opencv-python>=4.8.0
numpy>=1.24.0
deep-sort-realtime>=1.3.2
torch>=2.0.0
```

Install all:
```bash
pip install ultralytics opencv-python numpy deep-sort-realtime torch
```
