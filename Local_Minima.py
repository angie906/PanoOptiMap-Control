# File: c:\Users\leeg\Nextcloud\Codes\software_panoramic\local_minima_selector.py

import numpy as np
import matplotlib.pyplot as plt
import shutil
import csv
from pathlib import Path
from PIL import Image
from scipy.signal import argrelextrema
from natsort import natsorted


# =============================================================================
# CONFIGURATION
# =============================================================================
IMAGE_DIR = r"C:\Users\leeg\10_02_2026\Experiment_35\569"
ROI_SIZE = 25          # size of the small ROI in pixels (25x25)
MARGIN_RATIO = 0.25    # fraction to crop inward from each edge to get the
                       # "safe internal" heart region (0.25 = inner 50%)
MINIMA_ORDER = 3       # how many neighbours on each side to compare when
                       # detecting local minima (increase to ignore noise)
# =============================================================================


def find_internal_roi(image, margin_ratio, roi_size):
    """
    1. Crop to the safe internal heart region using margin_ratio.
    2. In the centre of that region, extract an roi_size x roi_size patch.

    Returns
    -------
    roi : np.ndarray
        The roi_size x roi_size patch.
    roi_y : int
        Top-left y coordinate of the ROI in the original image.
    roi_x : int
        Top-left x coordinate of the ROI in the original image.
    """
    h, w = image.shape
    margin_y = int(h * margin_ratio)
    margin_x = int(w * margin_ratio)

    # Internal region boundaries
    y0, y1 = margin_y, h - margin_y
    x0, x1 = margin_x, w - margin_x

    # Centre of the internal region
    cy = (y0 + y1) // 2
    cx = (x0 + x1) // 2

    # 25x25 ROI centred there
    half = roi_size // 2
    roi_y = cy - half
    roi_x = cx - half

    roi = image[roi_y:roi_y + roi_size, roi_x:roi_x + roi_size]
    return roi, roi_y, roi_x


def main():
    image_dir = Path(IMAGE_DIR)
    image_extensions = {'.jpg', '.jpeg', '.png', '.tif', '.tiff', '.bmp', '.gif'}

    # --- 1. Collect and sort image files ---
    image_files = natsorted([
        f for f in image_dir.iterdir()
        if f.is_file() and f.suffix.lower() in image_extensions
    ], key=lambda p: p.name)

    if not image_files:
        print(f'No images found in: {image_dir}')
        return

    n_frames = len(image_files)
    print(f'Found {n_frames} frame(s) in: {image_dir}')

    # --- 2–3. Compute mean intensity of the 25x25 ROI for every frame ---
    mean_intensities = np.zeros(n_frames)
    roi_origin = None  # will be set on the first frame (same for all)

    for i, img_path in enumerate(image_files):
        img = np.array(Image.open(img_path), dtype=np.float64)

        # If multi-channel, convert to grayscale
        if img.ndim == 3:
            img = np.mean(img, axis=2)

        roi, ry, rx = find_internal_roi(img, MARGIN_RATIO, ROI_SIZE)
        mean_intensities[i] = np.mean(roi)

        if roi_origin is None:
            roi_origin = (ry, rx)
            print(f'  ROI top-left corner (y, x) = ({ry}, {rx})')
            print(f'  ROI size = {ROI_SIZE}x{ROI_SIZE}')

    frame_numbers = np.arange(1, n_frames + 1)

    # --- 4. Plot mean intensity ---
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(frame_numbers, mean_intensities, '-o', markersize=3, linewidth=1,
            color='steelblue')

    # --- 5. Find local minima ---
    minima_indices = argrelextrema(mean_intensities, np.less, order=MINIMA_ORDER)[0]

    ax.plot(frame_numbers[minima_indices], mean_intensities[minima_indices],
            'rv', markersize=8, label=f'Local minima ({len(minima_indices)})')

    ax.set_xlabel('Frame Number')
    ax.set_ylabel('Mean Intensity (ROI)')
    ax.set_title(f'Mean Intensity per Frame  —  ROI {ROI_SIZE}×{ROI_SIZE} '
                 f'@ ({roi_origin[1]}, {roi_origin[0]})')
    ax.legend()
    ax.grid(True, linestyle='--', alpha=0.4)
    fig.tight_layout()
    plt.show()

    if len(minima_indices) == 0:
        print('No local minima found. Try decreasing MINIMA_ORDER.')
        return

    print(f'\nDetected {len(minima_indices)} local minima at frames: '
          f'{frame_numbers[minima_indices].tolist()}')

    # --- 6. Copy local-minima frames to Local_Minima folder ---
    local_minima_dir = image_dir / 'Local_Minima'
    local_minima_dir.mkdir(exist_ok=True)

    for idx in minima_indices:
        src = image_files[idx]
        dst = local_minima_dir / src.name
        shutil.copy2(src, dst)

    print(f'Copied {len(minima_indices)} image(s) to: {local_minima_dir}')

    # --- 7. Save CSV (frame number, mean intensity) ---
    csv_path = local_minima_dir / 'local_minima.csv'
    with open(csv_path, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['frame_number', 'mean_intensity'])
        for idx in minima_indices:
            writer.writerow([int(frame_numbers[idx]), f'{mean_intensities[idx]:.4f}'])

    print(f'Saved CSV to: {csv_path}')

    # --- 8. Renumbered copies ---
    renumbered_dir = local_minima_dir / 'renumbered'
    renumbered_dir.mkdir(exist_ok=True)

    # Collect files from Local_Minima and sort naturally
    minima_files = natsorted([
        f for f in local_minima_dir.iterdir()
        if f.is_file() and f.suffix.lower() in image_extensions
    ], key=lambda p: p.name)

    for new_num, src in enumerate(minima_files, start=1):
        new_name = f'{src.stem.split("_")[0]}_{new_num:05d}{src.suffix}'
        dst = renumbered_dir / new_name
        shutil.copy2(src, dst)

    print(f'Renumbered {len(minima_files)} image(s) in: {renumbered_dir}')
    print('Done.')


if __name__ == '__main__':
    main()