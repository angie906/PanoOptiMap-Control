import usb.core
import usb.util
# import hid

# Find all devices with TI's LightCrafter VID/PID
devices = usb.core.find(find_all=True, idVendor=0x0451, idProduct=0x6401)
print(devices)
print(type(devices))
for idx, dev in enumerate(devices):
    try:
        serial = usb.util.get_string(dev, dev.iSerialNumber)
    except Exception as e:
        serial = f"(Error reading serial: {e})"

    print(f"Device {idx+1}: Bus {dev.bus}, Address {dev.address}, Serial: {serial}")


# import usb.core
# import usb.util

# # Collect all LightCrafters into a list
# devices = list(usb.core.find(find_all=True, idVendor=0x0451, idProduct=0x6401))
# print(devices[0])

# # # Print number of devices found
# # print(f"Found {len(devices)} LightCrafter(s).")

# # List each device's bus/address
# for idx, dev in enumerate(devices):
#     print(f"Device {idx+1}: Bus {dev.bus}, Address {dev.address}")


# import usb.core
# devs = list(usb.core.find(find_all=True))
# print(f"Total USB devices: {len(devs)}")
# for dev in devs:
#     print(f"VID: {hex(dev.idVendor)}, PID: {hex(dev.idProduct)}")
