# 🏗️ JunctionIQ — System Architecture

## Philosophy

> The video is a sensor. Not the brain.

Traditional traffic systems (and most student projects) use raw vehicle counts directly to make decisions. JunctionIQ separates the **perception layer** (what the camera sees) from the **intelligence layer** (what the system knows and decides).

This is exactly how production-grade systems like SCATS (Sydney), SCOOT (UK), and Miovision (Canada) work.

---

## High-Level Architecture

```
╔══════════════════════════════════════════════════════════════════════╗
║                        JUNCTIONIQ SYSTEM                             ║
╠════════════════╦═════════════════════╦════════════════════════════════╣
║  PERCEPTION    ║    INTELLIGENCE     ║         OUTPUT                 ║
║  LAYER         ║    LAYER            ║         LAYER                  ║
╠════════════════╬═════════════════════╬════════════════════════════════╣
║                ║                     ║                                ║
║  Video Feeds   ║  Physics Engine     ║  Signal Controller             ║
║  ↓             ║  (Queue Simulation) ║  (GREEN/RED Decision)          ║
║  YOLOv8        ║                     ║  ↓                             ║
║  (Detection)   ║  ← Arrival Rate     ║  Dashboard Display             ║
║  ↓             ║    from YOLO        ║  (4-Road Live View)            ║
║  DeepSORT      ║  ← Signal State     ║  ↓                             ║
║  (Tracking)    ║    from Controller  ║  Feedback to Physics           ║
║  ↓             ║                     ║  Engine                        ║
║  Optical Flow  ║  → Queue State      ║                                ║
║  (Speed)       ║    to Controller    ║                                ║
║                ║                     ║                                ║
╚════════════════╩═════════════════════╩════════════════════════════════╝
```

---

## Component Architecture

### 1. Perception Layer

#### 1.1 YOLOv8 Detection Engine
```
Input  : Raw video frame (BGR, 960×540)
Process: Neural network inference — YOLOv8n (nano, fastest)
Output : [{class, confidence, bbox(x1,y1,x2,y2)}, ...]

Runs every 3 frames to balance accuracy vs performance.
Only keeps vehicle classes: car(2), motorcycle(3), bus(5), truck(7)
```

#### 1.2 DeepSORT Tracker
```
Input  : YOLO detections + current frame
Process: Hungarian algorithm + Kalman filter
Output : [{id, class, position, displacement, is_stationary}, ...]

Assigns persistent unique IDs to each vehicle.
Tracks identity even through brief occlusions.
Classifies each vehicle as stationary (queued) or moving.
Stationary threshold: displacement < 3 pixels/frame
```

#### 1.3 Optical Flow Engine
```
Input  : Previous frame + current frame (grayscale)
Process: Farneback dense optical flow
Output : Speed (km/h) per road zone

Computes flow vectors for every pixel.
Masks to vehicle bounding box regions.
Converts pixel/frame magnitude to km/h via scale factor.
Differentiates approach zone vs stopline zone speeds.
```

---

### 2. Intelligence Layer

#### 2.1 Physics Engine — LWR Traffic Flow Model
```
Core Formula:
  dQ/dt = Arrival_Rate - Departure_Rate

Where:
  Arrival_Rate   = YOLO count / time_window        [vehicles/sec]
  Departure_Rate = 0                if RED          [vehicles/sec]
                 = Sat_Flow / 3600  if GREEN

  Sat_Flow = 1800 vehicles/hour (Highway Capacity Manual standard)
  → Departure_Rate(GREEN) = 0.5 vehicles/second

Queue is always clamped: max(0, Q)  [cannot go negative]
```

**State per road (updated every second):**
```python
class RoadState:
    queue: float           # virtual vehicle count
    arrival_rate: float    # from YOLO (real-time)
    departure_rate: float  # 0 if RED, 0.5 if GREEN
    signal: str            # "RED" or "GREEN"
    wait_time: float       # seconds since last GREEN
    weighted_queue: float  # queue × vehicle weight scores
```

#### 2.2 Vehicle Weight Scoring
```
Vehicle Type  Weight  Rationale
────────────  ──────  ──────────────────────────────────
motorcycle    0.5     Takes half a car's road space
car           1.0     Baseline unit
bus           2.0     Blocks 2 car-lengths, carries many
truck         3.0     Heaviest road impact

Weighted_Queue = Σ (count[type] × weight[type])

Example:
  3 motorcycles + 2 cars + 1 bus
  = (3×0.5) + (2×1.0) + (1×2.0)
  = 1.5 + 2.0 + 2.0 = 5.5 weighted units
  (vs naive count of 6)
```

#### 2.3 Signal Priority Controller
```
Priority Score Formula:
  P = Weighted_Queue × Wait_Time × Urgency_Multiplier

Where:
  Urgency_Multiplier = 1.0 (normal)
                     = 1.5 (queue > 30 vehicles)
                     = 2.0 (wait_time > 120 seconds)

Decision: Road with highest P gets GREEN next.

Green Duration:
  T_green = MIN_GREEN + floor((Q / MAX_QUEUE) × (MAX_GREEN - MIN_GREEN))
  Clamped: [10s, 60s]

Early cutoff:
  If queue drops to 0 before timer ends → switch immediately
  (prevents giving green time to empty road)
```

#### 2.4 Emergency Override
```
Trigger Conditions:
  1. Vehicle class IN [bus, truck]
  2. Vehicle speed > 40 km/h (from Optical Flow)
  3. Vehicle is on a RED road

Action:
  → Immediately terminate current GREEN
  → Force GREEN on emergency vehicle's road
  → Duration: 20 seconds fixed
  → Resume normal priority queue after

Display: ⚠️ EMERGENCY VEHICLE OVERRIDE — ROAD [X]
```

---

### 3. Output Layer

#### 3.1 Dashboard Display
```
Layout: 2×2 grid (one cell per road)
Each cell shows:
  - Live video feed with bounding boxes
  - Signal state (🟢/🔴) prominently
  - Virtual queue count + trend arrow (↑/↓)
  - Real-time vehicle speed (km/h)
  - Green timer countdown or wait time
  - Vehicle type breakdown (car/bike/bus count)

Bottom bar:
  - Total vehicles across all roads
  - Time saved vs fixed timer (running counter)
  - System efficiency % vs traditional signal
```

#### 3.2 Data Logger
```
Logs to session_log.csv every second:
  timestamp, road, signal_state, queue_size,
  arrival_rate, departure_rate, vehicle_count,
  avg_speed, green_time_assigned

Used for: post-demo analysis, showing judges hard data
```

---

## The Closed Feedback Loop

This is the core innovation. The signal decision is not one-way — it feeds back into the physics model.

```
╔═══════════════════════════════════════════════════════════╗
║                   CLOSED FEEDBACK LOOP                    ║
╠═══════════════════════════════════════════════════════════╣
║                                                           ║
║   ┌─────────────┐     detections    ┌──────────────────┐  ║
║   │  VIDEO FEED │ ─────────────────▶│  PHYSICS ENGINE  │  ║
║   │  (4 roads)  │                   │  (queue state)   │  ║
║   └─────────────┘                   └────────┬─────────┘  ║
║                                              │             ║
║                                        queue state        ║
║                                              │             ║
║                                              ▼             ║
║                                    ┌─────────────────┐    ║
║                                    │ SIGNAL CONTROLLER│   ║
║                                    │ (AI decision)    │   ║
║                                    └────────┬────────┘    ║
║                                             │              ║
║                              signal state   │              ║
║                              (GREEN/RED)    │              ║
║   ┌──────────────────────────────────────────────────┐    ║
║   │  FEEDBACK: signal state changes departure_rate   │    ║
║   │  GREEN road: departure_rate = 0.5  → queue drops │    ║
║   │  RED roads:  departure_rate = 0    → queue grows  │    ║
║   └──────────────────────────────────────────────────┘    ║
║                                                           ║
╚═══════════════════════════════════════════════════════════╝
```

**Why this matters:**
Without the feedback loop, the system is open-loop — video in, signal out, no connection between them. With the feedback loop, a GREEN decision on Road 1 immediately changes Road 1's physics state, which changes its priority score next cycle. The system is self-regulating.

---

## Technology Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Detection | YOLOv8n (Ultralytics) | Fast, accurate vehicle detection |
| Tracking | DeepSORT | Persistent vehicle identity across frames |
| Speed | OpenCV Optical Flow (Farneback) | Pixel-level speed measurement |
| Physics | Custom LWR implementation | Traffic flow queue simulation |
| Signal AI | Priority scoring algorithm | Dynamic green time allocation |
| Display | OpenCV imshow + numpy overlay | 4-road live dashboard |
| Runtime | Python 3.10, PyTorch | Core runtime |

---

## Performance Characteristics

| Metric | Value |
|--------|-------|
| Detection FPS | ~15 fps (every 3 frames at 30fps input) |
| Tracking latency | < 5ms per frame |
| Queue update rate | 1 Hz (every second) |
| Signal decision rate | Per-cycle (after each green completes) |
| Min green time | 10 seconds |
| Max green time | 60 seconds |
| Emergency response | Immediate (< 1 cycle) |

---

## Why This Architecture Beats Simple Approaches

| Approach | Problem | JunctionIQ Solution |
|----------|---------|---------------------|
| Raw count → signal | Video count doesn't change with signal | Physics engine simulates real queue dynamics |
| Fixed timers | Wastes green time on empty roads | Dynamic green based on actual queue size |
| Single camera | Can't see all roads simultaneously | 4 parallel threads, one per road |
| No feedback | Signal has no effect on "traffic state" | Closed loop: signal → departure rate → queue |
| Count only | Can't distinguish bike vs truck | Weighted scoring by vehicle type |
| No speed info | Can't tell if traffic is moving | Optical flow gives real speed per zone |

---

## Real-World Comparison

| System | Detection | Queue Model | Feedback Loop | Adaptive |
|--------|-----------|-------------|---------------|---------|
| Fixed Timer | None | None | None | ❌ |
| Simple Count | Basic | None | None | Partial |
| **JunctionIQ** | **YOLO+Track+Flow** | **LWR Physics** | **Full Loop** | **✅** |
| SCATS (Production) | Loop detectors | Webster model | Full loop | ✅ |
| SCOOT (Production) | Video+loops | Platoon model | Full loop | ✅ |

JunctionIQ implements the same fundamental architecture as production systems — using only a laptop camera and open-source AI.
