import struct

FLASH_NUM_APP_ADDRS = 4
FLASH_NUM_ASIC_CFG_ADDRS = 4
FLASH_NUM_SEQ_ADDRS = 4
FLASH_NUM_APPL_CFG_ADDRS = 4
FLASH_NUM_OSD_ADDRS = 4
FLASH_NUM_SPLASH_ADDRS = 4
FLASH_NUM_OTHER_ADDRS = 4
FLASH_NUM_SPLASH2_ADDRS = 12
FLASH_NUM_BATCHFILES = 16
FLASH_MAX_APPS = 4


class SPLASH_BLOB_INFO:
    def __init__(self):
        self.blob_offset = 0
        self.blob_size = 0


class SPLASH_HEADER:
    def __init__(self):
        self.signature = 0
        self.image_width = 0
        self.image_height = 0
        self.byte_count = 0
        self.subimg_offset = 0
        self.subimg_end = 0
        self.bg_color = 0
        self.pixel_format = 0
        self.compression = 0
        self.byte_order = 0
        self.chroma_order = 0
        self.pad1 = 0
        self.pad2 = 0
        self.pad3 = 0
        self.pad4 = 0


class SPLASH_SUPER_BINARY_INFO:
    def __init__(self):
        self.sig1 = 0
        self.sig2 = 0
        self.blob_count = 0


class FLASH_BLOCK:
    def __init__(self):
        self.address = 0
        self.byte_count = 0


class FLASH_TABLE:
    def __init__(self):
        self.signature = 0
        self.boot_address = 0
        self.version = 0
        self.free_area_start = 0
        self.app_code = [FLASH_BLOCK() for _ in range(FLASH_NUM_APP_ADDRS)]
        self.asic_config_data = [FLASH_BLOCK() for _ in range(FLASH_NUM_ASIC_CFG_ADDRS)]
        self.sequence = [FLASH_BLOCK() for _ in range(FLASH_NUM_SEQ_ADDRS)]
        self.appl_config_data = [FLASH_BLOCK() for _ in range(FLASH_NUM_APPL_CFG_ADDRS)]
        self.osd_data = [FLASH_BLOCK() for _ in range(FLASH_NUM_OSD_ADDRS)]
        self.splash_data = [FLASH_BLOCK() for _ in range(FLASH_NUM_SPLASH_ADDRS)]
        self.appl_other_binary = [FLASH_BLOCK() for _ in range(FLASH_NUM_OTHER_ADDRS)]
        self.splash_data2 = [FLASH_BLOCK() for _ in range(FLASH_NUM_SPLASH2_ADDRS)]
        self.batch_files = [FLASH_BLOCK() for _ in range(FLASH_NUM_BATCHFILES)]

    @staticmethod
    def from_bytes(data):
        flash_table = FLASH_TABLE()
        flash_table.signature = int.from_bytes(data[0:4], byteorder='little')
        flash_table.boot_address = int.from_bytes(data[4:8], byteorder='little')
        flash_table.version = int.from_bytes(data[8:12], byteorder='little')
        flash_table.free_area_start = int.from_bytes(data[12:16], byteorder='little')
        for i in range(FLASH_NUM_APP_ADDRS):
            flash_table.app_code[i].address = int.from_bytes(data[16 + i * 8:20 + i * 8], byteorder='little')
            flash_table.app_code[i].byte_count = int.from_bytes(data[20 + i * 8:24 + i * 8], byteorder='little')
        for i in range(FLASH_NUM_ASIC_CFG_ADDRS):
            flash_table.asic_config_data[i].address = int.from_bytes(data[48 + i * 8:52 + i * 8], byteorder='little')
            flash_table.asic_config_data[i].byte_count = int.from_bytes(data[52 + i * 8:56 + i * 8], byteorder='little')
        for i in range(FLASH_NUM_SEQ_ADDRS):
            flash_table.sequence[i].address = int.from_bytes(data[80 + i * 8:84 + i * 8], byteorder='little')
            flash_table.sequence[i].byte_count = int.from_bytes(data[84 + i * 8:88 + i * 8], byteorder='little')
        for i in range(FLASH_NUM_APPL_CFG_ADDRS):
            flash_table.appl_config_data[i].address = int.from_bytes(data[112 + i * 8:116 + i * 8], byteorder='little')
            flash_table.appl_config_data[i].byte_count = int.from_bytes(data[116 + i * 8:120 + i * 8], byteorder='little')
        for i in range(FLASH_NUM_OSD_ADDRS):
            flash_table.osd_data[i].address = int.from_bytes(data[144 + i * 8:148 + i * 8], byteorder='little')
            flash_table.osd_data[i].byte_count = int.from_bytes(data[148 + i * 8:152 + i * 8], byteorder='little')
        for i in range(FLASH_NUM_SPLASH_ADDRS):
            flash_table.splash_data[i].address = int.from_bytes(data[176 + i * 8:180 + i * 8], byteorder='little')
            flash_table.splash_data[i].byte_count = int.from_bytes(data[180 + i * 8:184 + i * 8], byteorder='little')
        for i in range(FLASH_NUM_OTHER_ADDRS):
            flash_table.appl_other_binary[i].address = int.from_bytes(data[208 + i * 8:212 + i * 8], byteorder='little')
            flash_table.appl_other_binary[i].byte_count = int.from_bytes(data[212 + i * 8:216 + i * 8], byteorder='little')
        for i in range(FLASH_NUM_SPLASH2_ADDRS):
            flash_table.splash_data2[i].address = int.from_bytes(data[240 + i * 8:244 + i * 8], byteorder='little')
            flash_table.splash_data2[i].byte_count = int.from_bytes(data[244 + i * 8:248 + i * 8], byteorder='little')
        for i in range(FLASH_NUM_BATCHFILES):
            flash_table.batch_files[i].address = int.from_bytes(data[336 + i * 8:340 + i * 8], byteorder='little')
            flash_table.batch_files[i].byte_count = int.from_bytes(data[340 + i * 8:344 + i * 8], byteorder='little')
        return flash_table


class Dlpc350_firmware:
    def __init__(self):
        # Errors
        self.ERROR_NO_MEM_FOR_MALLOC = -1
        self.ERROR_FRMW_FLASH_TABLE_SIGN_MISMATCH = -2
        self.ERROR_NO_SPLASH_IMAGE = -3
        self.ERROR_INIT_NOT_DONE_PROPERLY = -6

        # Variables
        self.flash_table = FLASH_TABLE()
        self.FLASH_TABLE_ADDRESS = 0x00020000
        self.FLASH_TABLE_APP_SIGNATURE = 0x01234567
        self.FLASH_BASE_ADDRESS = 0xF9000000
        self.SPLASH_4LINE_COMPRESSION = 4
        self.SPLASH_RLE_COMPRESSION = 1
        self.SPLASH_UNCOMPRESSED = 0
        self.p_frmw_image_array = None
        self.splash_data_start_flash_address = 0
        self.appl_config_data_flash_address = None
        self.p_image_buffer = None

    def _get_flash_table(self, address):
        start_index = address
        end_index = address + 472
        flash_table_data = self.p_frmw_image_array[start_index:end_index]
        return FLASH_TABLE.from_bytes(flash_table_data)

    def splash_perform_rle_uncompression(self, source_addr, destination_addr, size):
        source_addr = bytearray(source_addr)
        pixel_size = 3
        S = 0
        D = 0

        while S < size:
            ctrl_byte = source_addr[S]
            color_byte = source_addr[S + 1]
            if ctrl_byte == 0:
                if color_byte == 1:
                    break
                elif color_byte == 0:
                    S += 2
                    if S % 4 != 0:
                        pad = 4 - (S % 4)
                        S += pad
                elif color_byte >= 2:
                    S += 2
                    destination_addr += source_addr[S:S + color_byte * pixel_size]
                    D += color_byte * pixel_size
                    S += color_byte * pixel_size
                else:
                    return -1, None, None
            elif ctrl_byte > 0:
                S += 1
                for i in range(ctrl_byte):
                    destination_addr += source_addr[S:S + pixel_size]
                    D += pixel_size
                S += pixel_size
            else:
                return -1, None, None

        size = D

        return 0, size, destination_addr

    def frmw_copy_and_verify_image(self, byte_array, size):
        if self.p_frmw_image_array is not None:
            self.p_frmw_image_array = None
            self.splash_data_start_flash_address = 0
            self.appl_config_data_flash_address = 0

        self.p_frmw_image_array = byte_array[:size]

        flash_table = self._get_flash_table(self.FLASH_TABLE_ADDRESS)
        if flash_table.signature != self.FLASH_TABLE_APP_SIGNATURE:
            self.FLASH_TABLE_ADDRESS = 0x00008000
            flash_table = self._get_flash_table(self.FLASH_TABLE_ADDRESS)
            if flash_table.signature != self.FLASH_TABLE_APP_SIGNATURE:
                self.FLASH_TABLE_ADDRESS = 0x00020000
                flash_table = self._get_flash_table(self.FLASH_TABLE_ADDRESS)
                if flash_table.signature != self.FLASH_TABLE_APP_SIGNATURE:
                    return self.ERROR_FRMW_FLASH_TABLE_SIGN_MISMATCH

        self.splash_data_start_flash_address = flash_table.splash_data[0].address
        self.appl_config_data_flash_address = flash_table.appl_config_data[0].address

        return 0

    def frmw_get_version_number(self):
        if self.appl_config_data_flash_address is None:
            return self.ERROR_INIT_NOT_DONE_PROPERLY

        version_number_bytes = self.p_frmw_image_array[(self.appl_config_data_flash_address - self.FLASH_BASE_ADDRESS):
                                                 (self.appl_config_data_flash_address - self.FLASH_BASE_ADDRESS + 4)]
        version_number = int.from_bytes(version_number_bytes, byteorder='little')

        return version_number

    def frmw_get_splash_count(self):
        splash_data_start_address = self.splash_data_start_flash_address - self.FLASH_BASE_ADDRESS
        binary_info = SPLASH_SUPER_BINARY_INFO()

        binary_info_data = self.p_frmw_image_array[splash_data_start_address:splash_data_start_address + 12]
        binary_info.sig1, binary_info.sig2, binary_info.blob_count = struct.unpack('<III', binary_info_data)

        if binary_info.sig1 == 0x12345678 and binary_info.sig2 == 0x87654321:
            return binary_info.blob_count
        else:
            return -1

    def frmw_get_splash_image(self, index):
        blob_info = SPLASH_BLOB_INFO()
        splash_header = SPLASH_HEADER()

        splash_data_start_address = self.splash_data_start_flash_address - self.FLASH_BASE_ADDRESS
        blob_address = splash_data_start_address + 12 + index * 8
        blob_info_data = self.p_frmw_image_array[blob_address:blob_address + 8]
        blob_info.blob_offset, blob_info.blob_size = struct.unpack('<II', blob_info_data)

        if blob_info.blob_offset == 0xffffffff:
            return self.ERROR_NO_SPLASH_IMAGE
        if blob_info.blob_offset < self.FLASH_BASE_ADDRESS:
            blob_info.blob_offset += 0x03000000

        splash_image_address = blob_info.blob_offset - self.FLASH_BASE_ADDRESS
        splash_header_data = self.p_frmw_image_array[splash_image_address:splash_image_address + 32]
        (splash_header.signature, splash_header.image_width, splash_header.image_height, splash_header.byte_count,
         splash_header.subimg_offset, splash_header.subimg_end, splash_header.bg_color, splash_header.pixel_format,
         splash_header.compression, splash_header.byte_order, splash_header.chroma_order, splash_header.pad1,
         splash_header.pad2, splash_header.pad3, splash_header.pad4) = struct.unpack('<IHHIIIIBBBBBBBB', splash_header_data)

        splash_image_address += 32

        splash_image_size = blob_info.blob_size - 32

        if splash_header.compression == self.SPLASH_4LINE_COMPRESSION:
            four_line_buffer = self.p_frmw_image_array[splash_image_address:splash_image_address + splash_image_size]

            image_buffer = bytearray(splash_header.image_width * splash_header.image_height * 3)

            for i in range(0, splash_header.image_height, 4):
                image_buffer[splash_header.image_width * 3 * i: splash_header.image_width * 3 * (i + 4)] = four_line_buffer[:splash_image_size]

            splash_image_size = splash_header.image_width * splash_header.image_height * 3

        elif splash_header.compression == self.SPLASH_RLE_COMPRESSION:
            #image_buffer = bytearray(splash_header.image_width * splash_header.image_height * 3)
            image_buffer = bytearray([])

            rle_buffer = self.p_frmw_image_array[splash_image_address:splash_image_address + splash_image_size]

            _, splash_image_size, image_buffer = self.splash_perform_rle_uncompression(rle_buffer, image_buffer, splash_image_size)

        elif splash_header.compression == self.SPLASH_UNCOMPRESSED:
            image_buffer = self.p_frmw_image_array[splash_image_address:splash_image_address + splash_image_size]

        line_length = splash_header.image_width * 3
        line_data = bytearray(line_length)
        for i in range(splash_header.image_height):
            line_data[:] = image_buffer[(line_length * i):(line_length * (i + 1))]
            for j in range(splash_header.image_width):
                temp_byte = line_data[j * 3 + 2]
                line_data[j * 3 + 2] = line_data[j * 3 + 1]
                line_data[j * 3 + 1] = temp_byte
            image_buffer[(line_length * i):(line_length * (i + 1))] = line_data

        self.p_image_buffer = image_buffer[:splash_image_size]

        return 0
