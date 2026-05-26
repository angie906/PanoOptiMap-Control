"""
Organize captured TIFF images into per-camera folders sorted by timestamp.

Filename conventions handled:
  - {serial_number}_{YYYYMMDD}_{HHMMSS}_{microseconds}.tiff
  - {serial_number}_frame_{YYYYMMDD}_{HHMMSS}_{microseconds}.tiff

Usage:
    python organize_images.py <directory_path>

Example:
    python organize_images.py "C:/Data/2026-02-11/Experiment_1"
"""

import os
import re
import sys
import shutil
from datetime import datetime
from natsort import natsorted

# Last 3 digits of each camera serial number
CAMERA_SUFFIXES = ["569", "859", "862", "863", "907", "908", "914", "915"]

# Regex to match both naming conventions:
#   <serial_number>_frame_<YYYYMMDD>_<HHMMSS>_<us>.tiff
#   <serial_number>_<YYYYMMDD>_<HHMMSS>_<us>.tiff
FILENAME_PATTERN = re.compile(
    r"^(?P<serial>\d+?)_(?:frame_)?(?P<date>\d{8})_(?P<time>\d{6})_(?P<micro>\d+)\.tiff$",
    re.IGNORECASE,
)


def parse_timestamp(match: re.Match) -> datetime:
    """Parse the timestamp components from a regex match into a datetime."""
    date_str = match.group("date")    # e.g. 20260211
    time_str = match.group("time")    # e.g. 143025
    micro_str = match.group("micro")  # e.g. 123456

    # Pad or truncate microseconds to 6 digits
    micro_str = micro_str.ljust(6, "0")[:6]

    return datetime.strptime(
        f"{date_str}_{time_str}_{micro_str}", "%Y%m%d_%H%M%S_%f"
    )


def organize_images(directory: str) -> None:
    """
    Organize TIFF images in *directory* into sub-folders by camera serial
    number (last 3 digits), sorted chronologically, and rename them with a
    sequential index appended before the extension.
    """
    if not os.path.isdir(directory):
        print(f"Error: '{directory}' is not a valid directory.")
        sys.exit(1)

    # Collect all matching .tiff files
    tiff_files = [
        f for f in os.listdir(directory)
        if os.path.isfile(os.path.join(directory, f)) and f.lower().endswith(".tiff")
    ]

    if not tiff_files:
        print("No .tiff files found in the specified directory.")
        return

    # Group files by the last 3 digits of their serial number
    # Key: suffix string, Value: list of (datetime, original_filename, serial_number)
    camera_groups: dict[str, list[tuple[datetime, str, str]]] = {
        suffix: [] for suffix in CAMERA_SUFFIXES
    }

    unmatched_files: list[str] = []

    for filename in tiff_files:
        match = FILENAME_PATTERN.match(filename)
        if not match:
            unmatched_files.append(filename)
            continue

        serial = match.group("serial")
        suffix = serial[-3:]

        if suffix not in camera_groups:
            unmatched_files.append(filename)
            continue

        timestamp = parse_timestamp(match)
        camera_groups[suffix].append((timestamp, filename, serial))

    # Report unmatched files
    if unmatched_files:
        print(f"Warning: {len(unmatched_files)} file(s) did not match expected patterns:")
        for uf in unmatched_files:
            print(f"  - {uf}")

    # Process each camera group
    total_moved = 0
    for suffix in CAMERA_SUFFIXES:
        files = camera_groups[suffix]
        if not files:
            print(f"[{suffix}] No images found — skipping folder creation.")
            continue

        # Sort naturally by filename (chronological order)
        files = natsorted(files, key=lambda x: x[1])
        print(files)
        # Create sub-folder
        folder_path = os.path.join(directory, suffix)
        os.makedirs(folder_path, exist_ok=True)

        # Move and rename files with sequential index
        for idx, (timestamp, original_filename, serial) in enumerate(files, start=1):
            # Rebuild timestamp string to preserve the original format
            ts_str = timestamp.strftime("%Y%m%d_%H%M%S_%f")

            # Determine whether the original had "_frame_" in it
            if "_frame_" in original_filename:
                new_filename = f"{serial}_frame_{ts_str}_{idx:04d}.tiff"
            else:
                new_filename = f"{serial}_{ts_str}_{idx:04d}.tiff"

            src = os.path.join(directory, original_filename)
            dst = os.path.join(folder_path, new_filename)

            shutil.move(src, dst)

        total_moved += len(files)
        print(f"[{suffix}] {len(files)} image(s) sorted and moved.")

    print(f"\nDone. {total_moved} image(s) organized into camera folders.")


if __name__ == "__main__":
    # target_directory = sys.argv[1]
    target_directory = r"C:\Users\leeg\Nextcloud\Data\17_02_2026\Experiment_36_o"
    organize_images(target_directory)


