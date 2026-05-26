from PIL import Image

def bmp_to_bin(bmp_path, bin_path):

    try:
        img = Image.open(bmp_path)
        width, height = img.size
        pixel_data = img.tobytes()

        with open(bin_path, "wb") as bin_file:
            bin_file.write(pixel_data)

        print(f"Successfully converted {bmp_path} to {bin_path}")

    except FileNotFoundError:
        print(f"Error: File not found at {bmp_path}")
    except Exception as e:
        print(f"An error occurred: {e}")

# Example usage
bmp_file = "temp_0.bmp"
bin_file = "output_0.bin"
bmp_to_bin(bmp_file, bin_file)