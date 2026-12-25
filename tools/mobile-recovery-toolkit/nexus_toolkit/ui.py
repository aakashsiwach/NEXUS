from __future__ import annotations
import json
import sys
from pathlib import Path
from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (QApplication, QComboBox, QFileDialog, QFormLayout, QHBoxLayout,
    QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton, QTabWidget, QTextEdit, QVBoxLayout,
    QWidget, QTableWidget, QTableWidgetItem)
from nexus_toolkit.backup import pull_shared_storage
from nexus_toolkit.diagnostics import run_diagnostics
from nexus_toolkit.reporting import save_report

class ScanWorker(QThread):
    done = Signal(dict)
    failed = Signal(str)
    def run(self):
        try:
            self.done.emit(run_diagnostics())
        except Exception as exc:
            self.failed.emit(str(exc))

class CopyWorker(QThread):
    done = Signal(str)
    failed = Signal(str)
    def __init__(self, adb, serial, remote, destination):
        super().__init__()
        self.args = (adb, serial, remote, destination)
    def run(self):
        try:
            self.done.emit(str(pull_shared_storage(*self.args)))
        except Exception as exc:
            self.failed.emit(str(exc))

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("NEXUS Mobile Recovery Toolkit v0.1.0")
        self.resize(980, 680)
        self.report = None
        self.scan_worker = None
        self.copy_worker = None
        root = QWidget()
        layout = QVBoxLayout(root)
        layout.addWidget(QLabel("<h1>NEXUS Mobile Recovery Toolkit</h1><p>Windows • Read-only diagnostics • Owner-authorized backup</p>"))
        warning = QLabel("<b>DATA PRESERVATION MODE:</b> No PIN bypass, reset, firmware changes, or protected-storage modification. USB detection does not mean files are accessible.")
        warning.setWordWrap(True)
        warning.setStyleSheet("background:#fff2cc;padding:12px;border:1px solid #d6b656;")
        layout.addWidget(warning)
        tabs = QTabWidget()
        layout.addWidget(tabs)
        diag = QWidget()
        dl = QVBoxLayout(diag)
        row = QHBoxLayout()
        scan = QPushButton("Run safe diagnostics")
        scan.clicked.connect(self.scan)
        row.addWidget(scan)
        self.scan_btn = scan
        export = QPushButton("Export JSON report")
        export.setEnabled(False)
        export.clicked.connect(self.export)
        row.addWidget(export)
        self.export_btn = export
        dl.addLayout(row)
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Check", "Status", "Details"])
        self.table.horizontalHeader().setStretchLastSection(True)
        dl.addWidget(self.table)
        self.raw = QTextEdit()
        self.raw.setReadOnly(True)
        dl.addWidget(self.raw)
        tabs.addTab(diag, "Device diagnostics")
        backup = QWidget()
        bl = QVBoxLayout(backup)
        form = QFormLayout()
        self.serial = QComboBox()
        self.serial.setEditable(True)
        form.addRow("Authorized ADB serial:", self.serial)
        self.remote = QLineEdit("/sdcard/DCIM")
        form.addRow("Shared-storage source:", self.remote)
        destrow = QHBoxLayout()
        self.dest = QLineEdit(str(Path.home() / "NEXUS-Backups" / "OPPO-A12"))
        destrow.addWidget(self.dest)
        browse = QPushButton("Browse")
        browse.clicked.connect(self.browse)
        destrow.addWidget(browse)
        form.addRow("PC destination:", destrow)
        bl.addLayout(form)
        copy = QPushButton("Copy selected folder (source remains unchanged)")
        copy.clicked.connect(self.copy)
        self.copy_btn = copy
        bl.addWidget(copy)
        self.copy_status = QLabel("Run diagnostics first. Only an already-authorized online ADB device can be copied.")
        self.copy_status.setWordWrap(True)
        bl.addWidget(self.copy_status)
        bl.addStretch()
        tabs.addTab(backup, "Safe backup")
        self.setCentralWidget(root)
        self.statusBar().showMessage("Ready — no device changes will be made.")

    def scan(self):
        self.scan_btn.setEnabled(False)
        self.scan_worker = ScanWorker()
        self.scan_worker.done.connect(self.show_report)
        self.scan_worker.failed.connect(self.error)
        self.scan_worker.finished.connect(lambda: self.scan_btn.setEnabled(True))
        self.scan_worker.start()

    def show_report(self, report):
        self.report = report
        self.table.setRowCount(0)
        for check in report["checks"]:
            row = self.table.rowCount()
            self.table.insertRow(row)
            for col, value in enumerate((check["name"], check["status"], check["detail"])):
                self.table.setItem(row, col, QTableWidgetItem(str(value)))
        self.raw.setPlainText(json.dumps(report, indent=2))
        self.serial.clear()
        for device in report["adb"].get("devices", []):
            if device["state"] == "device":
                self.serial.addItem(device["serial"])
        self.export_btn.setEnabled(True)
        self.statusBar().showMessage("Read-only diagnostics complete.")

    def export(self):
        if not self.report:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save report", "nexus-diagnostics.json", "JSON (*.json)")
        if path:
            try:
                QMessageBox.information(self, "Saved", str(save_report(self.report, path)))
            except Exception as exc:
                self.error(str(exc))

    def browse(self):
        path = QFileDialog.getExistingDirectory(self, "Choose backup folder", self.dest.text())
        if path:
            self.dest.setText(path)

    def copy(self):
        if not self.report or not self.report["adb"]["available"]:
            QMessageBox.warning(self, "ADB unavailable", "Run diagnostics and install official Platform Tools.")
            return
        serial = self.serial.currentText().strip()
        matches = [d for d in self.report["adb"]["devices"] if d["serial"] == serial and d["state"] == "device"]
        if not matches:
            QMessageBox.warning(self, "Not authorized", "Only an already-authorized online device can be used.")
            return
        answer = QMessageBox.question(self, "Confirm copy",
            f"Copy accessible files from:\n{self.remote.text()}\n\nTo:\n{self.dest.text()}\n\nSource files will not be changed.")
        if answer != QMessageBox.StandardButton.Yes:
            return
        self.copy_btn.setEnabled(False)
        adb = self.report["adb"]["path"]
        self.copy_worker = CopyWorker(adb, serial, self.remote.text(), self.dest.text())
        self.copy_worker.done.connect(self.copy_done)
        self.copy_worker.failed.connect(self.error)
        self.copy_worker.finished.connect(lambda: self.copy_btn.setEnabled(True))
        self.copy_worker.start()

    def copy_done(self, path):
        self.copy_status.setText("Copy completed; SHA-256 manifest created at " + path)
        QMessageBox.information(self, "Backup complete", path)

    def error(self, message):
        QMessageBox.critical(self, "NEXUS Toolkit", message)

def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return app.exec()
