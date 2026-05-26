import sys
import os
import json
import shutil
import subprocess
import cv2
import serial
from datetime import datetime
import pypylon.pylon as py
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QGroupBox, QTextEdit, QCheckBox, QFileDialog,
    QGridLayout, QDialog, QListWidget, QListWidgetItem, QSpacerItem, QSizePolicy
)
from PyQt6.QtGui import QIcon, QColor
from PyQt6.QtCore import Qt

class CameraSettingsDialog(QDialog):
    def __init__(self, file_path):
        super().__init__()
        self.setWindowTitle("Camera Settings")
        self.resize(500, 400)
        layout = QVBoxLayout()
        self.settings_path = file_path
        with open(file_path, 'r') as f:
            self.text = QTextEdit(f.read())
        layout.addWidget(self.text)
        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self.save_settings)
        layout.addWidget(save_btn)
        self.setLayout(layout)

    def save_settings(self):
        with open(self.settings_path, 'w') as f:
            f.write(self.text.toPlainText())
        self.accept()

class PlatformManager(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Platform Manager")
        self.setGeometry(100, 100, 1800, 1000)
        self.selected_cameras = []
        self.devices = []
        self.factory = py.TlFactory.GetInstance()
        self.initUI()

    def initUI(self):
        main_widget = QWidget()
        main_layout = QVBoxLayout()

        # Top Layout: Device Info horizontally + Alignment
        top_layout = QHBoxLayout()
        top_layout.addWidget(self.create_device_info_group())
        top_layout.addWidget(self.create_alignment_group())
        main_layout.addLayout(top_layout)

        # Status Layout
        status_layout = QHBoxLayout()
        status_layout.addWidget(self.create_platform_status_group("DMD and CAM Layout"))
        status_layout.addWidget(self.create_camera_layout_group("4-Camera Layout"))
        main_layout.addLayout(status_layout)

        # Stimulation + Experiment Layout
        stimulation_experiment_layout = QHBoxLayout()
        stimulation_experiment_layout.addWidget(self.create_electrical_stimulation_group())
        stimulation_experiment_layout.addWidget(self.create_experiment_group())
        main_layout.addLayout(stimulation_experiment_layout)

        main_widget.setLayout(main_layout)
        self.setCentralWidget(main_widget)

    def create_device_info_group(self):
        group = QGroupBox("Device Info")
        layout = QHBoxLayout()

        self.default_btn = QPushButton("Set Default Settings")
        self.default_btn.clicked.connect(lambda: self.load_camera_settings("camera_default_settings.json"))
        layout.addWidget(self.default_btn)

        self.change_btn = QPushButton("Change Settings")
        self.change_btn.clicked.connect(lambda: self.open_json_editor("camera_adjustable_settings.json"))
        layout.addWidget(self.change_btn)

        self.toggle_config = QCheckBox("Settings Configured")
        self.toggle_config.stateChanged.connect(self.apply_toggle_setting)
        layout.addWidget(self.toggle_config)

        group.setLayout(layout)
        return group

    def apply_toggle_setting(self):
        if self.toggle_config.isChecked():
            self.load_camera_settings("camera_adjustable_settings.json")
        else:
            self.load_camera_settings("camera_default_settings.json")

    def load_camera_settings(self, path):
        try:
            with open(path, 'r') as f:
                settings = json.load(f)
            print(f"Loaded settings: {settings}")
        except Exception as e:
            print(f"Failed to load settings: {e}")

    def open_json_editor(self, path):
        dlg = CameraSettingsDialog(path)
        dlg.exec()

    def create_alignment_group(self):
        group = QGroupBox("Alignment")
        layout = QVBoxLayout()
        layout.addWidget(QLabel("Alignment Interface Placeholder"))
        group.setLayout(layout)
        return group

    def create_platform_status_group(self, title):
        group = QGroupBox(title)
        layout = QVBoxLayout()
        layout.addWidget(QLabel(f"Image Layout Placeholder: {title}"))
        group.setLayout(layout)
        return group

    def create_camera_layout_group(self, title):
        group = QGroupBox(title)
        layout = QVBoxLayout()
        for i in range(4):
            layout.addWidget(QLabel(f"Camera Position {i+1}"))
        group.setLayout(layout)
        return group

    def create_electrical_stimulation_group(self):
        group = QGroupBox("Electrical Stimulation")
        layout = QVBoxLayout()

        protocol_group = QGroupBox("Protocol")
        protocol_layout = QGridLayout()
        
        protocol_layout.addWidget(QLabel("Frequency:"), 0, 0)
        protocol_layout.addWidget(QLineEdit(), 0, 1)
        protocol_layout.addWidget(QLabel("Hz"), 0, 2)
        protocol_layout.addWidget(QLabel("Duration:"), 1, 0)
        protocol_layout.addWidget(QLineEdit(), 1, 1)
        protocol_layout.addWidget(QLabel("ms"), 1, 2)
        protocol_layout.addWidget(QLabel("Number of Stimulation:"), 2, 0)
        protocol_layout.addWidget(QLineEdit(), 2, 1)
        protocol_layout.addWidget(QLabel("beats"), 2, 2)
        protocol_layout.addWidget(QCheckBox("Continuous pacing"), 3, 0, 1, 3)
        protocol_layout.addWidget(QCheckBox("S2 Stimulation"), 4, 0, 1, 3)
        protocol_layout.addWidget(QLabel("S1-S2 Interval:"), 5, 0)
        protocol_layout.addWidget(QLineEdit(), 5, 1)
        protocol_layout.addWidget(QLabel("ms"), 5, 2)
        protocol_layout.addWidget(QPushButton("Run"), 6, 0)
        protocol_layout.addWidget(QPushButton("Stop"), 6, 1)
        protocol_group.setLayout(protocol_layout)

        apd_group = QGroupBox("APD Restitution")
        apd_layout = QGridLayout()
        apd_layout.addWidget(QLabel("Stimulation per step:"), 0, 0)
        apd_layout.addWidget(QLineEdit(), 0, 1)
        apd_layout.addWidget(QLabel("beats"), 0, 2)
        apd_layout.addWidget(QLabel("Minimum Frequency:"), 1, 0)
        apd_layout.addWidget(QLineEdit(), 1, 1)
        apd_layout.addWidget(QLabel("Hz"), 1, 2)
        apd_layout.addWidget(QLabel("Maximum Frequency:"), 2, 0)
        apd_layout.addWidget(QLineEdit(), 2, 1)
        apd_layout.addWidget(QLabel("Hz"), 2, 2)
        apd_layout.addWidget(QLabel("Frequency Step:"), 3, 0)
        apd_layout.addWidget(QLineEdit(), 3, 1)
        apd_layout.addWidget(QLabel("Hz"), 3, 2)
        apd_layout.addWidget(QPushButton("Run"), 4, 0)
        apd_layout.addWidget(QPushButton("Stop"), 4, 1)
        apd_group.setLayout(apd_layout)

        layout.addWidget(protocol_group)
        layout.addWidget(apd_group)
        group.setLayout(layout)
        return group

    def create_experiment_group(self):
        group = QGroupBox("Experiment")
        layout = QVBoxLayout()
        layout.addWidget(QLabel("Folder name:"))
        layout.addWidget(QLineEdit())
        layout.addWidget(QLabel("Subfolder name:"))
        layout.addWidget(QLineEdit())
        layout.addWidget(QPushButton("Start"))
        layout.addWidget(QPushButton("Stop"))
        layout.addWidget(QPushButton("Interrupt"))
        group.setLayout(layout)
        return group

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = PlatformManager()
    window.show()
    sys.exit(app.exec())

##########################################

import tkinter as tk
from tkinter import ttk, messagebox
import serial
import time
from datetime import datetime
import json
import pypylon.pylon as py
import cv2
import os
import warnings
import subprocess

warnings.filterwarnings("ignore", category=DeprecationWarning)

# Serial connection
port = serial.Serial("COM3", baudrate=9600, timeout=1)

# Global Variables
cam_list = []
cameras = None
selected_cameras = []  # This should hold the actual camera objects!
# settings = {}
base_folder_path = r"C:\Users\leeg\Codes\propeller_gui_project\TestFolder"

global CameraLocation
CameraLocation = {
    "Camera Number 1": "top_00_degrees",
    "Camera Number 2": "top_90_degrees",
    "Camera Number 3": "top_180_degrees",
    "Camera Number 4": "top_270_degrees",
    "Camera Number 5": "bottom_00_degrees",
    "Camera Number 6": "bottom_90_degrees",
    "Camera Number 7": "bottom_180_degrees",
    "Camera Number 8": "bottom_270_degrees"
}

def sendUSB(serial_port, numbers):
    data = []
    for num in numbers:
        if num < 0 or num >= 256 ** 4:
            log_message("Number out of range for 4 bytes (0 to 4294967295)")
            raise ValueError("Number out of range for 4 bytes (0 to 4294967295)")
        datasend = []
        while num > 0:
            datasend_quotient = int(num // 256)
            datasend_remainder = num % 256
            datasend.append(datasend_remainder)
            num = datasend_quotient

        datasend.reverse()
        data.append(len(datasend))
        data.extend(datasend)

    serial_port.write(bytes(data))
    print(f"Sent bytes: {data}")

def send_data():
    """Handles the Start button action"""

    global running
    global frames
    global frame_rate
    global frequency
    global exposure
    global frames
    global camera_serial

    frequency = int(frequency_entry.get())
    exposure = int(exposure_entry.get())
    frames = int(frames_entry.get())


    period = int(1000000 // frequency)      # microseconds 
    
    frame_rate = frequency

    for i, cam in enumerate(cameras):
        camera_serial = cam.DeviceInfo.GetSerialNumber()
        if cam.IsGrabbing():
            cam.StopGrabbing()    
        cam.StartGrabbing(300)
        print(f"Camera {i}({camera_serial}) starts grabbing")

    sendUSB(port, [period, exposure, frames])
    running = True

    # Sequentially grab photos from each camera
    for i, cam in enumerate(cameras):    # Start taking photos one after another
        shoot_photos(cam, frames)
    return


def shoot_photos(camera, frames):
    """Function to grab and save images"""
    log_message(settings)
    log_message(type(settings))
    try :
        MakeMetaDataFile(cameras,settings)
        log_message(f"Cameras finished creating MetaData File.")
    except Exception as e:
        log_message(f"Error sending Metadatafile: {e}")

    converter = py.ImageFormatConverter()
    converter.OutputPixelFormat = py.PixelType_BGR8packed
    converter.OutputBitAlignment = py.OutputBitAlignment_MsbAligned

    frames_grabbed = 0
    while frames_grabbed < frames:
        grab_result = camera.RetrieveResult(1000)  # Timeout set to 1000ms

        if grab_result.GrabSucceeded():
            image = converter.Convert(grab_result)
            img = image.GetArray()

            serial_number = None
            try:
                # Attempt to get the serial number, if available
                serial_number = camera.DeviceInfo.GetSerialNumber()
            except Exception as e:
                print(f"Error getting serial number: {e}")
                serial_number = "Unknown"

            timestamp = datetime.now().strftime('%F_%H%M%S_%f')[:-3]

            filename = f"{serial_number}_{timestamp}_framerate_{frame_rate}.png"
            cv2.imwrite(os.path.join(main_path, filename), img)
            log_message(f"Photos Saved for camera : {serial_number}")
            frames_grabbed += 1
            print("frames grabbed: {frames_grabbed}")

        grab_result.Release()

    log_message(f"Camera with serial number {serial_number} finished grabbing photos.")
    return 

def cancel_process():
    """Handles Cancel button action"""
    global running
    running = False
    sendUSB(port, [1])  # Send cancel signal to propeller
    log_message("Process Cancelled")
    port.close()
    port.open()

def interrupt_process():
    """Handles Interrupt button action"""
    global running
    running = False
    sendUSB(port, [2])  # Send interrupt signal to propeller
    log_message("Process Interrupted")
    port.close()
    port.open()

# Load Camera Settings
def load_camera_settings(file_name):
    global settings
    try:
        with open(file_name, 'r') as f:
           settings = json.load(f)  
            # Apply settings to all selected cameras
        for cam in cameras: #selected_cameras:
            if isinstance(cam, py.InstantCamera):
                apply_camera_settings(cam, settings)
                # log_message(settings)
            else:
                log_message(f"Invalid camera object: {cam}")
    except Exception as e:
        log_message(f"Error loading {file_name}: {e}")
        return

def apply_camera_settings(camera, settings):
    """Apply settings to the camera."""
    try:
        # Apply camera settings
        camera.Gain.SetValue(settings["Gain"])
        camera.TriggerMode.Value = settings["TriggerMode"]
        camera.TriggerSource.Value = settings["TriggerSource"]
        camera.TriggerSelector = settings["TriggerSelector"]
        camera.UserSetSelector = camera.UserSetDefault.Value
        camera.PixelFormat = settings["PixelFormat"]
        camera.ExposureMode.Value = settings["ExposureMode"]
        camera.AcquisitionFrameRate.Value = settings["AcquisitionFrameRate"]
        camera.AcquisitionMode.Value = settings["AcquisitionMode"]
        camera.AcquisitionStart.Execute()
        
        # Log success
        log_message(f"Settings applied to camera {camera.DeviceInfo.GetSerialNumber()}")
    except Exception as e:
        # Log error
        log_message(f"Error applying settings to camera {camera.DeviceInfo.GetSerialNumber()}: {e}")


# Log Message Function
def log_message(message):
    timestamp = datetime.now().strftime('%H:%M:%S %d-%m-%Y')
    log_text.insert(tk.END, f"\u2022 {message}  {timestamp}\n")
    log_text.see(tk.END)


# Identify Cameras
def identify_cameras():
    global devices
    global factory
    listbox.delete(0, tk.END)  # Clear listbox
    factory = py.TlFactory.GetInstance()
    devices = factory.EnumerateDevices()
    
    if not devices:
        log_message("No cameras detected")
        return
    
    for i, d in enumerate(devices):
        listbox.insert(tk.END, f"Camera {i+1}: " + d.GetSerialNumber())
    log_message("All cameras detected!")    


# Toggle Camera Selection
def toggle_camera(event):
    selected = listbox.curselection()
    if not selected:
        return
    index = selected[0]
    camera_id = devices[index].GetSerialNumber()
    if camera_id in selected_cameras:
        selected_cameras.remove(camera_id)
        listbox.itemconfig(index, {'bg': 'white'})
    else:
        selected_cameras.append(camera_id)  # Store the actual camera object?
        listbox.itemconfig(index, {'bg': 'lightgray'})
    print(selected_cameras)
    
    
    
# Open Selected Cameras
def open_selected_cameras():
    global cameras

    cameras = py.InstantCameraArray(len(selected_cameras))
    for i, cam in enumerate(cameras):
        di = py.DeviceInfo()
        print(selected_cameras[i])
        di.SetSerialNumber(selected_cameras[i])
        devices = factory.EnumerateDevices([di,])
        cam.Attach(factory.CreateDevice(devices[0]))
        cam.Open()
        log_message(f"Camera " + devices[0].GetSerialNumber() + " opened")
    # print("devices[0]: "+ f"{devices[0]}")
    # print("devices: "+ f"{devices}")


# Open All Cameras
def open_all_cameras(): 
    for cam in cameras:
        cam.Open()
    log_message("All cameras opened")


# Close All Cameras
def close_all_cameras():
    for cam in cameras:
        cam.Close()
    log_message("All cameras closed")


# Open JSON File
def open_json(file_path):
    try:
        subprocess.run(["notepad.exe", file_path])
    except Exception as e:
        messagebox.showerror("Error", f"Cannot open {file_path}: {e}")


# Create Folder
def create_folder(entry, folder_type):
    global main_path
    global main_folder_name
    global sub_folder_name
    
    name = entry.get().strip()
    if not name:
        messagebox.showwarning("Warning", f"{folder_type} name cannot be empty!")
        return
    
    if folder_type=="Main Folder":
        main_path = os.path.join(base_folder_path, name)
        main_folder_name=name
    elif folder_type=="Sub Folder":
        main_path=os.path.join(main_path,name)  
        sub_folder_name=name
    if not os.path.exists(main_path):
        os.makedirs(main_path)
        log_message(f"{folder_type} '{name}' created")
    else:
        log_message(f"{folder_type} '{name}' already exists")

def MakeMetaDataFile(cameras,settings):
    txt_file_path = os.path.join(main_path, f"MetaData_{main_folder_name}_{sub_folder_name}.txt")
    os.makedirs(main_path, exist_ok=True)
    
    settings = json.dumps(settings, indent=4)  # This creates a pretty-printed version of the JSON

    # settings=list(settings)
    # settings.insert(settings.find(","),"\n")
    # if settings.find(","):
    #     settings.insert("\n")
    # try:
    #     with open(settings, 'r') as f:
    #         settings = json.load(f)  # Load the settings into the 'settings' dictionary
    #         log_message(f"Settings loaded from {settings}")
    # except Exception as e:
    #     log_message(f"Error loading setting file {settings}: {e}")
    #     # settings = {}  # Set settings to empty if there's an error

    with open(txt_file_path, "w") as metafile:
        metafile.write(f"Meta data for file {main_folder_name}/{sub_folder_name}\n")
        # metafile.write(f"Number of Cameras: {len(cameras)}\n")
        metafile.write(f"Cameras used: {', '.join([str(cam.DeviceInfo.GetSerialNumber()) for cam in cameras])}\n")
        # metafile.write(f"Camera settings: {json.dumps(data, indent=4)}\n")
        metafile.write(f"Camera Setup used : {settings}\n")
        metafile.write(f"Exposure time: {exposure}\n")
        metafile.write(f"Frame rate: {frequency}\n")

    log_message(f"Metadata file saved: {txt_file_path}")
    return

# GUI Setup
root = tk.Tk()
root.title("Optical Mapping Control Software")
root.geometry("500x1000")
root.minsize(500,1000)
root.maxsize(500,1000)

# Camera Control Panel
camera_frame = ttk.LabelFrame(root, text="Camera Control Panel")
camera_frame.grid(row=0, column=0, padx=10, pady=10, rowspan=3, sticky="nsew")

listbox = tk.Listbox(camera_frame, height=10, width=20)
listbox.pack()
listbox.bind("<<ListboxSelect>>", toggle_camera)

identify_btn = ttk.Button(camera_frame, text="Identify Cameras", command=identify_cameras)
identify_btn.pack(pady=5)
open_selected_btn = ttk.Button(camera_frame, text="Open Selected Cameras", command=open_selected_cameras)
open_selected_btn.pack(pady=5)
open_all_btn = ttk.Button(camera_frame, text="Open All", command=open_all_cameras)
open_all_btn.pack(pady=5)
close_all_btn = ttk.Button(camera_frame, text="Close All", command=close_all_cameras)
close_all_btn.pack(pady=5)

# Folder Controls
folder_frame = ttk.LabelFrame(root, text="Folder Controls")
folder_frame.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")

main_folder_entry = ttk.Entry(folder_frame, width=30)
main_folder_entry.pack()
main_folder_btn = ttk.Button(folder_frame, text="Create Main Folder", command=lambda: create_folder(main_folder_entry, "Main Folder"))
main_folder_btn.pack(pady=5)

sub_folder_entry = ttk.Entry(folder_frame, width=30)
sub_folder_entry.pack()
sub_folder_btn = ttk.Button(folder_frame, text="Create Sub Folder", command=lambda: create_folder(sub_folder_entry, "Sub Folder"))
sub_folder_btn.pack(pady=5)

# Camera Settings
settings_frame = ttk.LabelFrame(root, text="Camera Settings")
settings_frame.grid(row=1, column=1, padx=10, pady=10, sticky="nsew")

adjust_btn = ttk.Button(settings_frame, text="Adjust Camera Settigngs", command=lambda: open_json("camera_adjustable_settings.json"))
adjust_btn.pack(pady=5)
apply_adjusted_btn = ttk.Button(settings_frame, text="Apply Adjusted Settings", command=lambda: load_camera_settings("camera_adjustable_settings.json"))
apply_adjusted_btn.pack(pady=5)
apply_default_btn = ttk.Button(settings_frame, text="Apply Default Settings", command=lambda: load_camera_settings("camera_default_settings.json"))
apply_default_btn.pack(pady=5)

# Experiment Controls
exp_frame = ttk.LabelFrame(root, text="Experiment Controls")
exp_frame.grid(row=2, column=1, padx=10, pady=10, sticky="nsew")

ttk.Label(exp_frame, text="Frequency:").pack()
frequency_entry = ttk.Entry(exp_frame, width=10)
frequency_entry.pack()

ttk.Label(exp_frame, text="Exposure Time:").pack()
exposure_entry = ttk.Entry(exp_frame, width=10)
exposure_entry.pack()

ttk.Label(exp_frame, text="Number of Frames:").pack()
frames_entry = ttk.Entry(exp_frame, width=10)
frames_entry.pack()

start_btn = ttk.Button(exp_frame, text="Start", command=send_data)
start_btn.pack(pady=5)

cancel_btn = ttk.Button(exp_frame, text="Cancel", command=cancel_process)
cancel_btn.pack(pady=5)

interrupt_btn = ttk.Button(exp_frame, text="Interrupt", command=interrupt_process)
interrupt_btn.pack(pady=5)

# Log Box
log_frame = ttk.LabelFrame(root, text="Log")
log_frame.grid(row=3, column=0, columnspan=2, padx=10, pady=10, sticky="nsew")

log_text = tk.Text(log_frame, height=10, width=90)
log_text.pack()

# Adjust window layout
root.columnconfigure(0, weight=1)
root.columnconfigure(1, weight=2)
root.rowconfigure(3, weight=1)

root.mainloop()
