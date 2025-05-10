import pygame
import os
import cv2
import math
import pandas as pd

overwrite = input("Do you want to overwrite the previous analysis? (y/N) ").lower() == "y"
use_trimmed = input("Do you want to use trimmed data? (y/N) ").lower() == "y"


def cvimage_to_pygame(image):
    """Convert cvimage into a pygame image"""
    return pygame.image.frombuffer(image.tostring(), image.shape[1::-1],
                                   "RGB")

video_dir = os.path.dirname(__file__) + "/../videos"
results_dir = os.path.dirname(__file__) + "/../results"

if use_trimmed and not os.path.exists(os.path.join(results_dir, "trimmed")):
    print("There is no trimmed data to use!")
    print("Either trim your results using the data_trimmer script or use untrimmed data.")
    exit(0)

results_filenames = [os.path.join(results_dir,"trimmed" if use_trimmed else "", x) for x in os.listdir(os.path.join(results_dir, "trimmed" if use_trimmed else "")) if x.startswith("analysis_result_") and x.endswith(".csv")]
video_filenames = [video_dir+"/"+x for x in os.listdir(video_dir)]

dataframes = []

try:
    scale_factor = float(open(os.path.join(os.path.dirname(__file__), "../results/scaling.txt"),"r").read())
except:
    print("error fetching scale factor!")
    print("Make sure there is a scaling.txt file in the results directory")
    print("If there isn't one, you either have to re-analyse the videos,\nrun the scaling script, or enter it manually into the file")

print(scale_factor)

if len(video_filenames) == 0:
    print("No video files to trim!")
    exit(0)

for video_index, video_filename in enumerate(video_filenames):
    video = cv2.VideoCapture(video_filename)

    frames = []
    cv_frames = []

    print("loading video")
    ret = True
    while ret:
        ret, video_image = video.read()
        if type(video_image) != type(None):
            cv_frames.append(video_image)
            frames.append(cvimage_to_pygame(video_image))

    print(f"successfully loaded {len(frames)} frames")

    print("USE ARROW KEYS FOR FAST NAVIGATION")
    print("USE a AND d FOR SINGLE FRAME NAVIGATION")
    print("LEFT CLICK AT POSITION TO SET AS dx=0 AND dy=0")
    print("PRESS ctrl+t TO FIX DISPLACEMENT (RESULTS IN /results/disfix)")

    pygame.init()
    pygame.font.init()

    frame_width = int(video.get(cv2.CAP_PROP_FRAME_WIDTH))
    frame_height = int(video.get(cv2.CAP_PROP_FRAME_HEIGHT))

    fps = video.get(cv2.CAP_PROP_FPS)
    frame_interval = 1 / fps  # Frame interval in milliseconds for the framerate

    max_width = pygame.display.Info().current_w*0.7
    max_height = pygame.display.Info().current_h*0.7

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

    screen = pygame.display.set_mode(screen_size)

    frames = [pygame.transform.scale(frame, screen_size) for frame in frames]

    isRunning = True
    
    frame_index = 0

    clock = pygame.time.Clock()
    font = pygame.font.SysFont("Arial", 16)

    mouse_pos = pygame.mouse.get_pos()

    selected_start_pos = (0,0)

    while isRunning:
        events = pygame.event.get()

        for event in events:
            if event.type == pygame.QUIT:
                isRunning = False

            if event.type == pygame.MOUSEMOTION:
                mouse_pos = pygame.mouse.get_pos()

            if event.type == pygame.MOUSEBUTTONUP:
                selected_start_pos = mouse_pos
                print(f"Using dx={mouse_pos[0]}px and dy={mouse_pos[1]}px as (0,0)")
                print(f"Using dx={mouse_pos[0]*scale_factor}m and dy={mouse_pos[1]*scale_factor}m as (0,0)")

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_t and keys[pygame.K_LCTRL]:
                    df = pd.read_csv(results_filenames[video_index])
                    
                    df["X Position (m)"] -= selected_start_pos[0]*scale_factor
                    df["Y Position (m)"] -= selected_start_pos[1]*scale_factor

                    print(selected_start_pos[0]*scale_factor)

                    df["X Position (pixels)"] -= selected_start_pos[0]
                    df["Y Position (pixels)"] -= selected_start_pos[1]

                    dataframes.append(df)

                    p = results_filenames[video_index]

                    if not overwrite:
                        disfix_path = os.path.join(os.path.dirname(p), "disfix")
                        if not os.path.exists(disfix_path):
                            os.mkdir(disfix_path)

                        fileName = os.path.basename(p)
                        df.to_csv(os.path.join(disfix_path, fileName), index=False)
                    else:
                        df.to_csv(p, index=False)

                    isRunning = False

                    print(f"successfully disfixed video #{video_index}")

                elif event.key == pygame.K_a:
                    frame_index = max(frame_index-1, 0)
                elif event.key == pygame.K_d:
                    frame_index = min(len(frames)-1, frame_index+1)

        keys = pygame.key.get_pressed()
        if keys[pygame.K_RIGHT]:
            frame_index = min(len(frames)-1, frame_index+1)
        if keys[pygame.K_LEFT]:
            frame_index = max(frame_index-1, 0)

        screen.fill((255, 255, 255))

        screen.blit(frames[frame_index], (0, 0))

        pygame.draw.line(screen, (255, 0, 0), (0, mouse_pos[1]), (screen.get_width(), mouse_pos[1]))
        pygame.draw.line(screen, (255, 0, 0), (mouse_pos[0], 0), (mouse_pos[0],screen.get_height()))
        
        pygame.draw.rect(screen, (255, 255, 255), (0, 0, 150, 150))
        screen.blit(font.render(f"Frame {frame_index+1}/{len(frames)}", True,(0,0,0)), (15, 15))

        time_now = round(frame_interval*frame_index,2)
        time_max= round(frame_interval*len(frames),2)

        time_now_fixed = time_now.__str__().zfill(len(math.floor(time_max).__str__())+3)

        screen.blit(font.render(f"Time {time_now_fixed}/{time_max}", True,(0,0,0)), (15, 35))

        pygame.display.flip()

        clock.tick(60)

    pygame.quit()

print("Fixed all videos")