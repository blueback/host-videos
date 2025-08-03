# Modeline {{{
#	 vi: foldmethod=marker foldlevel=0 filetype=python
# }}}

# imports {{{
from flask import request, redirect, url_for, session
from flask import Flask, send_file, Response
from flask import render_template
import signal
import os
import sys
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Process
from urllib.parse import quote # For URL encoding
from urllib.parse import unquote # For URL decoding
import random
import pandas as pd
# }}}

# App initialization{{{
app = Flask(__name__)
app.secret_key = "your_secret_key"  # Change this to a secure key
# }}}

# Admin credentials{{{
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "password123"
# }}}

# Define the server's host and port{{{
HOST = "0.0.0.0"
PORT = 8888
# }}}

# Path to the directory containing video files{{{
#VIDEO_DIR = "videos"
PRE_THUMBNAIL_DIR = "pre-thumbnails"
PRE_CACHE_DIR = 'pre-cache'
MIME_TYPE = 'application/x-mpegURL'
#MIME_TYPE = 'application/vnd.apple.mpegurl'  # Updated MIME type
# }}}

# list of videos{{{
list_of_videos = []
# }}}

# List of keywords {{{
list_of_keywords = [
        'movies',
        'animation',
        'hindi',
        'english',
        'thriller',
        ]
# }}}

# list of Movie Titles {{{
list_of_titles = [
    'movie1',
    'movie2',
        ]
# }}}

@app.route("/", methods=["GET", "POST"])
def index():# {{{
    if request.method == "POST":# {{{
        #username = request.form["username"]
        password = request.form["password"]

        #if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
        if password == ADMIN_PASSWORD:
            session["admin"] = True
            return redirect(url_for("home"))
        else:
            return render_template("index.html", error="Invalid credentials")

    return render_template("index.html")# }}}}}}

@app.route("/home")
def home():# {{{
    if not session.get("admin"):# {{{
        return redirect(url_for("index"))
    return list_videos(PRE_CACHE_DIR, "videos")
    #return render_template("home.html")# }}}}}}


@app.route("/randomhome")
def randomHome():# {{{
    if not session.get("admin"):# {{{
        return redirect(url_for("index"))
    return list_videos_random(PRE_CACHE_DIR, "videos")# }}}}}}


@app.route("/searchhome")
def searchHome():# {{{
    if not session.get("admin"):# {{{
        return redirect(url_for("index"))
    return list_videos_search(PRE_CACHE_DIR, "videos")# }}}}}}

@app.route("/bookmarks")
def getBookmarks2():# {{{
    if not session.get("admin"):# {{{
        return redirect(url_for("index"))
    return render_template("bookmarks.html")# }}}}}}


@app.route("/logout")
def logout():# {{{
    session.pop("admin", None)# {{{
    return redirect(url_for("index"))# }}}}}}

def splitvideopath(video_path):# {{{
    video_path = video_path.replace('\\', '/')  # Normalize the incoming path
    split_path_elements = []
    head, tail = os.path.split(video_path)
    while head:
        if tail:
            split_path_elements.append(tail)
        head, tail = os.path.split(head)
    if tail:
        split_path_elements.append(tail)
    split_path_elements.reverse()
    #print(split_path_elements)
    return split_path_elements# }}}

def get_thumbnail_base_path(video_path):# {{{
    split_path_elements = splitvideopath(video_path)
    split_path_elements = split_path_elements[1:]
    thumbnail_base_path = os.path.join(PRE_THUMBNAIL_DIR, *split_path_elements)
    thumbnail_base_path = os.path.splitext(thumbnail_base_path)[0]
    return thumbnail_base_path# }}}

def collect_thumbnail_files(entry_path):# {{{
    thumbnail_base_path = get_thumbnail_base_path(entry_path)
    num_thumbnails = 10

    # check if exists
    has_missing_thumbnails = False
    missing_indices = []
    for idx in range(num_thumbnails):
        thumbnail_file = f"{thumbnail_base_path}_{idx+1}.jpg"
        thumbnail_file = thumbnail_file.replace("\\", "/")
        if not os.path.exists(thumbnail_file):
            has_missing_thumbnails = True
            missing_indices.append(idx+1)
    if has_missing_thumbnails:
        print(f"missing thumbnails for : {entry_path}")
        print(f"        -> missing indices:{missing_indices}")

    # Collect generated thumbnail paths
    thumbnails = []
    for idx in range(num_thumbnails):
        thumbnail_file = f"{thumbnail_base_path}_{idx+1}.jpg"
        if os.path.exists(thumbnail_file):
            thumbnails.append(thumbnail_file.replace("\\", "/"))
    return thumbnails# }}}

def list_videos(directory, url):# {{{
    entries = os.listdir(directory)
    files = []
    dir_list = []

    # List all directories and video files
    for entry in entries:
        entry_path = os.path.join(directory, entry)# {{{
        url_entry_path = os.path.join(url, entry)
        entry_path = entry_path.replace('\\', '/')
        # print("entry_path: ", entry_path)

        assert os.path.isdir(entry_path)
        subentries = os.listdir(entry_path)
        subentries_are_files = all([os.path.isfile(os.path.join(entry_path, subentry)) for subentry in subentries])# }}}

        #if os.path.isdir(entry_path):
        if not subentries_are_files:
            dir_list.append({# {{{
                "name": entry,
                "video_path": url_entry_path,
            })# }}}
        else:
            files.append({# {{{
                "name": entry,
                "video_path": url_entry_path,
                "thumbnails": collect_thumbnail_files(entry_path)
            })# }}}
    files = dir_list + files
    
    return render_template("video_list.html", files=files)# }}}

def list_videos_flatten_helper(directory, url, files):# {{{
    entries = os.listdir(directory)

    # List all directories and video files
    for entry in entries:
        entry_path = os.path.join(directory, entry)# {{{
        url_entry_path = os.path.join(url, entry)
        # url_entry_path = os.path.join(url, entry_path)
        entry_path = entry_path.replace('\\', '/')
        # print("entry_path: ", entry_path)

        assert os.path.isdir(entry_path)
        subentries = os.listdir(entry_path)
        subentries_are_files = all([os.path.isfile(os.path.join(entry_path, subentry)) for subentry in subentries])# }}}

        #if os.path.isdir(entry_path):
        if not subentries_are_files:
            list_videos_flatten_helper(entry_path, url_entry_path, files)
        else:
            files.append({# {{{
                "name": entry,
                "video_path": url_entry_path,
                "thumbnails": collect_thumbnail_files(entry_path)
            })# }}}
    return# }}}

def sanitize_path(path):# {{{
    path = path.replace('\\', '/')
    path = quote(path, safe='')
    return path# }}}

def list_videos_flattener(directory, url, files):# {{{
    list_videos_flatten_helper(directory, url, files)
    with open("file_list.txt", "w") as f:
        for i in range(len(files)):
            f.write(files[i]["name"])
            f.write("\n")
    for i in range(len(files)):
        files[i]["video_path"] = sanitize_path(files[i]["video_path"])
        for j in range(len(files[i]["thumbnails"])):
            files[i]["thumbnails"][j] = sanitize_path(files[i]["thumbnails"][j])# }}}

def list_videos_random(directory, url):# {{{
    sz = len(list_of_videos)
    files = []
    for i in range(10):
        files.append(random.choice(list_of_videos))
    return render_template("video_list.html", files=files)# }}}

def list_videos_search(directory, url):
    return render_template("search_engine.html", files=list_of_videos, keywords=list_of_keywords, title_keywords=list_of_title)

@app.route('/videos/<path:video_path>')
def serve_video(video_path):# {{{
    if not session.get("admin"):# {{{
        return redirect(url_for("index"))
    video_path = unquote(video_path)
    video_path = video_path.replace('\\', '/')  # Normalize the incoming path
    video_full_path = os.path.join("videos", video_path)
    pre_cache_dir = os.path.join(PRE_CACHE_DIR, video_path)

    # Check if the requested path is a directory
    # print("serve_video_path:", video_path)
    assert os.path.isdir(pre_cache_dir)
    subentries = os.listdir(pre_cache_dir)
    subentries_are_files = all([os.path.isfile(os.path.join(pre_cache_dir, subentry)) for subentry in subentries])

    if not subentries_are_files:
        return list_videos(pre_cache_dir, video_full_path)

    # Ensure cache directory for this video exists
    pre_cache_dir = pre_cache_dir.replace('\\', '/')

    # Transcode video to HLS if not already done
    if os.path.exists(os.path.join(pre_cache_dir, 'output.m3u8')):
        # Serve the video player HTML page and pass the m3u8 file path
        # Use quote to encode the video_path for the URL
        encoded_video_path = quote(video_path, safe='')
        m3u8_file = f"/pre-cache/{encoded_video_path}/output.m3u8"
        m3u8_file = m3u8_file.replace('\\', '/')
        # print("m3u8_file: ", m3u8_file)
        return render_template("video_player.html", m3u8_file=m3u8_file)

    return render_template("video_noplayer.html")# }}}}}}


@app.route('/pre-cache/<path:filename>')
def serve_pre_hls_file(filename):# {{{
    if not session.get("admin"):# {{{
        return redirect(url_for("index"))
    # Serve .ts and .m3u8 files with correct MIME type
    file_path = os.path.join(PRE_CACHE_DIR, filename)
    file_path = file_path.replace('\\', '/')
    file_path = unquote(file_path)
    #file_path = file_path.replace('/', '\\')
    # print("file_path: ", file_path)
    assert os.path.exists(file_path)

    if file_path.endswith('.m3u8'):
        return send_file(file_path, mimetype=MIME_TYPE)
    elif file_path.endswith('.ts'):
        return send_file(file_path, mimetype='video/mp2t')
    else:
        return send_file(file_path)# }}}}}}


@app.route('/pre-thumbnails/<path:filename>')
def serve_thumbnail(filename):# {{{
    if not session.get("admin"):# {{{
        return redirect(url_for("index"))
    thumbnain_path = os.path.join(PRE_THUMBNAIL_DIR, filename)
    thumbnain_path = thumbnain_path.replace('\\', '/')
    return send_file(thumbnain_path)# }}}}}}

if __name__ == '__main__':
    assert len(sys.argv) == 2
    ADMIN_PASSWORD = sys.argv[1]
    assert os.path.exists(PRE_CACHE_DIR)
    assert os.path.exists(PRE_THUMBNAIL_DIR)
    list_videos_flattener(PRE_CACHE_DIR, "videos", list_of_videos)
    print("Done Listing of Files!!")
    app.run(host=HOST, port=PORT, threaded=True, debug=False)
