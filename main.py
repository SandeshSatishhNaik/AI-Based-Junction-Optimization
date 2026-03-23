import cv2
import time
from detector import detect_vehicles
from signal_logic import calculate_signal_times, get_active_signal

cap = cv2.VideoCapture("traffic.mp4")

frame_count = 0
counts = {"North": 0, "South": 0, "East": 0, "West": 0}
timings = {"North": 20, "South": 20, "East": 20, "West": 20}

SIGNAL_COLORS = {
    "green": (0, 255, 0),
    "red": (0, 0, 255),
    "yellow": (0, 255, 255)
}

print("🚦 JunctionIQ Starting...")

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        continue

    frame = cv2.resize(frame, (960, 540))

    # Run detection every 10 frames (for speed)
    if frame_count % 10 == 0:
        frame, counts = detect_vehicles(frame)
        timings = calculate_signal_times(counts)
        active = get_active_signal(timings)
    else:
        active = get_active_signal(timings)

    # ── Dashboard Overlay ──
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (280, 280), (20, 20, 20), -1)
    cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)

    cv2.putText(frame, "JunctionIQ - AI Signal Control",
                (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)

    y = 60
    for lane, count in counts.items():
        is_active = (lane == active)
        sig_color = SIGNAL_COLORS["green"] if is_active else SIGNAL_COLORS["red"]
        signal_text = "🟢 GREEN" if is_active else "🔴 RED"

        cv2.putText(frame, f"{lane}: {count} vehicles | {timings[lane]}s | {signal_text}",
                    (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.52, sig_color, 2)
        y += 40

    # Total count
    cv2.putText(frame, f"Total Vehicles: {sum(counts.values())}",
                (10, y + 10), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (200, 200, 200), 1)

    cv2.imshow("JunctionIQ - AI Traffic Management", frame)

    frame_count += 1
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
print("✅ Done.")