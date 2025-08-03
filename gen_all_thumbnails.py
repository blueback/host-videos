import os
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed

# Configure paths and extensions
VIDEO_EXTENSIONS = (".mp4", ".mkv", ".avi", ".mov", ".flv")
OUTPUT_DIR = "pre-thumbnails"
THUMBNAILS_PER_VIDEO = 10
MAX_WORKERS = 2  # Adjust based on your CPU

# Get video duration
def get_video_duration(video_path):
    try:
        result = subprocess.run(
            [
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                video_path
            ],
            capture_output=True, text=True, check=True
        )
        return float(result.stdout.strip())
    except subprocess.CalledProcessError as e:
        print(f"Error getting video duration for {video_path}: {e}")
        return None

# Generate thumbnails for a video
def generate_fixed_thumbnails(video_info):
    video_path, thumbnail_base_path = video_info

    # check if exists
    th_exists = True
    for idx in range(THUMBNAILS_PER_VIDEO):
        thumbnail_file = f"{thumbnail_base_path}_{idx+1}.jpg"
        if not os.path.exists(thumbnail_file):
            th_exists = False

    if th_exists:
        return f"Already Completed before: {video_path}"
    else:
        print(f"Generating thumbnails for {video_path}...")

    duration = get_video_duration(video_path)
    if duration is None:
        return f"Failed: {video_path}"

    interval = duration / THUMBNAILS_PER_VIDEO
    thumbnail_pattern = f"{thumbnail_base_path}_%d.jpg"

    try:
        subprocess.run(
            [
                "ffmpeg", "-i", video_path,
                "-vf", f"fps=1/{interval},scale=160:90",
                "-vsync", "vfr", "-q:v", "2",
                thumbnail_pattern
            ],
            capture_output=True, text=True, check=True
            #check=True,
            #stdout=subprocess.DEVNULL,
            #stderr=subprocess.DEVNULL
        )
        return f"Completed: {video_path}"
    except subprocess.CalledProcessError as e:
        return f"Error generating thumbnails for {video_path}: {e}"

# Traverse the directory and gather files
def get_videos(root_dir):
    videos = []
    for dirpath, _, filenames in os.walk(root_dir):
        for filename in filenames:
            if filename.lower().endswith(VIDEO_EXTENSIONS):
                video_path = os.path.join(dirpath, filename)
                relative_dir = os.path.relpath(dirpath, root_dir)
                output_dir = os.path.join(OUTPUT_DIR, relative_dir)
                os.makedirs(output_dir, exist_ok=True)

                output_base = os.path.join(output_dir, os.path.splitext(filename)[0])
                videos.append((video_path, output_base))
    return videos

# Main execution with parallel processing
if __name__ == "__main__":
    ROOT_DIR = "videos"  # Change this to your video directory
    videos_to_process = get_videos(ROOT_DIR)

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(generate_fixed_thumbnails, video): video for video in videos_to_process}
        for future in as_completed(futures):
            print(future.result())
