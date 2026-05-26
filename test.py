# # dict={}
# # labels=["gain"]

# # for i,label in enumerate(labels):
# #     dict[label]="value"

# # print(dict)


# # import json

# # SET_CAM='camera_default_settings.json'


# # with open(SET_CAM, 'r') as f:
# #     settings=json.load(f)

# # print(int(settings["Gain"]))
# # print(type(int(settings["Gain"])))

# import usb.core
# import usb.util

# dev = usb.core.find(idVendor=0x0451, idProduct=0x6401)  # Adjust if needed

# if dev is None:
#     # print("not working")
#     raise ValueError('Device not found')

# print(dev)

# # if dev.is_kernel_driver_active(0):
# #     dev.detach_kernel_driver(0)

# dev.set_configuration()
# print("configuration completed")

# d= {
#     "Delay": 10,
#     "Start Cameras": 20,
#     "Start DMD": 0,
#     "Stop DMD": 0,
#     "Start Stimulation": 50,
#     "Stop Stimulation": 0
# }

# print(list(d))
# print(d.values())

