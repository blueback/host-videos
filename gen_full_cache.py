import os
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed

# Configure paths and extensions
VIDEO_DIR = "videos"
CACHE_DIR = 'pre-cache'  # Temporary folder to store transcoded files
VIDEO_EXTENSIONS = (".mp4", ".mkv", ".avi", ".mov", ".flv")

def transcode_to_hls(input_file_path, output_dir):
    """Transcode video to HLS using FFmpeg."""
    input_file_path = os.path.normpath(input_file_path).replace('\\', '/')
    output_dir = os.path.normpath(output_dir).replace('\\', '/')

    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    master_m3u8_file = os.path.join(output_dir, 'master.m3u8')
    master_m3u8_file = master_m3u8_file.replace('\\', '/')

    segment_m3u8_file = os.path.join(output_dir, 'segment_%03d.ts')
    segment_m3u8_file = segment_m3u8_file.replace('\\', '/')

    command = [
        'ffmpeg', '-i', input_file_path, 
        '-c:v', 'copy', 
        '-c:a', 'aac',
        '-b:a', '128k',
        '-ac', '2',
        '-sn',
        #'-scodec', 'webvtt',  # Convert subtitles to WebVTT
        '-start_number', '0',
        '-hls_time', '10',
        '-hls_list_size', '0', 
        '-f', 'hls', master_m3u8_file
    ]

    subprocess.run(command, check=True)

    # Output m3u8 file path
    m3u8_file = os.path.join(output_dir, 'output.m3u8')
    m3u8_file = m3u8_file.replace('\\', '/')

    shutil.copyfile(master_m3u8_file, m3u8_file)

    return m3u8_file


# Traverse the directory and gather files
def get_videos(root_dir):
    videos = []
    for dirpath, _, filenames in os.walk(root_dir):
        for filename in filenames:
            if filename.lower().endswith(VIDEO_EXTENSIONS):
                video_path = os.path.join(dirpath, filename)
                relative_dir = os.path.relpath(dirpath, root_dir)
                video_relative_path = os.path.relpath(video_path, root_dir)
                cache_dir = os.path.join(CACHE_DIR, video_relative_path)
                cache_dir = cache_dir.replace('\\', '/')
                os.makedirs(cache_dir, exist_ok=True)

                videos.append((video_path, cache_dir))
    return videos

# Main execution with parallel processing
if __name__ == "__main__":
    videos = get_videos(VIDEO_DIR)

    ## with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
    ##     futures = {executor.submit(generate_fixed_thumbnails, video): video for video in videos_to_process}
    ##     for future in as_completed(futures):
    ##         print(future.result())

    for video_path, cache_dir in videos:
        # Transcode video to HLS if not already done
        if not os.path.exists(os.path.join(cache_dir, 'output.m3u8')):
            transcode_to_hls(video_path, cache_dir)
        else:
            print(f"Already generated for {video_path}")
