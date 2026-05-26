
"""
Initial creation : 17.06.2025
Insturction : 
1. uncomment the line >>> port = serial.Serial("COM15", 9600, timeout=1)
2. uncomment all the lines with "# uncomment later" next to the code  
"""


import ctypes
# ctypes.CDLL('C:\\Users\\leeg\\Nextcloud\\Codes\\software_panoramic\\hidapi.dll')    # laptop 
# ctypes.CDLL('Z:\\M_Nebula\\Coding\\software_panoramic\\hidapi.dll') # MSOT Com

import math
import os
import sys
import time
# import hid
import numpy as np
import nidaqmx
import serial
import json
import shutil
import subprocess
import cv2
import warnings
from datetime import datetime
import pypylon.pylon as py
from PyQt6.QtCore import Qt, QSize, QProcess, pyqtSignal, QTimer, QFile, QIODevice, QSize 
from PyQt6.QtGui import QFont, QPixmap, QIcon, QIntValidator, QImage
from PyQt6.QtWidgets import QInputDialog, QMainWindow, QWidget, QVBoxLayout, QApplication, QCheckBox, QHBoxLayout, QGroupBox, \
    QLineEdit, QFormLayout, QPushButton, QMessageBox, QLabel, QToolButton, QGridLayout, QSpacerItem, QSizePolicy, \
    QListWidget, QDoubleSpinBox, QDialog, QWidget, QTextEdit, QFileDialog, QSpinBox, QFrame, QComboBox, QStackedLayout, \
          QStackedWidget, QTabWidget,QListWidget, QListWidgetItem, QScrollArea, QProgressBar, QRadioButton, QLayout
from PyQt6.QtGui import QColor
from nidaqmx.constants import LineGrouping
from threads import UploadPatternsThread, ShowUploadedImagesThread, AddAndValidateSequenceThreadDMD1, \
    AddAndValidateSequenceThreadDMD2, AddAndValidateSequenceThreadDMD3, AddAndValidateSequenceThreadDMD4, \
    AcquireSingleThread
import json
from support_classes import NotesDialog
import threading
from threads import CheckCameraConnectionThread, CheckDMDConnectionThread, PlaySequenceThread, StartAlignmentThread, \
    StopAlignmentThread, GenerateSequenceThread, EnableDMDThread, SendEnableDMDThread, StartTaskThread, CameraOpenWorkerThread
import support_functions as sf
from configure_dmd import ConfigureDMD
from configure_camera import ConfigureCamera
import style_sheet as ss
from datetime import datetime
import tifffile as tiff
from giotto import Giotto
import dlpc350_commands as comm
from functools import partial 
import pycrafter4500 as pycraft
import procrafter4500
import usb
from usb import core, util



DEFAULT_CURRENT="default_current.json"
DEFAULT_CAM="camera_default_settings.json"
SET_CAM="camera_settings.json"


class DefineSequenceAndControlPlatformGUI(QMainWindow):
    dmd_connected_signal = pyqtSignal()
    stop_condition_signal = pyqtSignal(int)
    enable_preview_signal = pyqtSignal(object, object, object, object)
    stop_experiment_signal = pyqtSignal()
    new_info_signal = pyqtSignal(str, object, str) 


    def __init__(self,file_path):
        super().__init__()

        self.setWindowTitle("Panoramic Optical Mapping Control")
        self.setWindowIcon(QIcon("Icons/panoramic.png"))
        self.setGeometry(100, 50, 400, 190)
        self.settings_path=file_path
        # self.port = serial.Serial("COM14", 9600, timeout=1)   # uncomment later 18.04.2026

        self.input_field_list=[]
        self.selected_camera_ids=[]
        self.selected_cameras = []
        self.devices = []
        self.factory = py.TlFactory.GetInstance()
        self.cameras = ()
        self.camera = [] # was "self.camera = ()" / may have to be changed
        self.preview_timer = QTimer(self)  
        self.all_cam_list = []
        self.camera_parameters = []
        self.protocol_list = []
        self.apd_restitution_list = []
        self.experiment_parameters_list = []
        self.command_parameters_dict = {}
        self.selected_index = None
        self.selected_pattern_image = None

        self.info_labels1 = None
        self.info_labels2 = None
        self.info_labels3 = None
        self.info_labels4 = None

        self.camflag = 0
        self.current_preview_camera = py.InstantCamera()

        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
     # - - - - - - - - - - - - - - - - - - - - - -
        self.local_system = nidaqmx.system.System.local()
        self.daq_board = None
        self.dmd_uploaded = 0
        self.m_added_splash_images = []
        self.command_dict = {
            '0': 0.6,
            '1': 0.6,
            '4': 0.6,
            '5': 0.6,
            '8': 0.6,
            '9': 0.6,
            '12': 0.6,
            '13': 0.6,
        }
        self.m_splash_image_add_index = 0
        self.m_splash_image_count = 0
        self.all_together = False
        self.start_done = False
        self.dmd_connected=[]
        label_size = QSize(550, 400)
         # Caricamento delle immagini principali
        self.image_off = QPixmap("Icons/platform_not_configured.png").scaled(label_size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)  # Immagine con dispositivi spenti
        self.image_on = QPixmap("icons/platform_configured.png").scaled(label_size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)  # Immagine con dispositivi accesi

        self.gi8 = Giotto(self.image_on, self.image_off)
        self.platform_status_label = QLabel()
        self.current_image = QPixmap(200, 200)


        self.update_dmd_connection() 
        self.dmd1 = comm.DMD()
        self.dmd2 = comm.DMD()
        self.dmd3 = comm.DMD()
        self.dmd4 = comm.DMD()

        self.red_pattern_dmd1 = QSpinBox()
        self.blue_pattern_dmd1 = QSpinBox()

        self.show_images_thread = ShowUploadedImagesThread(self)     # parent=self
        self.add_to_lut_dmd1_thread = AddAndValidateSequenceThreadDMD1(self)
        self.add_to_lut_dmd2_thread = AddAndValidateSequenceThreadDMD2(self)
        self.add_to_lut_dmd3_thread = AddAndValidateSequenceThreadDMD3(self)
        self.add_to_lut_dmd4_thread = AddAndValidateSequenceThreadDMD4(self)
        self.progress_bar_lut = QProgressBar()
        self.progress_bar_lut.setValue(0)

        # VARIABLES
        self.experiment_info = {
            "dmd_info": {},
            "cam_info": {},
        }
        self.electrical_stimulation = {}

        self.scan_rate = 10000000                       # Hz

        self.scan_time = 1 / self.scan_rate             # s

        self.cam1 = None
        self.cam2 = None
        self.cam3 = None
        self.cam4 = None
        self.cam5 = None
        self.cam6 = None
        self.cam7 = None
        self.cam8 = None
        self.cameras_connected = []

        # self.file_to_show = "C:\\Users\\leeg\\Nextcloud\\Codes\\software_panoramic\\PatternFolder"

        # self.main_layout.addWidget(widget, row, column)
        # self.device_infos_groupbox = QGroupBox("Device Infos")
        self.alignment_groupbox = QGroupBox("Alignment")
        # self.multicam_status_group = QGroupBox("Multicam Status")        # changed to Multicam Status groupbox 
        # self.electrical_stimulation_groupbox = QGroupBox("Electrical Stimulation")
        self.experiment_groupbox = QGroupBox("Experiment")

        # self.main_layout = QGridLayout()      # change?
        # self.setLayout(self.main_layout)

        # self.main_layout.addWidget(self.self.device_infos_groupbox, 0, 0)   # Top-left
        # self.main_layout.addWidget(self.alignment_groupbox, 0, 1)      # Top-right
        # self.main_layout.addWidget(self.multicam_status_groupbox, 1, 0) # Left-middle
        # self.main_layout.addWidget(self.electrical_stimulation_groupbox, 1, 1) # Right-middle
        # self.main_layout.addWidget(self.experiment_groupbox, 2, 1) # Right-lower corner


        self.experiment_notes_gui = NotesDialog()
        self.control_dmd_gui = None
        self.master_task = None
        self.alignment_task = None
        self.parent_directory = r"D:\MSOT Data\SaveCameraFiles"

        self.today_date = datetime.now().strftime("%Y-%m-%d")

        self.experiment_info["date"] = self.today_date
        self.experiment_info["alignment_done"] = False
        self.experiment_info["stopped_before"] = False

        self.check_cameras_connection_thread = CheckCameraConnectionThread()
        self.check_dmds_connection_thread = CheckDMDConnectionThread()
        self.enable_dmd_thread = EnableDMDThread(parent=self)
        self.generate_sequence_thread = GenerateSequenceThread(parent=self)
        self.play_sequence_thread = PlaySequenceThread(parent=self)
        self.send_enable_dmd_thread = SendEnableDMDThread(parent=self)
        self.start_alignment_thread = StartAlignmentThread(parent=self)
        self.start_task_thread = StartTaskThread(parent=self)
        self.stop_alignment_thread = StopAlignmentThread(parent=self)

        # Main Tab 
        # label11 = QLabel("Content of Tab 11")
        # layout1 = QVBoxLayout()
        # layout1.addWidget(label11)
        # self.tab1.setLayout(self.layout)


        # Camera-related functions
        

        # Create tab pages
        self.tab1 = QWidget()
        self.tab2 = QWidget()

        # Widget layout
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        central_layout=QVBoxLayout(self.central_widget)


        self.layout = QVBoxLayout(self.tab1)
        self.tab_widget = QTabWidget()
        self.tab1.setLayout(self.layout)


        tab2_group = QGroupBox("DMD Pattern Configuration")
        tab2_layout = QVBoxLayout()
        # tab2_layout.addWidget(tab2_group)
        # self.tab2.setLayout(tab2_layout)
        # tab2_group.setLayout(tab2_layout)
    

        # - - - - - - - 
        # Pattern File Upload
        pattern_file_group = QGroupBox("Pattern File Upload")
        pattern_file_group.setFixedWidth(460)
        pattern_file_layout = QVBoxLayout()

        browse_file_layout = QFormLayout()
        self.pattern_file_path = QLineEdit()
        # self.pattern_file_path.setText(r"C:\\Users\\leeg\\Desktop\\flash_firmware")
        self.pattern_file_path.setText(r"Z:\M_Nebula\Coding\software_panoramic\flash_firmware")
        browse_file_layout.addRow("Pattern File:", self.pattern_file_path)

        buttons_layout = QHBoxLayout()
        self.show_patterns_button = QPushButton("Show")
        self.browse_button = QPushButton("Browse")
        buttons_layout.addWidget(self.show_patterns_button)
        buttons_layout.addWidget(self.browse_button)

        self.upload_button = QPushButton("Upload")
        self.upload_button.setEnabled(False)

        uploading_layout = QGridLayout()

        # self.info_labels1 = QLabel("Not Started")
        # self.info_labels2 = QLabel("Not Started")
        # self.info_labels3 = QLabel("Not Started")
        # self.info_labels4 = QLabel("Not Started")

        icon = QIcon("Icons/dmd_icon.ico")
        self.dmd1_icon_upload = QToolButton()
        self.dmd1_icon_upload.setText("DMD 1")
        self.dmd1_icon_upload.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.dmd1_icon_upload.setIcon(icon)
        self.progress_bar_dmd1 = QProgressBar()
        self.progress_bar_dmd1.setFixedWidth(150)
        self.progress_bar_dmd1.setValue(0)

        self.dmd2_icon_upload = QToolButton()
        self.dmd2_icon_upload.setText("DMD 2")
        self.dmd2_icon_upload.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.dmd2_icon_upload.setIcon(icon)
        self.progress_bar_dmd2 = QProgressBar()
        self.progress_bar_dmd2.setFixedWidth(150)
        self.progress_bar_dmd2.setValue(0)

        self.dmd3_icon_upload = QToolButton()
        self.dmd3_icon_upload.setText("DMD 3")
        self.dmd3_icon_upload.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.dmd3_icon_upload.setIcon(icon)
        self.progress_bar_dmd3 = QProgressBar()
        self.progress_bar_dmd3.setFixedWidth(150)
        self.progress_bar_dmd3.setValue(0)

        self.dmd4_icon_upload = QToolButton()
        self.dmd4_icon_upload.setText("DMD 4")
        self.dmd4_icon_upload.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.dmd4_icon_upload.setIcon(icon)
        self.progress_bar_dmd4 = QProgressBar()
        self.progress_bar_dmd4.setFixedWidth(150)
        self.progress_bar_dmd4.setValue(0)

        uploading_layout.addWidget(self.dmd1_icon_upload, 0, 0)
        uploading_layout.addWidget(self.progress_bar_dmd1, 0, 1)
        # uploading_layout.addWidget(self.info_labels1, 0, 2)

        uploading_layout.addWidget(self.dmd2_icon_upload, 1, 0)
        uploading_layout.addWidget(self.progress_bar_dmd2, 1, 1)
        # uploading_layout.addWidget(self.info_labels2, 1, 2)

        uploading_layout.addWidget(self.dmd3_icon_upload, 2, 0)
        uploading_layout.addWidget(self.progress_bar_dmd3, 2, 1)
        # uploading_layout.addWidget(self.info_labels3, 2, 2)

        uploading_layout.addWidget(self.dmd4_icon_upload, 3, 0)
        uploading_layout.addWidget(self.progress_bar_dmd4, 3, 1)
        # uploading_layout.addWidget(self.info_labels4, 3, 2)

        pattern_file_layout.addLayout(browse_file_layout)
        pattern_file_layout.addLayout(buttons_layout)
        pattern_file_layout.addWidget(self.upload_button)
        pattern_file_layout.addLayout(uploading_layout)
        pattern_file_layout.addStretch()

        pattern_file_group.setLayout(pattern_file_layout)

        # Patterns Uploaded
        patterns_uploaded_group = QGroupBox("Patterns Uploaded")
        patterns_uploaded_group.setFixedHeight(420)
        patterns_uploaded_layout = QVBoxLayout()

        modify_file_layout = QHBoxLayout()

        images_infos_layout = QFormLayout()
        self.original_images_label = QLabel(str(self.m_splash_image_count))
        self.images_added_label = QLabel("0")
        self.images_removed_label = QLabel("0")
        self.total_images_label = QLabel(str(self.m_splash_image_count))
        images_infos_layout.addRow("<b>- Original Images</b>:", self.original_images_label)
        images_infos_layout.addRow("<b>- Images Added</b>:", self.images_added_label)
        images_infos_layout.addRow("<b>- Images Removed</b>:", self.images_removed_label)
        images_infos_layout.addRow("<b>- Total Images</b>:", self.total_images_label)

        change_remove_layout = QVBoxLayout()
        self.select_index_spinbox = QSpinBox()
        self.select_index_spinbox.setRange(0, self.m_splash_image_count - 1)
        self.select_index_spinbox.setFixedWidth(70)
        change_remove_buttons_layout = QHBoxLayout()
        self.change_pattern_button = QPushButton("Change")
        self.change_pattern_button.setFixedWidth(70)
        self.remove_pattern_button = QPushButton("Remove")
        self.remove_pattern_button.setFixedWidth(70)
        change_remove_buttons_layout.addWidget(self.change_pattern_button)
        change_remove_buttons_layout.addWidget(self.remove_pattern_button)
        change_remove_layout.addWidget(self.select_index_spinbox, alignment=Qt.AlignmentFlag.AlignCenter)
        change_remove_layout.addLayout(change_remove_buttons_layout)
        self.change_pattern_button.clicked.connect(self.change_patterns)

        self.add_pattern_button = QPushButton("Add Pattern to File")
        self.add_pattern_button.setFont(QFont("Arial", 14))
        self.add_pattern_button.setFixedSize(200, 65)

        spacer = QSpacerItem(200, 20, QSizePolicy.Policy.Minimum)
        modify_file_layout.addLayout(images_infos_layout)
        modify_file_layout.addLayout(change_remove_layout)
        modify_file_layout.addItem(spacer)
        modify_file_layout.addWidget(self.add_pattern_button)

        self.show_patterns_area = QScrollArea()
        self.show_patterns_area.setFixedHeight(290)
        self.show_patterns_area.setWidgetResizable(True)
        container = QWidget()
        self.show_pattern_layout = QHBoxLayout(container)

        self.show_patterns_area.setWidget(container)

        patterns_uploaded_layout.addLayout(modify_file_layout)
        patterns_uploaded_layout.addWidget(self.show_patterns_area)

        patterns_uploaded_group.setLayout(patterns_uploaded_layout)




        layout2_top_group=QGroupBox()
        layout2_top_layout=QHBoxLayout()
        layout2_bottom_group=QGroupBox()
        layout2_bottom_layout=QHBoxLayout()

        tab2_layout.addWidget(layout2_top_group,1)
        tab2_layout.addWidget(layout2_bottom_group,1)
      
        layout2_top_group.setLayout(layout2_top_layout)
        layout2_bottom_group.setLayout(layout2_bottom_layout)
       
        layout2_top_layout.addWidget(pattern_file_group)
        layout2_top_layout.addWidget(patterns_uploaded_group)

        self.tab2.setLayout(tab2_layout)
        # layout2.addLayout(layout2_top)
        # layout2.addLayout(layout2_bottom)

        # - - - - - - - 

        # Add tabs to the tab widget
        self.tab_widget.addTab(self.tab1, "Control")
        # self.tab_widget.addTab(self.tab2, "Settings")
        
        # self.layout.addWidget(self.tab_widget)    # uncomment if "settings" tab needed
        
        central_layout.addWidget(self.tab_widget)

        self.tab_widget.setStyleSheet("""
        QTabBar::tab {
            background: white;
            color: black;
            padding: 3px;
            border: 1px;
            border-top-left-radius: 5px;
            border-top-right-radius: 5px;
            border-bottom-right-radius: 5px;
            border-bottom-left-radius: 5px;
        }

        QTabBar::tab:selected {
            background: #0000FF; /* Blue */
            color: white;
        }

        QTabBar::tab:hover {
            background: #d3d3d3;
        }
        """)



        # UPPER LAYOUT
        upper_layout = QHBoxLayout()

        # Phase manager
        phase_manager_group = QGroupBox("Phase Manager")
        phase_manager_group.setFixedHeight(300)
        phase_manager_layout = QVBoxLayout()

        checkbox_font = QFont("Arial", 12)
    
        groupbox_layout = QHBoxLayout()
        self.pre_ill_group = QGroupBox()
        self.pre_ill_group.setStyleSheet("""
                QGroupBox {
                    background-color: #f0f0f0;
                    border: 2px solid gray;
                    border-radius: 10px;
                    margin-top: 15px;
                    box-shadow: 2px 2px 10px rgba(0, 0, 0, 0.2); 
                }
            """)
        pre_ill_layout = QVBoxLayout()
        self.pre_ill_phase_check = QCheckBox("Pre-Illumination")
        ss.update_checkbox_style(self.pre_ill_phase_check)
        self.pre_ill_phase_check.setFont(checkbox_font)
        self.pre_ill_phase_check.setCursor(Qt.CursorShape.PointingHandCursor)
        form_layout = QFormLayout()
        self.pre_ill_time_line = QLineEdit()
        ss.update_lineedit_style(self.pre_ill_time_line)
        self.pre_ill_time_line.setValidator(QIntValidator())
        self.pre_ill_time_line.setEnabled(False)
        self.label1 = QLabel("Time (ms):")
        self.label1.setStyleSheet("""
                                QLabel {
                                    background-color: #f0f0f0;
                                }
                            """)
        form_layout.addRow(self.label1, self.pre_ill_time_line)
        pre_ill_layout.addWidget(self.pre_ill_phase_check)
        pre_ill_layout.addLayout(form_layout)
        self.pre_ill_group.setLayout(pre_ill_layout)

        self.pre_stim_group = QGroupBox()
        self.pre_stim_group.setStyleSheet("""
                        QGroupBox {
                            background-color: #f0f0f0;
                            border: 2px solid gray;
                            border-radius: 10px;
                            margin-top: 15px;
                            box-shadow: 2px 2px 10px rgba(0, 0, 0, 0.2); 
                        }
                    """)
        pre_stim_layout = QVBoxLayout()
        self.pre_stim_phase_check = QCheckBox("Pre-Stimulation")
        ss.update_checkbox_style(self.pre_stim_phase_check)
        self.pre_stim_phase_check.setFont(checkbox_font)
        self.pre_stim_phase_check.setCursor(Qt.CursorShape.PointingHandCursor)
        form_layout = QFormLayout()
        self.pre_stim_time_line = QLineEdit()
        ss.update_lineedit_style(self.pre_stim_time_line)
        self.pre_stim_time_line.setValidator(QIntValidator())
        self.pre_stim_time_line.setEnabled(False)
        self.label2 = QLabel("Time (ms):")
        self.label2.setStyleSheet("""
                            QLabel {
                                background-color: #f0f0f0;
                            }
                        """)
        form_layout.addRow(self.label2, self.pre_stim_time_line)
        pre_stim_layout.addWidget(self.pre_stim_phase_check)
        pre_stim_layout.addLayout(form_layout)
        self.pre_stim_group.setLayout(pre_stim_layout)

        self.stim_group = QGroupBox()
        self.stim_group.setStyleSheet("""
                        QGroupBox {
                            background-color: #f0f0f0;
                            border: 2px solid gray;
                            border-radius: 10px;
                            margin-top: 15px;
                            box-shadow: 2px 2px 10px rgba(0, 0, 0, 0.2); 
                        }
                    """)
        stim_layout = QVBoxLayout()
        self.stim_phase_check = QCheckBox("Stimulation")
        ss.update_checkbox_style(self.stim_phase_check)
        self.stim_phase_check.setFont(checkbox_font)
        self.stim_phase_check.setCursor(Qt.CursorShape.PointingHandCursor)
        form_layout = QFormLayout()
        self.stim_time_line = QLineEdit()
        ss.update_lineedit_style(self.stim_time_line)
        self.stim_time_line.setValidator(QIntValidator())
        self.stim_time_line.setEnabled(False)
        self.label3 = QLabel("Time (ms):")
        self.label3.setStyleSheet("""
                                QLabel {
                                    background-color: #f0f0f0;
                                }
                            """)
        form_layout.addRow(self.label3, self.stim_time_line)
        stim_layout.addWidget(self.stim_phase_check)
        stim_layout.addLayout(form_layout)
        self.stim_group.setLayout(stim_layout)

        self.post_stim_group = QGroupBox()
        self.post_stim_group.setStyleSheet("""
                                QGroupBox {
                                    background-color: #f0f0f0;
                                    border: 2px solid gray;
                                    border-radius: 10px;
                                    margin-top: 15px;
                                    box-shadow: 2px 2px 10px rgba(0, 0, 0, 0.2); 
                                }
                            """)
        post_stim_layout = QVBoxLayout()
        self.post_stim_phase_check = QCheckBox("Post-Stimulation")
        ss.update_checkbox_style(self.post_stim_phase_check)
        self.post_stim_phase_check.setFont(checkbox_font)
        self.post_stim_phase_check.setCursor(Qt.CursorShape.PointingHandCursor)
        form_layout = QFormLayout()
        self.post_stim_time_line = QLineEdit()
        ss.update_lineedit_style(self.post_stim_time_line)
        self.post_stim_time_line.setValidator(QIntValidator())
        self.post_stim_time_line.setEnabled(False)
        self.label4 = QLabel("Time (ms):")
        self.label4.setStyleSheet("""
                                    QLabel {
                                        background-color: #f0f0f0;
                                    }
                                """)
        form_layout.addRow(self.label4, self.post_stim_time_line)
        post_stim_layout.addWidget(self.post_stim_phase_check)
        post_stim_layout.addLayout(form_layout)
        self.post_stim_group.setLayout(post_stim_layout)

        width = 200
        self.pre_ill_group.setFixedWidth(width)
        self.pre_stim_group.setFixedWidth(width)
        self.stim_group.setFixedWidth(width)
        self.post_stim_group.setFixedWidth(width)

        groupbox_layout.addWidget(self.pre_ill_group)
        groupbox_layout.addWidget(self.pre_stim_group)
        groupbox_layout.addWidget(self.stim_group)
        groupbox_layout.addWidget(self.post_stim_group)

        duty_cycle_layout = QHBoxLayout()
        red_duty_cycle_layout = QFormLayout()
        self.red_power_value = QDoubleSpinBox()
        self.red_power_value.setFixedWidth(80)
        self.red_power_value.setRange(0.0, 2.1)
        self.red_power_value.setSingleStep(0.1)
        self.red_power_value.setDecimals(1)
        self.red_power_value.setValue(2.1)

        label_font = QFont("Arial", 10, QFont.Weight.Bold)

        red_power_label = QLabel("Red LED Intensity (mW/mm<sup>2</sup>):")
        red_power_label.setFont(label_font)
        red_power_label.setStyleSheet("""                   
                                    QLabel {
                                        color: #333;
                                        font-size: 11pt;
                                    }
                                """)
        red_dutycycle_label = QLabel("Duty Cycle Value (%):")
        red_dutycycle_label.setFont(QFont("Arial", 10))
        red_dutycycle_label.setStyleSheet("""                   
                                            QLabel {
                                                color: #333;
                                                font-size: 11pt;
                                            }
                                        """)
        self.red_dutycycle_value = QLabel("50.0 %")

        red_duty_cycle_layout.addRow(red_power_label, self.red_power_value)
        red_duty_cycle_layout.addRow(red_dutycycle_label, self.red_dutycycle_value)

        blue_duty_cycle_layout = QFormLayout()
        self.blue_power_value = QDoubleSpinBox()
        self.blue_power_value.setFixedWidth(80)
        self.blue_power_value.setRange(0.0, 0.7)
        self.blue_power_value.setSingleStep(0.1)
        self.blue_power_value.setDecimals(1)
        self.blue_power_value.setValue(0.7)

        blue_power_label = QLabel("Blue LED Intensity (mW/mm<sup>2</sup>):")
        blue_power_label.setFont(label_font)
        blue_power_label.setStyleSheet("""                   
                            QLabel {
                                color: #333;
                                font-size: 11pt;
                            }
                        """)
        blue_dutycycle_label = QLabel("Duty Cycle Value (%):")
        blue_dutycycle_label.setFont(QFont("Arial", 10))
        blue_dutycycle_label.setStyleSheet("""                   
                                            QLabel {
                                                color: #333;
                                                font-size: 11pt;
                                            }
                                        """)
        self.blue_dutycycle_value = QLabel("50.0 %")

        blue_duty_cycle_layout.addRow(blue_power_label, self.blue_power_value)
        blue_duty_cycle_layout.addRow(blue_dutycycle_label, self.blue_dutycycle_value)

        duty_cycle_layout.addLayout(red_duty_cycle_layout)
        duty_cycle_layout.addLayout(blue_duty_cycle_layout)

        buttons_layout = QHBoxLayout()
        self.generate_sequence_button = QPushButton("SEND SEQUENCE")
        self.generate_sequence_button.setFont(QFont("Arial", 14))
        self.generate_sequence_button.setFixedSize(250, 50)

        self.clear_sequence_button = QPushButton("CLEAR SEQUENCE")
        self.clear_sequence_button.setFont(QFont("Arial", 14))
        self.clear_sequence_button.setFixedSize(250, 50)

        buttons_layout.addWidget(self.generate_sequence_button, alignment=Qt.AlignmentFlag.AlignCenter)
        buttons_layout.addWidget(self.clear_sequence_button, alignment=Qt.AlignmentFlag.AlignCenter)

        phase_manager_layout.addLayout(groupbox_layout)
        phase_manager_layout.addLayout(duty_cycle_layout)
        phase_manager_layout.addLayout(buttons_layout)
        phase_manager_group.setLayout(phase_manager_layout)




        # Electrical Stimulation
        self.stim_group = QGroupBox("Electrical Stimulation")
        self.stim_group.setFixedWidth(580)
        self.stim_layout = QHBoxLayout()

        # self.constant_group = QGroupBox()
        self.protocol_group=QGroupBox("Protocol")
        self.protocol_layout=QGridLayout()
        # self.protocol_group.setFixedSize(300,150)

        #self.constant_group.setFixedSize(300, 150)
        self.stim_group.setStyleSheet("""
                                        QGroupBox {
                                            background-color: #ffffff;
                                            border: 2px solid blue;
                                            border-radius: 10px;
                                            margin-top: 15px;
                                            box-shadow: 2px 2px 10px rgba(0, 0, 0, 0.2); 
                                        }
                                    """)
        # radio button for delay 

        self.protocol_delay_layout=QGridLayout()
        self.protocol_delay=QRadioButton('delay',self)
        self.protocol_delay.setStyleSheet("""
            QRadioButton {
                background-color: white;
                color: black;
                border: 2px white;
                border-radius: 10px;
                padding: 3px;
            }
        """) 

        self.protocol_delay.clicked.connect(lambda: self.update(1))
        # self.result_label=QLabel('',self)
        # self.protocol_layout.addWidget(self.result_label,8,0,1,3)
        self.delay_input_label = QLabel("Delay:")
        self.delay_unit_label = QLabel("ms")

        self.delay_input = QLineEdit()
        
        
        # delay_text=self.delay_input.text()
        # print(f"delay is : {int(delay_text)}")
        self.delay_input.setFixedWidth(60)
        self.delay_input.hide()
        self.delay_input_label.hide()
        self.delay_unit_label.hide()

        self.protocol_delay_layout.addWidget(self.protocol_delay,0,0)
        self.protocol_delay_layout.addWidget(self.delay_input_label,0,1)
        self.protocol_delay_layout.addWidget(self.delay_input,0,2)
        self.protocol_delay_layout.addWidget(self.delay_unit_label,0,3)
     

        self.protocol_param=[]

        self.input_field1 = QLineEdit()
        self.input_field2 = QLineEdit()
        self.input_field3 = QLineEdit()
        self.input_field4 = QLineEdit()

        self.protocol_layout.addWidget(QLabel("Frequency:"), 0, 0, 1, 2)
        self.protocol_layout.addWidget(self.input_field1, 0, 2)
        self.protocol_param.append(self.input_field1)
        self.protocol_layout.addWidget(QLabel("Hz"), 0, 3)
        self.protocol_layout.addWidget(QLabel("Duration:"), 1, 0)
        self.protocol_layout.addWidget(self.input_field2, 1, 2)
        self.protocol_param.append(self.input_field2)
        self.protocol_layout.addWidget(QLabel("ms"), 1, 3)
        self.protocol_layout.addWidget(QLabel("Num of Stimulation:"), 2, 0, 1, 2)
        self.protocol_layout.addWidget(self.input_field3, 2, 2)
        self.protocol_param.append(self.input_field3)
        self.protocol_layout.addWidget(QLabel("beats"), 2, 3)
        self.checkbox1=QCheckBox("Continuous pacing")
        self.checkbox2=QCheckBox("S2 Stimulation")
        self.protocol_layout.addWidget(self.checkbox1, 3, 0, 1, 3)
        self.protocol_layout.addWidget(self.checkbox2, 4, 0, 1, 3)
        self.protocol_layout.addWidget(QLabel("S1-S2 Interval:"), 5, 0)
        self.protocol_layout.addWidget(self.input_field4, 5, 2)
        self.protocol_param.append(self.input_field4)
        self.protocol_layout.addWidget(QLabel("ms"), 5, 3)
        self.protocol_set_button=QPushButton("Set")
        self.protocol_run_button=QPushButton("Run")
        self.protocol_stop_button=QPushButton("Stop")
        self.protocol_interrupt_button=QPushButton("Interrupt")

        self.is_interrupt=False
        self.protocol_interrupt_button.setEnabled(False)
        self.protocol_interrupt_button.clicked.connect(lambda: self.interrupt_stimulation(1,self.is_interrupt))
  
        self.protocol_layout.addWidget(self.protocol_set_button,6, 0)
        self.protocol_layout.addWidget(self.protocol_run_button, 6, 1)
        self.protocol_layout.addWidget(self.protocol_stop_button, 6, 2)  
        self.protocol_layout.addWidget(self.protocol_interrupt_button, 6, 3)


        self.protocol_set_button.clicked.connect(lambda: self.stim_set_param_list(1))    # uncomment later
        self.protocol_run_button.clicked.connect(self.run_protocol)    # uncomment later
        self.protocol_stop_button.clicked.connect(lambda: self.sendUSB(self.port,[10]))  
        




        protocol_combined_layout=QVBoxLayout()
        protocol_combined_layout.addLayout(self.protocol_delay_layout) 
        protocol_combined_layout.addLayout(self.protocol_layout)
        self.protocol_group.setLayout(protocol_combined_layout)

        # self.apd_delay_container=QGroupBox()
        self.apd_delay_layout=QGridLayout()
        # self.apd_delay_group=QGroupBox()
        # self.apd_delay_group.setFixedHeight(50)
        # self.apd_delay_container.setLayout(self.apd_delay_layout)
        # self.apd_delay_container.setFixedHeight(40)
        self.apd_delay=QRadioButton('delay',self)
        self.apd_delay.setStyleSheet("""
            QRadioButton {
                background-color: white;
                color: black;
                border: 2px white;
                border-radius: 10px;
                padding: 3px;
            }
        """)

        self.apd_delay.clicked.connect(lambda: self.update(2))
        # self.result_label=QLabel('',self)
        # self.protocol_layout.addWidget(self.result_label,8,0,1,3)
        self.apd_input_label = QLabel("Delay:")
        self.apd_unit_label = QLabel("ms")

        self.apd_input = QLineEdit()
        self.apd_input.setFixedWidth(60)
        self.apd_input.hide()
        self.apd_input_label.hide()
        self.apd_unit_label.hide()

        self.apd_delay_layout.addWidget(self.apd_delay,0,0)
        self.apd_delay_layout.addWidget(self.apd_input_label,0,1)
        self.apd_delay_layout.addWidget(self.apd_input,0,2)
        self.apd_delay_layout.addWidget(self.apd_unit_label,0,3)

        # self.apd_delay_group.setLayout(self.apd_delay_layout)
       

        # self.apd_input.hide()
        # self.apd_input_label.hide()
        # self.apd_unit_label.hide()


        self.apd_param=[]
        self.input_field1=QLineEdit()
        self.input_field2=QLineEdit()
        self.input_field3=QLineEdit()
        self.input_field4=QLineEdit()

        self.apd_group = QGroupBox("APD Restitution")
        self.apd_layout = QGridLayout()
        self.apd_layout.addWidget(QLabel("Stimulation per step:"), 0, 0, 1, 2)
        self.apd_layout.addWidget(self.input_field1, 0, 2)
        self.apd_param.append(self.input_field1)
        self.apd_layout.addWidget(QLabel("beats"), 0, 3)
        self.apd_layout.addWidget(QLabel("Minimum Frequency:"), 1, 0, 1, 2)
        self.apd_layout.addWidget(self.input_field2, 1, 2)
        self.apd_param.append(self.input_field2)
        self.apd_layout.addWidget(QLabel("Hz"), 1, 3)
        self.apd_layout.addWidget(QLabel("Maximum Frequency:"), 2, 0, 1, 2)
        self.apd_layout.addWidget(self.input_field3, 2, 2)
        self.apd_param.append(self.input_field3)
        self.apd_layout.addWidget(QLabel("Hz"), 2, 3)
        self.apd_layout.addWidget(QLabel("Frequency Step:"), 3, 0, 1, 2)
        self.apd_layout.addWidget(self.input_field4, 3, 2)
        self.apd_param.append(self.input_field4)
        self.apd_layout.addWidget(QLabel("Hz"), 3, 3)
        self.apd_run_button=QPushButton("Run")
        self.apd_run_button.clicked.connect(self.run_APD_restitution)
        self.apd_stop_button=QPushButton("Stop")
        self.apd_set_button=QPushButton("Set")
        # self.apd_stop_button.clicked.connect(lambda: self.sendUSB(self.port, [106]))
        self.apd_interrupt_button=QPushButton("Interrupt")
        self.apd_interrupt_button.setStyleSheet("""QRadioButton{
                                    border: 1px;
                                    font-size: 10px;}""")
        self.apd_interrupt_button.setEnabled(False)
        self.apd_interrupt_button.clicked.connect(lambda: self.interrupt_stimulation(2,self.is_interrupt))
        self.apd_layout.addWidget(self.apd_set_button, 4, 0)
        self.apd_layout.addWidget(self.apd_run_button, 4, 1)
        self.apd_layout.addWidget(self.apd_stop_button, 4, 2)
        self.apd_layout.addWidget(self.apd_interrupt_button, 4, 3)
        # self.apd_group.setLayout(self.apd_layout)

        self.apd_set_button.clicked.connect(lambda: self.stim_set_param_list(2))    # uncomment later

        self.apd_run_button.clicked.connect(self.run_APD_restitution) # uncomment later
        self.apd_stop_button.clicked.connect(lambda: self.sendUSB(self.port,[10])) # uncomment later (self.port,[1]))

        apd_combined_layout=QVBoxLayout()
        apd_combined_layout.addLayout(self.apd_delay_layout) 
        apd_combined_layout.addLayout(self.apd_layout)
        self.apd_group.setLayout(apd_combined_layout)

        self.stim_layout.addWidget(self.protocol_group)
        self.stim_layout.addWidget(self.apd_group)
        self.stim_group.setLayout(self.stim_layout)



        # Device Infos
        self.device_infos_group = QGroupBox("Device Infos")
        # self.device_infos_group.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        # ss.update_groupbox_style(self.device_infos_group, mode="subgroup")
        # self.device_infos_group.setFixedWidth(240)
        device_infos_layout = QHBoxLayout()

        device_infos_left_layout=QVBoxLayout()
        device_infos_layout.addLayout(device_infos_left_layout)
        device_infos_left_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        # pcie_connection_layout=QVBoxLayout()
        # pcie_connection_layout.addWidget()
        self.pcie_connection_label = QLabel()
        self.pcie_connection_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.pcie_connection_label.setFixedSize(110, 120)
        pixmap = QPixmap("Icons/pcie.png").scaled(self.pcie_connection_label.size(), Qt.AspectRatioMode.KeepAspectRatio)
        self.pcie_connection_label.setPixmap(pixmap)
        self.connection_status_button = QPushButton("Not Connected")
        self.connection_status_button.setFont(QFont("Arial", 11))
        self.connection_status_button.setStyleSheet("""
                                                    QPushButton {
                                                        border: 2px solid red;
                                                        border-radius: 10px;
                                                        background-color: #ffcccc;
                                                        padding: 10px;
                                                    }
                                                    QPushButton:hover {
                                                        background-color: #ffcccc;
                                                    }
                                                    QPushButton:pressed {
                                                        background-color: #ffcccc;
                                                    }
                                                """)
        self.connection_status_button.setFixedWidth(150)
        self.connection_status_button.setIcon(QIcon("Icons/led_red.png"))

        all_to_zero_layout = QHBoxLayout()
        self.all_set_zero_status = QPushButton()
        self.all_set_zero_status.setStyleSheet("""
                                                    QPushButton {
                                                        border: 2px solid black;
                                                        border-radius: 5px;
                                                        background-color: #f0f0f0;
                                                        padding: 2px;
                                                    }
                                                    QPushButton:hover {
                                                        background-color: #f0f0f0;
                                                    }
                                                    QPushButton:pressed {
                                                        background-color: #f0f0f0;
                                                    }
                                                """)
        self.all_set_zero_status.setIcon(QIcon("Icons/led_gray.png"))
        self.all_set_zero_label = QLabel("Setting Lines to 0...")
        self.all_set_zero_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        spacer = QSpacerItem(40, 30, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)
        all_to_zero_layout.setAlignment(Qt.AlignmentFlag.AlignRight)
        all_to_zero_layout.addItem(spacer)
        all_to_zero_layout.addWidget(self.all_set_zero_status,alignment=Qt.AlignmentFlag.AlignCenter)
        all_to_zero_layout.addWidget(self.all_set_zero_label,alignment=Qt.AlignmentFlag.AlignCenter)
        all_to_zero_layout.addStretch()
        all_to_zero_container=QWidget()
        all_to_zero_container.setLayout(all_to_zero_layout)

        # self.update_connection_status()

        device_infos_left_layout.addWidget(self.pcie_connection_label,alignment=Qt.AlignmentFlag.AlignCenter)
        device_infos_left_layout.addWidget(self.connection_status_button,alignment=Qt.AlignmentFlag.AlignCenter)
        device_infos_left_layout.addWidget(all_to_zero_container, alignment=Qt.AlignmentFlag.AlignCenter)
        device_infos_left_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        device_infos_left_layout.setContentsMargins(10, 20, 10, 20)


        dmd_connection_layout = QGridLayout()
        device_infos_layout.addLayout(dmd_connection_layout)
        icon = QIcon("Icons/dmd_icon.ico")
        self.dmd1_connection = QToolButton()
        self.dmd1_connection.setFixedSize(80, 80)
        self.dmd1_connection.setText("DMD 1")
        self.dmd1_connection.setFont(QFont("Arial", 10))
        self.dmd1_connection.setIcon(icon)
        self.dmd1_connection.setIconSize(QSize(50, 50))
        self.dmd1_connection.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.dmd2_connection = QToolButton()
        self.dmd2_connection.setFixedSize(80, 80)
        self.dmd2_connection.setText("DMD 2")
        self.dmd2_connection.setFont(QFont("Arial", 10))
        self.dmd2_connection.setIcon(icon)
        self.dmd2_connection.setIconSize(QSize(50, 50))
        self.dmd2_connection.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.dmd3_connection = QToolButton()
        self.dmd3_connection.setFixedSize(80, 80)
        self.dmd3_connection.setText("DMD 3")
        self.dmd3_connection.setFont(QFont("Arial", 10))
        self.dmd3_connection.setIcon(icon)
        self.dmd3_connection.setIconSize(QSize(50, 50))
        self.dmd3_connection.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.dmd4_connection = QToolButton()
        self.dmd4_connection.setFixedSize(80, 80)
        self.dmd4_connection.setText("DMD 4")
        self.dmd4_connection.setFont(QFont("Arial", 10))
        self.dmd4_connection.setIcon(icon)
        self.dmd4_connection.setIconSize(QSize(50, 50))
        self.dmd4_connection.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        dmd_connection_layout.addWidget(self.dmd1_connection, 0, 0)
        dmd_connection_layout.addWidget(self.dmd2_connection, 0, 1)
        dmd_connection_layout.addWidget(self.dmd3_connection, 1, 0)
        dmd_connection_layout.addWidget(self.dmd4_connection, 1, 1)
    
        device_infos_layout.addSpacing(20)

        camera_connection_layout = QGridLayout()
        device_infos_layout.addLayout(camera_connection_layout)
        icon = QIcon("Icons/camera.png")
        self.camera1_connection = QToolButton()
        self.camera1_connection.setFixedSize(80, 80)
        self.camera1_connection.setText("CAM 1")
        self.camera1_connection.setFont(QFont("Arial", 10))
        self.camera1_connection.setIcon(icon)
        self.camera1_connection.setIconSize(QSize(60, 60))
        self.camera1_connection.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.camera2_connection = QToolButton()
        self.camera2_connection.setFixedSize(80, 80)
        self.camera2_connection.setText("CAM 2")
        self.camera2_connection.setFont(QFont("Arial", 10))
        self.camera2_connection.setIcon(icon)
        self.camera2_connection.setIconSize(QSize(60, 60))
        self.camera2_connection.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.camera3_connection = QToolButton()
        self.camera3_connection.setFixedSize(80, 80)
        self.camera3_connection.setText("CAM 3")
        self.camera3_connection.setFont(QFont("Arial", 10))
        self.camera3_connection.setIcon(icon)
        self.camera3_connection.setIconSize(QSize(60, 60))
        self.camera3_connection.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.camera4_connection = QToolButton()
        self.camera4_connection.setFixedSize(80, 80)
        self.camera4_connection.setText("CAM 4")
        self.camera4_connection.setFont(QFont("Arial", 10))
        self.camera4_connection.setIcon(icon)
        self.camera4_connection.setIconSize(QSize(60, 60))
        self.camera4_connection.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.camera5_connection = QToolButton()
        self.camera5_connection.setFixedSize(80, 80)
        self.camera5_connection.setText("CAM 5")
        self.camera5_connection.setFont(QFont("Arial", 10))
        self.camera5_connection.setIcon(icon)
        self.camera5_connection.setIconSize(QSize(60, 60))
        self.camera5_connection.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.camera6_connection = QToolButton()
        self.camera6_connection.setFixedSize(80, 80)
        self.camera6_connection.setText("CAM 6")
        self.camera6_connection.setFont(QFont("Arial", 10))
        self.camera6_connection.setIcon(icon)
        self.camera6_connection.setIconSize(QSize(60, 60))
        self.camera6_connection.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.camera7_connection = QToolButton()
        self.camera7_connection.setFixedSize(80, 80)
        self.camera7_connection.setText("CAM 7")
        self.camera7_connection.setFont(QFont("Arial", 10))
        self.camera7_connection.setIcon(icon)
        self.camera7_connection.setIconSize(QSize(60, 60))
        self.camera7_connection.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.camera8_connection = QToolButton()
        self.camera8_connection.setFixedSize(80, 80)
        self.camera8_connection.setText("CAM 8")
        self.camera8_connection.setFont(QFont("Arial", 10))
        self.camera8_connection.setIcon(icon)
        self.camera8_connection.setIconSize(QSize(60, 60))
        self.camera8_connection.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        camera_connection_layout.addWidget(self.camera1_connection, 0, 0)
        camera_connection_layout.addWidget(self.camera2_connection, 0, 1)
        camera_connection_layout.addWidget(self.camera3_connection, 0, 2)
        camera_connection_layout.addWidget(self.camera4_connection, 0, 3)
        camera_connection_layout.addWidget(self.camera5_connection, 1, 0)
        camera_connection_layout.addWidget(self.camera6_connection, 1, 1)
        camera_connection_layout.addWidget(self.camera7_connection, 1, 2)
        camera_connection_layout.addWidget(self.camera8_connection, 1, 3)

        # spacer1 = QSpacerItem(10, 20, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
        # device_infos_layout.addWidget(self.pcie_connection_label, alignment=Qt.AlignmentFlag.AlignCenter)
        # device_infos_layout.addWidget(self.connection_status_button, alignment=Qt.AlignmentFlag.AlignCenter)
        # device_infos_layout.addLayout(all_to_zero_layout)
        # device_infos_layout.addItem(spacer)


        # device_infos_layout.addLayout(dmd_connection_layout)
        # device_infos_layout.addItem(spacer)
        # device_infos_layout.addLayout(camera_connection_layout)
        self.device_infos_group.setLayout(device_infos_layout) # 
        self.device_infos_group.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.check_dmds_connection()
        upper_layout.addWidget(self.device_infos_group)


        


        # upper_layout.addWidget(phase_manager_group)
        upper_layout.addWidget(self.stim_group)
        

        # LOWER LAYOUT
        lower_layout = QHBoxLayout()

        # Platform Status
        multicam_status_group = QGroupBox("Multicam  Status")
        multicam_status_layout = QHBoxLayout()

        multicam_status_left_group=QGroupBox()
        multicam_status_left_group.setStyleSheet("""
                                        QGroupBox {
                                            background-color: #ffffff;
                                            border: 2px light grey;
                                            border-radius: 10px;
                                            margin-top: 15px;
                                            box-shadow: 2px 2px 10px rgba(0, 0, 0, 0.2); 
                                        }
                                    """)
        multicam_status_left_layout=QVBoxLayout()

        multicam_status_layout.setContentsMargins(5, 5, 5, 5)
        multicam_status_layout.setSpacing(5)
        

        multicam_status_group.setStyleSheet("""
                                        QGroupBox {
                                            background-color: #ffffff;
                                            border: 2px solid blue;
                                            border-radius: 10px;
                                            margin-top: 15px;
                                            box-shadow: 2px 2px 10px rgba(0, 0, 0, 0.2); 
                                        }
                                    """)

        identify_multicam_group=QGroupBox("Identify Multicam")
        identify_multicam_layout=QVBoxLayout()

        # identify_multicam_buttons_layout=QVBoxLayout()
        identify_multicam_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        # multicam_status_layout.addWidget(identify_multicam_layout)

        identify_multicam_group.setStyleSheet("""
                                        QGroupBox {
                                            background-color: #ffffff;
                                            border: 2px solid blue;
                                            border-radius: 10px;
                                            margin-top: 15px;
                                            box-shadow: 2px 2px 10px rgba(0, 0, 0, 0.2); 
                                        }
                                    """)
        self.cam_list=QListWidget()
        self.cam_list.setFixedHeight(180)

        for device in self.devices:
            item=QListWidgetItem(device.GetSerialNumber())
            self.cam_list.addItem(item)
        
        self.cam_list.itemClicked.connect(self.toggle_camera) # lambda: self.toggle_camera 

        self.identify_camera_button=QPushButton("Identify Cameras")
        self.identify_camera_button.clicked.connect(lambda: self.identify_cameras(self.cam_list))
        self.identify_camera_button.setFont(QFont("Arial",11))

        # Cam-serial # Identification Listbox
    

        self.open_all_camera_button=QPushButton("Open All")
        self.open_all_camera_button.setFont(QFont("Arial",11))
        self.open_all_camera_button.clicked.connect(self.open_all_cameras)
        self.close_all_camera_button=QPushButton("Close All")
        self.close_all_camera_button.setFont(QFont("Arial",11))
        self.close_all_camera_button.clicked.connect(self.close_all_cameras)
        self.adjust_camera_settings_button=QPushButton("Settings")
        self.adjust_camera_settings_button.setFont(QFont("Arial",11))
        self.adjust_camera_settings_button.clicked.connect(lambda: self.open_popup(2))
        self.apply_default_camera_settings_button=QPushButton("Apply Default")
        self.apply_default_camera_settings_button.setFont(QFont("Arial",11))
        self.apply_default_camera_settings_button.clicked.connect(self.apply_default_camera_settings)  


        cam_experiment_control_group=QGroupBox("Cam Experiment")
        cam_experiment_control_layout=QVBoxLayout()
        cam_experiment_control_group.setStyleSheet("""
                                        QGroupBox {
                                            background-color: #ffffff;
                                            border: 2px solid blue;
                                            border-radius: 10px;
                                            margin-top: 15px;
                                            box-shadow: 2px 2px 10px rgba(0, 0, 0, 0.2); 
                                        }
                                    """)
        cam_experiment_control_layout.setAlignment(Qt.AlignmentFlag.AlignRight)

        self.input_field1_f=QLineEdit()
        self.input_field2_f=QLineEdit() 
        self.input_field3_f=QLineEdit()
        cam_control_layout=QGridLayout()
        cam_control_layout.setAlignment(Qt.AlignmentFlag.AlignRight)    # needed or not?
        cam_control_layout.addWidget(QLabel("Frequency(Hz): "),0,0)
        cam_control_layout.addWidget(self.input_field1_f,0,1)
        self.camera_parameters.append(self.input_field1_f)
        cam_control_layout.addWidget(QLabel("Exposure Time(ms): "),1,0)
        cam_control_layout.addWidget(self.input_field2_f,1,1)

        ### 31.01.2026
        raw = self.input_field2_f.text().strip().replace(",", ".")
        try:
            exposure_s = float(raw) if raw else 0.0
            self.exposure_time = int(round(exposure_s * 1_000))
        except ValueError:
            self.exposure_time_us = 0
            QMessageBox.warning(self, "Invalid input", "Exposure must be a number (e.g., 0.002).")


        self.camera_parameters.append(self.input_field2_f) #self.camera_parameters.append(self.input_field2_f)
        cam_control_layout.addWidget(QLabel("Num of Frames: "),2,0)
        cam_control_layout.addWidget(self.input_field3_f,2,1)
        self.camera_parameters.append(self.input_field3_f)
        cam_experiment_control_layout.addLayout(cam_control_layout)
        cam_experiment_control_group.setLayout(cam_experiment_control_layout)
        # identify_multicam_layout.addWidget(cam_experiment_control_group)

        self.cam_set_param = QPushButton("Set Cameras")
        self.cam_set_param.clicked.connect(self.camera_set_parameters)
        # multicam_status_left_layout.addWidget(self.cam_set_param)
        


        self.camera_view_label = QLabel()
        self.camera_view_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.camera_view_label.setStyleSheet("background-color: black;  \
                                            border-radius: 10px; ")
        # Connect to camera
        # self.camera = py.InstantCamera(py.TlFactory.GetInstance().CreateFirstDevice())
        # self.camera.Open()
        # self.camera.StartGrabbing(py.GrabStrategy_LatestImageOnly)
        # print(self.selected_cameras)


        # Cam Testing(approved) end  - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -  - - - - - - - - - - -


        preview_multicam_group=QGroupBox("Camera Preview")
        preview_multicam_group.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        preview_multicam_layout = QVBoxLayout()
        preview_multicam_layout.addWidget(self.camera_view_label)

        cam_buttons_align_layout=QHBoxLayout()
        cam_buttons_align_layout.addStretch()

        self.cam_preview_stop_button=QPushButton("Stop Preview",self)
        self.cam_preview_stop_button.setFixedWidth(180)
        self.cam_preview_stop_button.setFont(QFont("Arial",11))
        self.cam_preview_stop_button.setCheckable(True)
        self.cam_preview_stop_button.clicked.connect(lambda: self.close_selected_cameras(toggle=self.cam_preview_stop_button.isChecked()))

        cam_calibration_button=QPushButton("Camera Calibration",self)
        cam_calibration_button.setEnabled(False)
        cam_calibration_button.setFixedWidth(180)
        cam_calibration_button.setFont(QFont("Arial",11))


        all_cam_preview_button=QPushButton("All Cameras Preview",self)
        all_cam_preview_button.setFixedWidth(180)
        all_cam_preview_button.setFont(QFont("Arial",11))
        all_cam_preview_button.clicked.connect(lambda: self.open_popup(1))

        cam_buttons_align_layout.addWidget(self.cam_preview_stop_button)
        cam_buttons_align_layout.addWidget(cam_calibration_button)
        cam_buttons_align_layout.addWidget(all_cam_preview_button)
        
        
        combined_prev_multicam_layout=QVBoxLayout()
        combined_prev_multicam_layout.addLayout(preview_multicam_layout)
        combined_prev_multicam_layout.addLayout(cam_buttons_align_layout)
        preview_multicam_group.setLayout(combined_prev_multicam_layout)

        multicam_status_left_group.setLayout(multicam_status_left_layout)
        multicam_status_left_layout.addWidget(identify_multicam_group)
        multicam_status_left_layout.addWidget(cam_experiment_control_group)
        multicam_status_left_layout.addWidget(self.cam_set_param)
        multicam_status_layout.addWidget(multicam_status_left_group,1)
        multicam_status_layout.addWidget(preview_multicam_group,4)
        multicam_status_group.setLayout(multicam_status_layout)
        
            

        identify_multicam_layout.addWidget(self.identify_camera_button)
        identify_multicam_layout.addWidget(self.cam_list)
        identify_multicam_layout.addWidget(self.open_all_camera_button)
        identify_multicam_layout.addWidget(self.close_all_camera_button)
        identify_multicam_layout.addWidget(self.adjust_camera_settings_button)
        identify_multicam_layout.addWidget(self.apply_default_camera_settings_button)
        identify_multicam_group.setLayout(identify_multicam_layout)     # should be added to be shown on GUI
        # multicam_status_left_layout.addWidget(identify_multicam_layout)
        # multicam_status_left_layout.addWidget(cam_experiment_control_group)

        buttons_layout = QVBoxLayout()
        buttons_size = QSize(250, 40)



        # Central Layer - right corner
        right_corner_layout=QVBoxLayout()
        lower_layout.addLayout(right_corner_layout)


        # ALIGNMENT(LED Driver Control) 
        alignment_group = QGroupBox("LED Driver Control")
        alignment_group.setFixedWidth(525)
        alignment_layout = QVBoxLayout()

        
        alignment_buttons_layout = QHBoxLayout()
        self.start_alignment_button = QPushButton("START")
        self.stop_alignment_button = QPushButton("STOP")
        self.start_alignment_button.clicked.connect(self.start_led)
        self.stop_alignment_button.clicked.connect(self.stop_led)
        self.start_alignment_button.setFont(QFont("Arial", 14))
        self.stop_alignment_button.setFont(QFont("Arial", 14))
        self.start_alignment_button.setFixedSize(buttons_size)
        self.stop_alignment_button.setFixedSize(buttons_size)
        alignment_buttons_layout.addWidget(self.start_alignment_button)
        alignment_buttons_layout.addWidget(self.stop_alignment_button)

        alignment_toggle_mode_layout=QHBoxLayout()
        alignment_toggle_mode_layout.setAlignment(Qt.AlignmentFlag.AlignBaseline)
        self.video_mode_button=QRadioButton("Video Mode")
        self.video_mode_button.clicked.connect(lambda: self.mode_change(1))
        self.pattern_sequence_button=QRadioButton("Pattern Sequence")
        self.pattern_sequence_button.clicked.connect(lambda: self.mode_change(0))
        alignment_toggle_mode_layout.addWidget(self.video_mode_button)
        alignment_toggle_mode_layout.addWidget(self.pattern_sequence_button)
        self.video_mode_button.setChecked(True)



        settings_alignment_layout=QHBoxLayout()
        # settings_alignment_layout.setAlignment(Qt.AlignmentFlag.AlignJustify)


        # self.settings_alignment_layout.addLayout(self.alignment_current_layout) # ++
        # self.settings_alignment_layout.addLayout(self.dmd_selection_alignment_layout)
        dmd_selection_alignment_group=QGroupBox()
        dmd_selection_alignment_layout = QVBoxLayout()
        settings_alignment_layout.addLayout(dmd_selection_alignment_layout)
        dmd_selection_alignment_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)

        # self.red_led_dmd1 = QCheckBox("Red LED")
        # self.blue_led_dmd1 = QCheckBox("Blue LED")
        self.enable_dmd1 = QPushButton("Enable DMD 1")
        self.enable_dmd1.setFont(QFont("Arial", 12))
        self.enable_dmd1.setFixedSize(buttons_size)
        dmd_selection_alignment_layout.addWidget(self.enable_dmd1)
        self.enable_dmd2 = QPushButton("Enable DMD 2")
        self.enable_dmd2.setFont(QFont("Arial", 12))
        self.enable_dmd2.setFixedSize(buttons_size)
        dmd_selection_alignment_layout.addWidget(self.enable_dmd2)
        self.enable_dmd3 = QPushButton("Enable DMD 3")
        self.enable_dmd3.setFont(QFont("Arial", 12))
        self.enable_dmd3.setFixedSize(buttons_size)
        dmd_selection_alignment_layout.addWidget(self.enable_dmd3)
        self.enable_dmd4 = QPushButton("Enable DMD 4")
        self.enable_dmd4.setFont(QFont("Arial", 12))
        self.enable_dmd4.setFixedSize(buttons_size)
        dmd_selection_alignment_layout.addWidget(self.enable_dmd4)

        self.enable_dmd1.clicked.connect(lambda: self.LC_connected(1))
        self.enable_dmd2.clicked.connect(lambda: self.LC_connected(2))
        self.enable_dmd3.clicked.connect(lambda: self.LC_connected(3))
        self.enable_dmd4.clicked.connect(lambda: self.LC_connected(4))

        # dmd_selection_alignment_group.setLayout(dmd_selection_alignment_layout)
    
        alignment_current_group=QGroupBox("LED Current (0-255)")
        alignment_current_layout=QVBoxLayout()
        alignment_current_group.setStyleSheet("""
                                        QGroupBox {
                                            background-color: #ffffff;
                                            border: 2px solid blue;
                                            border-radius: 10px;
                                            margin-top: 15px;
                                            box-shadow: 2px 2px 10px rgba(0, 0, 0, 0.2); 
                                        }
                                    """)
        # self.title=QLabel("LED Current(0-255)")
        # alignment_current_layout.addWidget(self.title)
        alignment_current_layout.setAlignment(Qt.AlignmentFlag.AlignJustify)
        current_layout=QGridLayout()
        current_layout.setAlignment(Qt.AlignmentFlag.AlignRight)    # needed or not?
        current_layout.addWidget(QLabel("Red: "),0,0)
        current_layout.addWidget(QLabel("Green: "),1,0)
        current_layout.addWidget(QLabel("Blue: "),2,0)

        for i in range(3):
            input_field=QLineEdit()
            current_layout.addWidget(input_field,i,1)
            self.input_field_list.append(input_field)

        alignment_current_layout.addLayout(current_layout)
        alignment_current_group.setLayout(alignment_current_layout)
        settings_alignment_layout.addWidget(alignment_current_group)

    
        Buttons_layout=QHBoxLayout()
        Buttons_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.set_current_button=QPushButton("Set Current")
        self.set_current_button.clicked.connect(self.set_current)
        self.set_default_current_button=QPushButton("Apply Default Current")
        self.set_default_current_button.clicked.connect(self.set_default_current)
        self.adjust_default_current_button=QPushButton("Change Default Current")
        self.adjust_default_current_button.clicked.connect(lambda: self.open_popup(4))
        Buttons_layout.addWidget(self.set_default_current_button)
        Buttons_layout.addWidget(self.adjust_default_current_button)
        Buttons_layout.addWidget(self.set_current_button)

        

        self.spacer = QSpacerItem(25, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)
        alignment_group.setLayout(alignment_layout)
        alignment_layout.addLayout(alignment_buttons_layout)
        alignment_layout.addLayout(alignment_toggle_mode_layout)
        # alignment_layout.addItem(spacer)
        alignment_layout.addLayout(settings_alignment_layout,stretch=1)
        # dmd_selection_alignment_layout.addWidget(dmd_selection_alignment_group)
        alignment_layout.addLayout(dmd_selection_alignment_layout,stretch=1)
        # alignment_layout.addWidget(alignment_current_group)
        # alignment_layout.addLayout(alignment_current_layout)
        alignment_layout.addLayout(Buttons_layout)
        right_corner_layout.addLayout(alignment_layout)
        # lower_layout.addWidget(alignment_group)
        # self.alignment_layout.addLayout(self.alignment_current_layout)




        # Experiment Group 
        experiment_group = QGroupBox("Experiment")
        experiment_group.setFixedWidth(525)
        experiment_layout = QHBoxLayout()

        experiment_buttons_layout = QVBoxLayout()
        self.define_seq_experiment = QPushButton("Define Sequence")
        self.start_experiment = QPushButton("Start")
        self.stop_experiment = QPushButton("Stop")
        self.define_seq_experiment.setFont(QFont("Arial", 12))
        self.define_seq_experiment.setFixedSize(buttons_size)
        self.start_experiment.setFont(QFont("Arial", 14))
        self.start_experiment.setFixedSize(buttons_size)
        self.stop_experiment.setFont(QFont("Arial", 14))
        self.stop_experiment.setFixedSize(buttons_size)
        experiment_buttons_layout.addWidget(self.define_seq_experiment)
        experiment_buttons_layout.addWidget(self.start_experiment)
        experiment_buttons_layout.addWidget(self.stop_experiment)

        saves_layout = QVBoxLayout()
        self.files_list = QListWidget()
        self.files_list.setFixedSize(225, 150)
        self.save_all_files = QPushButton("Save All")
        self.save_all_files.setFixedWidth(225)
        saves_layout.addWidget(self.files_list)
        saves_layout.addWidget(self.save_all_files)

        experiment_layout.addLayout(experiment_buttons_layout)
        experiment_layout.addLayout(saves_layout)
        experiment_group.setLayout(experiment_layout)

        self.start_experiment.setEnabled(True)
        # self.start_alignment_button.setEnabled(True)
        # self.stop_alignment_button.setEnabled(True)
        self.stop_experiment.setEnabled(True)
        self.save_all_files.setEnabled(True)

        buttons_layout.addWidget(alignment_group)
        buttons_layout.addWidget(experiment_group)

        lower_layout.addWidget(multicam_status_group)
        lower_layout.addLayout(buttons_layout)
        lower_layout.addLayout(right_corner_layout)

        ss.style(widget=self)

        self.layout.addLayout(upper_layout)
        self.layout.addLayout(lower_layout)

        self.central_widget.setLayout(self.layout)


        # CONNECTIONS
        self.check_cameras_connection_thread.camera_found.connect(self.update_green_cameras_grid)
        self.check_cameras_connection_thread.process_finished.connect(self.update_red_cameras_grid)
        # self.check_dmds_connection_thread.process_finished.connect(self.update_dmds_grid) # comment out or not
        self.check_cameras_connection_thread.start()

        # self.check_dmds_connection_thread.start_control_dmd_gui.connect(self.start_control_dmd_gui)
        self.clear_sequence_button.clicked.connect(self.clear_sequence)
        # self.constant_check.stateChanged.connect(self.toggle_constant)
        # self.enable_dmd_button.clicked.connect(self.enable_dmds)
        # self.enable_dmd_thread.array_defined_signal.connect(self.send_sequence)
        self.generate_sequence_button.clicked.connect(self.generate_sequence)
        self.generate_sequence_thread.update_generation_signal.connect(self.update_generation_status)
        self.generate_sequence_thread.update_sending_signal.connect(self.update_sending_status)
        self.post_stim_phase_check.stateChanged.connect(self.toggle_post_stim_time)
        self.pre_ill_phase_check.stateChanged.connect(self.toggle_pre_ill_time)
        self.pre_stim_phase_check.stateChanged.connect(self.toggle_pre_stim_time)
        self.save_all_files.clicked.connect(self.save_files)
        self.send_enable_dmd_thread.ready_to_start_signal.connect(self.start_task)
        # self.start_alignment_button.clicked.connect(self.start_alignment)
        self.start_alignment_thread.process_finished.connect(self.update_stop_button)
        self.define_seq_experiment.clicked.connect(self.play_sequence)
        self.start_experiment.clicked.connect(self.begin_sequence)
        self.stop_experiment.clicked.connect(self.stop_sequence_all)
        self.start_task_thread.change_color_signal.connect(self.change_color_button)
        self.stim_phase_check.stateChanged.connect(self.toggle_stim_time)
        # self.stop_alignment_button.clicked.connect(self.stop_alignment)
        # self.start_experiment.clicked.connect(self.stop_sequence)
        # - - - - -
        #  self.add_all_pattern_to_lut_button.clicked.connect(self.prepare_all_patterns_to_lut)
        """connections from configure DMD"""
        # self.add_to_lut_dmd1_thread.finished_signal.connect(self.update_gui)
        # self.add_to_lut_dmd2_thread.finished_signal.connect(self.update_gui)
        # self.add_to_lut_dmd3_thread.finished_signal.connect(self.update_gui)
        # self.add_to_lut_dmd4_thread.finished_signal.connect(self.update_gui)
        self.add_to_lut_dmd1_thread.progress_signal.connect(self.update_progress_bar_lut)
        self.add_to_lut_dmd2_thread.progress_signal.connect(self.update_progress_bar_lut)
        self.add_to_lut_dmd3_thread.progress_signal.connect(self.update_progress_bar_lut)
        self.add_to_lut_dmd4_thread.progress_signal.connect(self.update_progress_bar_lut)
        self.browse_button.clicked.connect(self.browse_pattern_file)
        # self.clear_all_button.clicked.connect(self.clear_all)
    #    ◙ self.enable_preview.clicked.connect(self.acquire_single_frame)
    #    ◙ self.heart_apex_button.clicked.connect(self.define_heart_apex_sequence)
        # self.heart_all_button.clicked.connect(self.define_heart_all_sequence)
    #    ◙ self.heart_base_button.clicked.connect(self.define_heart_base_sequence)
    #    ◙ self.heart_sx_button.clicked.connect(self.define_heart_sx_sequence)
    #    ◙ self.heart_dx_button.clicked.connect(self.define_heart_dx_sequence)
        # self.heart_line_button.clicked.connect(self.define_heart_line_sequence)
        self.dmd_connected_signal.connect(self.update_dmd_connection)
        self.enable_preview_signal.connect(self.enable_preview_button)
        # self.pause_button.clicked.connect(self.pause_sequence)
        # self.set_led_dmd1_currents_button.clicked.connect(lambda: self.send_command_to_dac(dmd=1))
        # self.set_led_dmd2_currents_button.clicked.connect(lambda: self.send_command_to_dac(dmd=2))
        # self.set_led_dmd3_currents_button.clicked.connect(lambda: self.send_command_to_dac(dmd=3))
        # self.set_led_dmd4_currents_button.clicked.connect(lambda: self.send_command_to_dac(dmd=4))
        # self.preview_dmd1_button.clicked.connect(self.add_dmd1_patterns_to_lut)
        # self.preview_dmd2_button.clicked.connect(self.add_dmd2_patterns_to_lut)
        # self.preview_dmd3_button.clicked.connect(self.add_dmd3_patterns_to_lut)
        # self.preview_dmd4_button.clicked.connect(self.add_dmd4_patterns_to_lut)
        
        
        self.show_images_thread.finished_signal.connect(self.update_scroll_area)
        self.show_patterns_button.clicked.connect(self.show_patterns)
        # self.start_button.clicked.connect(self.start_sequence)
        # self.stop_button.clicked.connect(self.stop_sequence)
        self.upload_button.clicked.connect(self.upload_patterns_dmd1)
        # self.use_selection_dmd.toggled.connect(self.allow_dmd_selection) 
        # - - - - -
        self.dmd_connected_signal.connect(self.update_dmd_connection)   # added
        # self.enable_preview_signal.connect(self.enable_preview_button)
    
    def grab_from_camera(self, camera, num_frames, sub_directory_path):
        converter = py.ImageFormatConverter()
        converter.OutputPixelFormat = py.PixelType_Mono16 # commented 30.01.2026
        converter.OutputBitAlignment = py.OutputBitAlignment_MsbAligned

        serial_number = camera.DeviceInfo.GetSerialNumber()
        # camera.StartGrabbing(py.GrabStrategy_OneByOne)
        print(f"DEBUG: Trigger Mode is {camera.TriggerMode.Value}")
        print(f"DEBUG: Trigger Source is {camera.TriggerSource.Value}")
        try:
            for i in range(num_frames):
            #while camera.IsGrabbing(): 
                grab_result = camera.RetrieveResult(10000)
                if grab_result.GrabSucceeded():
                    image = converter.Convert(grab_result) # commented 31.01.2026
                    img = image.GetArray()    # commented 31.01.2026 img = image.GetArray()
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                    filename = f"{serial_number}_frame_{timestamp}.tiff"
                    filepath = os.path.join(sub_directory_path, filename)

                    cv2.imwrite(filepath, img)
                    # print(f"[{serial_number}] Saved {filename}")
                grab_result.Release()
            self.camflag=1
            print("Camera acquisition completed successfully.")
        except: 
            print(f"Camera failed: {serial_number}")
        finally:
            camera.StopGrabbing()

        '''
        try:
            #for i in range(num_frames):
            while camera.IsGrabbing(): 
                grab_result = camera.RetrieveResult(5000)
                if grab_result.GrabSucceeded():
                    image = converter.Convert(grab_result)
                    img = image.GetArray()

                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                    filename = f"{serial_number}_frame_{timestamp}.tiff"
                    filepath = os.path.join(sub_directory_path, filename)

                    cv2.imwrite(filepath, img)
                    # print(f"[{serial_number}] Saved {filename}")
                grab_result.Release()
        finally:
            camera.StopGrabbing()
        '''
    
    def metadata_generate(self):
        camera_settings_data = {
            "Gain": float(self.settings["Gain"]) if hasattr(self, 'settings') and "Gain" in self.settings else "N/A",
            "TriggerMode": self.settings.get("TriggerMode") if hasattr(self, 'settings') else "N/A",
            "TriggerSource": self.settings.get("TriggerSource") if hasattr(self, 'settings') else "N/A",
            "TriggerSelector": self.settings.get("TriggerSelector") if hasattr(self, 'settings') else "N/A",
            "UserSetSelector": self.settings.get("UserSetSelector") if hasattr(self, 'settings') else "Custom",
            "PixelFormat": self.settings.get("PixelFormat") if hasattr(self, 'settings') else "N/A",
            "Width": int(self.settings["Width"]) if hasattr(self, 'settings') and "Width" in self.settings else "N/A",
            "Height": int(self.settings["Height"]) if hasattr(self, 'settings') and "Height" in self.settings else "N/A",
            "OffsetX": int(self.settings["OffsetX"]) if hasattr(self, 'settings') and "OffsetX" in self.settings else "N/A",
            "OffsetY": int(self.settings["OffsetY"]) if hasattr(self, 'settings') and "OffsetY" in self.settings else "N/A",
            "ExposureMode": self.settings.get("ExposureMode") if hasattr(self, 'settings') else "N/A",
            # "ExposureTime": self.settings.get("ExposureTime") if hasattr(self, 'settings') else "N/A",
            "MaxNumBuffer": int(self.settings["MaxNumBuffer"]) if hasattr(self, 'settings') and "MaxNumBuffer" in self.settings else "N/A",
            "AcquisitionMode": self.settings.get("AcquisitionMode") if hasattr(self, 'settings') else "N/A",
            "MaxTransferSize": self.settings.get("MaxTransferSize") if hasattr(self, 'settings') else "N/A"
        }


        # 2. Capture Sequence of Experiments (Timing)
        sequence_data = {
            "Description": "Experiment Sequence",
            "Timing Events (Delay, Start Cameras, Start DMD, etc.)": self.command_parameters_dict if hasattr(self, 'command_parameters_dict') else {"Error": "command_parameters_dict not found"}
        }


        # 3. Capture Stimulation Settings
        stim_settings_data = {
            "Description": "stimulation protocol parameters",
            "Protocol_S1_Pacing": self.protocol_list if hasattr(self, 'protocol_list') and self.protocol_list else None,
            "APD_Restitution": self.apd_restitution_list if hasattr(self, 'apd_restitution_list') and self.apd_restitution_list else None,
            # Add other stimulation-related attributes as needed
        }
        if not stim_settings_data["Protocol_S1_Pacing"] and not stim_settings_data["APD_Restitution"]:
            stim_settings_data["Status"] = "No stimulation parameters appear to be set."

        metadata = {
            "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "General_Experiment_Info": {
                "Sub_Directory_Path": self.sub_directory_path,
                "Frequency": self.freq,
                "Exposure_Time": self.exposure_time,
                "Number_of_Frames": self.num_frames
            },
            "Camera_Settings": camera_settings_data,
            "Stimulation_Settings": stim_settings_data,
            "Sequence_of_Experiments": sequence_data
        }

        metadata_filepath = os.path.join(self.sub_directory_path, "metadata.json")

        try:
            with open(metadata_filepath, 'w') as f:
                json.dump(metadata, f, indent=4)
            print(f"✅ Metadata saved to: {metadata_filepath}")
        except Exception as e:
            print(f"❌ Error saving metadata: {e}")


    def begin_sequence(self):
        directory_name = f"{self.today_date}"
        directory_path = os.path.join(self.parent_directory, directory_name)

        if os.path.exists(directory_path):
            i = 1
            subfolders = [f.name for f in os.scandir(directory_path) if f.is_dir()]
            find = False
            while not find:
                sub_directory_name = f"Experiment_{i}"
                if sub_directory_name not in subfolders:
                    self.sub_directory_path = os.path.join(directory_path, sub_directory_name)
                    os.makedirs(self.sub_directory_path)
                    find = True
                i += 1
        else:
            os.makedirs(directory_path)

            sub_directory_name = "Experiment_1"
            self.sub_directory_path = os.path.join(directory_path, sub_directory_name)
            os.makedirs(self.sub_directory_path)



        for cam in self.camera:
            cam.StartGrabbing(py.GrabStrategy_OneByOne)
            print(cam.GetDeviceInfo().GetSerialNumber(), cam.IsOpen())


        command_to_number = {
        "Delay": 1,
        "Start Cameras": 2,
        "Start DMD": 3,
        "Stop DMD": 4,
        "Start Protocol": 5,
        "Start APD Restitution": 6,
        "Stop Stimulation": 7
        }

        # Transfer dictionary components to number-list
        self.command_parameters_list=[]

        for command, value in self.command_parameters_dict.items():
            self.command_parameters_list.append(command_to_number[command])
            self.command_parameters_list.append(value)

        print(self.command_parameters_list)


        # Indicating the beginning of the sequence 
        len_param_list = len(self.command_parameters_list)
        temp = [100]+[len_param_list]+self.command_parameters_list
        threads = []
        
        for cam in self.camera:  # self.camera should be a list of 8 camera objects
            t = threading.Thread(target=self.grab_from_camera, args=(cam, self.num_frames, self.sub_directory_path))
            threads.append(t)
    
        for t in threads:
            t.start()

        self.sendUSB(self.port, temp)    # uncomment later 

        for t in threads:
            t.join()
        
        if self.camflag==1:
            print("✅ All cameras finished grabbing.")
        else:
            print("❌ Cameras failed grabbing")
        
        self.camflag = 0
        
        self.metadata_generate()

        self.stop_experiment.setEnabled(True)
        return

    def stop_sequence_all(self):
        self.sendUSB(self.port,[10])  # change to [100] later
        print("Experiment Sequence stopped")


    
    def camera_set_parameters(self):
        self.cam_parameters = []

        # 1. Handle Frequency (Index 0)
        try:
            freq = int(self.input_field1_f.text() or 0)
            self.freq = freq
            print(type(freq))
            self.cam_parameters.append(freq)
        except ValueError:
            QMessageBox.warning(self, "Input Error", "Frequency must be a whole number.")
            return

        # 2. Handle Exposure Time with *1000 scaling (Index 1)
        try:
            raw_exp = self.input_field2_f.text().strip().replace(",", ".")
            exposure_ms = int(float(raw_exp or 0)*1000)
            print(type(exposure_ms))
            self.cam_parameters.append(exposure_ms)
            self.exposure_time = exposure_ms # Save to your class variable
        except ValueError:
            QMessageBox.warning(self, "Input Error", "Exposure must be a number (e.g. 1.4).")
            return

        # 3. Handle Num of Frames (Index 2)
        try:
            frames = int(float(self.input_field3_f.text().strip() or 0))
            self.num_frames = frames
            print(type(frames))
            self.cam_parameters.append(frames)
        except ValueError:
            QMessageBox.warning(self, "Input Error", "Frames must be a whole number.")
            return

        # Send via USB
        cam_param_values = [9] + self.cam_parameters
        self.sendUSB(self.port, cam_param_values)
        print(f"Camera parameters sent: {self.cam_parameters}")

    def send_stim_param(self,stim_option):
        if stim_option==1:
            self.sendUSB(self.port, [20]+self.protocol_list)
            #self.sendUSB(self.port, [20]+self.protocol_list)
            print(f"protocol_parameters_list: {self.protocol_list}")
            print("Stimulation Protocol parameters set completed")
        elif stim_option==2:
            self.sendUSB(self.port, [21]+self.apd_restitution_list)
            #self.sendUSB(self.port, self.apd_restitution_list)
            print("Stimulation APDRestitution parameters set completed")
        return

    # Methods from configure DMD
    def select_switch_channel(self, channel_num):
        if self.LC_connected(channel_num):
            print(f"Identification of Channel_{channel_num} successful ...")
        else:
            print(f"Identification of Channel_{channel_num} FAILED ...")
        time.sleep(1)

    def check_dmd_connection(self):     
        VID = 0x0451   # Texas Instruments Vendor ID
        PID = 0x6401   # DLPC4500 Product ID

        devices = hid.enumerate()

        for device in devices:
            if device['vendor_id'] == VID and device['product_id'] == PID:
                print(f"Found DLPC4500 at {device['path']}")

        print("DLPC4500 not found.")
        return False

    def acquire_single_frame(self):
        self.parent.control_camera_gui.subarray_mode(True)

        self.acquire_single_frame_thread.start()

    def add_all_patterns_to_lut(self):
        print("add_all_patterns_to_lut discovered")
        if self.dmd_selected == 1:
            self.add_dmd1_patterns_to_lut()

        elif self.dmd_selected == 2:
            self.add_dmd2_patterns_to_lut()

        elif self.dmd_selected == 3:
            self.add_dmd3_patterns_to_lut()

        elif self.dmd_selected == 4:
            self.all_together = False
            self.index_dmd_selected = 1
            self.add_dmd4_patterns_to_lut()


    def allow_dmd_selection(self):
        if self.use_selection_dmd.isChecked():
            self.dmd1_radiobutton.setEnabled(True)
            self.dmd2_radiobutton.setEnabled(True)
            self.dmd3_radiobutton.setEnabled(True)
            self.dmd4_radiobutton.setEnabled(True)
        else:
            self.dmd1_radiobutton.setEnabled(False)
            self.dmd2_radiobutton.setEnabled(False)
            self.dmd3_radiobutton.setEnabled(False)
            self.dmd4_radiobutton.setEnabled(False)

    # def browse_pattern_file(self):
    #     # self.file_path, _ = QFileDialog.getOpenFileName(self, "Select BIN File", "C:\\Users\\leeg\\Desktop\\flash_firmware", "BIN Files (*.bin)")
    #     self.file_path, _ = QFileDialog.getOpenFileName(self, "Select BIN File", r"Z:\M_Nebula\Coding\software_panoramic\flash_firmware", "BIN Files (*.bin)")

    #     if self.file_path:
    #         self.clear_all()
    #         self.show_patterns(True)
    def interrupt_stimulation(self,option,is_interrupted):
        if is_interrupted:
            if option==1:
                self.protocol_interrupt_button.setText("Interrupt")
                self.protocol_interrupt_button.setStyleSheet("background-color : white;")
                self.sendUSB(self.port,[150]) # uncomment later
                print("Continuous Pacing resumed")
                self.is_interrupt=False
            if option==2:
                self.apd_interrupt_button.setText("Interrupt")
                self.apd_interrupt_button.setStyleSheet("background-color : white;")
                self.sendUSB(self.port,[160]) # uncomment later
                print("APD Restitution resumed")
                self.is_interrupt=False
        else:
            if option==1: 
                self.protocol_interrupt_button.setText("Resume")
                self.protocol_interrupt_button.setStyleSheet("background-color : lightblue;")
                self.sendUSB(self.port,[110])   # activate when connected to serial port      # uncomment later
                print("Continuous Pacing interrupted")   
                self.is_interrupt=True 
            if option==2:
                self.apd_interrupt_button.setText("Resume")
                self.apd_interrupt_button.setStyleSheet("background-color : lightblue;")
                self.sendUSB(self.port,[120])   # activate when connected to serial port      # uncomment later
                print("APD Restitution interrupted.")   # Write this part later if necessary
                self.is_interrupt=True 
        return


    def clear_all(self):
        self.dmd1.clear_pat_lut()
        self.dmd2.clear_pat_lut()
        self.dmd3.clear_pat_lut()
        self.dmd4.clear_pat_lut()

        icon = QIcon("Icons/led_gray.png")
        self.state_dmd1_button.setIcon(icon)
        self.state_dmd2_button.setIcon(icon)
        self.state_dmd3_button.setIcon(icon)
        self.state_dmd4_button.setIcon(icon)
        self.state_dmd1_label.setText("<b>DMD 1:</b> No patterns in LUT ")
        self.state_dmd2_label.setText("<b>DMD 2:</b> No patterns in LUT ")
        self.state_dmd3_label.setText("<b>DMD 3:</b> No patterns in LUT ")
        self.state_dmd4_label.setText("<b>DMD 4:</b> No patterns in LUT ")

        device_index = [2, 3, 6, 7, 10, 11]
        for idx in device_index:
            if self.parent.gi8.platform_states[idx]:
                self.parent.current_image = self.parent.gi8.draw(idx, self.parent.current_image)
        self.parent.platform_status_label.setPixmap(self.parent.current_image)

    def define_heart_all_sequence(self):
        for spinbox in [self.blue_pattern_dmd1, self.blue_pattern_dmd2, self.blue_pattern_dmd3, self.blue_pattern_dmd4]:
            spinbox.setValue(1)
        for spinbox in [self.red_pattern_dmd1, self.red_pattern_dmd2, self.red_pattern_dmd3, self.red_pattern_dmd4]:
            spinbox.setValue(1)

    def define_heart_apex_sequence(self):
        for spinbox in [self.blue_pattern_dmd1, self.blue_pattern_dmd2, self.blue_pattern_dmd3, self.blue_pattern_dmd4]:
            spinbox.setValue(6)
        for spinbox in [self.red_pattern_dmd1, self.red_pattern_dmd2, self.red_pattern_dmd3, self.red_pattern_dmd4]:
            spinbox.setValue(1)

    def define_heart_base_sequence(self):
        for spinbox in [self.blue_pattern_dmd1, self.blue_pattern_dmd2, self.blue_pattern_dmd3, self.blue_pattern_dmd4]:
            spinbox.setValue(5)
        for spinbox in [self.red_pattern_dmd1, self.red_pattern_dmd2, self.red_pattern_dmd3, self.red_pattern_dmd4]:
            spinbox.setValue(1)

    def define_heart_dx_sequence(self):
        self.blue_pattern_dmd1.setValue(3)
        self.blue_pattern_dmd2.setValue(1)
        self.blue_pattern_dmd3.setValue(4)
        self.blue_pattern_dmd4.setValue(2)
        for spinbox in [self.red_pattern_dmd1, self.red_pattern_dmd2, self.red_pattern_dmd3, self.red_pattern_dmd4]:
            spinbox.setValue(1)


    def define_heart_sx_sequence(self):
        self.blue_pattern_dmd1.setValue(4)
        self.blue_pattern_dmd2.setValue(2)
        self.blue_pattern_dmd3.setValue(3)
        self.blue_pattern_dmd4.setValue(1)
        for spinbox in [self.red_pattern_dmd1, self.red_pattern_dmd2, self.red_pattern_dmd3, self.red_pattern_dmd4]:
            spinbox.setValue(1)

    def define_heart_line_sequence(self):
        for spinbox in [self.blue_pattern_dmd1, self.blue_pattern_dmd2, self.blue_pattern_dmd3, self.blue_pattern_dmd4]:
            spinbox.setValue(7 + self.line_width.value())
        for spinbox in [self.red_pattern_dmd1, self.red_pattern_dmd2, self.red_pattern_dmd3, self.red_pattern_dmd4]:
            spinbox.setValue(1)

    def enable_preview_button(self, cam1, cam2, cam3, cam4):
        self.enable_preview.setEnabled(True)

        self.acquire_single_frame_thread = AcquireSingleThread(cam1, cam2, cam3, cam4, parent=self)
        self.acquire_single_frame_thread.finished_signal.connect(self.enable_preview_buttons)

    def enable_preview_buttons(self, frame1, frame2, frame3, frame4):
        self.parent.control_camera_gui.subarray_mode(False)

        self.preview_dmd1_button.setEnabled(True)
        self.preview_dmd2_button.setEnabled(True)
        self.preview_dmd3_button.setEnabled(True)
        self.preview_dmd4_button.setEnabled(True)

        self.frame_cam1 = frame1
        self.frame_cam2 = frame2
        self.frame_cam3 = frame3
        self.frame_cam4 = frame4 # QUI

    def pause_sequence(self):
        self.start_done = False

        if self.use_selection_dmd.isChecked():
            if self.dmd1_radiobutton.isChecked():
                sf.select_channel(1)
                comm.pause_display()

                device_index = [10, 11]
                for idx in device_index:
                    self.parent.current_image = self.parent.gi8.draw(idx, self.parent.current_image)
                self.parent.platform_status_label.setPixmap(self.parent.current_image)
            if self.dmd2_radiobutton.isChecked():
                sf.select_channel(2)
                comm.pause_display()

                self.parent.current_image = self.parent.gi8.draw(7, self.parent.current_image)
                self.parent.platform_status_label.setPixmap(self.parent.current_image)
            if self.dmd3_radiobutton.isChecked():
                sf.select_channel(3)
                comm.pause_display()

                device_index = [2, 3]
                for idx in device_index:
                    self.parent.current_image = self.parent.gi8.draw(idx, self.parent.current_image)
                self.parent.platform_status_label.setPixmap(self.parent.current_image)
            if self.dmd4_radiobutton.isChecked():
                sf.select_channel(4)
                comm.pause_display()

                self.parent.current_image = self.parent.gi8.draw(6, self.parent.current_image)
                self.parent.platform_status_label.setPixmap(self.parent.current_image)

            self.dmd1_radiobutton.setEnabled(True)
            self.dmd2_radiobutton.setEnabled(True)
            self.dmd3_radiobutton.setEnabled(True)
            self.dmd4_radiobutton.setEnabled(True)

        else:
            for i in self.dmd_connected:
                sf.select_channel(i)
                comm.pause_display()

            device_index = [2, 3, 6, 7, 10, 11]
            for idx in device_index:
                self.parent.current_image = self.parent.gi8.draw(idx, self.parent.current_image)
            self.parent.platform_status_label.setPixmap(self.parent.current_image)

        sf.select_channel(0)
        self.start_button.setEnabled(True)

    def send_command_to_dac(self, dmd):
        if dmd == 1:
            red_current = self.red_led_power_dmd1.value()
            blue_current = self.blue_led_power_dmd1.value()
            #self.new_info_signal.emit("dmd_info", ("DMD 1", red_current, blue_current), "led_currents")
            self.parent.dmd1_info.setText(f"""
                                            <b>DMD 1:</b>
                                            <ul>
                                                <li>Red LED Current: {self.red_led_power_dmd1.value()} A</li>
                                                <li>Blue LED Current: {self.blue_led_power_dmd1.value()} A</li>
                                                </ul>
                                        """)

            self.command_dict['0'] = 0.125 * red_current
            self.command_dict['1'] = 0.125 * blue_current

        elif dmd == 2:
            red_current = self.red_led_power_dmd2.value()
            blue_current = self.blue_led_power_dmd2.value()
            self.parent.dmd2_info.setText(f"""
                                <b>DMD 2:</b>
                                <ul>
                                    <li>Red LED Current: {self.red_led_power_dmd2.value()} A</li>
                                    <li>Blue LED Current: {self.blue_led_power_dmd2.value()} A</li>
                                    </ul>
                            """)

            self.command_dict['4'] = 0.125 * red_current
            self.command_dict['5'] = 0.125 * blue_current

        elif dmd == 3:
            red_current = self.red_led_power_dmd3.value()
            blue_current = self.blue_led_power_dmd3.value()
            self.parent.dmd3_info.setText(f"""
                                <b>DMD 3:</b>
                                <ul>
                                    <li>Red LED Current: {self.red_led_power_dmd3.value()} A</li>
                                    <li>Blue LED Current: {self.blue_led_power_dmd3.value()} A</li>
                                    </ul>
                            """)

            self.command_dict['8'] = 0.125 * red_current
            self.command_dict['9'] = 0.125 * blue_current

        elif dmd == 4:
            red_current = self.red_led_power_dmd4.value()
            blue_current = self.blue_led_power_dmd4.value()
            self.parent.dmd4_info.setText(f"""
                                            <b>DMD 4:</b>
                                            <ul>
                                                <li>Red LED Current: {self.red_led_power_dmd4.value()} A</li>
                                                <li>Blue LED Current: {self.blue_led_power_dmd4.value()} A</li>
                                                </ul>
                                        """)

            self.command_dict['12'] = 0.125 * red_current
            self.command_dict['13'] = 0.125 * blue_current

        sf.run_server_32bit()
        sf.send_command_to_board(self.command_dict)

    def show_patterns(self, browse):
        self.show_images_thread = ShowUploadedImagesThread(parent=self)
        if browse and self.pattern_file_path.text() and self.file_path:
            self.file_to_show = self.file_path
            self.show_images_thread.start()
        elif not browse:
            file = os.listdir("flash_firmware")[0]

            self.file_to_show = os.path.join("flash_firmware", file)
            self.show_images_thread.start()

    def start_sequence(self, warning=True, draw=True):
        for label in [self.state_dmd1_label, self.state_dmd2_label, self.state_dmd3_label, self.state_dmd4_label]:
            if label.text() == "<b>DMD 1:</b> No patterns in LUT " or label.text() == "<b>DMD 2:</b> No patterns in LUT " or label.text() == "<b>DMD 3:</b> No patterns in LUT " or label.text() == "<b>DMD 4:</b> No patterns in LUT ":
                QMessageBox.warning(self, "Warning", "Please add patterns to the LUT before starting the sequence!")
                return

        warnings = []
        self.start_done = True
        self.start_button.setEnabled(False)

        if self.use_selection_dmd.isChecked():
            self.dmd1_radiobutton.setEnabled(False)
            self.dmd2_radiobutton.setEnabled(False)
            self.dmd3_radiobutton.setEnabled(False)
            self.dmd4_radiobutton.setEnabled(False)

            if self.dmd1_radiobutton.isChecked():
                if 1 in self.dmd_connected:
                    sf.select_channel(1)
                    comm.pattern_display(2)

                    device_index = [10, 11]
                    for idx in device_index:
                        self.parent.current_image = self.parent.gi8.draw(idx, self.parent.current_image)
                    self.parent.platform_status_label.setPixmap(self.parent.current_image)
                else:
                    self.dmd1_radiobutton.setChecked(False)
                    warnings.append("DMD 1")

            if self.dmd2_radiobutton.isChecked():
                if 2 in self.dmd_connected:
                    sf.select_channel(2)
                    comm.pattern_display(2)

                    self.parent.current_image = self.parent.gi8.draw(7, self.parent.current_image)
                    self.parent.platform_status_label.setPixmap(self.parent.current_image)
                else:
                    self.dmd2_radiobutton.setChecked(False)
                    warnings.append("DMD 2")

            if self.dmd3_radiobutton.isChecked():
                if 3 in self.dmd_connected:
                    sf.select_channel(3)
                    comm.pattern_display(2)

                    device_index = [2, 3]
                    for idx in device_index:
                        self.parent.current_image = self.parent.gi8.draw(idx, self.parent.current_image)
                    self.parent.platform_status_label.setPixmap(self.parent.current_image)
                else:
                    self.dmd3_radiobutton.setChecked(False)
                    warnings.append("DMD 3")

            if self.dmd4_radiobutton.isChecked():
                if 4 in self.dmd_connected:
                    sf.select_channel(4)
                    comm.pattern_display(2)

                    self.parent.current_image = self.parent.gi8.draw(6, self.parent.current_image)
                    self.parent.platform_status_label.setPixmap(self.parent.current_image)
                else:
                    self.dmd4_radiobutton.setChecked(False)
                    warnings.append("DMD 4")

        else:
            if 1 in self.dmd_connected:
                sf.select_channel(1)
                comm.pattern_display(2)

                if draw:
                    device_index = [10, 11]
                    for idx in device_index:
                        self.parent.current_image = self.parent.gi8.draw(idx, self.parent.current_image)
                    self.parent.platform_status_label.setPixmap(self.parent.current_image)
            else:
                warnings.append("DMD 1")
            if 2 in self.dmd_connected:
                sf.select_channel(2)
                comm.pattern_display(2)

                if draw:
                    self.parent.current_image = self.parent.gi8.draw(7, self.parent.current_image)
                    self.parent.platform_status_label.setPixmap(self.parent.current_image)
            else:
                warnings.append("DMD 2")
            if 3 in self.dmd_connected:
                sf.select_channel(3)
                comm.pattern_display(2)

                if draw:
                    device_index = [2, 3]
                    for idx in device_index:
                        self.parent.current_image = self.parent.gi8.draw(idx, self.parent.current_image)
                    self.parent.platform_status_label.setPixmap(self.parent.current_image)
            else:
                warnings.append("DMD 3")
            if 4 in self.dmd_connected:
                sf.select_channel(4)
                comm.pattern_display(2)

                if draw:
                    self.parent.current_image = self.parent.gi8.draw(6, self.parent.current_image)
                    self.parent.platform_status_label.setPixmap(self.parent.current_image)
            else:
                warnings.append("DMD 4")

        if warning and warnings:
            QMessageBox.warning(self, "Warning", f"The following DMDs are not connected: {', '.join(warnings)}")

        sf.select_channel(0)

    def stop_sequence(self):
        self.start_done = False

        if self.use_selection_dmd.isChecked():
            if self.dmd1_radiobutton.isChecked():
                sf.select_channel(1)
                comm.stop_display()

                device_index = [10, 11]
                for idx in device_index:
                    self.parent.current_image = self.parent.gi8.draw(idx, self.parent.current_image)
                self.parent.platform_status_label.setPixmap(self.parent.current_image)
            if self.dmd2_radiobutton.isChecked():
                sf.select_channel(2)
                comm.stop_display()

                self.parent.current_image = self.parent.gi8.draw(7, self.parent.current_image)
                self.parent.platform_status_label.setPixmap(self.parent.current_image)
            if self.dmd3_radiobutton.isChecked():
                sf.select_channel(3)
                comm.stop_display()

                device_index = [2, 3]
                for idx in device_index:
                    self.parent.current_image = self.parent.gi8.draw(idx, self.parent.current_image)
                self.parent.platform_status_label.setPixmap(self.parent.current_image)
            if self.dmd4_radiobutton.isChecked():
                sf.select_channel(4)
                comm.stop_display()

                self.parent.current_image = self.parent.gi8.draw(6, self.parent.current_image)
                self.parent.platform_status_label.setPixmap(self.parent.current_image)

            self.dmd1_radiobutton.setEnabled(True)
            self.dmd2_radiobutton.setEnabled(True)
            self.dmd3_radiobutton.setEnabled(True)
            self.dmd4_radiobutton.setEnabled(True)

        else:
            for i in self.dmd_connected:
                sf.select_channel(i)
                comm.stop_display()

            device_index = [2, 3, 6, 7, 10, 11]
            for idx in device_index:
                self.parent.current_image = self.parent.gi8.draw(idx, self.parent.current_image)
            self.parent.platform_status_label.setPixmap(self.parent.current_image)

        sf.select_channel(0)
        self.start_button.setEnabled(True)

    def update_dmd_connection(self):    
        # self.dmd_connected=False 
        if self.parent is not None: # added 
            self.dmd_connected = self.parent.dmd_connected 
        else:   # added 
            self.dmd_connected=[1,2,3,4]    # added
        

    def update_gui(self, success):
        if self.all_together:
            self.index_dmd_selected += 1
            if self.index_dmd_selected < len(self.dmd_connected):
                self.dmd_selected = self.dmd_connected[self.index_dmd_selected]
            if success:
                self.start_button.setEnabled(True)
                self.pause_button.setEnabled(True)
                self.stop_button.setEnabled(True)
                self.add_all_patterns_to_lut()
            else:
                self.add_all_patterns_to_lut()

        else:
            sf.select_channel(0)

            self.lut_infos_labels.setText("No Process in Progress")
            self.progress_bar_lut.setValue(0)

            if success:
                self.start_button.setEnabled(True)
                self.pause_button.setEnabled(True)
                self.stop_button.setEnabled(True)
                self.wait = False
            else:
                return

    def change_patterns(self):
        self.red_pattern_dmd1.setValue(1)      
        self.blue_pattern_dmd1.setValue(0)
        sf.select_channel(1)
        self.add_to_lut_dmd1_thread.start()
        self.add_to_lut_dmd1_thread.wait()
        print("index 2 selected")
       
    def update_image_index(self):
        if len(self.dmd_connected) > 0:
            sf.select_channel(self.dmd_connected[0])

            num_images_in_flash = comm.get_num_images_in_flash()
            self.parent.experiment_info["numb_pattern_file"] = num_images_in_flash
            self.red_pattern_dmd1.setRange(0, num_images_in_flash - 1)
            self.blue_pattern_dmd1.setRange(0, num_images_in_flash - 1)
            self.red_pattern_dmd2.setRange(0, num_images_in_flash - 1)
            self.blue_pattern_dmd2.setRange(0, num_images_in_flash - 1)
            self.red_pattern_dmd3.setRange(0, num_images_in_flash - 1)
            self.blue_pattern_dmd3.setRange(0, num_images_in_flash - 1)
            self.red_pattern_dmd4.setRange(0, num_images_in_flash - 1)
            self.blue_pattern_dmd4.setRange(0, num_images_in_flash - 1)

            sf.select_channel(0)

    def upload_patterns_dmd1(self):
        if not hasattr(self, 'file_path') or not self.file_path:
            print("No file path selected.")
            return 
        print(f"file path is : {self.file_path}")

        # directory = 'flash_firmware'
        # directory =  r"C:\Users\leeg\Nextcloud\Codes\software_panoramic\flash_firmware"
        directory =  "Z:\\M_Nebula\\3_Software\\software_panoramic\\flash_firmware"
        files = os.listdir(directory)

        # if files:
        #     for filename in files:
        #         file_path = os.path.join(directory, filename)
        #         if os.path.isfile(file_path):
        #             os.remove(file_path)

        # file_name = os.path.basename(self.file_path)
        # destination_file = os.path.join(directory, file_name)
        # shutil.copy(self.file_path, destination_file)
        # print("File copied successfully")

        self.index_to_upload = 0
        print(f"connected dmd is: {self.dmd_connected}") 
        sf.select_channel(self.dmd_connected[self.index_to_upload])
        self.dmd_selected = self.dmd_connected[self.index_to_upload]

        self.upload_patterns_thread.start()

        

    def upload_patterns_other_dmds(self, success):

        self.upload_patterns_thread.quit()
        self.upload_patterns_thread.wait()

        if success:
            # if self.dmd_connected[self.index_to_upload] == 1:
            #     ss.update_toolbutton_style(self.dmd1_icon_upload, 'on')

            # elif self.dmd_connected[self.index_to_upload] == 2:
            #     ss.update_toolbutton_style(self.dmd2_icon_upload, 'on')

            # elif self.dmd_connected[self.index_to_upload] == 3:
            #     ss.update_toolbutton_style(self.dmd3_icon_upload, 'on')

            # elif self.dmd_connected[self.index_to_upload] == 4:
            #     ss.update_toolbutton_style(self.dmd4_icon_upload, 'on')

            self.index_to_upload += 1
            if self.index_to_upload < len(self.dmd_connected):
                sf.select_channel(self.dmd_connected[self.index_to_upload])
                self.dmd_selected = self.dmd_connected[self.index_to_upload]
                self.upload_patterns_thread.start()

            else:
                self.update_image_index()

        else:
            ss.update_toolbutton_style(self.dmd1_icon_upload, 'off')

    def update_progress_bar_lut(self, progress):
        self.progress_bar_lut.setValue(progress)

    def update_progress_bar_upload(self, progress):
        if self.dmd_selected == 1:
            self.progress_bar_dmd1.setValue(progress)
        elif self.dmd_selected == 2:
            self.progress_bar_dmd2.setValue(progress)
        elif self.dmd_selected == 3:
            self.progress_bar_dmd3.setValue(progress)
        elif self.dmd_selected == 4:
            self.progress_bar_dmd4.setValue(progress)

    def update_scroll_area(self):
        self.upload_button.setEnabled(True)

        self.original_images_label.setText(str(self.m_splash_image_count))
        self.total_images_label.setText(str(self.m_splash_image_count))
        self.select_index_spinbox.setRange(0, self.m_splash_image_count - 1)

        for i in range(self.m_splash_image_count):
            img_file = QFile(self.m_added_splash_images[i])
            img = QImage(912, 1140, QImage.Format.Format_RGB32)
            img_size = QSize(140, 150)

            img_file.open(QIODevice.OpenModeFlag.ReadOnly)
            img.load(img_file.fileName())

            group_box = QGroupBox()
            group_box.setStyleSheet("""
                                    QGroupBox {
                                        background-color: #d3d3d3;
                                        border: 2px solid blue;
                                        border-radius: 10px;
                                        margin-top: 15px;
                                        box-shadow: 2px 2px 10px rgba(0, 0, 0, 0.2); /* effetto ombra */
                                    }

                                    QGroupBox:title {
                                        subcontrol-origin: margin;
                                        subcontrol-position: top center;
                                        padding: 0 5px;
                                        background-color: blue;
                                        color: white;
                                        font-weight: bold;
                                        border-radius: 5px;
                                    }
                                """)
            group_box_layout = QVBoxLayout()
            number_label = QLabel(f"<b>Index:</b><br>  <br> {i}")
            number_label.setFont(QFont("Arial", 12))
            number_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

            image_label = QLabel()
            image_label.setFixedSize(140, 150)
            image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

            pixmap = QPixmap.fromImage(img)
            
            pixmap = pixmap.scaled(img_size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)

            image_label.setPixmap(pixmap)

            group_box_layout.addWidget(image_label, alignment=Qt.AlignmentFlag.AlignCenter)
            group_box_layout.addWidget(number_label, alignment=Qt.AlignmentFlag.AlignCenter)

            group_box.setLayout(group_box_layout)

            self.show_pattern_layout.addWidget(group_box)

    # def closeEvent(self, event):
    #     reply = QMessageBox.question(
    #         self,
    #         "Confirm Exit",
    #         "Are you sure you want to close the window?",
    #         QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
    #         QMessageBox.StandardButton.No
    #     )
    #     if reply == QMessageBox.StandardButton.Yes:
    #         event.accept()
    #     else:
    #         event.ignore()



    # METHODS from control_platform
    def add_info_to_experiment(self, key, value, priv_key):
        if key == "dmd_info":
            if value[0] in self.experiment_info[key].keys():
                if priv_key in self.experiment_info[key][value[0]].keys():
                    self.experiment_info[key][value[0]][priv_key] = [value[1], value[2]]
                else:
                    self.experiment_info[key][value[0]].update({priv_key: [value[1], value[2]]})

            else:
                self.experiment_info[key].update({value[0]: {priv_key: [value[1], value[2]]}})

        elif key == "cam_info":
            if priv_key in self.experiment_info[key].keys():
                if priv_key == "roi":
                    self.experiment_info[key][priv_key] = [value[0], value[1]]
                elif priv_key == "trigger":
                    self.experiment_info[key][priv_key] = [value[0], value[1], value[2], value[3], value[4]]

            else:
                if priv_key == "roi":
                    self.experiment_info[key].update({priv_key: [value[0], value[1]]})
                elif priv_key == "trigger":
                    self.experiment_info[key].update({priv_key: [value[0], value[1], value[2], value[3], value[4]]})

    def change_color_button(self, state):
        if state:
            self.enable_dmd_button.setStyleSheet("""
                    QPushButton {
                        background-color: #0078D4;
                        border: 2px solid green;
                        border-radius: 10px;
                        background-color: #ccffcc;
                        padding: 5px;
                    }
                    QPushButton:hover {
                        background-color: #e0e0e0;
                    }
                    QPushButton:pressed {
                        background-color: #d0d0d0;
                    }
                    """)
        else:
            for button in [self.control_dmd_gui.start_button, self.control_dmd_gui.pause_button, self.control_dmd_gui.stop_button]:
                button.setEnabled(True)

            self.enable_dmd_button.setStyleSheet("""
                    QPushButton {
                        background-color: #0078D4;
                        border: 2px solid blue;
                        border-radius: 10px;
                        background-color: #f0f0f0;
                        padding: 5px;
                    }
                    QPushButton:hover {
                        background-color: #e0e0e0;
                    }
                    QPushButton:pressed {
                        background-color: #d0d0d0;
                    }
                    """)

    def check_cameras_connection(self):
        self.check_cameras_connection_thread.start()

    def check_dmds_connection(self):
        ss.style(self.dmd1_connection)
        ss.style(self.dmd2_connection)
        ss.style(self.dmd3_connection)
        ss.style(self.dmd4_connection)

        self.dmd_connected = []

        self.check_dmds_connection_thread.start()

    def clear_sequence(self):
        if self.master_task is not None:
            self.master_task.close()
            self.master_task = None

            self.sequence_defined_status.setIcon(QIcon("Icons/led_gray.png"))
            self.sequence_defined_label.setText("NO SEQUENCE DEFINED")
            self.sequence_sent_status.setIcon(QIcon("Icons/led_gray.png"))
            self.sequence_sent_label.setText("NO SEQUENCE SENT")
            self.electrical_stimulation_defined.setIcon(QIcon("Icons/led_gray.png"))
            self.electrical_stimulation_label.setText("NO ELECTRICAL STIMULATION DEFINED")
            for label in [self.sequence_defined_label, self.sequence_sent_label, self.electrical_stimulation_label]:
                label.setFont(QFont("Arial", 10))
                label.setStyleSheet("""
                                    QLabel {
                                        color: black;
                                        font-size: 11pt;
                                        font-weight: bold;
                                    }
                                    """)
                label.setWordWrap(True)
                label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                label.setFixedSize(100, 50)
            for button in [self.sequence_defined_status, self.sequence_sent_status,
                           self.electrical_stimulation_defined]:
                button.setStyleSheet("""
                                       QPushButton {
                                           border: 2px solid black;
                                           border-radius: 5px;
                                           background-color: #f0f0f0;
                                           padding: 2px;
                                       }
                                       QPushButton:hover {
                                           background-color: #f0f0f0;
                                       }
                                       QPushButton:pressed {
                                           background-color: #f0f0f0;
                                       }
                                    """)

            self.gi8.sequences_sent = False
            for idx in range(len(self.gi8.platform_regions[:-1])):
                self.gi8.platform_states[idx] = not self.gi8.platform_states[idx]
                self.current_image = self.gi8.draw(idx, self.current_image)
            self.multicam_status_label.setPixmap(self.current_image)

        self.pre_ill_phase_check.setChecked(False)
        self.pre_stim_phase_check.setChecked(False)
        self.stim_phase_check.setChecked(False)
        self.post_stim_phase_check.setChecked(False)
        self.constant_check.setChecked(False)

        self.pre_ill_time_line.clear()
        self.pre_stim_time_line.clear()
        self.stim_time_line.clear()
        self.post_stim_time_line.clear()
        self.delay_line.clear()
        self.duration_line.clear()
        self.frequency_line.clear()

        self.sequence_defined_status.setIcon(QIcon("Icons/led_gray.png"))
        self.sequence_defined_label.setText("NO SEQUENCE DEFINED")
        self.sequence_sent_status.setIcon(QIcon("Icons/led_gray.png"))
        self.sequence_sent_label.setText("NO SEQUENCE SENT")
        self.electrical_stimulation_defined.setIcon(QIcon("Icons/led_gray.png"))
        self.electrical_stimulation_label.setText("NO ELECTRICAL STIMULATION DEFINED")
        for label in [self.sequence_defined_label, self.sequence_sent_label, self.electrical_stimulation_label]:
            label.setFont(QFont("Arial", 10))
            label.setStyleSheet("""
                                    QLabel {
                                        color: black;
                                        font-size: 11pt;
                                        font-weight: bold;
                                    }
                                    """)
            label.setWordWrap(True)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setFixedSize(100, 50)
        for button in [self.sequence_defined_status, self.sequence_sent_status, self.electrical_stimulation_defined]:
            button.setStyleSheet("""
                                   QPushButton {
                                       border: 2px solid black;
                                       border-radius: 5px;
                                       background-color: #f0f0f0;
                                       padding: 2px;
                                   }
                                   QPushButton:hover {
                                       background-color: #f0f0f0;
                                   }
                                   QPushButton:pressed {
                                       background-color: #f0f0f0;
                                   }
                                """)

        self.phases_info.setText("""
            <b>Experiment:</b>
            <ul>
                <li>Red LED Intensity: N/A</li>
                <li>Blue LED Intensity: N/A</li>
                <li>Real Pre-Illumination Time (s): N/A</li>
                <li>Real Pre-Stimulation Time (s): N/A</li>
                <li>Real Stimulation Time (s): N/A</li>
                <li>Real Post-Stimulation Time (s): N/A</li>
                <li>Electrical Stimulation Protocol: N/A</li>
                </ul>
            """)

        self.stop_condition_signal.emit(0)


    def enable_dmds(self):
        if self.master_task is not None:
            self.master_task.close()
            self.master_task = None

            self.sequence_defined_status.setIcon(QIcon("Icons/led_gray.png"))
            self.sequence_defined_label.setText("NO SEQUENCE DEFINED")
            self.sequence_sent_status.setIcon(QIcon("Icons/led_gray.png"))
            self.sequence_sent_label.setText("NO SEQUENCE SENT")
            self.electrical_stimulation_defined.setIcon(QIcon("Icons/led_gray.png"))
            self.electrical_stimulation_label.setText("NO ELECTRICAL STIMULATION DEFINED")
            for label in [self.sequence_defined_label, self.sequence_sent_label, self.electrical_stimulation_label]:
                label.setFont(QFont("Arial", 10))
                label.setStyleSheet("""
                                        QLabel {
                                            color: black;
                                            font-size: 11pt;
                                            font-weight: bold;
                                        }
                                        """)
                label.setWordWrap(True)
                label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                label.setFixedSize(100, 50)
            for button in [self.sequence_defined_status, self.sequence_sent_status,
                           self.electrical_stimulation_defined]:
                button.setStyleSheet("""
                                       QPushButton {
                                           border: 2px solid black;
                                           border-radius: 5px;
                                           background-color: #f0f0f0;
                                           padding: 2px;
                                       }
                                       QPushButton:hover {
                                           background-color: #f0f0f0;
                                       }
                                       QPushButton:pressed {
                                           background-color: #f0f0f0;
                                       }
                                    """)

            self.gi8.sequences_sent = False
            for idx in range(len(self.gi8.platform_regions[:-1])):
                self.gi8.platform_states[idx] = not self.gi8.platform_states[idx]
                self.current_image = self.gi8.draw(idx, self.current_image)
            self.multicam_status_label.setPixmap(self.current_image)

        for button in [self.control_dmd_gui.start_button, self.control_dmd_gui.pause_button, self.control_dmd_gui.stop_button]:
            button.setEnabled(False)

        if self.alignment_task is None:
            if not any([self.red_led_dmd1.isChecked(), self.blue_led_dmd1.isChecked(), self.red_led_dmd2.isChecked(),
                    self.blue_led_dmd2.isChecked(), self.red_led_dmd3.isChecked(), self.blue_led_dmd3.isChecked(),
                    self.red_led_dmd4.isChecked(), self.blue_led_dmd4.isChecked()]):
                #with nidaqmx.Task() as task:
                #    task.do_channels.add_do_chan("Dev2/port0", line_grouping=LineGrouping.CHAN_FOR_ALL_LINES)
                #    task.start()
                #    task.write(0)
                #    task.stop()

                for button in [self.control_dmd_gui.start_button, self.control_dmd_gui.pause_button, self.control_dmd_gui.stop_button]:
                    button.setEnabled(True)
            else:
                self.enable_dmd_thread.start()

        else:
            self.start_task_thread.requestInterruption()

            time.sleep(1)

            if any([self.red_led_dmd1.isChecked(), self.blue_led_dmd1.isChecked(), self.red_led_dmd2.isChecked(),
                    self.blue_led_dmd2.isChecked(), self.red_led_dmd3.isChecked(), self.blue_led_dmd3.isChecked(),
                    self.red_led_dmd4.isChecked(), self.blue_led_dmd4.isChecked()]):
                #with nidaqmx.Task() as task:
                #    task.do_channels.add_do_chan("Dev2/port0", line_grouping=LineGrouping.CHAN_FOR_ALL_LINES)
                #    task.start()
                #    task.write(0)
                #    task.stop()
                self.enable_dmd_thread.start()

            else:
                #with nidaqmx.Task() as task:
                #    task.do_channels.add_do_chan("Dev2/port0", line_grouping=LineGrouping.CHAN_FOR_ALL_LINES)
                #    task.start()
                #    task.write(0)
                #    task.stop()

                for button in [self.control_dmd_gui.start_button, self.control_dmd_gui.pause_button, self.control_dmd_gui.stop_button]:
                    button.setEnabled(True)

    def generate_sequence(self):
        self.electrical_stimulation = {}
        self.experiment_info.pop("stimulation_protocol", None)

        if self.master_task is not None:
            self.master_task.close()
            self.master_task = None

            self.sequence_defined_status.setIcon(QIcon("Icons/led_gray.png"))
            self.sequence_defined_label.setText("NO SEQUENCE DEFINED")
            self.sequence_sent_status.setIcon(QIcon("Icons/led_gray.png"))
            self.sequence_sent_label.setText("NO SEQUENCE SENT")
            self.electrical_stimulation_defined.setIcon(QIcon("Icons/led_gray.png"))
            self.electrical_stimulation_label.setText("NO ELECTRICAL STIMULATION DEFINED")
            for label in [self.sequence_defined_label, self.sequence_sent_label, self.electrical_stimulation_label]:
                label.setFont(QFont("Arial", 10))
                label.setStyleSheet("""
                                        QLabel {
                                            color: black;
                                            font-size: 11pt;
                                            font-weight: bold;
                                        }
                                        """)
                label.setWordWrap(True)
                label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                label.setFixedSize(100, 50)
            for button in [self.sequence_defined_status, self.sequence_sent_status,
                           self.electrical_stimulation_defined]:
                button.setStyleSheet("""
                                       QPushButton {
                                           border: 2px solid black;
                                           border-radius: 5px;
                                           background-color: #f0f0f0;
                                           padding: 2px;
                                       }
                                       QPushButton:hover {
                                           background-color: #f0f0f0;
                                       }
                                       QPushButton:pressed {
                                           background-color: #f0f0f0;
                                       }
                                    """)

            self.gi8.sequences_sent = False
            for idx in range(len(self.gi8.platform_regions[:-1])):
                self.gi8.platform_states[idx] = not self.gi8.platform_states[idx]
                self.current_image = self.gi8.draw(idx, self.current_image)
            self.multicam_status_label.setPixmap(self.current_image)

            QApplication.processEvents()

        if not self.pre_ill_phase_check.isChecked() and not self.pre_stim_phase_check.isChecked() and \
            not self.stim_phase_check.isChecked() and not self.post_stim_phase_check.isChecked():
            QMessageBox.warning(self, "Warning", "Please select at least one phase.")
            return

        if self.constant_check.isChecked():
            if self.delay_line.text() == "" or self.duration_line.text() == "" or self.frequency_line.text() == "":
                QMessageBox.warning(self, "Warning", "Please insert all the necessary values for the electrical stimulation.")
                return
            if int(self.frequency_line.text()) < 0 or int(self.frequency_line.text()) > 30:
                QMessageBox.warning(self, "Warning", "The frequency must be between 0 and 30 Hz.")
                return
            pre_ill_time = int(self.pre_ill_time_line.text()) if self.pre_ill_phase_check.isChecked() else 0
            pre_stim_time = int(self.pre_stim_time_line.text()) if self.pre_stim_phase_check.isChecked() else 0
            stim_time = int(self.stim_time_line.text()) if self.stim_phase_check.isChecked() else 0
            post_stim_time = int(self.post_stim_time_line.text()) if self.post_stim_phase_check.isChecked() else 0
            delay = int(self.delay_line.text())
            duration = int(self.duration_line.text())
            frequency = int(self.frequency_line.text())
            if pre_ill_time + pre_stim_time + stim_time + post_stim_time >= delay + duration:
                self.electrical_stimulation['Constant'] = [delay, duration, frequency]
                stimulation_starting_frame = math.floor(delay * 0.99631)
                stimulation_ending_frame = math.floor((delay + duration) * 0.99631)
                self.experiment_info["stimulation_protocol"] = ["Constant", frequency, stimulation_starting_frame, stimulation_ending_frame]
            else:
                QMessageBox.warning(self, "Warning", "The sum of the phases must be more than the delay + duration.")
                return

        self.experiment_info["red_led_intensity"] = round(self.red_power_value.value(), 1)
        self.experiment_info["blue_led_intensity"] = round(self.blue_power_value.value(), 1)

        self.sequence_defined_label.setText("GENERATING SEQUENCE...")
        self.sequence_defined_label.setFont(QFont("Arial", 10))
        self.sequence_defined_label.setStyleSheet("""
                                                QLabel {
                                                    color: black;
                                                    font-size: 11pt;
                                                    font-weight: bold;
                                                }
                                                """)
        self.sequence_defined_label.setWordWrap(True)
        self.sequence_defined_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.sequence_defined_label.setFixedSize(100, 50)

        self.red_duty_cycle = round(self.red_power_value.value() * 100 / 4.2, 1)
        self.blue_duty_cycle = round(self.blue_power_value.value() * 100 / 1.4, 1)
        self.experiment_info["red_duty_cycle"] = self.red_duty_cycle
        self.experiment_info["blue_duty_cycle"] = self.blue_duty_cycle
        self.red_dutycycle_value.setText(f"{self.red_duty_cycle} %")
        self.blue_dutycycle_value.setText(f"{self.blue_duty_cycle} %")
        self.generate_sequence_thread.start()

    def update_generation_status(self, datasize):
        self.sequence_defined_status.setIcon(QIcon("Icons/led_green.png"))
        self.sequence_defined_label.setText("SEQUENCE CORRECTLY GENERATED")
        self.sequence_defined_label.setFont(QFont("Arial", 10))
        self.sequence_defined_label.setStyleSheet("""
                                        QLabel {
                                            color: green;
                                            font-size: 11pt;
                                            font-weight: bold;
                                        }
                                        """)
        self.sequence_defined_status.setStyleSheet("""
                                           QPushButton {
                                               border: 2px solid green;
                                               border-radius: 5px;
                                               background-color: #f0f0f0;
                                               padding: 2px;
                                           }
                                           QPushButton:hover {
                                               background-color: #f0f0f0;
                                           }
                                           QPushButton:pressed {
                                               background-color: #f0f0f0;
                                           }
                                        """)
        self.sequence_defined_label.setWordWrap(True)
        self.sequence_defined_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.sequence_defined_label.setFixedSize(100, 50)
        self.sequence_sent_label.setText("SENDING SEQUENCE...")
        self.sequence_sent_label.setFont(QFont("Arial", 10))
        self.sequence_sent_label.setStyleSheet("""
                                                QLabel {
                                                    color: black;
                                                    font-size: 11pt;
                                                    font-weight: bold;
                                                }
                                                """)
        self.sequence_sent_label.setWordWrap(True)
        self.sequence_sent_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.sequence_sent_label.setFixedSize(100, 50)

        self.datasize = datasize

    def update_sending_status(self, success, stop_number):
        if success:
            self.sequence_sent_status.setIcon(QIcon("Icons/led_green.png"))
            self.sequence_sent_label.setText("SEQUENCE CORRECTLY SENT")
            self.sequence_sent_label.setFont(QFont("Arial", 10))
            self.sequence_sent_label.setStyleSheet("""
                                                    QLabel {
                                                        color: green;
                                                        font-size: 11pt;
                                                        font-weight: bold;
                                                    }
                                                    """)
            self.sequence_sent_status.setStyleSheet("""
                                                       QPushButton {
                                                           border: 2px solid green;
                                                           border-radius: 5px;
                                                           background-color: #f0f0f0;
                                                           padding: 2px;
                                                       }
                                                       QPushButton:hover {
                                                           background-color: #f0f0f0;
                                                       }
                                                       QPushButton:pressed {
                                                           background-color: #f0f0f0;
                                                       }
                                                    """)
            self.sequence_sent_label.setWordWrap(True)
            self.sequence_sent_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.sequence_sent_label.setFixedSize(100, 50)
            self.stop_condition_signal.emit(stop_number)

            self.gi8.sequences_sent = True
            for idx in range(len(self.gi8.platform_regions[:-1])):
                self.gi8.platform_states[idx] = not self.gi8.platform_states[idx]
                self.current_image = self.gi8.draw(idx, self.current_image)
            self.multicam_status_label.setPixmap(self.current_image)

        else:
            self.sequence_sent_status.setIcon(QIcon("Icons/led_red.png"))
            self.sequence_sent_label.setText("ERROR IN SENDING SEQUENCE")
            self.sequence_sent_label.setFont(QFont("Arial", 10))
            self.sequence_sent_label.setStyleSheet("""
                                                        QLabel {
                                                            color: black;
                                                            font-size: 11pt;
                                                            font-weight: bold;
                                                        }
                                                        """)
            self.sequence_sent_label.setWordWrap(True)
            self.sequence_sent_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.sequence_sent_label.setFixedSize(100, 50)

            self.gi8.sequences_sent = False
            for idx in range(len(self.gi8.platform_regions[:-1])):
                self.gi8.platform_states[idx] = not self.gi8.platform_states[idx]
                self.current_image = self.gi8.draw(idx, self.current_image)
            self.multicam_status_label.setPixmap(self.current_image)



    def play_sequence(self):
        # if self.files_list.count() > 0:
        #     reply = QMessageBox.question(self, "Warning", "Do you want to start a new experiment without saving the previous data?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
        #     if reply == QMessageBox.StandardButton.No:
        #         return
        # self.files_list.clear()

        # try:
        #     if not self.control_dmd_gui.start_done:
        #         reply = QMessageBox.question(self, "Warning", "Start command was not sent to the DMDs. Do you want to proceed anyway?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
        #         if reply == QMessageBox.StandardButton.No:
        #             return
        # except AttributeError:
        #     pass

        # try:
        #     if not self.control_camera_gui.start_done:
        #         reply = QMessageBox.question(self, "Warning", "Start command was not sent to the cameras. Do you want to proceed anyway?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
        #         if reply == QMessageBox.StandardButton.No:
        #             return
        # except AttributeError:
        #     pass
        
        self.open_popup(6)

        # if self.master_task is None:
        #     QMessageBox.critical(self, "Error", "No sequence defined.")
        #     return

        # self.start_experiment.setEnabled(True)
        self.experiment_info["start_time"] = datetime.now().strftime("%H:%M:%S")
        # self.play_sequence_thread.start()
    
    def stim_set_param_list(self,stim_option):
        if stim_option==1:
            self.protocol_list.clear()
            if self.delay_input.text():
                self.protocol_list.append(int(self.delay_input.text()))
            else:
                self.protocol_list.append(0)

            for input_field in self.protocol_param:
                text_value = input_field.text()
                if text_value:
                    self.protocol_list.append(int(text_value))
                else:
                    self.protocol_list.append(0)
            
            
            self.protocol_list.append(1 if self.checkbox1.isChecked() else 0)   # Continuous Pacing
            self.protocol_list.append(1 if self.checkbox2.isChecked() else 0)   # S2 Stimulation
            self.send_stim_param(1)
        elif stim_option==2:
            self.apd_restitution_list.clear()
            if self.apd_input.text():
                self.apd_restitution_list.append(int(self.apd_input.text()))
            else:
                self.apd_restitution_list.append(0)

            for input_field in self.apd_param:
                text_value = input_field.text()
                if text_value:
                    self.apd_restitution_list.append(int(text_value))
                else:
                    self.apd_restitution_list.append(0)
            self.send_stim_param(2)
        else:
            print("Choose the Stimulation option again")
            return
        
        return


    def run_protocol(self):
        # self.stim_set_param_list(1)
        self.sendUSB(self.port,[7])   # uncomment later 
        print(f"Stimulation Protocol started. Sent parameters: {self.protocol_list}")
        return



    def run_APD_restitution(self):
        # self.stim_set_param_list(2)
        self.sendUSB(self.port,[8])   # uncomment later
        print(f"APD Restitution started. Sent parameters: {self.apd_restitution_list}")
        return
        
        

    def save_files(self):
        # if self.files_list.count() == 0:
        #     QMessageBox.critical(self, "Error", "No files to save.")
        #     return


        directory_name = f"{self.today_date}"
        directory_path = os.path.join(self.parent_directory, directory_name)

        if os.path.exists(directory_path):
            i = 1
            subfolders = [f.name for f in os.scandir(directory_path) if f.is_dir()]
            find = False
            while not find:
                sub_directory_name = f"Experiment_{i}"
                if sub_directory_name not in subfolders:
                    self.sub_directory_path = os.path.join(directory_path, sub_directory_name)
                    os.makedirs(self.sub_directory_path)
                    find = True
                i += 1

        else:
            os.makedirs(directory_path)

            sub_directory_name = "Experiment_1"
            self.sub_directory_path = os.path.join(directory_path, sub_directory_name)
            os.makedirs(self.sub_directory_path)


        converter = py.ImageFormatConverter()
        ### 30.01.2026
        # converter.OutputPixelFormat = py.PixelType_BGR8packed # commented 30.01.2026
        converter.OutputPixelFormat = py.PixelType_Mono12packed
        ### 30.01.2026
        converter.OutputBitAlignment = py.OutputBitAlignment_MsbAligned
        
        ## have to fix this part
        for camera in self.camera:
            # camera.StartGrabbing(py.GrabStrategy_LatestImageOnly, py.GrabLoop_ProvidedByUser) 
            # grab_result = camera.RetrieveResult(5000, py.TimeoutHandling_ThrowException)
            print("hello")
    
            grab_result = camera.RetrieveResult(3000)
            # works till here
            if grab_result.GrabSucceeded():          
                # img = grab_result.GetArray()
                image = converter.Convert(grab_result)
                img = image.GetArray()
                serial_number = camera.DeviceInfo.GetSerialNumber()
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                filename = f"{serial_number}_{timestamp}.tiff"
                
                filepath = os.path.join(sub_directory_path, filename)
                
                # Save the image using OpenCV
                cv2.imwrite(filepath, img)
                # tiff.imwrite(filepath,img)
                print(f"Photo saved for camera: {serial_number} at {filepath}")
            grab_result.Release() 

        """
        # meta data 
        # finish the code below             
        meta_data_file_name=f"{timestamp}_MetaData.json"      
        filepath = os.path.join(sub_directory_path, meta_data_file_name)
        """


        reply = QMessageBox.question(self, "LOG File Generator", "Do you want to generate a LOG file?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            if self.experiment_notes_gui.exec() == QDialog.DialogCode.Accepted:
                self.experiment_info["notes"] = self.experiment_notes_gui.notes

            self.experiment_info["saving_time"] = datetime.now().strftime("%H:%M:%S")
            if "numb_dmd_connected" in self.experiment_info.keys():
                self.experiment_info["file_directory"] = os.listdir('flash_firmware')[0]

            file_log_path = os.path.join(self.sub_directory_path, "Experiment Info.txt")
            sf.generate_experiment_log(file_log_path, self.experiment_info)

        self.files_list.clear()

    def show_frames(self, cam1_acquisition, cam2_acquisition, cam3_acquisition, cam4_acquisition,\
                    cam5_acquisition,cam6_acquisition,cam7_acquisition,cam8_acquisition):
        self.control_camera_gui.start_done = False

        self.start_experiment.setEnabled(False)

        self.cam1_acquisition = np.array(cam1_acquisition, dtype=np.uint16)
        self.cam2_acquisition = np.array(cam2_acquisition, dtype=np.uint16)
        self.cam3_acquisition = np.array(cam3_acquisition, dtype=np.uint16)
        self.cam4_acquisition = np.array(cam4_acquisition, dtype=np.uint16)
        self.cam1_acquisition = np.array(cam5_acquisition, dtype=np.uint16)
        self.cam2_acquisition = np.array(cam6_acquisition, dtype=np.uint16)
        self.cam3_acquisition = np.array(cam7_acquisition, dtype=np.uint16)
        self.cam4_acquisition = np.array(cam8_acquisition, dtype=np.uint16)
        print(self.cam1_acquisition.shape)

        print(self.cam2_acquisition.shape)
        print(self.cam3_acquisition.shape)
        print(self.cam4_acquisition.shape)
        print(self.cam5_acquisition.shape)
        print(self.cam6_acquisition.shape)
        print(self.cam7_acquisition.shape)
        print(self.cam8_acquisition.shape)

        self.experiment_info["numb_frames_acquired"] = self.cam1_acquisition.shape[0]

        self.files_list.addItem("Acquisition CAM 1")
        self.files_list.addItem("Acquisition CAM 2")
        self.files_list.addItem("Acquisition CAM 3")
        self.files_list.addItem("Acquisition CAM 4")
        self.files_list.addItem("Acquisition CAM 5")
        self.files_list.addItem("Acquisition CAM 6")
        self.files_list.addItem("Acquisition CAM 7")
        self.files_list.addItem("Acquisition CAM 8")

        self.save_all_files.setEnabled(True)

    def start_alignment(self):
        self.experiment_info["alignment_done"] = True

        self.start_alignment_thread.start()

    def display_image_on_lcr(self, image_path, index):
        from PIL import Image

        img = Image.open(image_path) # grayscale
        img = img.resize((912, 1140))  # match splash resolution
        img_array = np.array(img)

        print(f"index in display_image_on_lcr is {index}")

        with procrafter4500.connect_usb() as lcr:
            lcr.set_led_enables(False,True,True,True)
            # lcr.set_led_enables(False,False,False,False)
            
        self.red_pattern_dmd1.setValue(index)     
        sf.select_channel(1)
        self.add_to_lut_dmd1_thread.start()
        self.add_to_lut_dmd1_thread.wait()
        print(f"image label {index} preview completed")
        
        comm.pattern_display(2)

    def start_led(self):
        if procrafter4500.connect_usb()!=None:
            if self.video_mode_button.isChecked():
                # sf.select_channel(1)    # 4 lines : don't work / pattern sequence mode all the time
                # comm.pattern_display(0)
                # pycraft.set_display_mode(mode='video')
                # sf.select_channel(2)
                # comm.pattern_display(0)
                # with procrafter4500.connect_usb() as lcr:
                #     lcr.set_led_enables(True,True,True,True)
                    # pycraft.set_display_mode(mode='video')
                self.sendUSB(self.port,[5])   # uncomment later
            elif self.pattern_sequence_button.isChecked():
                self.display_image_on_lcr(self.selected_pattern_image, self.selected_index)
                self.sendUSB(self.port, [5])
        print("LED started")
        pass


    def stop_led(self):
        self.sendUSB(self.port,[6])   # uncomment later 
        pass

    def start_control_dmd_gui(self):
        if self.control_dmd_gui is not None:
            self.dmd_connected_signal.emit()

        elif len(self.dmd_connected) == 0:
            QMessageBox.warning(self, "Warning", "No DMDs connected")
            return

    def stop_alignment(self):
        self.stop_alignment_thread.start()

    def stop_sequence(self):
        self.control_camera_gui.start_done = False

        self.master_task.stop()

        self.cam1.stopAcq()
        self.cam2.stopAcq()
        self.cam3.stopAcq()
        self.cam4.stopAcq()
        self.cam5.stopAcq()
        self.cam6.stopAcq()
        self.cam7.stopAcq()
        self.cam8.stopAcq()

        n_frames_acquired = self.control_camera_gui.acquire_thread.n_frames_acquired1
        self.control_camera_gui.acquire_thread.quit()

        self.experiment_info["stopped_before"] = True

        self.control_camera_gui.stop_recording(n_frames_acquired)

        self.control_camera_gui.cam1_acquisition = sf.elaborate_frame(self.control_camera_gui.cam1_acquisition)
        self.control_camera_gui.cam2_acquisition = sf.elaborate_frame(self.control_camera_gui.cam2_acquisition)
        self.control_camera_gui.cam3_acquisition = sf.elaborate_frame(self.control_camera_gui.cam3_acquisition)
        self.control_camera_gui.cam4_acquisition = sf.elaborate_frame(self.control_camera_gui.cam4_acquisition)
        self.control_camera_gui.cam5_acquisition = sf.elaborate_frame(self.control_camera_gui.cam5_acquisition)     # cam5~8 changes made
        self.control_camera_gui.cam6_acquisition = sf.elaborate_frame(self.control_camera_gui.cam6_acquisition)
        self.control_camera_gui.cam7_acquisition = sf.elaborate_frame(self.control_camera_gui.cam7_acquisition)
        self.control_camera_gui.cam8_acquisition = sf.elaborate_frame(self.control_camera_gui.cam8_acquisition)
        self.show_frames(self.control_camera_gui.cam1_acquisition, self.control_camera_gui.cam2_acquisition, self.control_camera_gui.cam3_acquisition, self.control_camera_gui.cam4_acquisition, \
                         self.control_camera_gui.cam5_acquisition,self.control_camera_gui.cam6_acquisition,self.control_camera_gui.cam7_acquisition,self.control_camera_gui.cam8_acquisition)

    def send_sequence(self, array_defined):
        self.array_defined = array_defined

        self.send_enable_dmd_thread.start()

    def start_task(self):
        self.start_task_thread.start()

    def toggle_constant(self):
        if self.constant_check.isChecked():
            ss.update_groupbox_style(self.constant_group,'checked', self.label5, self.label6, self.label7)
            self.delay_line.setEnabled(True)
            self.duration_line.setEnabled(True)
            self.frequency_line.setEnabled(True)
        else:
            ss.update_groupbox_style(self.constant_group,'unchecked', self.label5, self.label6, self.label7)
            self.delay_line.setEnabled(False)
            self.duration_line.setEnabled(False)
            self.frequency_line.setEnabled(False)

    def toggle_pre_ill_time(self):
        if self.pre_ill_phase_check.isChecked():
            ss.update_groupbox_style(self.pre_ill_group,'checked', self.label1)
            self.pre_ill_time_line.setEnabled(True)
        else:
            ss.update_groupbox_style(self.pre_ill_group,'unchecked', self.label1)
            self.pre_ill_time_line.setEnabled(False)

    def toggle_pre_stim_time(self):
        if self.pre_stim_phase_check.isChecked():
            ss.update_groupbox_style(self.pre_stim_group,'checked', self.label2)
            self.pre_stim_time_line.setEnabled(True)
        else:
            ss.update_groupbox_style(self.pre_stim_group,'unchecked', self.label2)
            self.pre_stim_time_line.setEnabled(False)

    def toggle_stim_time(self):
        if self.stim_phase_check.isChecked():
            ss.update_groupbox_style(self.stim_group,'checked', self.label3)
            self.stim_time_line.setEnabled(True)
        else:
            ss.update_groupbox_style(self.stim_group,'unchecked', self.label3)
            self.stim_time_line.setEnabled(False)

    def toggle_post_stim_time(self):
        if self.post_stim_phase_check.isChecked():
            ss.update_groupbox_style(self.post_stim_group,'checked', self.label4)
            self.post_stim_time_line.setEnabled(True)
        else:
            ss.update_groupbox_style(self.post_stim_group,'unchecked', self.label4)
            self.post_stim_time_line.setEnabled(False)

    def update_connection_status_on(self):
        # if self.check_dmd_connection():
        icon = QIcon("Icons/led_green.png")
        self.connection_status_button.setText("Connected")
        self.connection_status_button.setStyleSheet("""
                                        QPushButton {
                                            border: 2px solid green;
                                            border-radius: 10px;
                                            background-color: #ccffcc;
                                            padding: 10px;
                                        }
                                    """)
        self.connection_status_button.setIcon(icon)

        self.all_set_zero_label.setText("All Lines Set to 0")
        self.all_set_zero_status.setIcon(icon)

    def update_connection_status_off(self):
        icon = QIcon("Icons/led_red.png")
        self.connection_status_button.setText("Disconnected")
        self.connection_status_button.setStyleSheet("""
                                                    QPushButton {
                                                        border: 2px solid red;
                                                        border-radius: 10px;
                                                        background-color: #ffcccc;
                                                        padding: 10px;
                                                    }
                                                    QPushButton:hover {
                                                        background-color: #ffcccc;
                                                    }
                                                    QPushButton:pressed {
                                                        background-color: #ffcccc;
                                                    }
                                                """)
        self.connection_status_button.setIcon(icon)


    def update_dmds_grid(self, success, dmd):
        import logging
        if success:
            self.dmd_connected.append(dmd)
            logging.error(self.dmd_connected)
            if dmd == 1:
                ss.update_toolbutton_style(self.dmd1_connection, 'on')
            elif dmd == 2:
                ss.update_toolbutton_style(self.dmd2_connection, 'on')
            elif dmd == 3:
                ss.update_toolbutton_style(self.dmd3_connection, 'on')
            elif dmd == 4:
                # self.check_cameras_connection()
                ss.update_toolbutton_style(self.dmd4_connection, 'on')
                self.experiment_info["numb_dmd_connected"] = len(self.dmd_connected)

                # if len(self.dmd_connected) > 0:
                #     self.control_dmd_gui = ConfigureDMD(parent=self)
                #     self.control_dmd_gui.new_info_signal.connect(self.add_info_to_experiment)
                #     self.control_dmd_gui.show()

        else:
            if dmd == 1:
                ss.update_toolbutton_style(self.dmd1_connection, 'off')
            elif dmd == 2:
                ss.update_toolbutton_style(self.dmd2_connection, 'off')
            elif dmd == 3:
                ss.update_toolbutton_style(self.dmd3_connection, 'off')
            elif dmd == 4:
                #self.check_cameras_connection()
                ss.update_toolbutton_style(self.dmd4_connection, 'off')

                if len(self.dmd_connected) > 0:
                    self.control_dmd_gui = ConfigureDMD(parent=self)
                    self.control_dmd_gui.new_info_signal.connect(self.add_info_to_experiment)
                    self.control_dmd_gui.show()

    def update_green_cameras_grid(self, n_cam, cam):
        if n_cam == 1:
            self.cam1 = cam
            self.cameras_connected.append(n_cam)
            ss.update_toolbutton_style(self.camera1_connection, 'on')
        elif n_cam == 2:
            self.cam2 = cam
            self.cameras_connected.append(n_cam)
            ss.update_toolbutton_style(self.camera2_connection, 'on')
        elif n_cam == 3:
            self.cam3 = cam
            self.cameras_connected.append(n_cam)
            ss.update_toolbutton_style(self.camera3_connection, 'on')
        elif n_cam == 4:
            self.cam4 = cam
            self.cameras_connected.append(n_cam)
            ss.update_toolbutton_style(self.camera4_connection, 'on')
        if n_cam == 5:
            self.cam5 = cam
            self.cameras_connected.append(n_cam)
            ss.update_toolbutton_style(self.camera5_connection, 'on')
        elif n_cam == 6:
            self.cam6 = cam
            self.cameras_connected.append(n_cam)
            ss.update_toolbutton_style(self.camera6_connection, 'on')
        elif n_cam == 7:
            self.cam7 = cam
            self.cameras_connected.append(n_cam)
            ss.update_toolbutton_style(self.camera7_connection, 'on')
        elif n_cam == 8:
            self.cam8 = cam
            self.cameras_connected.append(n_cam)
            ss.update_toolbutton_style(self.camera8_connection, 'on')



    def update_initial_cameras_grid(self, n_cam, cam):
        if n_cam == 1:
            self.cam1 = cam
            self.cameras_connected.append(n_cam)
            ss.update_toolbutton_style(self.camera1_connection, 'exists')
        elif n_cam == 2:
            self.cam2 = cam
            self.cameras_connected.append(n_cam)
            ss.update_toolbutton_style(self.camera2_connection, 'exists' )
        elif n_cam == 3:
            self.cam3 = cam
            self.cameras_connected.append(n_cam)
            ss.update_toolbutton_style(self.camera3_connection, 'exists' )
        elif n_cam == 4:
            self.cam4 = cam
            self.cameras_connected.append(n_cam)
            ss.update_toolbutton_style(self.camera4_connection, 'exists' )
        if n_cam == 5:
            self.cam5 = cam
            self.cameras_connected.append(n_cam)
            ss.update_toolbutton_style(self.camera5_connection, 'exists' )
        elif n_cam == 6:
            self.cam6 = cam
            self.cameras_connected.append(n_cam)
            ss.update_toolbutton_style(self.camera6_connection, 'exists' )
        elif n_cam == 7:
            self.cam7 = cam
            self.cameras_connected.append(n_cam)
            ss.update_toolbutton_style(self.camera7_connection, 'exists' )
        elif n_cam == 8:
            self.cam8 = cam
            self.cameras_connected.append(n_cam)
            ss.update_toolbutton_style(self.camera8_connection, 'exists')




    def update_red_cameras_grid(self):
        if 1 not in self.cameras_connected:
            ss.update_toolbutton_style(self.camera1_connection, 'off')
        if 2 not in self.cameras_connected:
            ss.update_toolbutton_style(self.camera2_connection, 'off')
        if 3 not in self.cameras_connected:
            ss.update_toolbutton_style(self.camera3_connection, 'off')
        if 4 not in self.cameras_connected:
            ss.update_toolbutton_style(self.camera4_connection, 'off')
        if 5 not in self.cameras_connected:
            ss.update_toolbutton_style(self.camera5_connection, 'off')
        if 6 not in self.cameras_connected:
            ss.update_toolbutton_style(self.camera6_connection, 'off')
        if 7 not in self.cameras_connected:
            ss.update_toolbutton_style(self.camera7_connection, 'off')
        if 8 not in self.cameras_connected:
            ss.update_toolbutton_style(self.camera8_connection, 'off')

        if len(self.cameras_connected) == 8:
            self.start_alignment_button.setEnabled(True)
            self.control_camera_gui = ConfigureCamera(parent=self)
            self.control_camera_gui.acquire_thread.send_frames.connect(self.show_frames)
            self.control_camera_gui.show()
            self.control_camera_gui.new_info_signal.connect(self.add_info_to_experiment)
            self.enable_preview_signal.emit(self.cam1, self.cam2, self.cam3, self.cam4, self.cam5, self.cam6, self.cam7, self.cam8)
            self.experiment_info["numb_cam_connected"] = len(self.cameras_connected)

        else:
            msg_box = QMessageBox()
            msg_box.setIcon(QMessageBox.Icon.Warning)
            msg_box.setText("All cameras must be connected.<br>Please check the connections and then click <b>Retry</b>.")
            msg_box.setWindowTitle("Warning")
            msg_box.exec()

    def update_stop_button(self, success):
        if not success:
            QMessageBox.warning(self, "Warning", "Not all DMDs are connected. Proceeding with the alignment anyway.")

        self.stop_alignment_button.setEnabled(True)

    def update_dmd_connection(self):    
        # self.dmd_connected=False #added?
        self.dmd_connected = self.dmd_connected 
        

    # def closeEvent(self, event):
    #     reply = QMessageBox.question(
    #         self,
    #         "Confirm Exit",
    #         "Are you sure you want to close the window?",
    #         QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
    #         QMessageBox.StandardButton.No
    #     )

    #     if reply == QMessageBox.StandardButton.Yes:
    #         if self.cam1 is not None:
    #             self.cam1.stopCamera()
    #         if self.cam2 is not None:
    #             self.cam2.stopCamera()
    #         if self.cam3 is not None:
    #             self.cam3.stopCamera()
    #         if self.cam4 is not None:
    #             self.cam4.stopCamera()
    #         if self.cam5 is not None:
    #             self.cam5.stopCamera()
    #         if self.cam6 is not None:
    #             self.cam6.stopCamera()
    #         if self.cam7 is not None:
    #             self.cam7.stopCamera()
    #         if self.cam8 is not None:
    #             self.cam8.stopCamera()

    #         self.control_dmd_gui.close()
    #         self.control_camera_gui.close()

    #         event.accept()

    #     else:
    #         event.ignore()

    def acquire_single_frame(self):
        self.parent.control_camera_gui.subarray_mode(True)

        self.acquire_single_frame_thread.start()

    # def add_all_patterns_to_lut(self):
    #     if self.dmd_selected == 1:
    #         self.add_dmd1_patterns_to_lut()

    #     elif self.dmd_selected == 2:
    #         self.add_dmd2_patterns_to_lut()

    #     elif self.dmd_selected == 3:
    #         self.add_dmd3_patterns_to_lut()

    #     elif self.dmd_selected == 4:
    #         self.all_together = False
    #         self.index_dmd_selected = 1
    #         self.add_dmd4_patterns_to_lut()

    def add_dmd1_patterns_to_lut(self, warning=True):
        if 1 in self.dmd_connected:
            self.start_done = False

            # for i in [10, 11]:
            #     self.parent.current_image = self.parent.gi8.draw(i, self.parent.current_image, True, 1)
            # self.parent.platform_status_label.setPixmap(self.parent.current_image)
           
            # self.new_info_signal.emit("dmd_info",("DMD 1", self.red_pattern_dmd1.value(), self.blue_pattern_dmd1.value()), "pattern_index")
            # self.progress_bar_lut.setValue(0)

            self.red_pattern_dmd1 = QSpinBox()
            self.red_pattern_dmd1.setRange(0, 3)  # Set range of valid splash image indices
            self.red_pattern_dmd1.setValue(2)      # Default to splash index 0

            self.blue_pattern_dmd1 = QSpinBox()
            self.blue_pattern_dmd1.setRange(0, 3)  # Set range of valid splash image indices
            self.blue_pattern_dmd1.setValue(2)      # Default to splash index 0

            sf.select_channel(1)

            # self.lut_infos_labels.setText("Validating DMD 1 pattern LUT...")
            self.add_to_lut_dmd1_thread.start()

        elif warning:
            QMessageBox.warning(self, "Warning", "DMD 1 is not connected to the system!", QMessageBox.StandardButton.Ok)

    def add_dmd2_patterns_to_lut(self, warning=True):
        if 2 in self.dmd_connected:
            self.start_done = False

            self.parent.current_image = self.parent.gi8.draw(7, self.parent.current_image, True, 2)
            self.parent.platform_status_label.setPixmap(self.parent.current_image)

            self.new_info_signal.emit("dmd_info", ("DMD 2", self.red_pattern_dmd2.value(), self.blue_pattern_dmd2.value()), "pattern_index")
            self.progress_bar_lut.setValue(0)
            sf.select_channel(2)

            self.lut_infos_labels.setText("Validating DMD 2 pattern LUT...")
            self.add_to_lut_dmd2_thread.start()

        elif warning:
            QMessageBox.warning(self, "Warning", "DMD 2 is not connected to the system!", QMessageBox.StandardButton.Ok)

    def add_dmd3_patterns_to_lut(self, warning=True):
        if 3 in self.dmd_connected:
            self.start_done = False

            for i in [2, 3]:
                self.parent.current_image = self.parent.gi8.draw(i, self.parent.current_image, True, 3)
            self.parent.platform_status_label.setPixmap(self.parent.current_image)

            self.new_info_signal.emit("dmd_info", ("DMD 3", self.red_pattern_dmd3.value(), self.blue_pattern_dmd3.value()), "pattern_index")
            self.progress_bar_lut.setValue(0)
            sf.select_channel(3)

            self.lut_infos_labels.setText("Validating DMD 3 pattern LUT...")
            self.add_to_lut_dmd3_thread.start()

        elif warning:
            QMessageBox.warning(self, "Warning", "DMD 3 is not connected to the system!", QMessageBox.StandardButton.Ok)

    def add_dmd4_patterns_to_lut(self, warning=True):
        if 4 in self.dmd_connected:
            self.start_done = False


            self.parent.current_image = self.parent.gi8.draw(6, self.parent.current_image, True, 4)
            self.parent.platform_status_label.setPixmap(self.parent.current_image)

            self.new_info_signal.emit("dmd_info", ("DMD 4", self.red_pattern_dmd4.value(), self.blue_pattern_dmd4.value()), "pattern_index")
            self.progress_bar_lut.setValue(0)
            sf.select_channel(4)

            self.lut_infos_labels.setText("Validating DMD 4 pattern LUT...")
            self.add_to_lut_dmd4_thread.start()

        elif warning:
            QMessageBox.warning(self, "Warning", "DMD 4 is not connected to the system!", QMessageBox.StandardButton.Ok)

    def allow_dmd_selection(self):
        if self.use_selection_dmd.isChecked():
            self.dmd1_radiobutton.setEnabled(True)
            self.dmd2_radiobutton.setEnabled(True)
            self.dmd3_radiobutton.setEnabled(True)
            self.dmd4_radiobutton.setEnabled(True)
        else:
            self.dmd1_radiobutton.setEnabled(False)
            self.dmd2_radiobutton.setEnabled(False)
            self.dmd3_radiobutton.setEnabled(False)
            self.dmd4_radiobutton.setEnabled(False)

    def browse_pattern_file(self):
        self.file_path, _ = QFileDialog.getOpenFileName(self, "Select BIN File", "Z:\\M_Nebula\\Coding\\software_panoramic\\flash_firmware\\DLPR350PROM_v4.1.0_Extra.bin", "BIN Files (*.bin)")
        if self.file_path:
            self.clear_all()

            self.upload_patterns_thread = UploadPatternsThread(parent=self, upload_file=self.file_path)
            # self.upload_patterns_thread.finished_signal.connect(self.upload_patterns_other_dmds)
            self.upload_patterns_thread.progress_signal.connect(self.update_progress_bar_upload)
            self.pattern_file_path.setText(self.file_path)
            self.show_patterns(True)

    def clear_all(self):
        self.dmd1.clear_pat_lut()
        self.dmd2.clear_pat_lut()
        self.dmd3.clear_pat_lut()
        self.dmd4.clear_pat_lut()

        icon = QIcon("Icons/led_gray.png")


        device_index = [2, 3, 6, 7, 10, 11]
        for idx in device_index:
            if self.gi8.platform_states[idx]:
                self.current_image = self.gi8.draw(idx, self.current_image)
        self.platform_status_label.setPixmap(self.current_image)

  

    def pause_sequence(self):
        self.start_done = False

        if self.use_selection_dmd.isChecked():
            if self.dmd1_radiobutton.isChecked():
                sf.select_channel(1)
                comm.pause_display()

                device_index = [10, 11]
                for idx in device_index:
                    self.current_image = self.gi8.draw(idx, self.current_image)
                self.platform_status_label.setPixmap(self.current_image)
            if self.dmd2_radiobutton.isChecked():
                sf.select_channel(2)
                comm.pause_display()

                self.current_image = self.gi8.draw(7, self.current_image)
                self.platform_status_label.setPixmap(self.current_image)
            if self.dmd3_radiobutton.isChecked():
                sf.select_channel(3)
                comm.pause_display()

                device_index = [2, 3]
                for idx in device_index:
                    self.current_image = self.gi8.draw(idx, self.current_image)
                self.platform_status_label.setPixmap(self.current_image)
            if self.dmd4_radiobutton.isChecked():
                sf.select_channel(4)
                comm.pause_display()

                self.current_image = self.gi8.draw(6, self.current_image)
                self.platform_status_label.setPixmap(self.current_image)

            self.dmd1_radiobutton.setEnabled(True)
            self.dmd2_radiobutton.setEnabled(True)
            self.dmd3_radiobutton.setEnabled(True)
            self.dmd4_radiobutton.setEnabled(True)

        else:
            for i in self.dmd_connected:
                sf.select_channel(i)
                comm.pause_display()

            device_index = [2, 3, 6, 7, 10, 11]
            for idx in device_index:
                self.current_image = self.gi8.draw(idx, self.current_image)
            self.platform_status_label.setPixmap(self.current_image)

        sf.select_channel(0)
        self.start_button.setEnabled(True)

    def prepare_all_patterns_to_lut(self):

        self.index_dmd_selected = 0
        self.dmd_selected = self.dmd_connected[self.index_dmd_selected]

        self.all_together = True
        self.wait = True
        self.warnings_lut = []
        self.add_all_patterns_to_lut()

    def send_command_to_dac(self, dmd):
        if dmd == 1:
            red_current = self.red_led_power_dmd1.value()
            blue_current = self.blue_led_power_dmd1.value()
            #self.new_info_signal.emit("dmd_info", ("DMD 1", red_current, blue_current), "led_currents")
            self.dmd1_info.setText(f"""
                                            <b>DMD 1:</b>
                                            <ul>
                                                <li>Red LED Current: {self.red_led_power_dmd1.value()} A</li>
                                                <li>Blue LED Current: {self.blue_led_power_dmd1.value()} A</li>
                                                </ul>
                                        """)

            self.command_dict['0'] = 0.125 * red_current
            self.command_dict['1'] = 0.125 * blue_current

        elif dmd == 2:
            red_current = self.red_led_power_dmd2.value()
            blue_current = self.blue_led_power_dmd2.value()
            self.dmd2_info.setText(f"""
                                <b>DMD 2:</b>
                                <ul>
                                    <li>Red LED Current: {self.red_led_power_dmd2.value()} A</li>
                                    <li>Blue LED Current: {self.blue_led_power_dmd2.value()} A</li>
                                    </ul>
                            """)

            self.command_dict['4'] = 0.125 * red_current
            self.command_dict['5'] = 0.125 * blue_current

        elif dmd == 3:
            red_current = self.red_led_power_dmd3.value()
            blue_current = self.blue_led_power_dmd3.value()
            self.dmd3_info.setText(f"""
                                <b>DMD 3:</b>
                                <ul>
                                    <li>Red LED Current: {self.red_led_power_dmd3.value()} A</li>
                                    <li>Blue LED Current: {self.blue_led_power_dmd3.value()} A</li>
                                    </ul>
                            """)

            self.command_dict['8'] = 0.125 * red_current
            self.command_dict['9'] = 0.125 * blue_current

        elif dmd == 4:
            red_current = self.red_led_power_dmd4.value()
            blue_current = self.blue_led_power_dmd4.value()
            self.dmd4_info.setText(f"""
                                            <b>DMD 4:</b>
                                            <ul>
                                                <li>Red LED Current: {self.red_led_power_dmd4.value()} A</li>
                                                <li>Blue LED Current: {self.blue_led_power_dmd4.value()} A</li>
                                                </ul>
                                        """)

            self.command_dict['12'] = 0.125 * red_current
            self.command_dict['13'] = 0.125 * blue_current

        sf.run_server_32bit()
        sf.send_command_to_board(self.command_dict)



    def start_sequence(self, warning=True, draw=True):
        # for label in [self.state_dmd1_label, self.state_dmd2_label, self.state_dmd3_label, self.state_dmd4_label]:
        #     if label.text() == "<b>DMD 1:</b> No patterns in LUT " or label.text() == "<b>DMD 2:</b> No patterns in LUT " or label.text() == "<b>DMD 3:</b> No patterns in LUT " or label.text() == "<b>DMD 4:</b> No patterns in LUT ":
        #         QMessageBox.warning(self, "Warning", "Please add patterns to the LUT before starting the sequence!")
        #         return

        warnings = []
        self.start_done = True
        self.start_button.setEnabled(False)

        if self.use_selection_dmd.isChecked():
            # self.dmd1_radiobutton.setEnabled(False)
            # self.dmd2_radiobutton.setEnabled(False)
            # self.dmd3_radiobutton.setEnabled(False)
            # self.dmd4_radiobutton.setEnabled(False)

            if self.dmd1_radiobutton.isChecked():
                if 1 in self.dmd_connected:
                    sf.select_channel(1)
                    comm.pattern_display(2)

                    device_index = [10, 11]
                    # for idx in device_index:
                    #     self.parent.current_image = self.parent.gi8.draw(idx, self.parent.current_image)
                    # self.parent.platform_status_label.setPixmap(self.parent.current_image)
                else:
                    # self.dmd1_radiobutton.setChecked(False)
                    warnings.append("DMD 1")

            if self.dmd2_radiobutton.isChecked():
                if 2 in self.dmd_connected:
                    sf.select_channel(2)
                    comm.pattern_display(2)

                    # self.parent.current_image = self.parent.gi8.draw(7, self.parent.current_image)
                    # self.parent.platform_status_label.setPixmap(self.parent.current_image)
                else:
                    # self.dmd2_radiobutton.setChecked(False)
                    warnings.append("DMD 2")

            if self.dmd3_radiobutton.isChecked():
                if 3 in self.dmd_connected:
                    sf.select_channel(3)
                    comm.pattern_display(2)

                    device_index = [2, 3]
                    # for idx in device_index:
                    #     self.parent.current_image = self.parent.gi8.draw(idx, self.parent.current_image)
                    # self.parent.platform_status_label.setPixmap(self.parent.current_image)
                else:
                    # self.dmd3_radiobutton.setChecked(False)
                    warnings.append("DMD 3")

            if self.dmd4_radiobutton.isChecked():
                if 4 in self.dmd_connected:
                    sf.select_channel(4)
                    comm.pattern_display(2)

                    # self.parent.current_image = self.parent.gi8.draw(6, self.parent.current_image)
                    # self.parent.platform_status_label.setPixmap(self.parent.current_image)
                else:
                    # self.dmd4_radiobutton.setChecked(False)
                    warnings.append("DMD 4")

        else:
            pass


        if warning and warnings:
            QMessageBox.warning(self, "Warning", f"The following DMDs are not connected: {', '.join(warnings)}")

        sf.select_channel(0)

    def stop_sequence(self):
        self.start_done = False

        if self.use_selection_dmd.isChecked():
            if self.dmd1_radiobutton.isChecked():
                sf.select_channel(1)
                comm.stop_display()

                device_index = [10, 11]
                for idx in device_index:
                    self.current_image = self.gi8.draw(idx, self.current_image)
                self.platform_status_label.setPixmap(self.current_image)
            if self.dmd2_radiobutton.isChecked():
                sf.select_channel(2)
                comm.stop_display()

                self.current_image = self.gi8.draw(7, self.current_image)
                self.platform_status_label.setPixmap(self.current_image)
            if self.dmd3_radiobutton.isChecked():
                sf.select_channel(3)
                comm.stop_display()

                device_index = [2, 3]
                for idx in device_index:
                    self.current_image = self.gi8.draw(idx, self.current_image)
                self.platform_status_label.setPixmap(self.current_image)
            if self.dmd4_radiobutton.isChecked():
                sf.select_channel(4)
                comm.stop_display()

                self.current_image = self.gi8.draw(6, self.current_image)
                self.platform_status_label.setPixmap(self.current_image)

            self.dmd1_radiobutton.setEnabled(True)
            self.dmd2_radiobutton.setEnabled(True)
            self.dmd3_radiobutton.setEnabled(True)
            self.dmd4_radiobutton.setEnabled(True)

        else:
            for i in self.dmd_connected:
                sf.select_channel(i)
                comm.stop_display()

            device_index = [2, 3, 6, 7, 10, 11]
            for idx in device_index:
                self.current_image = self.gi8.draw(idx, self.current_image)
            self.platform_status_label.setPixmap(self.current_image)

        sf.select_channel(0)
        self.start_button.setEnabled(True)

    def update_camera_view(self,single_selected,label):
        
        if single_selected.IsGrabbing():  
            grabResult = single_selected.RetrieveResult(2000, py.TimeoutHandling_ThrowException)
            if grabResult.GrabSucceeded():
                image = grabResult.Array
                h, w = image.shape
                qimg = QImage(image.data, w, h, w, QImage.Format.Format_Grayscale8)
                label.setPixmap(QPixmap.fromImage(qimg))
            grabResult.Release()
        else:
            single_selected.StartGrabbing(py.GrabStrategy_OneByOne)

    def update(self,num):   # delay hover turns to blue
        self.num=num
        size=60
        border=2
        rb = self.sender()
        if num==1:
            if rb.isChecked():
                rb.setStyleSheet("""          
                    QRadioButton:checked{
                    background-color: white;
                    color: blue;
                    border: 20px black;
                    border-radius: 10px;
                    padding: 6px;
                }
                """) #.format(
                # size=size - border * 2, 
                # Sborder=border, 
                # radius=size // 2, 
                # innerRatio=1 - (border * 2 + 1) / size, 
                # checkColor="#0000FF"))
                self.delay_input.show()
                self.delay_input_label.show()
                self.delay_unit_label.show()
            else:
                rb.setStyleSheet("""
                    QRadioButton:unchecked{
                    background-color: white;
                    color: black;
                    border: 2px black;
                    border-radius: 10px;
                    padding: 6px;
                    }
                """)
                self.delay_input.hide()
                self.delay_input_label.hide()
                self.delay_unit_label.hide()
        elif num==2:
            if rb.isChecked():
                rb.setStyleSheet("""          
                    QRadioButton:checked{
                    background-color: white;
                    color: blue;
                    border: 20px black;
                    border-radius: 10px;
                    padding: 6px;
                }
                """) #.format(
                # size=size - border * 2, 
                # Sborder=border, 
                # radius=size // 2, 
                # innerRatio=1 - (border * 2 + 1) / size, 
                # checkColor="#0000FF"))
                self.apd_input.show()
                self.apd_input_label.show()
                self.apd_unit_label.show()
            else:
                rb.setStyleSheet("""
                    QRadioButton:unchecked{
                    background-color: white;
                    color: black;
                    border: 2px black;
                    border-radius: 10px;
                    padding: 6px;
                    }
                """)
                self.apd_input.hide()
                self.apd_input_label.hide()
                self.apd_unit_label.hide()
        else: 
            pass


    def open_popup(self,param):
        if param==1:
            if self.camera:    # if self.camera:
                popup=PopupCamPreview(parent=self)
                popup.exec()
            else:
                print("No cameras detected for preview")
        elif param==2:
            popup=PopupSettings(parent=self)
            popup.exec()
        elif param==3:
            popup=PopupCameraDefault(parent=self)
            popup.exec()
        elif param==4:
            popup=PopupChangeDefaultCurrent(parent=self)
            popup.exec()
        elif param==5:
            popup=PopupPatternSequence(parent=self)
            popup.exec()
        elif param==6:
            popup=PopupStartExperiment(parent=self)
            popup.exec()
        else: 
            pass
    
    def convert_empty_str_to_int(self,str_value):
        return 0 if str_value=="" else int(str_value)
    

    def set_current(self):
        current_values=[self.convert_empty_str_to_int(field.text()) for field in self.input_field_list]
        print("current value : ", current_values)
        self.DMD_set_color(current_values)
        return current_values
    
    def set_default_current(self):
        if os.path.exists(DEFAULT_CURRENT):
            with open(DEFAULT_CURRENT,'r') as f:
                loaded_default_current=json.load(f) # list
                print(f"loaded default current : {loaded_default_current}")
                self.DMD_set_color(loaded_default_current)
            return 

        
    def apply_default_camera_settings(self):
        if os.path.exists(DEFAULT_CAM):
            with open(DEFAULT_CAM,'r') as f:
                self.settings=json.load(f)   #settings : Camera Default Settings

        for camera in self.camera: 
            camera.Open()
            try:
                if camera.IsGrabbing():
                    camera.StopGrabbing()

                camera.AcquisitionStop.Execute()
                # initialize Offset 
                camera.OffsetX.Value = int(0)
                camera.OffsetY.Value = int(0)


                camera.Gain.Value = float(self.settings["Gain"])
                camera.TriggerMode.Value = self.settings["TriggerMode"]
                camera.TriggerSource.Value = self.settings["TriggerSource"]
                camera.TriggerSelector = self.settings["TriggerSelector"]
                camera.UserSetSelector = camera.UserSetDefault.Value
                # camera.TriggerActivation = settings["TriggerActivation"]
                camera.PixelFormat = self.settings["PixelFormat"]
                camera.Width.Value = int(self.settings["Width"])
                camera.Height.Value = int(self.settings["Height"])
                camera.OffsetX.Value = int(self.settings["OffsetX"])
                camera.OffsetY.Value = int(self.settings["OffsetY"])
                camera.ExposureMode.Value = self.settings["ExposureMode"]
                # camera.ExposureTime.Value = int(settings["ExposureTime"])
                camera.MaxNumBuffer.Value = int(self.settings["MaxNumBuffer"])
                # camera.AcquisitionFrameRate.Value = float(settings["AcquisitionFrameRate"])
                camera.AcquisitionMode.Value = self.settings["AcquisitionMode"]
                camera.StreamGrabber.MaxTransferSize.Value = int(self.settings["MaxTransferSize"])
                camera.AcquisitionStart.Execute()
                
                # Log success
                print(f"Settings applied to camera {camera.DeviceInfo.GetSerialNumber()}")
                # camera.StartGrabbing(py.GrabStrategy_OneByOne)
            except Exception as e:
                print(f"Error applying settings to camera {camera.DeviceInfo.GetSerialNumber()}: {e}")

        print("Settings applied to all cameras!")
    


    def _close_all_cameras(self):
        """Closes and detaches all cameras in self.selected_cameras."""
        for cam in self.selected_cameras:
            if cam.IsOpen():
                cam.Close()
            if cam.IsAttached():
                cam.Detach()
        self.selected_cameras.clear()
        
        # Also stop the timer if no cameras are selected
        if not self.selected_camera_ids and self.preview_timer.isActive():
            self.preview_timer.stop()

    def open_selected_cameras(self):
        # 1. STOP TIMER AND CLOSE PREVIOUS CAMERAS
        if self.preview_timer.isActive():
            self.preview_timer.stop()
            
        # self._close_all_cameras() # Use the new close method

        if not self.selected_camera_ids:
            print("No Cameras selected")
            return 


        camera_id_to_preview = self.selected_camera_ids[-1]

        # 3. CLOSE/DETACH PREVIOUS CAMERA BEFORE OPENING NEW ONE
        try:
            if self.current_preview_camera.IsGrabbing():
                self.current_preview_camera.StopGrabbing()
            if self.current_preview_camera.IsOpen():
                self.current_preview_camera.Close()
            if self.current_preview_camera.IsPylonDeviceAttached():
                self.current_preview_camera.DetachDevice()
        except Exception:
            pass

        # 4. OPEN THE NEWLY SELECTED CAMERA
        try:
            # Create DeviceInfo to get device by serial number
            di = py.DeviceInfo()
            di.SetSerialNumber(camera_id_to_preview)
            
            # Enumerate just the device we need
            devices = factory.EnumerateDevices([di,])
            print(devices)
            if devices:
                device_to_open = devices[0]
                print
                # Attach and Open the camera
                self.current_preview_camera.Attach(factory.CreateDevice(device_to_open))
                self.current_preview_camera.Open()
                
                print(f"Camera {device_to_open.GetSerialNumber()} opened for main preview.")
                
                # 4. START THE PREVIEW TIMER
                # Disconnect previous slot to ensure only the current camera is updated
                try:
                    self.preview_timer.timeout.disconnect()
                except TypeError:
                    pass # Ignore if no previous slot was connected
                    
                # Connect timer to update the main preview label with the new camera

                # self.preview_timer.timeout.connect(
                #     lambda: self.update_camera_view(self.current_preview_camera, self.camera_view_label)
                # )

                self.preview_slot = lambda: self.update_camera_view(self.current_preview_camera, self.camera_view_label)
                self.preview_timer.timeout.connect(self.preview_slot)
                
                self.preview_timer.start(33) # Start at a stable 30 FPS (~33ms)
                
                # Update the button text and state
                self.cam_preview_stop_button.setChecked(False)
                self.cam_preview_stop_button.setText("Stop Preview")
                self.cam_preview_stop_button.setStyleSheet("")
                
            else:
                print(f"Error: Camera with ID {camera_id_to_preview} not found.")
                
        except Exception as e:
            print(f"Failed to open camera {camera_id_to_preview}: {e}")
            if hasattr(self, 'current_preview_camera') and self.current_preview_camera.IsOpen():
                self.current_preview_camera.Close()
                self.current_preview_camera.DetachDevice()


    def apply_camera_settings(self,num,list=None):
        if num==1:
            if os.path.exists(DEFAULT_CAM):
                with open(DEFAULT_CAM,'r') as f:
                    self.settings=json.load(f)   #settings : Camera Default Settings       
        elif num==2:    #input_field_dict
            if os.path.exists(SET_CAM):
                values=[value.text() for value in list] 
                with open(SET_CAM,'r+') as f:
                    self.settings=json.load(f)
                    for i,key in enumerate(self.settings):
                        self.settings[key]=values[i]
                    f.seek(0)
                    f.truncate()
                    json.dump(self.settings,f,indent=4) 
        
        self.apply_to_cameras(self.settings)


    def apply_to_cameras(self,setting):
        if os.path.exists(SET_CAM):
            with open(SET_CAM, 'r') as f:
                self.settings=json.load(f)
        print(self.settings)
        # STOP preview timer to prevent crash from concurrent camera access
        preview_was_active = self.preview_timer.isActive()
        if preview_was_active:
            self.preview_timer.stop()

        try:
            if self.current_preview_camera.IsOpen():
                try:
                    if self.current_preview_camera.IsGrabbing():
                        self.current_preview_camera.StopGrabbing()

                    self.current_preview_camera.AcquisitionStop.Execute()

                    # Reset offsets before changing Width/Height to avoid out-of-range errors
                    self.current_preview_camera.OffsetX.Value = 0
                    self.current_preview_camera.OffsetY.Value = 0

                    self.current_preview_camera.Gain.Value = float(self.settings["Gain"])
                    self.current_preview_camera.TriggerMode.Value = self.settings["TriggerMode"]
                    self.current_preview_camera.TriggerSource.Value = self.settings["TriggerSource"]
                    self.current_preview_camera.TriggerSelector = self.settings["TriggerSelector"]
                    self.current_preview_camera.UserSetSelector = self.current_preview_camera.UserSetDefault.Value
                    self.current_preview_camera.PixelFormat = self.settings["PixelFormat"]
                    self.current_preview_camera.Width.Value = int(self.settings["Width"])
                    self.current_preview_camera.Height.Value = int(self.settings["Height"])
                    self.current_preview_camera.OffsetX.Value = int(self.settings["OffsetX"])
                    self.current_preview_camera.OffsetY.Value = int(self.settings["OffsetY"])
                    self.current_preview_camera.ExposureMode.Value = self.settings["ExposureMode"]
                    self.current_preview_camera.MaxNumBuffer.Value = int(self.settings["MaxNumBuffer"])
                    self.current_preview_camera.AcquisitionMode.Value = self.settings["AcquisitionMode"]
                    self.current_preview_camera.StreamGrabber.MaxTransferSize.Value = int(self.settings["MaxTransferSize"])
                    
                    # For live preview, override trigger mode to free-run
                    # (settings are already saved to JSON for experiment use)
                    self.current_preview_camera.TriggerMode.Value = "Off"
                    
                    self.current_preview_camera.StartGrabbing(py.GrabStrategy_LatestImageOnly)
                    print(f"Settings applied to camera: {self.current_preview_camera.DeviceInfo.GetSerialNumber()}")
                except Exception as e:
                    print(f"[ERROR] Failed to apply settings to preview camera: {e}")

            elif not self.current_preview_camera.IsOpen():
                for camera in self.camera:
                    try:
                        if not camera.IsOpen():
                            camera.Open()
                        if camera.IsGrabbing():
                            camera.StopGrabbing()

                        # camera.OffsetX.Value = 0
                        # camera.OffsetY.Value = 0

                        camera.Gain.Value = float(self.settings["Gain"])
                        camera.TriggerMode.Value = self.settings["TriggerMode"]
                        camera.TriggerSource.Value = self.settings["TriggerSource"]
                        camera.TriggerSelector = self.settings["TriggerSelector"]
                        camera.UserSetSelector = camera.UserSetDefault.Value
                        camera.PixelFormat = self.settings["PixelFormat"]
                        camera.Width.Value = int(self.settings["Width"])
                        camera.Height.Value = int(self.settings["Height"])
                        camera.OffsetX.Value = int(self.settings["OffsetX"])
                        camera.OffsetY.Value = int(self.settings["OffsetY"])
                        camera.ExposureMode.Value = self.settings["ExposureMode"]
                        camera.MaxNumBuffer.Value = int(self.settings["MaxNumBuffer"])
                        camera.AcquisitionMode.Value = self.settings["AcquisitionMode"]
                        camera.StreamGrabber.MaxTransferSize.Value = int(self.settings["MaxTransferSize"])
                        camera.AcquisitionStart.Execute()
                        print(f"Settings applied to camera {camera.DeviceInfo.GetSerialNumber()}")
                    except Exception as e:
                        print(f"Error applying settings to camera {camera.DeviceInfo.GetSerialNumber()}: {e}")

        finally:
            # RESTART preview timer so preview resumes after settings are applied
            if preview_was_active:
                self.preview_timer.start(33)



    def toggle_camera(self,item):
        print(f"cam_list : {self.cam_list}")
        index = self.cam_list.row(item)
        if index >= 0:
            camera_id = self.devices[index].GetSerialNumber()
        else:
            text = item.text()
            if "(" in text and ")" in text:
                camera_id = text.split("(")[-1].rstrip(")")
            else:
                camera_id = text  
        print(f"[DEBUG] toggle_camera: index={index}, camera_id={camera_id}")

        if camera_id in self.selected_camera_ids:
            self.selected_camera_ids.remove(camera_id)
            item.setBackground(QColor("white"))
        else:
            self.selected_camera_ids.append(camera_id)
            item.setBackground(QColor("lightgray"))

        # self.start_camera_opener()    
        self.open_selected_cameras() 
    
    
    def identify_cameras(self,cam_list):
        global factory
        cam_list.clear()  # Clear listbox
        factory = py.TlFactory.GetInstance()
        self.devices = factory.EnumerateDevices()
        
        if not self.devices:
            print("No cameras detected")
            return
        
        for i, d in enumerate(self.devices):
            cam_list.addItem(f"Camera {i+1}: " + d.GetSerialNumber()[-3:])
        print("All cameras detected!")   
        # print(self.devices)
        # print(f"length of self.devices: {len(self.devices)}")
        print(f"self.devices: {self.devices}")
        print(len(cam_list))

        
        # self.camera = py.InstantCameraArray(len(self.devices))
        # print(f"self.camera : {self.camera}")


    def start_camera_opener(self):
        self.worker = CameraOpenWorkerThread(self,self.selected_camera_ids)
        self.worker.finished.connect(self.on_camera_open_finished) 
        self.worker.start()

    def on_camera_open_finished(self):
        #runs back on the main thread when done
        print("Camera configuration complete. GUI is responsive.")

    
    # Open All Cameras
    def open_all_cameras(self): 
        self.camera = py.InstantCameraArray(len(self.devices))
        global factory 

        for cam in self.camera:
            if cam.IsGrabbing():
                cam.StopGrabbing()
            if cam.IsOpen():
                cam.Close()
        
        print("All previously open cameras closed successfully.")

        self.devices = factory.EnumerateDevices()
        self.camera = py.InstantCameraArray(len(self.devices))

        for i, cam in enumerate(self.camera): 
            # di = py.DeviceInfo() 
            # self.devices = factory.EnumerateDevices([di,])
            cam.Attach(factory.CreateDevice(self.devices[i]))  
            cam.Open() 
            print(f"opened camera : {cam}")
        self.preview_timer.start(1)
        print("All cameras opened")


    # Close All Cameras
    def close_all_cameras(self):
        for i, cam in enumerate(self.camera):
            cam.Close()
            print(f"closed all camera : {cam}")

        if self.current_preview_camera.IsOpen():
            self.current_preview_camera.Close()
            self.preview_timer.timeout.disconnect(self.preview_slot)
            print(f"close selected camera : {self.current_preview_camera}")
        
        self.preview_timer.stop()
        print("All cameras closed")

    def close_selected_cameras(self,cam=None, toggle=None):
        global cam_close
        cam_close=self.current_preview_camera   
        if cam is not None : 
            cam_close=cam
        elif toggle is not None:
            self.resume_stopped_camera(cam_close,stop=toggle)
            
    def resume_stopped_camera(self,cam_close,stop): 
        if stop==1:
            cam_close.Close()
            self.preview_timer.stop()
            self.cam_preview_stop_button.setText("Resume Preview")
            self.cam_preview_stop_button.setStyleSheet("background-color : lightblue;")
            self.cam_preview_stop_button.clicked.connect(lambda: self.resume_stopped_camera)
            print("Cam Preview Stopped")
        if stop==0:
            self.cam_preview_stop_button.setText("Stop Preview")
            self.cam_preview_stop_button.setStyleSheet("background-color : white;")
            cam_close.Open()
            self.preview_timer.start(1)
            print("Cam Preview Resumed")

    def mode_change(self,toggle):
        self.set_current_button.setEnabled(toggle)
        self.set_default_current_button.setEnabled(toggle)
        if toggle==0:
            # QTimer.singleShot(10, lambda: self.open_popup(5)) # solution for GUI Breakdown ? 
            self.open_popup(5) # original
            

    def sendUSB(self, serial_port, numbers):     
        sent_data = bytearray()
        for num in numbers:
            if len(numbers)==1:
                channel=num
            if num < 0 or num >= 256 ** 4:
                raise ValueError("Number out of range (0 to 4294967295)")

            # Convert number to big-endian byte list
            if num == 0:
                byte_list = [0]
            else:
                byte_list = []
                temp = num
                while temp > 0:
                    byte_list.insert(0, temp % 256)
                    temp //= 256
            sent_data.append(len(byte_list))   # Add length of this number's bytes
            sent_data.extend(byte_list)        # Add actual bytes
        print(sent_data)
        serial_port.write(sent_data)
        print(f"Sent bytes: {sent_data}")

        sent_data.clear()  


      
    def receiveUSB(self, value):
        received_value= int.from_bytes(value,byteorder='big',signed='unsigned')  
        print(f"received data is : {received_value}")
        return received_value


    def check_DMD_existence(self,flag,dmd):
        if flag==1:
            if dmd==1:
                ss.update_toolbutton_style(self.dmd1_connection,'on') #(tool_button,mode=exists)
                ss.update_toolbutton_style(self.dmd2_connection,'dmd_unchecked')
                ss.update_toolbutton_style(self.dmd3_connection,'dmd_unchecked')
                ss.update_toolbutton_style(self.dmd4_connection,'dmd_unchecked')
                self.dmd_connected = [1]
                self.update_connection_status_on()
            if dmd==2:
                ss.update_toolbutton_style(self.dmd1_connection,'dmd_unchecked')
                ss.update_toolbutton_style(self.dmd2_connection,'on')
                ss.update_toolbutton_style(self.dmd3_connection,'dmd_unchecked')
                ss.update_toolbutton_style(self.dmd4_connection,'dmd_unchecked')   
                self.dmd_connected = [2]
                self.update_connection_status_on()            
            if dmd==3:
                ss.update_toolbutton_style(self.dmd1_connection,'dmd_unchecked')
                ss.update_toolbutton_style(self.dmd2_connection,'dmd_unchecked')
                ss.update_toolbutton_style(self.dmd3_connection,'on')
                ss.update_toolbutton_style(self.dmd4_connection,'dmd_unchecked')
                self.dmd_connected = [3]
                self.update_connection_status_on()
            if dmd==4:
                ss.update_toolbutton_style(self.dmd1_connection,'dmd_unchecked')
                ss.update_toolbutton_style(self.dmd2_connection,'dmd_unchecked')
                ss.update_toolbutton_style(self.dmd3_connection,'dmd_unchecked')
                ss.update_toolbutton_style(self.dmd4_connection,'on')
                self.dmd_connected = [4]
                self.update_connection_status_on()
        else:
            self.update_connection_status_off()
        # self.update_connection_status()

    def DMD_set_color(self,rgb_values):
        # dev = usb.core.find(idVendor=0x0451, idProduct=0x6401)   
        # dev.set_configuration()
        with procrafter4500.connect_usb() as lcr:
            r_pct=255-rgb_values[0]#*0.0175+0.4495
            g_pct=255-rgb_values[1]#*0.0181+0.3587
            b_pct=255-rgb_values[2]#*0.0160+0.1529
            # lcr.set_led_enables(False,False,False,False)  # not working from here / original
            # # lcr.set_led_enables(False,True,True,True)   
            # lcr.set_led_currents(red_current=r_pct, green_current=g_pct, blue_current=b_pct)

            # lcr.set_led_enables(False, True, True, True) 
            # time.sleep(0.05) # Wait 50ms for hardware state change?

            lcr.set_led_currents(
                red_current=r_pct, 
                green_current=g_pct,  
                blue_current=b_pct
            )
            time.sleep(0.05) 
            # False=External, True=Internal/RGB ?
            lcr.set_led_enables(False, True, True, True) 
        print("DMD RGB color set")
        # lcr.set_led_enables(True,True,True,True)



    def LC_connected(self,channel_num): 
        self.check_DMD_existence(1,channel_num)
        self.start_alignment_button.setEnabled(True)
        self.stop_alignment_button.setEnabled(True)
        self.sendUSB(self.port,[channel_num])  
        return channel_num


    def show_rgb_frame(r,g,b,ctrl):
        if ctrl == 1:
            cv2.destroyAllWindows()
        img=np.zeros((912,1140,3),dtype=np.uint8)
        img[:,:]=[b,g,r]
        
        
        # self.check_DMD_existence(1,channel)


 ###########################################################
class PopupStartExperiment(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.setWindowTitle("Experiment Procedure")

        main_layout = QVBoxLayout(self)
        self.setFixedHeight(600)
        self.setFixedWidth(600)

        # Dictionary to store the experiment sequence
        self.parent.command_parameters_dict.clear() # clear the dictionary 
        
        # --- Top Half: Procedure Group ---
        self.experiment_procedure_group = QGroupBox()
        self.experiment_procedure_group.setStyleSheet("""
            QGroupBox {
                border: none;
                margin: 0px;
                padding: 0px;
            }
        """)
        self.experiment_procedure_layout = QHBoxLayout()
        self.experiment_procedure_group.setLayout(self.experiment_procedure_layout)
        
        # --- Left Side: Parameter Buttons ---
        self.experiment_parameters_layout = QVBoxLayout()
        self.experiment_parameters_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.experiment_parameters_layout.setContentsMargins(0, 30, 0, 0)

        self.param_delay_button = QPushButton("Delay")
        self.param_startcamera_button = QPushButton("Start Cameras")
        self.param_startDMD_button = QPushButton("Start DMD")
        self.param_stopDMD_button = QPushButton("Stop DMD")
        self.param_start_stim_button = QPushButton("Start Protocol")
        self.param_start_apd_button=QPushButton("Start APD Restitution")
        self.param_stop_stim_button = QPushButton("Stop Stimulation")

        # Set font for all buttons
        buttons = [
            self.param_delay_button,
            self.param_startcamera_button,
            self.param_startDMD_button,
            self.param_stopDMD_button,
            self.param_start_stim_button,
            self.param_start_apd_button,
            self.param_stop_stim_button
        ]
        for button in buttons:
            button.setFont(QFont("Arial", 11))
            self.experiment_parameters_layout.addWidget(button)

        # Connect button signals to their slots
        self.param_delay_button.clicked.connect(lambda: self.add_command_with_time("Delay"))
        self.param_startcamera_button.clicked.connect(lambda: self.add_command_with_time("Start Cameras"))
        self.param_startDMD_button.clicked.connect(lambda: self.add_command("Start DMD"))
        self.param_stopDMD_button.clicked.connect(lambda: self.add_command("Stop DMD"))
        self.param_start_stim_button.clicked.connect(lambda: self.add_command_with_time("Start Protocol"))
        self.param_start_apd_button.clicked.connect(lambda: self.add_command_with_time("Start APD Restitution"))
        self.param_stop_stim_button.clicked.connect(lambda: self.add_command("Stop Stimulation"))

        # --- Right Side: Experiment Sequence Group ---
        self.experiment_sequence_group = QGroupBox("Experiment Sequence")
        self.experiment_sequence_group.setStyleSheet("""
            QGroupBox {
                background-color: #ffffff;
                border: 2px solid blue;
                border-radius: 10px;
                margin-top: 15px;
                box-shadow: 2px 2px 10px rgba(0, 0, 0, 0.2); 
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top center;
                padding: 0 3px;
            }
        """)
        self.experiment_sequence_layout = QVBoxLayout()
        self.seqeuence_list_widget = QListWidget()
        self.experiment_sequence_layout.addWidget(self.seqeuence_list_widget)
        self.experiment_sequence_group.setLayout(self.experiment_sequence_layout)
        
        # Connect signal to remove an item on double-click
        self.seqeuence_list_widget.itemClicked.connect(self.remove_item)

        # Add both layouts to the main procedure layout
        self.experiment_procedure_layout.addLayout(self.experiment_parameters_layout)
        self.experiment_procedure_layout.addWidget(self.experiment_sequence_group)

        # --- Bottom Half: Setup Buttons ---
        self.experiment_setup_button_group = QGroupBox()
        self.experiment_setup_button_group.setStyleSheet("""
            QGroupBox {
                border: none;
                margin: 0px;
                padding: 0px;
            }
        """)
        self.experiment_setup_button_layout = QHBoxLayout()

        self.experiment_start_button = QPushButton("Done")
        self.experiment_start_button.setFont(QFont("Arial", 12))
        self.experiment_start_button.setFixedSize(180, 40)
        self.experiment_start_button.clicked.connect(self.save_sequence)

        self.experiment_setup_save_button = QPushButton("Save Sequence")
        self.experiment_setup_save_button.setFont(QFont("Arial", 12))
        self.experiment_setup_save_button.setFixedSize(180, 40)
        self.experiment_setup_save_button.clicked.connect(self.save_experiment_setup)

        self.experiment_setup_load_button = QPushButton("Load Default")
        self.experiment_setup_load_button.setFont(QFont("Arial", 12))
        self.experiment_setup_load_button.setFixedSize(180, 40)
        self.experiment_setup_load_button.clicked.connect(self.load_experiment_setup)

        self.experiment_setup_button_layout.addWidget(self.experiment_setup_save_button)
        self.experiment_setup_button_layout.addWidget(self.experiment_setup_load_button)
        self.experiment_setup_button_layout.addWidget(self.experiment_start_button)
        self.experiment_setup_button_group.setLayout(self.experiment_setup_button_layout)

        main_layout.addWidget(self.experiment_procedure_group)
        main_layout.addWidget(self.experiment_setup_button_group)

    def save_sequence(self):
        if self.parent.command_parameters_dict:
            print("Experiment Sequence ready")
            self.parent.stop_experiment.setEnabled(True)
        else: 
            print("Experiment Sequence is not defined")
        self.close()


    def add_command(self, command_name):
        self.parent.command_parameters_dict[command_name] = 0
        self.seqeuence_list_widget.addItem(command_name)
        print(f"Added: {command_name}: 0. Current sequence: {self.parent.command_parameters_dict}")

    def add_command_with_time(self, command_name):
        time_input, ok = QInputDialog.getInt(self, "Time Input", f"Enter time for {command_name} (in s):", min=0)
        
        if ok:
            self.parent.command_parameters_dict[command_name] = time_input
            list_item_text = f"{command_name} (Time: {time_input} sec )"
            self.seqeuence_list_widget.addItem(list_item_text)
            print(f"Added: {command_name}: {time_input}. Current sequence: {self.parent.command_parameters_dict}")

    def remove_item(self, item):
        row = self.seqeuence_list_widget.row(item)
        text = item.text()
        if "(Time:" in text:
            command_name = text.split(" (Time:")[0]
        else:
            command_name = text
            
        del self.parent.command_parameters_dict[command_name]
        self.seqeuence_list_widget.takeItem(row)
        print(f"Removed: {command_name}. Current sequence: {self.parent.command_parameters_dict}")



    def save_experiment_setup(self):
        """Saves the command_parameters_dict to a JSON file."""
        default_path = r"C:\Users\leeg\Nextcloud\Codes\software_panoramic\Experiment_Sequence"
        file_path, _ = QFileDialog.getSaveFileName(
        self,
        "Save Experiment Sequence File",
        default_path,
        "JSON Files (*.json)"
    )
        if file_path:
            if not file_path.endswith('.json'):
                file_path += '.json'
            try:
                with open(file_path, "w") as f:
                    json.dump(self.parent.command_parameters_dict, f, indent=4)
                QMessageBox.information(self, "Save Successful", f"Experiment sequence saved")
                print(f"Experiment sequence saved to {file_path}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to save file: {e}")

    def select_file_explorer(self):
       # open the file explorer, user should select the json file that they want and return it as file_path
        default_path = r"C:\Users\leeg\Nextcloud\Codes\software_panoramic\Experiment_Sequence"
        file_path, _ = QFileDialog.getOpenFileName(
        self,
        "Select Experiment Sequence File",
        default_path,
        "JSON Files (*.json)")
        return file_path
    

    def load_experiment_setup(self):
        """Loads the command_parameters_dict from a JSON file & updates the list widget"""
        # file_path = "default_experiment_sequence.json"
        file_path=self.select_file_explorer()
        if file_path:
            try:
                with open(file_path, "r") as f:
                    loaded_dict = json.load(f)
                
                self.parent.command_parameters_dict = loaded_dict
                
                # Clear the current list widget
                self.seqeuence_list_widget.clear()
                
                # Repopulate the list widget from the loaded dictionary
                for command, time_val in self.parent.command_parameters_dict.items():
                    if time_val > 0:
                        self.seqeuence_list_widget.addItem(f"{command} (Time: {time_val} ms)")
                    else:
                        self.seqeuence_list_widget.addItem(command)

                file_name=os.path.basename(file_path)

                print(f"Experiment sequence loaded.")



            except FileNotFoundError:
                QMessageBox.warning(self, "Error", f"File not found: {file_path}")
            except json.JSONDecodeError:
                QMessageBox.critical(self, "Error", f"Failed to decode JSON from {file_path}. The file may be corrupted.")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"An unexpected error occurred: {e}")
 
class PopupSettings(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.setWindowTitle("Camera Settings")

        # Set the window size to be wider and longer
        self.setFixedSize(800, 550)

        # Main horizontal layout to hold selection (left) and settings (right)
        self.main_layout = QHBoxLayout(self)

        # ==========================================================
        # LEFT SIDE: CAMERA SELECTION
        # ==========================================================
        self.selection_container = QGroupBox("Select Camera")
        self.selection_container.setStyleSheet("""
            QGroupBox {
                background-color: #ffffff;
                border: 2px solid blue;
                border-radius: 10px;
                margin-top: 15px;
            }
        """)
        selection_layout = QVBoxLayout()
        self.cam_list_widget = QListWidget()

        
        for i, device in enumerate(self.parent.devices):
            serial = device.GetSerialNumber()
            item = QListWidgetItem(f"Camera {i+1} ({serial})")
            
            if serial in self.parent.selected_camera_ids:
                item.setBackground(QColor("lightgray"))
            else:
                item.setBackground(QColor("white"))
                
            self.cam_list_widget.addItem(item)
            
        # Connect to parent's toggle_camera function
        self.cam_list_widget.itemClicked.connect(self.parent.toggle_camera)
        
        selection_layout.addWidget(self.cam_list_widget)
        self.selection_container.setLayout(selection_layout)
        
        # ==========================================================
        # RIGHT SIDE: CAMERA PARAMETERS
        # ==========================================================
        self.param_main_container = QGroupBox("Camera Parameters")
        self.param_main_container.setStyleSheet("""
            QGroupBox {
                background-color: #ffffff;
                border: 2px solid blue;
                border-radius: 10px;
                margin-top: 15px;
            }
        """)
        param_v_layout = QVBoxLayout()

        # Input Group
        self.cam_settings_input_group = QGroupBox()
        self.cam_settings_input_group.setStyleSheet("QGroupBox { border: none; margin: 0px; padding: 0px; }")
        self.cam_settings_input_layout = QGridLayout()
        self.cam_settings_input_group.setLayout(self.cam_settings_input_layout)

        labels = [
            "Gain", "TriggerMode", "TriggerSource", "TriggerSelector",
            "UserSetSelector", "PixelFormat", "Width", "Height", "OffsetX", "OffsetY",
            "ExposureMode", "MaxNumBuffer", "AcquisitionMode", "MaxTransferSize"
        ]
        
        # Load default settings from parent variable path
        with open(DEFAULT_CAM, 'r') as f:
            default_settings = json.load(f)

        # self.input_field_dict = {} # Dictionary to map label to its QLineEdit
        self.input_field_dict = [] # Dictionary to map label to its QLineEdit
        for i, label in enumerate(labels):
            self.cam_settings_input_layout.addWidget(QLabel(label + ":"), i, 0, alignment=Qt.AlignmentFlag.AlignCenter)
            input_field = QLineEdit()
            # Set text from default_settings as requested
            input_field.setText(f"{default_settings[label]}")
            self.cam_settings_input_layout.addWidget(input_field, i, 1)
            # self.input_field_dict[label] = input_field
            self.input_field_dict.append(input_field)


        
        # Button Group
        self.cam_settings_button_group = QGroupBox()
        self.cam_settings_button_group.setStyleSheet("QGroupBox { border: none; margin: 0px; padding: 0px; }")
        self.cam_settings_button_layout = QHBoxLayout()
        self.cam_settings_button_group.setLayout(self.cam_settings_button_layout)
        
        # 1. Set Button (For Selected)
        self.cam_set_button = QPushButton("Set Selected")
        self.cam_set_button.setFixedWidth(120)
        self.cam_set_button.clicked.connect(self.apply_to_selected)
        
        # 2. Set for All Button
        self.cam_set_all_button = QPushButton("Set for All")
        self.cam_set_all_button.setFixedWidth(120)
        self.cam_set_all_button.clicked.connect(self.apply_to_all)
        
        # 3. Set Default Button (Reset to JSON values)
        self.cam_set_default_button = QPushButton("Set Default")
        self.cam_set_default_button.setFixedWidth(120)
        self.cam_set_default_button.clicked.connect(self.reset_fields_to_default)

        # 4. Change Default Settings Button
        self.cam_default_change_button = QPushButton("Change Default")
        self.cam_default_change_button.setFixedWidth(120)
        self.cam_default_change_button.clicked.connect(lambda: self.parent.open_popup(3))

        self.cam_settings_button_layout.addWidget(self.cam_set_button)
        self.cam_settings_button_layout.addWidget(self.cam_set_all_button)
        self.cam_settings_button_layout.addWidget(self.cam_set_default_button)
        self.cam_settings_button_layout.addWidget(self.cam_default_change_button)

        param_v_layout.addWidget(self.cam_settings_input_group)
        param_v_layout.addWidget(self.cam_settings_button_group)
        self.param_main_container.setLayout(param_v_layout)

        # Add components to main horizontal layout
        self.main_layout.addWidget(self.selection_container, 1)
        self.main_layout.addWidget(self.param_main_container, 2)

    def get_input_data(self):
        return {label: field.text() for label, field in self.input_field_dict.items()}

    def apply_to_selected(self): 
        if not self.parent.selected_camera_ids:
            QMessageBox.warning(self, "Selection Empty", "Please select a camera on the left first.")
            return
        # data = self.get_input_data()
        print(self.input_field_dict)
        self.parent.apply_camera_settings(2, list=self.input_field_dict) # , self.parent.selected_camera_ids

    def apply_to_all(self):
        # apply_to_cameras handles timer stop/restart internally
        self.parent.apply_camera_settings(2, list=self.input_field_dict)
        QMessageBox.information(self, "Success", "Settings applied to all cameras.")

    def reset_fields_to_default(self):
        """Reloads the DEFAULT_CAM file and populates the boxes"""
        with open(DEFAULT_CAM, 'r') as f:
            default_settings = json.load(f)
        
        # input_field_dict is a list, populate fields in order
        labels = [
            "Gain", "TriggerMode", "TriggerSource", "TriggerSelector",
            "UserSetSelector", "PixelFormat", "Width", "Height", "OffsetX", "OffsetY",
            "ExposureMode", "MaxNumBuffer", "AcquisitionMode", "MaxTransferSize"
        ]
        for i, field in enumerate(self.input_field_dict):
            field.setText(f"{default_settings[labels[i]]}")
        self.parent.apply_camera_settings(2, list=self.input_field_dict) # apply default settings immediately to all cameras

class ClickableImageLabel(QLabel):
    clicked = pyqtSignal(int)

    def __init__(self, index, parent=None):
        super().__init__(parent)
        self.index = index

    def mousePressEvent(self, event):
        self.clicked.emit(self.index)


class PopupPatternSequence(QDialog):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.parent=parent
        self.setWindowTitle("Pattern Sequence Settings")

        self.parent.selected_index=None
        self.selected_image_label=None
        self.selected_pattern_path=None

        self.main_layout=QGridLayout()
        self.setFixedWidth(800)

        self.pattern_seq_group=QGroupBox("Pattern Sequence")
        self.pattern_seq_layout=QVBoxLayout()
#         self.pattern_seq_group.setStyleSheet("""
#     QGroupBox {
#         border: none;
#         margin: 0px;
#         padding: 0px;
#     }
# """)
        self.pattern_scroll_area=QScrollArea()
        self.pattern_scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.pattern_scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.pattern_scroll_area.setFixedHeight(250)
        self.pattern_scroll_area.setWidgetResizable(True)


        self.pattern_list_container=QWidget()
        self.pattern_list_layout=QHBoxLayout(self.pattern_list_container)
        self.pattern_scroll_area.setWidget(self.pattern_list_container)
        self.pattern_list_container.setLayout(self.pattern_list_layout)

        # self.file_to_show = "C:\\Users\\leeg\\Nextcloud\\Codes\\software_panoramic"


        # 2 lines below update pattern 
        self.parent.show_images_thread.start()
        self.parent.show_images_thread.finished_signal.connect(self.update_scroll_area)

        self.parent.add_to_lut_dmd1_thread.progress_signal.connect(self.update_progress_bar_lut)
        self.parent.add_to_lut_dmd2_thread.progress_signal.connect(self.update_progress_bar_lut)
        self.parent.add_to_lut_dmd3_thread.progress_signal.connect(self.update_progress_bar_lut)
        self.parent.add_to_lut_dmd4_thread.progress_signal.connect(self.update_progress_bar_lut)
    
        self.bottom_button_layout=QVBoxLayout()

        self.add_pattern_button = QPushButton("Add Pattern to File")
        self.add_pattern_button.setFont(QFont("Arial", 12))
        self.add_pattern_button.setFixedSize(250, 60)

        self.pattern_upload_button = QPushButton("Upload Firmware")
        self.pattern_upload_button.setFont(QFont("Arial", 12))
        self.pattern_upload_button.setFixedSize(250, 60)
        self.pattern_upload_button.clicked.connect(self.upload_patterns)

        self.display_pattern_button = QPushButton("Set Pattern")
        self.display_pattern_button.setFont(QFont("Arial", 12))
        self.display_pattern_button.setFixedSize(250, 60)
        self.display_pattern_button.clicked.connect(self.display_pattern_sequence)

        self.pattern_file_group=QGroupBox("Firmware Upload")
        self.uploading_layout=QGridLayout()

        self.parent.info_labels1 = QLabel("Not Started")
        self.parent.info_labels2 = QLabel("Not Started")
        self.parent.info_labels3 = QLabel("Not Started")
        self.parent.info_labels4 = QLabel("Not Started")

        icon = QIcon("Icons/dmd_icon.ico")
        self.dmd1_icon_upload = QToolButton()
        self.dmd1_icon_upload.setText("DMD 1")
        self.dmd1_icon_upload.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.dmd1_icon_upload.setIcon(icon)
        self.progress_bar_dmd1 = QProgressBar()
        self.progress_bar_dmd1.setFixedWidth(200)
        self.progress_bar_dmd1.setValue(0)

        self.dmd2_icon_upload = QToolButton()
        self.dmd2_icon_upload.setText("DMD 2")
        self.dmd2_icon_upload.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.dmd2_icon_upload.setIcon(icon)
        self.progress_bar_dmd2 = QProgressBar()
        self.progress_bar_dmd2.setFixedWidth(200)
        self.progress_bar_dmd2.setValue(0)

        self.dmd3_icon_upload = QToolButton()
        self.dmd3_icon_upload.setText("DMD 3")
        self.dmd3_icon_upload.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.dmd3_icon_upload.setIcon(icon)
        self.progress_bar_dmd3 = QProgressBar()
        self.progress_bar_dmd3.setFixedWidth(200)
        self.progress_bar_dmd3.setValue(0)

        self.dmd4_icon_upload = QToolButton()
        self.dmd4_icon_upload.setText("DMD 4")
        self.dmd4_icon_upload.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.dmd4_icon_upload.setIcon(icon)
        self.progress_bar_dmd4 = QProgressBar()
        self.progress_bar_dmd4.setFixedWidth(200)
        self.progress_bar_dmd4.setValue(0)

        self.uploading_layout.addWidget(self.dmd1_icon_upload, 0, 0)
        self.uploading_layout.addWidget(self.progress_bar_dmd1, 0, 1)
        self.uploading_layout.addWidget(self.parent.info_labels1, 0, 2)
        self.uploading_layout.addWidget(self.dmd2_icon_upload, 1, 0)
        self.uploading_layout.addWidget(self.progress_bar_dmd2, 1, 1)
        self.uploading_layout.addWidget(self.parent.info_labels2, 1, 2)
        self.uploading_layout.addWidget(self.dmd3_icon_upload, 2, 0)
        self.uploading_layout.addWidget(self.progress_bar_dmd3, 2, 1)
        self.uploading_layout.addWidget(self.parent.info_labels3, 2, 2)
        self.uploading_layout.addWidget(self.dmd4_icon_upload, 3, 0)
        self.uploading_layout.addWidget(self.progress_bar_dmd4, 3, 1)
        self.uploading_layout.addWidget(self.parent.info_labels4, 3, 2)


        self.bottom_button_layout.addWidget(self.add_pattern_button)
        self.bottom_button_layout.addWidget(self.pattern_upload_button)
        self.bottom_button_layout.addWidget(self.display_pattern_button)

        self.pattern_seq_group.setLayout(self.pattern_seq_layout)
        self.pattern_seq_layout.addWidget(self.pattern_scroll_area)
        self.main_layout.addWidget(self.pattern_seq_group,0,0,1,2)
        self.main_layout.addLayout(self.pattern_seq_layout,0,0,1,2)
        self.main_layout.addWidget(self.pattern_file_group)
        self.pattern_file_group.setLayout(self.uploading_layout)
        self.main_layout.addLayout(self.uploading_layout,1,0)
        self.main_layout.addLayout(self.bottom_button_layout,1,1)

        self.setLayout(self.main_layout)

    def update_scroll_area(self):
        self.pattern_upload_button.setEnabled(False)

        while self.pattern_list_layout.count():
            item = self.pattern_list_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        # self.original_images_label.setText(str(self.m_splash_image_count))
        # self.total_images_label.setText(str(self.m_splash_image_count))
        # self.select_index_spinbox.setRange(0, self.m_splash_image_count - 1)

        for i in range(self.parent.m_splash_image_count):
            img_file = QFile(self.parent.m_added_splash_images[i])
            img = QImage(912, 1140, QImage.Format.Format_RGB32)
            img_size = QSize(130, 140)
            img_file.open(QIODevice.OpenModeFlag.ReadOnly)
            img.load(img_file.fileName())

            group_box = QGroupBox()
            group_box.setStyleSheet("""
                                    QGroupBox {
                                        background-color: #d3d3d3;
                                        border: 2px solid blue;
                                        border-radius: 10px;
                                        margin-top: 15px;
                                        box-shadow: 2px 2px 10px rgba(0, 0, 0, 0.2); /* effetto ombra */
                                    }

                                    QGroupBox:title {
                                        subcontrol-origin: margin;
                                        subcontrol-position: top center;
                                        padding: 0 5px;
                                        background-color: blue;
                                        color: white;
                                        font-weight: bold;
                                        border-radius: 5px;
                                    }
                                """)
            group_box_layout = QVBoxLayout()
            number_label = QLabel(f"<b>Index:</b><br>  <br> {i}")
            number_label.setFont(QFont("Arial", 12))
            number_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

            # image_label = QLabel()
            # image_label.setFixedSize(140, 150)
            # image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

            image_label = ClickableImageLabel(i)
            image_label.setFixedSize(140, 150)
            image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            image_label.clicked.connect(self.image_clicked)

            pixmap = QPixmap.fromImage(img)
            pixmap = pixmap.scaled(img_size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)

            image_label.setPixmap(pixmap)

            # group_box_layout.addWidget(image_label, alignment=Qt.AlignmentFlag.AlignCenter)
            group_box_layout.addWidget(image_label)
            group_box_layout.addWidget(number_label, alignment=Qt.AlignmentFlag.AlignCenter)

            group_box.setLayout(group_box_layout)

            self.pattern_list_layout.addWidget(group_box)
            self.pattern_upload_button.setEnabled(True)

    def image_clicked(self, index):
        # Deselect previous

        if self.selected_image_label:
            self.selected_image_label.setStyleSheet("")

        # Set new
        self.parent.selected_index = index
        image_path = self.parent.m_added_splash_images[index]
        self.selected_pattern_path = image_path

        # Highlight new
        clicked_label = self.pattern_list_layout.itemAt(index).widget().findChild(QLabel)
        clicked_label.setStyleSheet("border: 3px solid red;")

        self.selected_image_label = clicked_label
        print(f"selected index is {index}")
        # Display on LightCrafter immediately
        self.parent.display_image_on_lcr(image_path, index)


    # def display_image_on_lcr(self, image_path, index):
    #     from PIL import Image

    #     img = Image.open(image_path) # grayscale
    #     img = img.resize((912, 1140))  # match splash resolution
    #     img_array = np.array(img)

    #     print(f"index in display_image_on_lcr is {index}")

    #     with procrafter4500.connect_usb() as lcr:
    #         lcr.set_led_enables(False,True,True,True)
    #         # lcr.set_led_enables(False,False,False,False)
            
    #     self.parent.red_pattern_dmd1.setValue(index)     
    #     sf.select_channel(1)
    #     self.parent.add_to_lut_dmd1_thread.start()
    #     self.parent.add_to_lut_dmd1_thread.wait()
    #     print(f"image label {index} preview completed")
        
    #     comm.pattern_display(2)

    def display_pattern_sequence(self):
        if not self.selected_pattern_path:
            QMessageBox.warning(self, "No Selection", "Please select an image first.")
            return

        # Blink the selected image twice

        for _ in range(2):
            sf.select_channel(1) # display with lightcrafter 1 only
            self.parent.display_image_on_lcr(self.selected_pattern_path, self.parent.selected_index)
            time.sleep(0.2)
            comm.pause_display()
            time.sleep(0.2)

        # Save selected image
        self.parent.selected_pattern_image = self.selected_pattern_path   
        print("Selected pattern saved for later sequence.")
    
    def update_progress_bar_lut(self, progress):
        self.parent.progress_bar_lut.setValue(progress)

    def update_progress_bar_upload(self, progress):
        if self.parent.dmd_selected == 1:
            self.progress_bar_dmd1.setValue(progress)
        elif self.parent.dmd_selected == 2:
            self.progress_bar_dmd2.setValue(progress)
        elif self.parent.dmd_selected == 3:
            self.progress_bar_dmd3.setValue(progress)
        elif self.parent.dmd_selected == 4:
            self.progress_bar_dmd4.setValue(progress)

    def upload_patterns(self):

        self.parent.file_path, _ = QFileDialog.getOpenFileName(self, "Select BIN File", "Z:\\M_Nebula\\3_Software\\software_panoramic\\flash_firmware\\DLPR350PROM_v4.1.0_Extra.bin", "BIN Files (*.bin)")
        if self.parent.file_path:
            # self.clear_all()

            self.parent.upload_patterns_thread = UploadPatternsThread(parent=self.parent, upload_file=self.parent.file_path)
            # self.upload_patterns_thread.finished_signal.connect(self.upload_patterns_other_dmds)
            self.parent.upload_patterns_thread.progress_signal.connect(self.update_progress_bar_upload)
          
        self.parent.upload_patterns_dmd1()  # only 1 selected LC can have its firmware uploaded at once
        # self.parent.upload_patterns_dmd2() 
        # self.parent.upload_patterns_dmd3() # uncomment later
        # self.parent.upload_patterns_dmd4() # uncomment later
        print("Firmware upload completed")

    def closeEvent(self, event):      
        comm.pattern_display(0)
        super().closeEvent(event)



class PopupCameraDefault(QDialog):
    def __init__(self,parent=None):
        super().__init__(parent)

        self.default_settings_values=[]
        self.parent=parent
        self.setWindowTitle("Default Camera Settings")
         # Main layout for the popup window
        main_layout = QVBoxLayout(self)
        self.setFixedWidth(450)


        # Group for input fields
        self.cam_settings_input_group = QGroupBox()
        self.cam_settings_input_group.setStyleSheet("""
    QGroupBox {
        border: none;
        margin: 0px;
        padding: 0px;
    }
""")
        self.cam_settings_input_layout = QGridLayout()
        self.cam_settings_input_group.setLayout(self.cam_settings_input_layout)

        # labels = [
        #     "Gain", "TriggerMode", "TriggerSource", "TriggerSelector",
        #     "UserSetSelector", "PixelFormat", "ExposureMode", 
        #     "MaxNumBuffer", "AcquisitionFrameRate", "AcquisitionMode"
        # ]

        # default_settings = [
        #     "12", "On", "Line1", "FrameStart",
        #     "Custom", "Mono8", "TriggerWidth", 
        #     "100", "100", "Continuous"
        # ]
        keys=self.load_default_cam_settings()
        self.input_field_list=[]
        for i, label in enumerate(keys):
            self.cam_settings_input_layout.addWidget(QLabel(label + ":"), i, 0, alignment=Qt.AlignmentFlag.AlignCenter)
            self.input_field=QLineEdit()
            self.input_field.setText(f"{self.default_settings_values[i]}")
            self.cam_settings_input_layout.addWidget(self.input_field, i, 1)
            self.input_field_list.append(self.input_field)
        print(self.input_field_list)

        # Group for buttons
        self.cam_settings_button_group = QGroupBox()
        self.cam_settings_button_group.setStyleSheet("""
    QGroupBox {
        border: none;
        margin: 0px;
        padding: 0px;
    }
""")
        self.cam_settings_button_layout = QHBoxLayout()
        self.cam_settings_button_group.setLayout(self.cam_settings_button_layout)
        self.cam_settings_button_layout.addStretch()
        self.cam_set_button=QPushButton("Set")
        self.cam_set_button.clicked.connect(self.save_input)
        self.cam_set_button.setFixedWidth(150)
        self.cam_settings_button_layout.addWidget(self.cam_set_button)

        self.main_container=QGroupBox("Default Camera Parameters")
        self.main_container.setStyleSheet("""
                                        QGroupBox {
                                            background-color: #ffffff;
                                            border: 2px solid blue;
                                            border-radius: 10px;
                                            margin-top: 15px;
                                            box-shadow: 2px 2px 10px rgba(0, 0, 0, 0.2); 
                                        }
                                    """)

        # Add widgets to main layout
        main_layout.addWidget(self.cam_settings_input_group)
        main_layout.addWidget(self.cam_settings_button_group)
        self.main_container.setLayout(main_layout)

        container_layout=QVBoxLayout(self)
        container_layout.addWidget(self.main_container)

    def load_default_cam_settings(self):
        if os.path.exists(DEFAULT_CAM):
            with open(DEFAULT_CAM,'r') as f:   
                default_settings_json=json.load(f)
                for i,key in enumerate(default_settings_json):
                    default_settings_keys=[key for key in default_settings_json]
                    self.default_settings_values.append(default_settings_json[key])
            self.close()
            return default_settings_keys
    
    def save_input(self):
        values=[field.text() for field in self.input_field_list]
        with open(DEFAULT_CAM,'r+') as f:
            data=json.load(f)
            for i,key in enumerate(data):
                data[key]=values[i]
            f.seek(0)
            f.truncate()
            json.dump(data,f,indent=4)
        print("Default Cam Settings changed")
        self.close()
        return   
    

            

class PopupChangeDefaultCurrent(QDialog):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.parent=parent
        self.setWindowTitle("Default Current Settings")

        self.default_current=self.load_default_current()

        main_layout=QVBoxLayout(self)
        self.setFixedWidth(300)

        self.settings_alignment_group=QGroupBox()
        self.settings_alignment_layout=QHBoxLayout()
        self.settings_alignment_group.setStyleSheet("""
    QGroupBox {
        border: none;
        margin: 0px;
        padding: 0px;
    }
""")
           
        alignment_current_group=QGroupBox("LED Current (0-255)")
        alignment_current_layout=QVBoxLayout()
        alignment_current_group.setStyleSheet("""
                                        QGroupBox {
                                            background-color: #ffffff;
                                            border: 2px solid blue;
                                            border-radius: 10px;
                                            margin-top: 15px;
                                            box-shadow: 2px 2px 10px rgba(0, 0, 0, 0.2); 
                                        }
                                    """)
        
        # alignment_current_layout.addWidget(self.title)
        alignment_current_layout.setAlignment(Qt.AlignmentFlag.AlignJustify)

        current_layout=QGridLayout()
        current_layout.setAlignment(Qt.AlignmentFlag.AlignRight)    # needed or not?
        current_layout.addWidget(QLabel("Red: "),0,0)
        # current_layout.addWidget(QLineEdit(),0,1)
        current_layout.addWidget(QLabel("Green: "),1,0)
        # current_layout.addWidget(QLineEdit(),1,1)
        current_layout.addWidget(QLabel("Blue: "),2,0)
        # current_layout.addWidget(QLineEdit(),2,1)


        self.input_field_list=[]
        for idx,values in enumerate(self.default_current):
            input_field=QLineEdit()
            input_field.setText(str(values))
            self.input_field_list.append(input_field)
            current_layout.addWidget(input_field,idx,1)


        alignment_current_layout.addLayout(current_layout)
        alignment_current_group.setLayout(alignment_current_layout)

        self.settings_alignment_layout.addWidget(alignment_current_group)

        Buttons_layout=QHBoxLayout()
        Buttons_group=QGroupBox()
        Buttons_group.setStyleSheet("""
    QGroupBox {
        border: none;
        margin: 0px;
        padding: 0px;
    }
""")
        Buttons_group.setLayout(Buttons_layout)
        Buttons_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.set_current_button=QPushButton("Save Default Current")
        self.set_current_button.setFixedWidth(170)
        self.set_current_button.clicked.connect(self.save_input)
        Buttons_layout.addWidget(self.set_current_button)

        self.main_container=QGroupBox()
        self.main_container.setStyleSheet("""
    QGroupBox {
        border: none;
        margin: 0px;
        padding: 0px;
    }
""")
        main_layout.addWidget(alignment_current_group)
        main_layout.addWidget(Buttons_group)
        self.main_container.setLayout(main_layout)

        container_layout=QVBoxLayout(self)
        container_layout.addWidget(self.main_container)

    def load_default_current(self):
        if os.path.exists(DEFAULT_CURRENT):
            with open(DEFAULT_CURRENT,'r') as f:
                return json.load(f)
            return [40, 0, 0]

    def save_input(self):
        values=[self.parent.convert_empty_str_to_int(field.text()) for field in self.input_field_list]
        with open(DEFAULT_CURRENT,'w') as f:
            json.dump(values,f)
        print("saved values : ",values)
        self.close()
        return values
        

        



class PopupCamPreview(QDialog):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.parent=parent
        self.timer=QTimer(self)
        self.camera_timers = []
    
        self.setWindowTitle("All Cameras Preview")
        # self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        self.all_cam_main_layout=QVBoxLayout()
        self.all_cam_main_group=QGroupBox()
        # self.all_cam_main_group.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        self.all_cam_main_group.setStyleSheet("""
    QGroupBox {
        border: none;
        margin: 0px;
        padding: 0px;
    }
""")

        self.all_cam_buttons_group=QGroupBox()
        self.all_cam_buttons_group.setStyleSheet("""
    QGroupBox {
        border: none;
        margin: 0px;
        padding: 0px;
    }
""")
        self.all_cam_buttons_layout=QHBoxLayout()
        self.all_cam_photoshot=QPushButton("Snapshot",self)
        self.all_cam_photoshot.clicked.connect(lambda: self.shoot_photos(self.parent.camera)) 
        self.all_cam_start=QPushButton("Stop",self)
        self.all_cam_start.setCheckable(True)
        self.all_cam_start.clicked.connect(lambda: self.toggle_all_cam(self.all_cam_start.isChecked()))
        # self.all_cam_stop=QPushButton("Stop",self)
        # self.all_cam_start.clicked.connect(self.camera_open)
        # self.all_cam_stop.clicked.connect(self.camera_close)
        # self.all_cam_main_layout.addWidget(self.all_cam_photoshot,alignment=Qt.AlignmentFlag.AlignRight)
        self.all_cam_main_layout.addStretch()
       
        # self.all_cam_photoshot.setFixedWidth(150)
        # self.all_cam_stop.setFixedWidth(150)
        # self.all_cam_start.setFixedWidth(150)
        self.all_cam_buttons_layout.addWidget(self.all_cam_photoshot)
        # self.all_cam_buttons_layout.addWidget(self.all_cam_stop)
        self.all_cam_buttons_layout.addWidget(self.all_cam_start)
        self.all_cam_buttons_group.setLayout(self.all_cam_buttons_layout)    

        self.all_cam_layout=QGridLayout()
        self.all_cam_group=QGroupBox()
        self.all_cam_group.setLayout(self.all_cam_layout)
        if self.parent.preview_timer.isActive():  # if self.parent.preview_timer?
            self.parent.preview_timer.stop()

        # self.parent._close_all_cameras() 
        self.parent.camera=py.InstantCameraArray(len(self.parent.devices)) 

        for i,cam in enumerate(self.parent.camera): 

            di = py.DeviceInfo() 
            self.devices = factory.EnumerateDevices([di,])  # 2 lines commented out 27.11.2025
            cam.Attach(factory.CreateDevice(self.devices[i])) 
             
            self.camera_view_label = QLabel(f"Camera {i+1} Loading...")
            self.camera_view_label.setFixedSize(400, 400)     # back to fixed size if 8 camera views are not shown well 09.12.2025
            self.camera_view_label.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
            self.camera_view_label.setStyleSheet("background-color: black;  \
                                                border-radius: 10px; ")
            if i<4:
                self.all_cam_layout.addWidget(self.camera_view_label,0,i)
                cam.Open()

                cam.StartGrabbing(py.GrabStrategy_LatestImageOnly)

                self.timer=QTimer(self)
                self.timer.timeout.connect(lambda cam=cam, label=self.camera_view_label: self.parent.update_camera_view(cam, label))
                # self.timer.start(1)
                self.camera_timers.append(self.timer)
            else:
                self.all_cam_layout.addWidget(self.camera_view_label,1,i-4)
                cam.Open()
                cam.StartGrabbing(py.GrabStrategy_LatestImageOnly)

                self.timer=QTimer(self)
                self.timer.timeout.connect(lambda cam=cam, label=self.camera_view_label: self.parent.update_camera_view(cam, label))
                # self.timer.start(1)
                self.camera_timers.append(self.timer)
                

        #self.timer = QTimer(self)
        #self.timer.timeout.connect(lambda cam=cam, label=self.camera_view_label: self.parent.update_camera_view(cam, label))
        self.all_cam_main_layout.addWidget(self.all_cam_buttons_group)
        self.all_cam_main_layout.addWidget(self.all_cam_group)
        self.setLayout(self.all_cam_main_layout)
        # self.timer.start(30)
        for self.timer in self.camera_timers: # Start all timers
            self.timer.start(30)

        print(f"All {len(self.camera_timers)} camera previews initialized and running.")
        
    def camera_close(self):
        for i, cam in enumerate(self.parent.camera):
            if cam.IsOpen():
                cam.Close()
            print(f"closed camera : {cam}")
        
        for self.timer in self.camera_timers:
            self.timer.stop()
        print("All cameras closed")


    def camera_open(self):
        self.parent.preview_timer.start(1)
        for i, cam in enumerate(self.parent.camera):
            cam.Open()
            self.timer.timeout.connect(lambda cam=cam, label=self.camera_view_label: self.parent.update_camera_view(cam, label))
            self.timer.start(1)
        print("All cameras opened")
        
    def toggle_all_cam(self,stop): 
        if stop==1:
            for i, cam in enumerate(self.parent.camera):
                if cam.IsOpen():
                    cam.Close()
                # self.timer.timeout.connect(lambda cam=cam, label=self.camera_view_label: self.parent.update_camera_view(cam, label))
                for self.timer in self.camera_timers:
                    self.timer.stop()
                # self.timer.stop()
            print("Cam Preview Stopped")
            self.all_cam_start.setText("Resume")
            # self.all_cam_start.clicked.connect(lambda: self.resume_stopped_camera)
            self.all_cam_start.setStyleSheet("background-color : lightblue;")
        if stop==0:
            self.all_cam_start.setText("Stop")
            self.all_cam_start.setStyleSheet("background-color : white;")
            for i, cam in enumerate(self.parent.camera):
                if not cam.IsOpen():
                    cam.Open()
                    cam.StartGrabbing(py.GrabStrategy_LatestImageOnly)
                for self.timer in self.camera_timers: # Start all timers
                    self.timer.start(30) # Use 30ms interval
                    # cam.Open()
                    # self.timer.start(1)
                print("Cam Preview Resumed")


    def shoot_photos(self, selected_cameras):
        snapshot_frequency=10 #hz(fps)
        snapshot_frame_rate=snapshot_frequency
        converter = py.ImageFormatConverter()
        # converter.OutputPixelFormat = py.PixelType_BGR8packed # commented 30.01.2026
        converter.OutputPixelFormat = py.PixelType_Mono12packed
        ### 30.01.2026
        converter.OutputBitAlignment = py.OutputBitAlignment_MsbAligned
        
        snapshot_main_path = r"D:\MSOT Data\SaveCameraFiles" # self.parent.parent_directory 
        snapshot_dir_name=f"snapshot_{self.parent.today_date}"
        snapshot_dir_path=os.path.join(snapshot_main_path,snapshot_dir_name)

        if not os.path.exists(snapshot_dir_path):
            os.makedirs(snapshot_dir_path)
            print("Snapshot Folder created")
        else: 
            print("Snapshot Folder already exists")
            pass


        for camera in selected_cameras:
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
                timestamp = datetime.now().strftime('%F_%S%M%H_%f')[:-3]

                filename = f"{serial_number}_{timestamp}_framerate_{snapshot_frame_rate}fps.png"
               
                cv2.imwrite(os.path.join(snapshot_dir_path, filename), img)
                print(f"Photos Saved for camera : {serial_number}")

                grab_result.Release()
        # self.camera_close()
        print("Snapshot captured")
        return 




if __name__ == '__main__':

    # Serial Connection first
    warnings.filterwarnings("ignore", category=DeprecationWarning)

    # port = serial.Serial("COM15", 9600, timeout=1)    # uncomment later

    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon("/Icons/panoramic.ico"))


    my_app_id = 'optocardlab.device.panoramic'
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(my_app_id)

    save_path=r"C:\Users\leeg\Desktop\SaveTest"      # Changeable Path

    main_window = DefineSequenceAndControlPlatformGUI(save_path)
    main_window.show()

     # # when open up the GUI, start checking LC Connections first
    # for channel in range(1,5):
    #     main_window.select_switch_channel(channel)
    #     found=main_window.check_dmd_connection()

    #     if found:
    #         print(f"DLPC4500 detected on channel {channel}")
    #     else:
    #         print(f"No DMD on channel {channel}")


    sys.exit(app.exec())

   

            
    
"""
- Installare pyinstaller
- pyinstaller --onefile --windowed control_platform.py

Per aggiungere icona personalizzata:
- pyinstaller --onefile --windowed --icon=icon.ico control_platform.py
"""


