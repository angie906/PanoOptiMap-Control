# Task : Concatenates images from 8 cameras into a single 2x4 image grid for analysis for all steps.
# 2 folders created(with or without labelling)

# labelling of photos, filenames should be adjusted later

import matplotlib.pyplot as plt
import matplotlib.image as mpimg
import os
import numpy as np
from PIL import Image


def concatenate_images(savepath, output_path, output_path_plain, total_steps, camera_positions):
    """
    Args(Parameters):
            savepath (str): base path where images are stored.
            output_path (str): directory where concatenated images with labels will be saved.
            output_path_plain (str): directory where plain concatenated images will be saved.
            total_steps (int): total number of steps (movements).
            camera_positions (dict): mapping of camera serial numbers to their positions ("Upper" or "Lower").
    """

    # Create output directories if they don't exist
    os.makedirs(output_path, exist_ok=True)
    os.makedirs(output_path_plain, exist_ok=True)

    for step in range(total_steps):
        concat_labeled = np.zeros((2 * 480 + 50, 4 * 640, 3), dtype=np.uint8)  # Add 50 pixels at the top for labels
        concat_plain = np.zeros((2 * 480, 4 * 640, 3), dtype=np.uint8)

        # Add individual images
        for idx, (camera_serial, position) in enumerate(camera_positions.items()):
            if position == "Upper":
                row = 0 
            else : 1 
            col = idx % 4

            # Build the file path for the image
            image_folder = f"{savepath}/camera_{camera_serial}"
            image_file = f"{image_folder}/step_{step}_frame_1.jpeg"

            try:
                with open(image_file, 'rb') as img_file:
                    img = mpimg.imread(img_file)

                    # Resize image to 640x480 (can be changed according to pixel sizes)
                    if img.shape[:2] != (480, 640):
                        img = np.array(Image.fromarray(img).resize((640, 480)))

                    # Add the image to the labeled concatenated canvas
                    concat_labeled[row * 480 + 50:(row + 1) * 480 + 50, col * 640:(col + 1) * 640] = img

                    # Add the image to the plain concatenated canvas
                    concat_plain[row * 480:(row + 1) * 480, col * 640:(col + 1) * 640] = img

            except FileNotFoundError:
                print(f"Error: Image for camera serial {camera_serial[-3:]}, step {step} not found.")
                continue

        # Create labeled image with text annotations
        fig_labeled, ax_labeled = plt.subplots(figsize=(16, 10))
        ax_labeled.imshow(concat_labeled)
        ax_labeled.axis('off')

        # Add labels above each image
        for idx, (camera_serial, position) in enumerate(camera_positions.items()):
            col = idx % 4
            row = 0 if position == "Upper" else 1
            label = f" Camera Serial#({position}) : {camera_serial[-3:]}"  
            x = col * 640 + 320  # Centered above each image
            y = (row * 480) + 25  # Adjust y-position for labels (50 px padding at the top included)
            ax_labeled.text(x, y, label, fontsize=10, ha='center', color='white', backgroundcolor='black')

        ax_labeled.set_title(f"concatenated_images | Positions: {step}", fontsize=16, fontweight='bold') # should be adjusted as e.g. [positions: x: y: z: ]
        output_file = f"{output_path}/step_{step}_concatenated.jpeg"
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        plt.close(fig_labeled)

        # Save the plain images
        fig_plain, ax_plain = plt.subplots(figsize=(16, 8))
        ax_plain.imshow(concat_plain)
        ax_plain.axis('off')

        output_file_plain = f"{output_path_plain}/step_{step}_plain_concatenated.jpeg"
        plt.savefig(output_file_plain, dpi=300, bbox_inches='tight')
        plt.close(fig_plain)

        print(f"Step {step}: Labeled image saved at {output_file}, Plain image saved at {output_file_plain}")


if __name__ == "__main__":
    # Replace with actual paths
    base_savepath = "/Users/gyuwonlee/Desktop/Masters/Thesis_IEKM/calibration_photos_20241211_151027"
    output_dir = "/Users/gyuwonlee/Desktop/Masters/Thesis_IEKM/concatenated_images"
    output_dir_plain = "/Users/gyuwonlee/Desktop/Masters/Thesis_IEKM/concatenated_images_plain"

    camera_positions = {    # should be adjusted according to camera positions
        "40265859": "Upper",
        "40265860": "Upper",
        "40265862": "Upper",
        "40265863": "Upper",
        "40431907": "Lower",
        "40431908": "Lower",
        "40431914": "Lower",
        "40431915": "Lower",
    }

    total_steps = 10  # Adjust step size to match the actual number of steps

    concatenate_images(savepath=base_savepath, output_path=output_dir, output_path_plain=output_dir_plain, total_steps=total_steps, camera_positions=camera_positions)
