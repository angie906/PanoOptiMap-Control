def natsort_imgs(path: str) -> list:
    import glob
    import natsort

    files = glob.glob(f"{path}/*.tiff")

    sorted_tifs = natsort.natsorted(files, key=lambda x: x[1])

    return sorted_tifs

def create_stack(sorted_tifs: list, output_path: str) -> None:
    import tifffile
    import numpy

    # Read all sorted TIFF files and stack them into a 3D array
    image_stack = [tifffile.imread(tif) for tif in sorted_tifs]
    image_stack = numpy.stack(image_stack, axis=0)

    # Save the stacked array as a new TIFF file
    tifffile.imwrite(output_path, image_stack)
    
create_stack(natsort_imgs(r"C:\Users\leeg\Nextcloud\Data\17_02_2026\Experiment_36_o\914"),
             r"C:\Users\leeg\Nextcloud\Data\17_02_2026\Experiment_36_o\914_stack.tiff")