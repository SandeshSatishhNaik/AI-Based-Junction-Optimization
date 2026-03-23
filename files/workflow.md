# 🔄 JunctionIQ — Complete Workflow

## Overview

The system runs as a **fully autonomous closed-loop pipeline**. Zero manual inputs at any stage. Data flows from raw video pixels all the way to a signal decision and feeds back into itself.

```
VIDEO FEED → DETECT → TRACK → MEASURE SPEED → PHYSICS → AI DECISION → SIGNAL STATE → (feeds back)
```

---

## Stage 1 — Video Input (4 Parallel Threads)

```
road1.mp4 ──┐
road2.mp4 ──┤──→ Each road runs in its own thread
road3.mp4 ──┤    simultaneously at 30fps
road4.mp4 ──┘
```

- Each road is an independent thread
- All 4 feeds are processed in parallel
- Every 3 frames: detection runs (saves CPU)
- Every frame: tracking and flow updates

**Input:** Raw MP4 video frames (BGR pixel arrays)
**Output:** Individual frames ready for processing

---

## Stage 2 — YOLOv8 Vehicle Detection

```
Raw Frame (960x540 pixels)
        │
        ▼
   YOLOv8n Model
        │
        ▼
┌───────────────────────────────────────┐
│  Detections:                          │
│  [{class: "car",    bbox: [x1,y1,x2,y2], conf: 0.91}]  │
│  [{class: "bus",    bbox: [...],       conf: 0.87}]  │
│  [{class: "motorcycle", bbox: [...],   conf: 0.83}]  │
└───────────────────────────────────────┘
```

- Classes detected: car(2), motorcycle(3), bus(5), truck(7)
- Only vehicle classes are kept — people/other objects ignored
- Confidence threshold: 0.5 (filters weak detections)

**Input:** Single video frame
**Output:** List of bounding boxes + vehicle types

---

## Stage 3 — DeepSORT Vehicle Tracking

```
Frame N detections:         Frame N+1 detections:
Car at (120, 340)      →    Car at (122, 341)   = Vehicle #001
Bus at (80,  360)      →    Bus at (80,  360)   = Vehicle #002
Bike at (260, 320)     →    Bike at (275, 318)  = Vehicle #003
```

- Each vehicle gets a **persistent unique ID** across frames
- ID is maintained even if briefly occluded
- Calculates displacement between frames per vehicle

**Key Output Per Vehicle:**
```python
{
  "id": 7,
  "class": "car",
  "position": (340, 422),
  "displacement": 2.1,      # pixels moved since last frame
  "is_stationary": True     # displacement < 3px threshold
}
```

**Input:** YOLO detections from current frame
**Output:** Tracked vehicle objects with unique IDs and motion state

---

## Stage 4 — Optical Flow Speed Measurement

```
Frame N (grayscale) + Frame N+1 (grayscale)
              │
              ▼
   Lucas-Kanade Optical Flow
              │
              ▼
   Flow vectors for every pixel
              │
              ▼
   Mask with YOLO bounding boxes
              │
              ▼
   Average flow magnitude per vehicle zone
              │
              ▼
   Convert pixels/frame → km/h
```

- Optical flow runs on the FULL frame
- Masked to vehicle bounding box regions only
- Magnitude of flow vector = speed of that region
- Pixel/frame → km/h via calibration factor

**Key Output:**
```python
{
  "road": "Road1",
  "avg_speed_kmh": 3.2,       # near-zero = congested
  "zone_speeds": {
    "stopline": 0.4,           # vehicles queued at red
    "approach": 22.1           # vehicles freely moving in
  }
}
```

**Input:** Two consecutive grayscale frames
**Output:** Speed measurements per road zone

---

## Stage 5 — Physics Engine (The Core Brain)

This is the stage that solves the simulation problem. The video doesn't control the queue — the Physics Engine does.

```
Every second, for each road:

New_Queue = Old_Queue + (Arrival_Rate × dt) - (Departure_Rate × dt)

Where:
  Arrival_Rate  = vehicles detected by YOLO per second (REAL DATA)
  Departure_Rate = 0           if signal is RED
                 = 0.5 veh/s   if signal is GREEN (from saturation flow)
  dt            = time elapsed since last update (seconds)
```

### Queue State Transitions

```
SIGNAL = RED                    SIGNAL = GREEN
────────────────                ────────────────────
Queue grows every second        Queue shrinks every second
Departure rate = 0              Departure rate = 1800 veh/hr ÷ 3600
Queue = Q + arrivals            Queue = Q + arrivals - departures
```

### Vehicle Weight Scoring

```python
WEIGHTS = {
    "car":        1.0,
    "motorcycle": 0.5,   # bikes take less space
    "bus":        2.0,   # bus blocks more space
    "truck":      3.0    # truck = heaviest impact
}

Weighted_Queue = Σ (vehicle_count[type] × WEIGHT[type])
```

**Input:** YOLO counts + current signal state
**Output:** Weighted virtual queue per road (updates every second)

---

## Stage 6 — AI Signal Controller

```
Every cycle reads all 4 road queue states:

Road 1: Queue=14, Wait=10s, Weighted=16.2
Road 2: Queue=28, Wait=45s, Weighted=34.5  ← HIGHEST
Road 3: Queue=8,  Wait=45s, Weighted=9.6
Road 4: Queue=3,  Wait=45s, Weighted=2.4

Priority Score = Weighted_Queue × Wait_Time × Urgency_Factor

Road 1: 16.2 × 10 × 1.0 = 162
Road 2: 34.5 × 45 × 1.2 = 1863.0  ← GREEN NEXT
Road 3: 9.6  × 45 × 1.0 = 432
Road 4: 2.4  × 45 × 0.8 = 86.4
```

### Green Time Calculation

```python
# Proportional to queue size, clamped between min and max
green_time = MIN_GREEN + int((queue / max_queue) × (MAX_GREEN - MIN_GREEN))

# MIN_GREEN = 10 seconds
# MAX_GREEN = 60 seconds
```

### Emergency Override

```python
# If a high-speed large vehicle detected on any RED road:
if vehicle.class in ["bus", "truck"] and vehicle.speed > 40:
    EMERGENCY_OVERRIDE = True
    force_green(vehicle.road)
    display("⚠️ EMERGENCY VEHICLE OVERRIDE")
```

**Input:** Queue states from Physics Engine
**Output:** Signal decision (which road gets GREEN + for how long)

---

## Stage 7 — Feedback Loop (Closes The Loop)

```
Signal Decision (GREEN: Road2, Duration: 32s)
          │
          ▼
Physics Engine receives the decision
          │
          ├── Road2: set departure_rate = 0.5 veh/s → queue STARTS SHRINKING
          │
          ├── Road1: set departure_rate = 0   → queue STARTS BUILDING
          ├── Road3: set departure_rate = 0   → queue STARTS BUILDING
          └── Road4: set departure_rate = 0   → queue STARTS BUILDING
          │
          ▼
Next YOLO frame arrives → updates arrival rates
          │
          ▼
Physics Engine recalculates all queues
          │
          ▼
Signal Controller re-evaluates priorities
          │
          ▼
If Road2 queue drops to 0 before timer ends → switch early
If Road3 hits critical threshold → switch after Road2 done
```

**This is the closed feedback loop. The signal decision changes the physics state, which changes the next signal decision. Fully autonomous.**

---

## Complete Data Flow Summary

```
┌─────────────────────────────────────────────────────────┐
│                   JUNCTIONIQ PIPELINE                    │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  [Video Feeds × 4]                                      │
│       ↓                                                 │
│  [YOLOv8] → vehicle type + bbox                         │
│       ↓                                                 │
│  [DeepSORT] → unique ID + stationary/moving state       │
│       ↓                                                 │
│  [Optical Flow] → speed per road zone                   │
│       ↓                                                 │
│  [Physics Engine] → virtual queue per road              │
│       ↓                                                 │
│  [Signal Controller] → GREEN/RED decision               │
│       ↓                                                 │
│  [Dashboard] → live 4-road display                      │
│       ↓                                                 │
│  [Feedback] → back to Physics Engine ←──────────────┐  │
│                                                      │  │
│  (Signal state changes departure rate → queue        │  │
│   changes → new signal decision → loops back)   ─────┘  │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

---

## Key Numbers (Real Traffic Engineering Standards)

| Parameter | Value | Source |
|-----------|-------|--------|
| Saturation flow rate | 1800 veh/hr | Highway Capacity Manual |
| Departure rate (GREEN) | 0.5 veh/sec | 1800 ÷ 3600 |
| Min green time | 10 seconds | IRC:SP:41 India |
| Max green time | 60 seconds | IRC:SP:41 India |
| Stationary threshold | < 3 px/frame | Calibrated |
| Detection frequency | Every 3 frames | Performance balance |
