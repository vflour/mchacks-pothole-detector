# importing necessary libraries
import cv2 as cv
import time
import os
from collections import defaultdict
import numpy as np


# Pothole tracker class
class PotholeTracker:
    def __init__(self, max_disappeared=5, distance_threshold=50):
        self.next_id = 0
        self.objects = {}  # id -> centroid
        self.disappeared = defaultdict(int)  # id -> frame count
        self.bboxes = {}  # id -> bounding box
        self.max_disappeared = max_disappeared
        self.distance_threshold = distance_threshold
        self.exited_potholes = []  # Store potholes that exited

    def register(self, centroid, bbox):
        """Register a new pothole with next available ID"""
        self.objects[self.next_id] = centroid
        self.bboxes[self.next_id] = bbox
        self.disappeared[self.next_id] = 0
        self.next_id += 1

    def deregister(self, object_id, frame_number, timestamp, exit_line_y):
        """Remove pothole and record exit information"""
        if object_id in self.bboxes:
            x, y, w, h = self.bboxes[object_id]
            centroid_x = x + w // 2

            # Check if exited at or past the exit line
            if y + h >= exit_line_y:
                exit_info = {
                    'id': int(object_id),
                    'x_coordinate': int(centroid_x),
                    'timestamp': float(timestamp),
                    'frame_number': int(frame_number)
                }
                self.exited_potholes.append(exit_info)
                print(
                    f"[EXIT] Pothole ID {object_id} exited at x={centroid_x}, frame={frame_number}, time={timestamp:.2f}s")

        del self.objects[object_id]
        del self.disappeared[object_id]
        del self.bboxes[object_id]

    def update(self, detections, frame_number, timestamp, exit_line_y):
        """Update tracked potholes with new detections"""
        if len(detections) == 0:
            for object_id in list(self.disappeared.keys()):
                self.disappeared[object_id] += 1
                if self.disappeared[object_id] > self.max_disappeared:
                    self.deregister(object_id, frame_number, timestamp, exit_line_y)
            return self.objects

        input_centroids = []
        input_bboxes = []
        for (x, y, w, h) in detections:
            cX = x + w // 2
            cY = y + h // 2
            input_centroids.append((cX, cY))
            input_bboxes.append((x, y, w, h))

        if len(self.objects) == 0:
            for i in range(len(input_centroids)):
                self.register(input_centroids[i], input_bboxes[i])
        else:
            object_ids = list(self.objects.keys())
            object_centroids = list(self.objects.values())

            D = np.zeros((len(object_centroids), len(input_centroids)))
            for i, obj_centroid in enumerate(object_centroids):
                for j, input_centroid in enumerate(input_centroids):
                    D[i, j] = np.linalg.norm(np.array(obj_centroid) - np.array(input_centroid))

            rows = D.min(axis=1).argsort()
            cols = D.argmin(axis=1)[rows]

            used_rows = set()
            used_cols = set()

            for (row, col) in zip(rows, cols):
                if row in used_rows or col in used_cols:
                    continue
                if D[row, col] > self.distance_threshold:
                    continue

                object_id = object_ids[row]
                self.objects[object_id] = input_centroids[col]
                self.bboxes[object_id] = input_bboxes[col]
                self.disappeared[object_id] = 0

                used_rows.add(row)
                used_cols.add(col)

            unused_rows = set(range(D.shape[0])) - used_rows
            for row in unused_rows:
                object_id = object_ids[row]
                self.disappeared[object_id] += 1
                if self.disappeared[object_id] > self.max_disappeared:
                    self.deregister(object_id, frame_number, timestamp, exit_line_y)

            unused_cols = set(range(D.shape[1])) - used_cols
            for col in unused_cols:
                self.register(input_centroids[col], input_bboxes[col])

        return self.objects


# Global variables for Flask access
exited_potholes_data = []
tracker = None

# reading label name from obj.names file
class_name = []
with open(os.path.join("project_files", 'obj.names'), 'r') as f:
    class_name = [cname.strip() for cname in f.readlines()]

# importing model weights and config file
net1 = cv.dnn.readNet('project_files/yolov4_tiny.weights', 'project_files/yolov4_tiny.cfg')

# Use CPU instead of CUDA (change these if you get CUDA working)
net1.setPreferableBackend(cv.dnn.DNN_BACKEND_OPENCV)
net1.setPreferableTarget(cv.dnn.DNN_TARGET_CPU)

model1 = cv.dnn_DetectionModel(net1)
model1.setInputParams(size=(640, 480), scale=1 / 255, swapRB=True)

# defining the video source
cap = cv.VideoCapture(0)

if not cap.isOpened():
    print("Error: Could not open camera. Trying camera index 1...")
    cap = cv.VideoCapture(1)
    if not cap.isOpened():
        print("Error: Could not open any camera.")
        exit()

cap.set(cv.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv.CAP_PROP_FRAME_HEIGHT, 480)

width = int(cap.get(3))
height = int(cap.get(4))

# Exit line placement (raise it to avoid tiny boxes disappearing near the bottom)
EXIT_LINE_OFFSET = 80  # pixels from bottom
exit_line_y = max(10, height - EXIT_LINE_OFFSET)

# Initialize tracker
tracker = PotholeTracker(max_disappeared=5, distance_threshold=80)

# Setup video writer
result_path = "pothole_results"
os.makedirs(result_path, exist_ok=True)
result = cv.VideoWriter(os.path.join(result_path, 'result.avi'),
                        cv.VideoWriter_fourcc(*'XVID'),
                        10, (width, height))

# Parameters
starting_time = time.time()
Conf_threshold = 0.5
NMS_threshold = 0.4
frame_counter = 0

print("Camera opened successfully!")
print("Running pothole detection and tracking...")
print("Press 'q' to quit")

# Main detection loop
while True:
    ret, frame = cap.read()

    if not ret:
        print("Error: Failed to grab frame")
        break

    frame_counter += 1
    current_time = time.time() - starting_time

    # Detect potholes
    classes, scores, boxes = model1.detect(frame, Conf_threshold, NMS_threshold)

    # Filter high-confidence detections
    valid_detections = []
    for (classid, score, box) in zip(classes, scores, boxes):
        if score >= 0.7:
            x, y, w, h = box
            recarea = w * h
            area = width * height
            # Filter by size and position; keep boxes above exit line to avoid vanishing early
            if (recarea / area) <= 0.1 and y < exit_line_y - 10:
                valid_detections.append((x, y, w, h))

    # Update tracker
    objects = tracker.update(valid_detections, frame_counter, current_time, exit_line_y)

    # Draw tracking information
    for object_id, centroid in objects.items():
        x, y, w, h = tracker.bboxes[object_id]

        cv.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
        cv.putText(frame, f"ID: {object_id}", (x, y - 10), cv.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
        cv.circle(frame, (int(centroid[0]), int(centroid[1])), 4, (0, 255, 0), -1)

    # Draw exit line
    cv.line(frame, (0, exit_line_y), (width, exit_line_y), (0, 0, 255), 2)
    cv.putText(frame, "EXIT LINE", (10, max(15, exit_line_y - 10)), cv.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)

    # Display FPS and stats
    fps = frame_counter / current_time if current_time > 0 else 0
    cv.putText(frame, f'FPS: {fps:.2f}', (20, 30), cv.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    cv.putText(frame, f'Active: {len(objects)} | Exited: {len(tracker.exited_potholes)}',
               (20, 60), cv.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

    cv.imshow('Pothole Detection & Tracking - Press Q to quit', frame)
    result.write(frame)

    exited_potholes_data = tracker.exited_potholes.copy()

    key = cv.waitKey(1) & 0xFF
    if key == ord('q') or key == ord('Q'):
        break

print(f"\n=== Session Summary ===")
print(f"Total frames processed: {frame_counter}")
print(f"Total potholes exited: {len(tracker.exited_potholes)}")
print(f"\nExited potholes data:")
for exit_data in tracker.exited_potholes:
    print(f"  ID {exit_data['id']}: x={exit_data['x_coordinate']}, "
          f"frame={exit_data['frame_number']}, time={exit_data['timestamp']:.2f}s")

# Save exit data to file
import json
with open(os.path.join(result_path, 'exited_potholes.json'), 'w') as f:
    json.dump(tracker.exited_potholes, f, indent=2)

print(f"\nResults saved to '{result_path}/' folder")

cap.release()
result.release()
cv.destroyAllWindows()
