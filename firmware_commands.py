from PyQt6.QtCore import QFile, QIODevice, Qt
from PyQt6.QtGui import QImage

import dlpc350_firmware as fw
import dlpc350_bmpparser as bmp

RELEASE_FW_VERSION = 0x030000
PTN_WIDTH = 912
PTN_HEIGHT = 1140
BYTES_PER_PIXEL = 3
MAX_SPLASH_IMAGES = 256

m_added_splash_images = [None for _ in range(MAX_SPLASH_IMAGES)]
m_splash_image_add_index = 0
m_splash_image_count = 0
m_splash_image_added = 0
m_splash_image_removed = 0


def my_file_write(param, data, size):
    """
    Simulazione della funzione My_FileWrite in Python.

    :param param: Oggetto file (ad esempio un BytesIO o un file aperto in modalità binaria)
    :param data: Dati da scrivere come bytearray o None se si desidera solo eseguire seek
    :param size: Dimensione dei dati in byte o posizione di seek se data è None
    :return: 0 se l'operazione ha successo, -1 in caso di errore
    """
    try:
        # Se `data` è None, esegui solo seek
        if data is None:
            param.seek(size)
        else:
            # Scrivi i dati se `size` è maggiore di 0
            if size > 0:
                written_bytes = param.write(data[:size])
                if written_bytes < size:
                    # Se non sono stati scritti tutti i byte richiesti, ritorna errore
                    return -1
        return 0
    except Exception as e:
        print(f"Errore durante la scrittura o il seek: {e}")
        return -1


def my_image_get(param, X, Y, pix, count, buffer):
    if param is None:
        param = None

    if X >= PTN_WIDTH or Y >= PTN_HEIGHT:
        return 0, None
    if X + count > PTN_WIDTH:
        count = PTN_WIDTH - X
    pix[:] = buffer[(X + Y * PTN_WIDTH) * BYTES_PER_PIXEL: (X + Y * PTN_WIDTH + count) * BYTES_PER_PIXEL]

    return 0, pix

import os
def obtain_images_loaded(file):
    if os.path.isfile(file):
        with open(file, 'rb') as f:
            for i in range(MAX_SPLASH_IMAGES):
                m_added_splash_images[i] = None
            p_byte_array = f.read()
            len_data = len(p_byte_array)

            firmware = fw.Dlpc350_firmware()

            ret = firmware.frmw_copy_and_verify_image(p_byte_array, len_data)

            if ret == -2:
                print("ERROR: Flash Table Signature doesn't match! Bad Firmware Image!\n")
                return
            elif ret == -1:
                print("Fatal Error! System Run out of memory\n")
                return

            p_byte_array = None
            if firmware.frmw_get_version_number() & 0xFFFFFF < RELEASE_FW_VERSION:
                print("WARNING: Old version of Firmware detected.\n\nDownload the latest release from http://www.ti.com/tool/dlpr350.")
            print("1")
            splash_count = firmware.frmw_get_splash_count()
            actual_splash_count = splash_count
            print("2")
            if splash_count < 0:
                print("Firmware file image header format not recognized\n")
            else:
                for i in range(splash_count):
                    file_name = f"temp_{i}.bmp"
                    out_file = QFile(file_name)
                    if out_file.open(QIODevice.OpenModeFlag.ReadWrite):
                        splash_image = bmp.bmp_image_t()
                        print("3")
                        ret = firmware.frmw_get_splash_image(i)
                        g_pimage_buffer = firmware.p_image_buffer

                        if ret != 0:
                            out_file.close()
                            if ret == -3:
                                actual_splash_count -= 1
                                continue
                            else:
                                continue

                        _, splash_image = bmp.bmp_init_image(splash_image, PTN_WIDTH, PTN_HEIGHT, 8 * BYTES_PER_PIXEL)
                        _, splash_image, out_file = bmp.bmp_store_image(splash_image, my_file_write, out_file, my_image_get, g_pimage_buffer)
                        out_file.close()
                        m_added_splash_images[i] = out_file.fileName()
                        print("4")
                    else:
                        print("Cannot save pattern image as .bmp to display. Try relocating GUI to a folder that has write permission")

                m_splash_image_add_index = actual_splash_count
                m_splash_image_count = actual_splash_count


        return m_added_splash_images, m_splash_image_add_index, m_splash_image_count

