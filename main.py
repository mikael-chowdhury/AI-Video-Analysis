import cv2
import numpy as np
import pandas as pd
import os
import tkinter as tk
from PIL import Image, ImageTk
from tkinter import simpledialog
import pygame

root = tk.Tk()
root.withdraw()

# Load the video
video_files = ["./videos/" + x for x in os.listdir("./videos")]

dataframes = []

if len(video_files) == 0:
    print("make sure to populate the videos directory with the videos you want to analyse!")
    exit(0)


for index,video_filename in enumerate(video_files):
    cap = cv2.VideoCapture(video_filename)

    if not cap.isOpened():
        print(f"Error: Could not open video file {video_filename}")
        exit()

    # Get the total number of frames
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    # Global variables for the current frame and the tracker
    current_frame = 0
    bbox = None
    tracker = None
    positions = []

    # Variables for start and stop frames
    start_frame = None
    end_frame = None

    # Get the frame rate of the video
    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_interval = 1 / fps  # Frame interval in milliseconds for the framerate

    print(fps, frame_interval)

    def show_frame(frame):
        """Display the frame with the frame number."""
        frame_num_text = f"Frame: {current_frame + 1}/{total_frames}"  # Display 1-based frame number
        cv2.putText(frame, frame_num_text, (10, frame.shape[0] - 10), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
        cv2.imshow("Frame by Frame Viewer", frame)

    def select_object(event, x, y, flags, param):
        """Mouse callback for selecting the object to track."""
        global bbox, tracker
        if event == cv2.EVENT_LBUTTONDOWN:
            # Define a small region around the click point to use as the initial bounding box
            size = 50  # Define the size of the bounding box
            bbox = (x - size // 2, y - size // 2, size, size)

            # Initialize the tracker with the selected bounding box
            ret, frame = cap.read()
            if ret:
                tracker = cv2.TrackerCSRT_create()
                tracker.init(frame, bbox)
                print(f"Object selected at {x}, {y}")

    print("Click on the object you want to track.")

    # Read the first frame
    ret, first_frame = cap.read()
    if not ret:
        print("Error: Could not read the first frame of the video.")
        cap.release()
        exit()

    cv2.imshow("Frame by Frame Viewer", first_frame)
    cv2.setMouseCallback("Frame by Frame Viewer", select_object)

    # Wait for user to click on the object to track
    print("after selecting an object, press any key to start")
    cv2.waitKey(0)
    print("started tracking.")

    # Check if the tracker was initialized
    if tracker is None or bbox is None:
        print("Error: No object selected for tracking.")
        cap.release()
        exit()

    cv2.namedWindow("Frame by Frame Viewer")

    # Start tracking and displaying frames
    while True:
        # Read the frame and update the tracker
        ret, frame = cap.read()
        if not ret:
            break

        # Update tracker and draw bounding box
        if tracker:
            success, new_bbox = tracker.update(frame)
            if success:
                x, y, w, h = map(int, new_bbox)
                center_x, center_y = x + w // 2, y + h // 2
                positions.append((center_x, center_y))
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
                cv2.circle(frame, (center_x, center_y), 5, (0, 0, 255), -1)
            else:
                cv2.putText(frame, "Tracking failed", (50, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 255), 2)

        show_frame(frame)

        # # Handle key presses
        # key = cv2.waitKey(frame_interval) & 0xFF
        # if not handle_key(key):
        #     break

    ## Do all velocity and acceleration calculations here
    velocity_x = [0]  # Insert a zero for the first frame
    velocity_y = [0]  # Insert a zero for the first frame
    acceleration_x = [0]  # Insert a zero for the first frame
    acceleration_y = [0]  # Insert a zero for the first frame

    print(str(len(positions)) + " positions")

    # Compute velocities and accelerations
    for i in range(1, len(positions)):
        # Calculate velocity components (difference in position divided by time interval)
        vx = (positions[i][0] - positions[i - 1][0]) / frame_interval
        vy = (positions[i][1] - positions[i - 1][1]) / frame_interval
        velocity_x.append(vx)
        velocity_y.append(vy)

        # Calculate acceleration components (difference in velocity divided by time interval)
        ax = (vx - velocity_x[i - 1]) / frame_interval
        ay = (vy - velocity_y[i - 1]) / frame_interval
        acceleration_x.append(ax)
        acceleration_y.append(ay)

    # Calculate magnitudes
    velocity_magnitude = []
    acceleration_magnitude = []

    # Calculate the magnitude of velocity and acceleration
    for i in range(len(velocity_x)):
        velocity_magnitude.append((velocity_x[i]**2 + velocity_y[i]**2)**0.5)
        acceleration_magnitude.append((acceleration_x[i]**2 + acceleration_y[i]**2)**0.5)

    # Create time array
    time = [i * frame_interval for i in range(len(positions))]

    # Save data to a CSV file
    data = {
        "Time (s)": time,
        "X Position (pixels)": [pos[0] for pos in positions],
        "Y Position (pixels)": [pos[1] for pos in positions],
        "X Velocity (pixels/s)": velocity_x,
        "Y Velocity (pixels/s)": velocity_y,
        "X Acceleration (pixels/s²)": acceleration_x,
        "Y Acceleration (pixels/s²)": acceleration_y,
        "Velocity Magnitude (pixels/s)": velocity_magnitude,
        "Acceleration Magnitude (pixels/s²)": acceleration_magnitude,
    }

    df = pd.DataFrame(data)

    dataframes.append(df)

    cap.release()
    cv2.destroyAllWindows()

    print(f"Finished Analysis {index+1}/{len(video_files)}, {(index+1)/(len(video_files))*100}% finished")

# Initialize variables
drawing = False
start_point = None
end_point = None
scale_factor = None

video_filename = video_files[0]
cap = cv2.VideoCapture(video_filename)

if not cap.isOpened():
    print(f"Error: Could not open video file {video_filename}")
    exit()

# Get video frame size
frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

# Tkinter Window setup
root = tk.Tk()
root.title("Draw Reference Line")

max_width = root.winfo_screenwidth() *0.7
max_height = root.winfo_screenheight() * 0.7

# Calculate the aspect ratio of the video
aspect_ratio = frame_width / frame_height

if aspect_ratio > 1:  # Landscape video
    # Scale down based on max width
    scaled_width = min(max_width, frame_width)
    scaled_height = scaled_width / aspect_ratio
else:  # Portrait video
    # Scale down based on max height
    scaled_height = min(max_height, frame_height)
    scaled_width = scaled_height * aspect_ratio

# Ensure the dimensions are integers for tkinter
screen_size = (int(scaled_width), int(scaled_height))

# Resize window to fit the video's resolution
root.geometry(f"{screen_size[0]}x{screen_size[1]+50}")

scale_x = screen_size[0] / frame_width  # Horizontal scaling factor
scale_y = screen_size[1] / frame_height  # Vertical scaling factor

for df in dataframes:
    df["X Position (pixels)"] *= scale_x
    df["Y Position (pixels)"] *= scale_y

    df["X Velocity (pixels/s)"] *= scale_x
    df["Y Velocity (pixels/s)"] *= scale_y

    df["X Acceleration (pixels/s²)"] *= scale_x
    df["Y Acceleration (pixels/s²)"] *= scale_y

    df["Velocity Magnitude (pixels/s)"] = (
        (df["X Velocity (pixels/s)"] ** 2 + df["Y Velocity (pixels/s)"] ** 2) ** 0.5
    )
    df["Acceleration Magnitude (pixels/s²)"] = (
        (df["X Acceleration (pixels/s²)"] ** 2 + df["Y Acceleration (pixels/s²)"] ** 2) ** 0.5
    )

# Create a canvas for displaying the video
canvas = tk.Canvas(root, width=screen_size[0], height=screen_size[1])
canvas.pack()

# Function to convert OpenCV image to Tkinter PhotoImage
def cv_to_tk(frame):
    # Resize the frame to fit within the canvas size
    frame_resized = cv2.resize(frame, (frame_width, frame_height))
    
    # Convert the resized frame from BGR to RGB
    frame_rgb = cv2.cvtColor(frame_resized, cv2.COLOR_BGR2RGB)
    
    # Convert the frame to PIL Image
    image_pil = Image.fromarray(frame_rgb)

    image_pil = image_pil.resize(screen_size)
    
    # Convert the PIL Image to Tkinter PhotoImage
    return ImageTk.PhotoImage(image_pil, None, master=canvas)

# Load first frame of video
ret, first_frame = cap.read()
if not ret:
    print("Error: Could not read the first frame of the video.")
    cap.release()
    exit()

# Convert the first frame to Tkinter format and display it
frame_tk = cv_to_tk(first_frame)
canvas.create_image(0, 0, anchor=tk.NW, image=frame_tk)

# Function to draw the line
def draw_line(event):
    global drawing, start_point, end_point
    if not drawing:
        start_point = (event.x, event.y)
        drawing = True
    else:
        end_point = (event.x, event.y)
        canvas.create_line(start_point[0], start_point[1], end_point[0], end_point[1], fill="red", width=2)
        drawing = False
        # Ask for the real-world length of the ruler
        real_length = simpledialog.askfloat("Input", "Enter the real-world length of the ruler (in meters):")
        if real_length is not None:
            calculate_scale_factor(start_point, end_point, real_length)

# Function to calculate the scale factor
def calculate_scale_factor(start_point, end_point, real_length):
    global scale_factor
    # Calculate the pixel length of the line
    pixel_length = np.linalg.norm(np.array(end_point) - np.array(start_point))
    # Calculate the scale factor (real_length in meters / pixel_length)
    scale_factor = real_length / pixel_length
    print(f"Scale factor: {scale_factor} meters per pixel")

# Bind mouse click event to draw line
canvas.bind("<Button-1>", draw_line)

# Function to process the video frames and compute velocity and acceleration in meters
def process_videos():
    # Process video to calculate velocity and acceleration
    if scale_factor is None:
        print("Please draw a reference line first.")
        return
    
    with open(os.path.join(os.path.dirname(__file__), "results/scaling.txt"), "w") as f:
        f.write(str(scale_factor))
        f.close()
    
    print("processing motion data")
    
    for dfindex,df in enumerate(dataframes):
        df["X Position (m)"] = ["X Position (m)"] + [float(x) * scale_factor for x in df["X Position (pixels)"][1:]]
        df["Y Position (m)"] = ["Y Position (m)"] + [float(y) * scale_factor for y in df["Y Position (pixels)"][1:]]
        df["X Velocity (m/s)"] = ["X Velocity (m/s)"] + [float(x) * scale_factor for x in df["X Velocity (pixels/s)"][1:]]
        df["Y Velocity (m/s)"] = ["Y Velocity (m/s)"] + [float(y) * scale_factor for y in df["Y Velocity (pixels/s)"][1:]]
        df["X Acceleration (m/s²)"] = ["X Acceleration (m/s²)"] + [float(x) * scale_factor for x in df["X Acceleration (pixels/s²)"][1:]]
        df["Y Acceleration (m/s²)"] = ["Y Acceleration (m/s²)"] + [float(y) * scale_factor for y in df["Y Acceleration (pixels/s²)"][1:]]
        df["Velocity Magnitude (m/s)"] = ["Velocity Magnitude (m/s)"] + [float(x) * scale_factor for x in df["Velocity Magnitude (pixels/s)"][1:]]
        df["Acceleration Magnitude (m/s²)"] = ["Acceleration Magnitude (m/s²)"] + [float(x) * scale_factor for x in df["Acceleration Magnitude (pixels/s²)"][1:]]

        df = df.iloc[1:]

        part = ["Time (s)", "X Position (m)", "Y Position (m)", "X Velocity (m/s)", "Y Velocity (m/s)","X Acceleration (m/s²)", "Y Acceleration (m/s²)", "Velocity Magnitude (m/s)", "Acceleration Magnitude (m/s²)"]
        df = df[part+[x for x in df.columns.values if x not in part]]

        file = f"./results/analysis_result_{dfindex+1}.csv"
        df.to_csv(file, index=False)

        print(f"saved motion data in results/analysis_result_{dfindex+1}.csv")

    print("processed all motion data.")
    exit(0)

# Button to process video and save data
process_button = tk.Button(root, text="re-calculate motion data", command=process_videos)
process_button.pack()

# Start the Tkinter loop
root.mainloop()
