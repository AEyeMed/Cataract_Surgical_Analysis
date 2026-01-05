from ultralytics import YOLO
import cv2

mode = "train"  # "train" or "inference"
if mode == "train":
############ training ############
## Load a model
    # model = YOLO("yolo11n-cls.yaml")  # build a new model from YAML
    model = YOLO("yolo11x-cls.pt")  # load a pretrained model (recommended for training)
    # model = YOLO("yolo11n-cls.yaml").load("yolo11n-cls.pt")  # build from YAML and transfer weights

    # Train the model
    results = model.train(data="/media/zack/Data/Data/data/Cataract/Phase_recognition_dataset/yoloimg", epochs=50, batch=32, imgsz=640,device=[0, 1])
###################################



else:
######################################## inference ########################################
    # Load your classification model
    # model = YOLO("yolo11n-cls.pt")      # Use this for the official model
    model = YOLO("runs/classify/train2/weights/best.pt")       # Replace with your custom model path

    # Video input and output paths
    input_video_path = "/media/zack/Data/Data/data/Cataract/Phase_recognition_dataset/videos/case_4687.mp4"   # Replace with your input video path

    CONFIDENCE_THRESHOLD = 0.5              # Minimum confidence to show class (adjust as needed)
    FONT = cv2.FONT_HERSHEY_SIMPLEX
    FONT_SCALE = 1.2
    FONT_COLOR = (0, 255, 0)  # Green in BGR
    FONT_THICKNESS = 2
    TEXT_POSITION = (20, 50)

    # Open webcam (use 0 for default camera; change to video file path if needed)
    cap = cv2.VideoCapture(input_video_path)

    if not cap.isOpened():
        raise IOError("Cannot open webcam")

    print("Press 'q' to quit.")

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Failed to grab frame")
            break

        # Run YOLO classification on the current frame
        results = model(frame, verbose=False)  # Disable verbose logging for smoother FPS

        # Default label
        label = "IDLE"

        # Check if we got valid results
        if results and len(results) > 0:
            probs = results[0].probs  # Classification probabilities
            confidence = float(probs.top1conf)
            if confidence >= CONFIDENCE_THRESHOLD:
                class_id = probs.top1
                label = model.names[class_id]

        # Overlay label on frame
        cv2.putText(
            frame,
            label,
            TEXT_POSITION,
            FONT,
            FONT_SCALE,
            FONT_COLOR,
            FONT_THICKNESS,
            cv2.LINE_AA
        )

        # Display the frame in a window
        cv2.imshow("YOLO Classification - Real Time", frame)

        # Exit on 'q' key press
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    # Clean up
    cap.release()
    cv2.destroyAllWindows()