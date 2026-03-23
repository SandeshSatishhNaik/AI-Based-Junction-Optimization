from ultralytics import YOLO
import cv2

model = YOLO("yolov8n.pt")

VEHICLE_CLASSES = {
    2: "car",
    3: "motorcycle",
    5: "bus",
    7: "truck"
}

def detect_vehicles(frame):
    results = model(frame, verbose=False)[0]
    lanes = {"North": 0, "South": 0, "East": 0, "West": 0}

    h, w = frame.shape[:2]
    counts = {"North": 0, "South": 0, "East": 0, "West": 0}

    for box in results.boxes:
        cls = int(box.cls[0])
        if cls not in VEHICLE_CLASSES:
            continue

        x1, y1, x2, y2 = map(int, box.xyxy[0])
        cx = (x1 + x2) // 2
        cy = (y1 + y2) // 2

        # Divide frame into 4 zones
        if cy < h // 2 and cx > w // 4 and cx < 3 * w // 4:
            counts["North"] += 1
            color = (0, 255, 255)
        elif cy > h // 2 and cx > w // 4 and cx < 3 * w // 4:
            counts["South"] += 1
            color = (255, 165, 0)
        elif cx < w // 2:
            counts["East"] += 1
            color = (0, 255, 0)
        else:
            counts["West"] += 1
            color = (255, 0, 0)

        # Draw bounding box
        label = VEHICLE_CLASSES[cls]
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        cv2.putText(frame, label, (x1, y1 - 5),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

    return frame, counts