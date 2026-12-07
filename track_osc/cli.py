import argparse
import cv2
# https://docs.ultralytics.com/reference/engine/results/#ultralytics.engine.results.Results

from ultralytics import YOLO
import logging  # Import the logging module
import math
from pythonosc import udp_client
import time

DEFAULT_LOST_TRACK_GRACE = 0.5

#def process_file(file, number, verbose):
def process_file(include_people=False, port=8000, lost_track_grace=DEFAULT_LOST_TRACK_GRACE):
    #print(f"Processing file: {file}")

    # Print the number with its default value if not provided
    #print(f"Number used for processing: {number}")

    # Handle verbose flag with default set to False
    #if verbose:
    #    print("Verbose mode is enabled.")

    # https://docs.ultralytics.com/modes/track/#tracker-selection

    # Create an OSC client
    ip_address = "127.0.0.1"  # The IP address of the OSC server
    client = udp_client.SimpleUDPClient(ip_address, port)

    #client.send_message("/object/created", [0, 0.1, 1.0])
    #time.sleep(1)
    #client.send_message("/object/movement", [0, 0.7,0.6])
    #time.sleep(1)
    #client.send_message("/object/deleted", [0])
    processVideo(client, include_people=include_people, lost_track_grace=lost_track_grace)

def processVideo(client, include_people=False, lost_track_grace=DEFAULT_LOST_TRACK_GRACE):
    # Suppress YOLOv8 info-level logs by setting the logging level to WARNING
    logging.getLogger("ultralytics").setLevel(logging.WARNING)

    # Load the YOLOv11 model
    # This will download the model from the internet
    model = YOLO("yolo11n.pt")
    classes = None
    if not include_people:
        classes = [class_id for class_id, name in model.names.items() if name != "person"]

    # Start the camera capture
    cap = cv2.VideoCapture(0)

    active_ids = set()
    stop_deadlines = {}

    # Loop through the video frames
    while cap.isOpened():
        # Read a frame from the video
        success, frame = cap.read()

        if success:
            # Get the frame dimensions
            frame_height, frame_width = frame.shape[:2]

            # Run YOLOv11 tracking on the frame, persisting tracks between frames
            # documentation: https://docs.ultralytics.com/modes/predict/#inference-arguments
            # conf - Sets the minimum confidence threshold for detections.
            # https://docs.ultralytics.com/reference/engine/model/#ultralytics.engine.model.Model.track
            results = model.track(
                frame, persist=True, conf=0.5, tracker="bytetrack.yaml", classes=classes
            )

            boxes = results[0].boxes
            if boxes.id is None:
                detections = {}
            else:
                boxes_ids = boxes.id.cpu().numpy().tolist()
                boxes_xyxy = boxes.xyxy.cpu().numpy().tolist()
                if len(boxes_ids) != len(boxes_xyxy):
                    print(f"Got {len(boxes_ids)} track IDs for {len(boxes_xyxy)} boxes")
                detections = {int(track_id): box for track_id, box in zip(boxes_ids, boxes_xyxy)}

            now = time.monotonic()
            for track_id in active_ids - detections.keys():
                stop_deadlines.setdefault(track_id, now + lost_track_grace)

            for track_id, deadline in list(stop_deadlines.items()):
                if now >= deadline:
                    client.send_message("/object/deleted", track_id)
                    print(f"/object/deleted {[track_id]}")
                    active_ids.remove(track_id)
                    del stop_deadlines[track_id]

            for track_id, (x1, y1, x2, y2) in detections.items():
                stop_deadlines.pop(track_id, None)
                x = (x1 + x2) / (2 * frame_width)
                y = (y1 + y2) / (2 * frame_height)
                if track_id in active_ids:
                    client.send_message("/object/movement", [track_id, x, y])
                else:
                    client.send_message("/object/created", [track_id, x, y])
                    print(f"/object/created {[track_id, x, y]}")
                    active_ids.add(track_id)

            # Visualize the results on the frame
            annotated_frame = results[0].plot()

            # Display the annotated frame
            cv2.imshow("YOLOv11 Tracking", annotated_frame)

            # Break the loop if 'q' is pressed
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
        else:
            # Break the loop if the end of the video is reached
            break

    for track_id in sorted(active_ids):
        client.send_message("/object/deleted", track_id)
        print(f"/object/deleted {[track_id]}")

    # Release the video capture object and close the display window
    cap.release()
    cv2.destroyAllWindows()

def main():
    parser = argparse.ArgumentParser(description="Track objects and send OSC messages.")
    parser.add_argument(
        "--include-people", action="store_true", help="Track people as well as other objects."
    )
    parser.add_argument("--port", type=int, default=8000, help="OSC destination UDP port (default: 8000).")
    parser.add_argument(
        "--lost-track-grace", type=float, default=DEFAULT_LOST_TRACK_GRACE, metavar="SECONDS",
        help="Seconds to wait before deleting a missing track (default: %(default)s).",
    )
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    if not math.isfinite(args.lost_track_grace) or args.lost_track_grace < 0:
        parser.error("--lost-track-grace must be a finite, non-negative number of seconds")
    process_file(include_people=args.include_people, port=args.port, lost_track_grace=args.lost_track_grace)

if __name__ == "__main__":
    main()
