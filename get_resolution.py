import subprocess

def get_resolution(ts_file):
    try:
        result = subprocess.run(
            [
                'ffprobe',
                '-v', 'quiet',
                '-show_streams',
                ts_file
            ],
            capture_output=True, text=True, check=True
        )
        output = result.stdout
        for line in output.splitlines():
            if 'width:' in line:
                width = int(line.split(':')[1].strip())
            if 'height:' in line:
                height = int(line.split(':')[1].strip())
        return width, height
    except subprocess.CalledProcessError as e:
        print(f"Error: {e}")
        return None

# Example usage:
ts_file = "your_video.ts"
width, height = get_resolution(ts_file)

if width and height:
    print(f"Video Resolution: {width} x {height}")
    if width >= 3840 and height >= 2160:
        print("Detected: 4K")
    elif width >= 2048 and height >= 1080:
        print("Detected: 2K")
    else:
        print("Detected: Not 2K or 4K")
