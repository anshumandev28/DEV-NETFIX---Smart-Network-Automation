import json
import os
import sys
import subprocess
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QTextEdit, QMessageBox, QComboBox, QGridLayout,
    QProgressBar
)
from . import network_engine as net

STYLE = """
QMainWindow, QWidget { background: #0b1220; color: #e7edf7; font-family: Segoe UI; font-size: 10pt; }
QFrame#Card { background: #121d30; border: 1px solid #263650; border-radius: 13px; }
QLabel#Title { font-size: 23pt; font-weight: 700; color: #f4f7fb; }
QLabel#Sub { color: #9fb0c8; font-size: 10pt; }
QLabel#Metric { font-size: 15pt; font-weight: 650; color: #eaf2ff; }
QLabel#Caption { color: #94a8c4; font-size: 9pt; }
QPushButton { background: #1d3150; border: 1px solid #36547d; border-radius: 9px; padding: 10px 13px; color: #f4f7fb; font-weight: 600; }
QPushButton:hover { background: #29466e; }
QPushButton#Primary { background: #1478e8; border: 0; font-size: 12pt; padding: 15px; }
QPushButton#Primary:hover { background: #2b8cff; }
QPushButton#Danger { background: #5b2932; border-color: #87404b; }
QTextEdit, QComboBox { background: #0e1929; border: 1px solid #2a3c56; border-radius: 8px; padding: 8px; color: #e7edf7; }
QProgressBar { border: 1px solid #2a3c56; border-radius: 6px; background: #0e1929; height: 10px; }
QProgressBar::chunk { background: #1684ef; border-radius: 5px; }
"""

class Worker(QThread):
    done = Signal(object)
    failed = Signal(str)
    def __init__(self, fn):
        super().__init__()
        self.fn = fn
    def run(self):
        try: self.done.emit(self.fn())
        except Exception as e: self.failed.emit(str(e))

class Card(QFrame):
    def __init__(self, title, value="Checking…"):
        super().__init__()
        self.setObjectName("Card")
        lay = QVBoxLayout(self)
        cap = QLabel(title); cap.setObjectName("Caption")
        self.value = QLabel(value); self.value.setObjectName("Metric")
        lay.addWidget(cap); lay.addWidget(self.value)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("DEV NETFIX")
        self.resize(1100, 760)
        self.worker = None
        central = QWidget(); self.setCentralWidget(central)
        root = QVBoxLayout(central); root.setContentsMargins(26, 22, 26, 22); root.setSpacing(16)

        top = QHBoxLayout()
        heading = QVBoxLayout()
        title = QLabel("DEV NETFIX"); title.setObjectName("Title")
        sub = QLabel("Smart Network Automation  •  Windows 10 / 11"); sub.setObjectName("Sub")
        heading.addWidget(title); heading.addWidget(sub)
        top.addLayout(heading); top.addStretch()
        self.admin_label = QLabel("Administrator: " + ("Yes" if net.is_admin() else "No — repairs may need elevation"))
        self.admin_label.setObjectName("Sub"); top.addWidget(self.admin_label)
        root.addLayout(top)

        grid = QGridLayout(); grid.setSpacing(12)
        self.cards = {
            "ethernet": Card("PRIMARY NETWORK ADAPTER"),
            "ip": Card("IP ADDRESS"),
            "dhcp": Card("DHCP"),
            "dns": Card("DNS / RESOLUTION"),
            "gateway": Card("DEFAULT GATEWAY"),
            "internet": Card("INTERNET CONNECTIVITY"),
        }
        for i, c in enumerate(self.cards.values()): grid.addWidget(c, i//3, i%3)
        root.addLayout(grid)

        self.auto = QPushButton("ONE-CLICK AUTO FIX"); self.auto.setObjectName("Primary")
        self.auto.clicked.connect(self.confirm_auto_fix); root.addWidget(self.auto)

        actions = QGridLayout(); actions.setSpacing(10)
        buttons = [
            ("Refresh Diagnostics", self.refresh),
            ("Flush DNS Cache", self.confirm_dns),
            ("DHCP Release / Renew", self.confirm_renew),
            ("Enable DHCP + Automatic DNS", self.confirm_enable_dhcp),
            ("Reset Winsock", self.confirm_winsock),
            ("Reset TCP/IP", self.confirm_tcp),
        ]
        for i, (label, fn) in enumerate(buttons):
            b = QPushButton(label); b.clicked.connect(fn); actions.addWidget(b, i//3, i%3)
        root.addLayout(actions)

        row = QHBoxLayout()
        row.addWidget(QLabel("Ethernet adapter:"))
        self.adapter = QComboBox(); self.adapter.setMinimumWidth(330); row.addWidget(self.adapter)
        row.addStretch()
        self.progress = QProgressBar(); self.progress.setRange(0, 0); self.progress.hide(); self.progress.setMaximumWidth(160)
        row.addWidget(self.progress); root.addLayout(row)

        self.report = QTextEdit(); self.report.setReadOnly(True); self.report.setPlaceholderText("Diagnostics and repair results will appear here.")
        root.addWidget(self.report, 1)
        self.statusBar().showMessage("Ready. Run diagnostics to inspect the network.")
        self.refresh()

    def start(self, fn, callback):
        if self.worker and self.worker.isRunning(): return
        self.progress.show(); self.statusBar().showMessage("Working…")
        self.worker = Worker(fn); self.worker.done.connect(lambda x: (self.progress.hide(), callback(x)))
        self.worker.failed.connect(lambda e: (self.progress.hide(), QMessageBox.critical(self, "Operation failed", e), self.statusBar().showMessage("Operation failed")))
        self.worker.start()

    def refresh(self):
        self.start(net.diagnostics, self.show_diagnostics)

    def show_diagnostics(self, data):
        self.last = data
        ads = data.get("adapters", [])
        if not isinstance(ads, list):
            ads = [ads] if ads else []

        primary = data.get("primary_adapter") or {}
        self.adapter.clear()
        for adapter in ads:
            name = adapter.get("Name") or adapter.get("InterfaceAlias") or "Unknown adapter"
            status = adapter.get("Status", "Unknown")
            self.adapter.addItem(f"{name} — {status}", name)

        primary_name = primary.get("Name") or primary.get("InterfaceAlias")
        if primary_name:
            selected_index = self.adapter.findData(primary_name)
            if selected_index >= 0:
                self.adapter.setCurrentIndex(selected_index)
            self.cards["ethernet"].value.setText(primary_name)
            self.cards["ip"].value.setText(primary.get("IPv4Address") or "No IPv4 address")
            self.cards["gateway"].value.setText(primary.get("DefaultGateway") or "No default gateway")
            self.cards["dns"].value.setText(primary.get("DnsServers") or "No DNS server detected")
            self.cards["dhcp"].value.setText(primary.get("Dhcp") or "Unknown")
        else:
            self.cards["ethernet"].value.setText("No default-route adapter")
            self.cards["ip"].value.setText("Not detected")
            self.cards["gateway"].value.setText("Not detected")
            self.cards["dns"].value.setText("Not detected")
            self.cards["dhcp"].value.setText("Unknown")

        tests = data.get("tests", {})
        self.cards["internet"].value.setText("Online" if data.get("internet_ok") else "Needs attention")
        self.report.setPlainText(json.dumps(data, indent=2, ensure_ascii=False, default=str))
        self.statusBar().showMessage("Diagnostics complete. Primary adapter: " + (primary_name or "not detected"))

    def require_admin(self):
        if not net.is_admin():
            QMessageBox.warning(self, "Administrator required",
                "This repair requires Administrator rights. Close the app and choose “Run as administrator”.")
            return False
        return True

    def confirm_auto_fix(self):
        if not self.require_admin(): return
        msg = ("Create a network configuration backup, flush DNS, and renew DHCP-enabled adapters?\n\n"
               "Static IP adapters will not be changed. DHCP renewal can briefly disconnect the network.")
        if QMessageBox.question(self, "Confirm Auto Fix", msg) == QMessageBox.Yes:
            self.start(net.auto_fix, self.show_repair)

    def confirm_dns(self):
        if not self.require_admin(): return
        if QMessageBox.question(self, "Flush DNS", "Flush the local DNS resolver cache?") == QMessageBox.Yes:
            self.start(net.flush_dns, self.show_repair)

    def confirm_renew(self):
        if not self.require_admin(): return
        if QMessageBox.question(self, "DHCP Renew", "Release and renew DHCP leases? This can briefly disconnect the network.") == QMessageBox.Yes:
            self.start(net.renew_dhcp, self.show_repair)

    def confirm_enable_dhcp(self):
        if not self.require_admin(): return
        alias = self.adapter.currentData()
        if not alias:
            QMessageBox.information(self, "No adapter", "No adapter is selected."); return
        if QMessageBox.question(self, "Enable DHCP", f"Set IPv4 and DNS to automatic on “{alias}”?\n\nThis will overwrite manual IPv4/DNS settings on this adapter. A backup will be created first.") == QMessageBox.Yes:
            def action():
                backup = net.snapshot()
                return {"backup": backup, "result": net.enable_dhcp(alias)}
            self.start(action, self.show_repair)

    def confirm_winsock(self):
        if not self.require_admin(): return
        if QMessageBox.question(self, "Reset Winsock", "Reset Winsock catalog? A Windows restart may be required.") == QMessageBox.Yes:
            self.start(net.reset_winsock, self.show_repair)

    def confirm_tcp(self):
        if not self.require_admin(): return
        if QMessageBox.question(self, "Reset TCP/IP", "Reset TCP/IP settings? This may affect custom network settings; a restart may be required.") == QMessageBox.Yes:
            self.start(net.reset_tcpip, self.show_repair)

    def show_repair(self, result):
        self.report.setPlainText(json.dumps(result, indent=2, ensure_ascii=False, default=str))
        self.statusBar().showMessage("Action completed. Run Refresh Diagnostics to verify connectivity.")
        QMessageBox.information(self, "Operation finished", "The requested operation has finished. Refresh Diagnostics to verify the result.")

def main():
    if os.name != "nt":
        print("DEV NETFIX is designed for Windows 10/11.")
        sys.exit(1)
    app = QApplication(sys.argv); app.setStyleSheet(STYLE)
    w = MainWindow(); w.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
