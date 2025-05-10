import pygame
import os
import cv2
import math
import pandas as pd

def cvimage_to_pygame(image):
    """Convert cvimage into a pygame image"""
    return pygame.image.frombuffer(image.tostring(), image.shape[1::-1],
                                   "RGB")

video_dir = os.path.dirname(__file__) + "/../videos"
results_dir = os.path.dirname(__file__) + "/../results"

results_filenames = [results_dir+"/"+x for x in os.listdir(results_dir) if x.startswith("analysis_result_") and x.endswith(".csv")]
video_filenames = [video_dir+"/"+x for x in os.listdir(video_dir)]

dataframes = []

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
    print("PRESS s TO SELECT START FRAME")
    print("PRESS e TO SELECT END FRAME")
    print("PRESS ctrl+t TO TRIM DATA")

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
    
    start_frame = -1
    end_frame = -1
    frame_index = 0

    clock = pygame.time.Clock()
    font = pygame.font.SysFont("Arial", 16)

    while isRunning:
        events = pygame.event.get()

        for event in events:
            if event.type == pygame.QUIT:
                isRunning = False

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_s:
                    start_frame = frame_index
                    print(f"set start to frame #{frame_index+1}")
                if event.key == pygame.K_e:
                    end_frame = frame_index
                    print(f"set end to frame #{frame_index+1}")
                if event.key == pygame.K_t and keys[pygame.K_LCTRL]:
                    if start_frame > -1 and end_frame > -1:
                        df = pd.read_csv(results_filenames[video_index])
                        
                        df = df.iloc[0] + df.iloc[start_frame+1:end_frame+1]
                        time_0 = df.iloc[1]["Time (s)"]

                        new_time_column = df["Time (s)"].apply(lambda x: x-float(time_0))
                        df["Time (s)"] = new_time_column

                        dataframes.append(df)

                        p = results_filenames[video_index]
                        trimmed_dir = os.path.join(os.path.dirname(p),"trimmed")
                        if not os.path.exists(trimmed_dir):
                            os.mkdir(trimmed_dir)
                        fileName = os.path.basename(p)
                        df.to_csv(os.path.join(trimmed_dir, fileName), index=False)

                        isRunning = False

                    else:
                        print("you have to set a start and an end frame to trim!")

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
        
        pygame.draw.rect(screen, (255, 255, 255), (0, 0, 150, 150))
        screen.blit(font.render(f"Frame {frame_index+1}/{len(frames)}", True,(0,0,0)), (15, 15))

        time_now = round(frame_interval*frame_index,2)
        time_max= round(frame_interval*len(frames),2)

        time_now_fixed = time_now.__str__().zfill(len(math.floor(time_max).__str__())+3)

        screen.blit(font.render(f"Time {time_now_fixed}/{time_max}", True,(0,0,0)), (15, 35))
        screen.blit(font.render(f"Start: {start_frame+1 if start_frame > -1 else "N/A"}", True,(0,0,0)), (15,55))
        screen.blit(font.render(f"End: {end_frame+1 if end_frame > -1 else "N/A"}", True,(0,0,0)), (15, 75))
    
        pygame.display.flip()

        clock.tick(60)

    pygame.quit()

if len(dataframes) == 0:
    for filepath in [os.path.join(results_dir, x) for x in os.listdir(os.path.join(results_dir, "trimmed")) if x.endswith(".csv")]:
        dataframes.append(pd.read_csv(filepath))

print("Trimmed all videos")