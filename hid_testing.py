import hid

def find_lightcrafters():
    """
    Finds all connected DLP LightCrafter 4500 devices and prints their details.
    """
    # Vendor ID and Product ID for DLP LightCrafter 4500
    vendor_id = 0x0451
    product_id = 0x6401
    
    # Enumerate all HID devices and filter by VID and PID
    devices = hid.enumerate(vendor_id, product_id)
    
    if not devices:
        print("No DLP LightCrafter 4500 devices found.")
        return
        
    print(f"Found {len(devices)} DLP LightCrafter 4500 devices:")
    
    for i, device in enumerate(devices):
        # The 'serial_number' is a unique identifier for each device
        serial = device.get('serial_number')
        path = device.get('path')
        
        print(f"----------------------------------------")
        print(f"Device {i + 1}:")
        print(f"  Manufacturer: {device.get('manufacturer_string')}")
        print(f"  Product: {device.get('product_string')}")
        print(f"  Serial Number: {serial}")
        print(f"  Path: {path}")

if __name__ == "__main__":
    find_lightcrafters()