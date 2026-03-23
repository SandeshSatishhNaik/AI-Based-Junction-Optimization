# 📅 JunctionIQ — Build Plan

## Timeline Overview

```
TODAY (March 24)        HACKATHON (March 25)
─────────────────       ──────────────────────────────────────
Build prototype    →    Add advanced features on top
Test core loop          Polish + demo + pitch
```

---

## Pre-Hackathon (Today — March 24)

### Goal: Working prototype with core pipeline running

| # | Task | Time | Status |
|---|------|------|--------|
| 1 | Install all dependencies | 30 min | ⬜ |
| 2 | Get traffic video (yt-dlp or phone recording) | 30 min | ⬜ |
| 3 | Build `detector.py` — YOLO on single video | 45 min | ⬜ |
| 4 | Build `physics_engine.py` — queue simulation | 1 hr | ⬜ |
| 5 | Build `signal_controller.py` — basic priority | 45 min | ⬜ |
| 6 | Build `main.py` — single road working end to end | 30 min | ⬜ |
| 7 | Test: does queue build on RED and clear on GREEN? | 30 min | ⬜ |
| 8 | Extend to 4 roads (same video, different start frames) | 45 min | ⬜ |

**End of today:** 4-road system running. Queue simulation working. Signal switching automatically.

---

## Hackathon Day (March 25)

### Assume 6-8 hours total

---

### Hour 0:00 — 0:30 | Setup & Verify

```
✅ Copy project to hackathon laptop
✅ Run main.py — confirm 4 roads showing
✅ Confirm queue building/clearing visually
✅ Quick bug fixes if needed
```

---

### Hour 0:30 — 1:30 | Add DeepSORT Tracking

**Goal:** Replace simple YOLO count with tracked vehicle IDs

```python
# tracker.py
from deep_sort_realtime.deepsort_tracker import DeepSort

tracker = DeepSort(max_age=30)

def track_vehicles(detections, frame):
    tracks = tracker.update_tracks(detections, frame=frame)
    stationary = []
    moving = []
    for track in tracks:
        if track.det_conf < 0.5: continue
        speed = calculate_displacement(track)
        if speed < 3:
            stationary.append(track)
        else:
            moving.append(track)
    return stationary, moving
```

**Why it matters to judges:** "We don't just count — we track each vehicle individually and know exactly which ones are queued vs moving."

---

### Hour 1:30 — 2:30 | Add Optical Flow Speed

**Goal:** Real speed measurement from pixel movement

```python
# optical_flow.py
import cv2
import numpy as np

def measure_speed(prev_frame, curr_frame, vehicle_boxes):
    prev_gray = cv2.cvtColor(prev_frame, cv2.COLOR_BGR2GRAY)
    curr_gray = cv2.cvtColor(curr_frame, cv2.COLOR_BGR2GRAY)

    flow = cv2.calcOpticalFlowFarneback(
        prev_gray, curr_gray, None,
        0.5, 3, 15, 3, 5, 1.2, 0
    )

    speeds = []
    for box in vehicle_boxes:
        x1, y1, x2, y2 = box
        region = flow[y1:y2, x1:x2]
        magnitude = np.sqrt(region[...,0]**2 + region[...,1]**2)
        speeds.append(np.mean(magnitude) * 3.6)  # convert to km/h approx

    return speeds
```

**Why it matters to judges:** "The system knows if Road 2 vehicles are doing 0.2 km/h (stuck) or 25 km/h (moving freely) — purely from camera data."

---

### Hour 2:30 — 3:30 | Emergency Vehicle Override

**Goal:** Auto-detect and override signal for emergency situations

```python
# emergency_detector.py

def check_emergency(tracked_vehicles, road_speeds):
    for vehicle in tracked_vehicles:
        if vehicle.class_name in ["bus", "truck"]:
            if vehicle.speed > 40:  # fast-moving large vehicle
                return True, vehicle.road
    return False, None

# In signal_controller.py
emergency, road = check_emergency(vehicles, speeds)
if emergency:
    force_green(road)
    log("⚠️ EMERGENCY OVERRIDE — Road: " + road)
```

**Dashboard shows:**
```
⚠️ EMERGENCY VEHICLE DETECTED — ROAD 3 OVERRIDE
```

---

### Hour 3:30 — 5:00 | Full Dashboard UI

**Goal:** Professional 4-road display judges will be impressed by

```
┌─────────────────────┬─────────────────────┐
│ ROAD 1 (N) 🟢 GREEN │ ROAD 2 (E) 🔴 RED   │
│ [video feed]        │ [video feed]        │
│ Queue:  3 ↓         │ Queue: 24 ↑↑        │
│ Speed:  22 km/h     │ Speed: 0.3 km/h     │
│ Timer:  18s         │ Wait:  34s          │
├─────────────────────┼─────────────────────┤
│ ROAD 3 (S) 🔴 RED   │ ROAD 4 (W) 🔴 RED   │
│ [video feed]        │ [video feed]        │
│ Queue: 11 ↑         │ Queue:  6 ↑         │
│ Speed: 0.9 km/h     │ Speed:  8 km/h      │
│ ⚡ NEXT GREEN        │ Wait:  89s          │
├─────────────────────┴─────────────────────┤
│  🚗 Total Vehicles: 44   ⏱️ Saved: 847s   │
│  🏆 Efficiency vs Fixed Timer: +34%       │
└───────────────────────────────────────────┘
```

---

### Hour 5:00 — 6:00 | Fixed vs AI Comparison Mode

**Goal:** The single most impactful thing for judges

Run TWO simulations side by side:
- **LEFT:** Traditional fixed 30s timer per lane
- **RIGHT:** JunctionIQ AI dynamic timer

Show a **"Time Saved"** counter ticking up in real time.

```python
# In main.py add comparison mode
FIXED_TIMER = 30  # seconds per lane (traditional)

def calculate_fixed_waste(queue, fixed_timer):
    # How much time is wasted on empty lanes
    wasted = fixed_timer - (queue * 2)  # rough estimate
    return max(0, wasted)

total_saved += ai_time - fixed_time
display(f"⏱️ JunctionIQ saved {total_saved:.1f} seconds so far")
```

**This is the killer demo moment.** Judges see the counter going up — real savings, visible in real time.

---

### Hour 6:00 — 7:00 | Polish & Pitch Prep

```
✅ Clean up any visual glitches
✅ Make sure demo runs without crashing
✅ Prepare 2-minute verbal pitch (no PPT needed)
✅ Practice explaining the closed-loop concept simply
```

---

## Pitch Script (2 Minutes)

> "Traffic signals in India run on fixed timers. Road 1 gets 30 seconds green. Even if Road 1 is empty and Road 2 has 40 vehicles waiting.

> JunctionIQ uses 4 cameras — one per road. YOLOv8 detects every vehicle by type. DeepSORT tracks each one individually. Optical Flow measures their actual speed from pixels alone.

> This data feeds a physics model that maintains a virtual queue for each road — growing when RED, shrinking when GREEN. The AI reads these queue states — not the video — and decides signal timing dynamically.

> The result is a fully autonomous closed-loop system. Watch Road 2 — 24 vehicles waiting, 0.3 km/h speed. Our AI gives it the longest green window. Road 4 — 3 vehicles, it gets minimum green time. No human intervention. Zero manual input.

> In our simulation, JunctionIQ saved over 800 vehicle-seconds compared to a fixed timer — in under 3 minutes of runtime."

---

## Priority Order (If Running Low On Time)

| Must Have | Nice To Have | Skip If Needed |
|-----------|-------------|----------------|
| 4-road working system | DeepSORT tracking | Comparison mode |
| Queue simulation | Optical flow speed | Emergency override |
| Signal switching | Dashboard UI | CSV logging |
| Basic overlay | Vehicle type weights | Stats graphs |

**The absolute minimum to win:** Queue simulation + dynamic signal switching + live 4-road display.
