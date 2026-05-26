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
    QGridLayout, QDialog
)
from PyQt6.QtGui import QIcon
from PyQt6.QtCore import Qt


class CameraSettingsDialog(QDialog):
    def __init__(self, file_path):
        super().__init__()
        self.setWindowTitle("Camera Settings")
        self.resize(400, 300)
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
        self.setGeometry(100, 100, 1600, 1000)
        self.initUI()

    def initUI(self):
        main_widget = QWidget()
        main_layout = QVBoxLayout()

        top_layout = QHBoxLayout()
        top_layout.addWidget(self.create_device_info_group())
        top_layout.addWidget(self.create_alignment_group())
        main_layout.addLayout(top_layout)

        status_layout = QHBoxLayout()
        status_layout.addWidget(self.create_platform_status_group("DMD and CAM Layout"))
        status_layout.addWidget(self.create_platform_status_group("4-Camera Layout"))
        main_layout.addLayout(status_layout)

        stimulation_and_experiment_layout = QHBoxLayout()
        stimulation_and_experiment_layout.addWidget(self.create_electrical_stimulation_group())
        stimulation_and_experiment_layout.addWidget(self.create_experiment_group())
        main_layout.addLayout(stimulation_and_experiment_layout)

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
        layout.addWidget(QLabel(f"Image Layout for {title}"))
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
        protocol_layout.addWidget(QLabel("S1-S2 interval:"), 5, 0)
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
