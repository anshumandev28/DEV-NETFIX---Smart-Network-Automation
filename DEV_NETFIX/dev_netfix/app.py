import json
import os
import sys
from datetime import datetime

from PySide6.QtCore import Qt, QThread, Signal, QTimer
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QTextEdit, QMessageBox, QComboBox, QGridLayout,
    QProgressBar, QTabWidget, QListWidget, QListWidgetItem, QScrollArea,
    QSizePolicy, QTableWidget, QTableWidgetItem, QHeaderView
)
from . import network_engine as net


STYLE = """
* { font-family: "Segoe UI"; }
QMainWindow, QWidget#Root { background: #0a1020; color: #e8eef8; font-size: 10pt; }
QWidget#Page { background: #0a1020; }
QFrame#Sidebar { background: #0d1729; border: 1px solid #1e2c43; border-radius: 16px; }
QLabel#Brand { color: #f5f8ff; font-size: 15pt; font-weight: 800; letter-spacing: 0.4px; }
QLabel#BrandMark { color: #55a8ff; font-size: 23pt; font-weight: 900; }
QLabel#Eyebrow { color: #6eaef5; font-size: 8pt; font-weight: 700; letter-spacing: 1.2px; }
QLabel#PageTitle { color: #f4f7fc; font-size: 23pt; font-weight: 750; }
QLabel#Subtle { color: #91a3bd; font-size: 9pt; }
QLabel#SectionTitle { color: #edf3fc; font-size: 12pt; font-weight: 700; }
QLabel#Metric { color: #f6f9ff; font-size: 19pt; font-weight: 750; }
QLabel#MetricSmall { color: #eaf2ff; font-size: 13pt; font-weight: 650; }
QLabel#CardCaption { color: #8fa4c2; font-size: 8pt; font-weight: 700; letter-spacing: 0.8px; }
QLabel#StatusPill { background: #123a32; color: #70e0b3; border: 1px solid #21644f; border-radius: 10px; padding: 6px 12px; font-weight: 700; }
QLabel#StatusWarn { background: #3b2c17; color: #ffd27b; border: 1px solid #705225; border-radius: 10px; padding: 6px 12px; font-weight: 700; }
QFrame#MetricCard { background: #111d31; border: 1px solid #243650; border-radius: 14px; }
QFrame#Panel { background: #0f1a2c; border: 1px solid #22344e; border-radius: 14px; }
QFrame#HealthPanel { background: #10243a; border: 1px solid #23517a; border-radius: 14px; }
QPushButton { background: #172943; color: #eaf2ff; border: 1px solid #2c4567; border-radius: 9px; padding: 10px 13px; font-weight: 600; }
QPushButton:hover { background: #203b60; border-color: #4778ad; }
QPushButton:pressed { background: #10213a; }
QPushButton#Primary { background: #1678e8; color: white; border: 1px solid #2589f5; padding: 13px 16px; font-size: 11pt; font-weight: 750; }
QPushButton#Primary:hover { background: #2a8cf7; }
QPushButton#SidebarButton { text-align: left; background: transparent; border: 0; color: #9aacc5; padding: 11px 13px; }
QPushButton#SidebarButton:hover, QPushButton#SidebarButton:checked { background: #172b47; color: #ffffff; border: 1px solid #2b4c72; }
QPushButton#Danger { background: #38202a; border-color: #70404d; color: #ffdce2; }
QComboBox, QTextEdit, QListWidget { background: #0b1627; color: #e8eef8; border: 1px solid #293c57; border-radius: 9px; padding: 8px; selection-background-color: #1b65b5; }
QComboBox::drop-down { border: 0; width: 25px; }
QTabWidget::pane { border: 1px solid #243650; border-radius: 12px; background: #0d1728; top: -1px; }
QTabBar::tab { background: #111d31; color: #91a3bd; padding: 10px 18px; margin-right: 5px; border-top-left-radius: 8px; border-top-right-radius: 8px; }
QTabBar::tab:selected { background: #1a3454; color: #ffffff; border-bottom: 2px solid #3c9cff; }
QProgressBar { background: #0b1627; border: 1px solid #293c57; border-radius: 5px; height: 8px; }
QProgressBar::chunk { background: #258cf0; border-radius: 4px; }
QStatusBar { background: #0b1423; color: #8fa4c2; border-top: 1px solid #1d2c42; }
QScrollArea { border: 0; }
"""


class Worker(QThread):
    done = Signal(object)
    failed = Signal(str)

    def __init__(self, fn):
        super().__init__()
        self.fn = fn

    def run(self):
        try:
            self.done.emit(self.fn())
        except Exception as exc:
            self.failed.emit(str(exc))


class MetricCard(QFrame):
    def __init__(self, caption, value="Checking…", icon="•"):
        super().__init__()
        self.setObjectName("MetricCard")
        self.setMinimumHeight(112)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 13, 16, 14)
        layout.setSpacing(8)
        top = QHBoxLayout()
        cap = QLabel(caption.upper())
        cap.setObjectName("CardCaption")
        mark = QLabel(icon)
        mark.setStyleSheet("color:#57a9ff;font-size:15pt;font-weight:800;")
        top.addWidget(cap)
        top.addStretch()
        top.addWidget(mark)
        self.value = QLabel(value)
        self.value.setObjectName("Metric")
        self.value.setTextInteractionFlags(Qt.TextSelectableByMouse)
        layout.addLayout(top)
        layout.addWidget(self.value)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("DEV NETFIX — Smart Network Automation")
        self.resize(1240, 850)
        self.setMinimumSize(980, 700)
        self.worker = None
        self.last = {}
        self.activity_items = []

        root_widget = QWidget()
        root_widget.setObjectName("Root")
        self.setCentralWidget(root_widget)
        shell = QHBoxLayout(root_widget)
        shell.setContentsMargins(18, 16, 18, 14)
        shell.setSpacing(16)

        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(205)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(16, 20, 16, 16)
        side.setSpacing(12)

        brand_row = QHBoxLayout()
        brand_mark = QLabel("D")
        brand_mark.setObjectName("BrandMark")
        brand_name = QLabel("DEV NETFIX")
        brand_name.setObjectName("Brand")
        brand_row.addWidget(brand_mark)
        brand_row.addWidget(brand_name)
        brand_row.addStretch()
        side.addLayout(brand_row)

        tagline = QLabel("SMART NETWORK\nAUTOMATION")
        tagline.setObjectName("Eyebrow")
        side.addWidget(tagline)
        side.addSpacing(22)

        nav_label = QLabel("WORKSPACE")
        nav_label.setObjectName("Eyebrow")
        side.addWidget(nav_label)

        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.tabBar().hide()
        self.dashboard_page = self.build_dashboard_page()
        self.details_page = self.build_details_page()
        self.repair_page = self.build_repair_page()
        self.adapters_page = self.build_adapters_page()
        self.tabs.addTab(self.dashboard_page, "Overview")
        self.tabs.addTab(self.details_page, "Diagnostics")
        self.tabs.addTab(self.adapters_page, "Adapters")
        self.tabs.addTab(self.repair_page, "Repair Center")

        self.nav_buttons = []
        for label, index in [("▦   Overview", 0), ("⌁   Diagnostics", 1), ("▤   Adapters", 2), ("⚙   Repair Center", 3)]:
            button = QPushButton(label)
            button.setObjectName("SidebarButton")
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, i=index: self.navigate(i))
            side.addWidget(button)
            self.nav_buttons.append(button)
        self.nav_buttons[0].setChecked(True)

        side.addStretch()
        version = QLabel("DEV NETFIX\nWindows 10 / 11\n\nLocal diagnostics • No cloud required")
        version.setObjectName("Subtle")
        side.addWidget(version)
        shell.addWidget(sidebar)

        main_col = QVBoxLayout()
        main_col.setSpacing(12)
        header = QHBoxLayout()
        header_text = QVBoxLayout()
        eyebrow = QLabel("NETWORK CONTROL CENTER")
        eyebrow.setObjectName("Eyebrow")
        self.page_title = QLabel("Network Overview")
        self.page_title.setObjectName("PageTitle")
        self.page_subtitle = QLabel("Monitor your connection, inspect adapters and run guided repairs.")
        self.page_subtitle.setObjectName("Subtle")
        header_text.addWidget(eyebrow)
        header_text.addWidget(self.page_title)
        header_text.addWidget(self.page_subtitle)
        header.addLayout(header_text)
        header.addStretch()

        self.admin_label = QLabel("ADMIN  •  " + ("ACTIVE" if net.is_admin() else "NOT ELEVATED"))
        self.admin_label.setObjectName("StatusPill" if net.is_admin() else "StatusWarn")
        header.addWidget(self.admin_label, alignment=Qt.AlignTop)
        main_col.addLayout(header)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.hide()
        self.progress.setMaximumHeight(8)
        main_col.addWidget(self.progress)

        main_col.addWidget(self.tabs, 1)
        shell.addLayout(main_col, 1)
        self.statusBar().showMessage("Ready • Run diagnostics to inspect your active network.")
        self.monitor_timer = QTimer(self)
        self.monitor_timer.setInterval(10000)
        self.monitor_timer.timeout.connect(self.refresh_live_overview)
        self._last_live_signature = None
        self.navigate(0)
        self.refresh()

    def build_dashboard_page(self):
        page = QScrollArea()
        page.setObjectName("Page")
        page.setWidgetResizable(True)
        page.setFrameShape(QFrame.NoFrame)
        content = QWidget()
        content.setObjectName("Page")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 8, 0, 0)
        layout.setSpacing(13)

        health = QFrame()
        health.setObjectName("HealthPanel")
        h = QHBoxLayout(health)
        h.setContentsMargins(18, 13, 18, 13)
        health_text = QVBoxLayout()
        label = QLabel("CONNECTION HEALTH")
        label.setObjectName("Eyebrow")
        self.health_title = QLabel("Checking your network…")
        self.health_title.setStyleSheet("font-size:14pt;font-weight:750;color:#f4f8ff;")
        self.health_subtitle = QLabel("Diagnostics are running in the background.")
        self.health_subtitle.setObjectName("Subtle")
        health_text.addWidget(label)
        health_text.addWidget(self.health_title)
        health_text.addWidget(self.health_subtitle)
        h.addLayout(health_text)
        h.addStretch()
        self.internet_badge = QLabel("CHECKING")
        self.internet_badge.setObjectName("StatusWarn")
        h.addWidget(self.internet_badge)
        layout.addWidget(health)

        metrics = QGridLayout()
        metrics.setHorizontalSpacing(12)
        metrics.setVerticalSpacing(16)
        metrics.setContentsMargins(0, 2, 0, 4)
        self.cards = {
            "ethernet": MetricCard("Primary network adapter", "Checking…", "⌁"),
            "ip": MetricCard("IPv4 address", "Checking…", "IP"),
            "gateway": MetricCard("Default gateway", "Checking…", "↗"),
            "dns": MetricCard("DNS resolver", "Checking…", "DNS"),
            "dhcp": MetricCard("DHCP mode", "Checking…", "◉"),
            "internet": MetricCard("Internet connectivity", "Checking…", "◎"),
        }
        for index, card in enumerate(self.cards.values()):
            card.setMinimumHeight(124)
            card.setMaximumHeight(142)
            card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            metrics.addWidget(card, index // 3, index % 3)
        for column in range(3):
            metrics.setColumnStretch(column, 1)
        metrics.setRowMinimumHeight(0, 124)
        metrics.setRowMinimumHeight(1, 124)
        metrics.setRowStretch(0, 0)
        metrics.setRowStretch(1, 0)
        layout.addLayout(metrics)

        action_header = QHBoxLayout()
        action_title = QLabel("QUICK ACTIONS")
        action_title.setObjectName("Eyebrow")
        action_header.addWidget(action_title)
        action_header.addStretch()
        self.refresh_button = QPushButton("↻  Refresh diagnostics")
        self.refresh_button.clicked.connect(self.refresh)
        action_header.addWidget(self.refresh_button)
        layout.addLayout(action_header)

        action_panel = QFrame()
        action_panel.setObjectName("Panel")
        actions = QGridLayout(action_panel)
        actions.setContentsMargins(14, 14, 14, 14)
        actions.setSpacing(10)
        self.auto = QPushButton("✦  ONE-CLICK AUTO FIX")
        self.auto.setObjectName("Primary")
        self.auto.clicked.connect(self.confirm_auto_fix)
        actions.addWidget(self.auto, 0, 0, 1, 2)

        self.adapter = QComboBox()
        self.adapter.setMinimumHeight(42)
        self.adapter.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.adapter_label = QLabel("TARGET NETWORK ADAPTER")
        self.adapter_label.setObjectName("CardCaption")
        actions.addWidget(self.adapter_label, 1, 0)
        actions.addWidget(self.adapter, 1, 1)
        layout.addWidget(action_panel)

        monitor_row = QHBoxLayout()
        self.monitor_state = QLabel("LIVE MONITORING  •  STARTING")
        self.monitor_state.setObjectName("Eyebrow")
        self.monitor_toggle = QPushButton("Pause monitoring")
        self.monitor_toggle.clicked.connect(self.toggle_monitoring)
        monitor_row.addWidget(self.monitor_state)
        monitor_row.addStretch()
        monitor_row.addWidget(self.monitor_toggle)
        layout.addLayout(monitor_row)

        activity_panel = QFrame()
        activity_panel.setObjectName("Panel")
        activity_layout = QVBoxLayout(activity_panel)
        activity_layout.setContentsMargins(14, 12, 14, 12)
        activity_heading = QLabel("RECENT ACTIVITY")
        activity_heading.setObjectName("Eyebrow")
        self.activity_list = QListWidget()
        self.activity_list.setMinimumHeight(76)
        self.activity_list.setMaximumHeight(104)
        self.activity_list.setSpacing(3)
        self.activity_list.addItem("Waiting for the first diagnostics run…")
        activity_layout.addWidget(activity_heading)
        activity_layout.addWidget(self.activity_list)
        layout.addWidget(activity_panel)
        layout.addStretch()
        page.setWidget(content)
        return page

    def build_details_page(self):
        page = QWidget()
        page.setObjectName("Page")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 8, 0, 0)
        title = QLabel("Diagnostic Details")
        title.setObjectName("SectionTitle")
        desc = QLabel("Structured output from Windows network diagnostics.")
        desc.setObjectName("Subtle")
        self.report = QTextEdit()
        self.report.setReadOnly(True)
        self.report.setPlaceholderText("Diagnostic report will appear here.")
        layout.addWidget(title)
        layout.addWidget(desc)
        layout.addWidget(self.report, 1)
        return page

    def build_repair_page(self):
        page = QWidget()
        page.setObjectName("Page")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 8, 0, 0)
        title = QLabel("Repair Center")
        title.setObjectName("PageTitle")
        desc = QLabel("Choose a specific repair. Administrator permission and confirmation are required.")
        desc.setObjectName("Subtle")
        layout.addWidget(title)
        layout.addWidget(desc)

        panel = QFrame()
        panel.setObjectName("Panel")
        grid = QGridLayout(panel)
        grid.setContentsMargins(18, 18, 18, 18)
        grid.setSpacing(12)
        actions = [
            ("Flush DNS Cache", self.confirm_dns, "Clears the local DNS resolver cache."),
            ("DHCP Release / Renew", self.confirm_renew, "Renews DHCP leases; connection may briefly drop."),
            ("Enable DHCP + Automatic DNS", self.confirm_enable_dhcp, "Changes the selected adapter to automatic IPv4 and DNS."),
            ("Reset Winsock", self.confirm_winsock, "Resets the Winsock catalog; restart may be required."),
            ("Reset TCP/IP", self.confirm_tcp, "Resets Windows TCP/IP configuration; custom settings may be affected."),
        ]
        for i, (name, fn, detail) in enumerate(actions):
            card = QFrame()
            card.setObjectName("MetricCard")
            box = QVBoxLayout(card)
            box.setContentsMargins(13, 12, 13, 12)
            name_label = QLabel(name)
            name_label.setObjectName("SectionTitle")
            detail_label = QLabel(detail)
            detail_label.setObjectName("Subtle")
            detail_label.setWordWrap(True)
            button = QPushButton("Run action")
            if "Reset" in name:
                button.setObjectName("Danger")
            button.clicked.connect(fn)
            box.addWidget(name_label)
            box.addWidget(detail_label)
            box.addStretch()
            box.addWidget(button)
            grid.addWidget(card, i // 2, i % 2)
        layout.addWidget(panel)
        layout.addStretch()
        return page


    def build_adapters_page(self):
        page = QWidget()
        page.setObjectName("Page")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 8, 0, 0)
        title = QLabel("Network Adapters")
        title.setObjectName("PageTitle")
        desc = QLabel("Live inventory of detected network interfaces, including virtual adapters.")
        desc.setObjectName("Subtle")
        layout.addWidget(title)
        layout.addWidget(desc)
        panel = QFrame()
        panel.setObjectName("Panel")
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(14, 14, 14, 14)
        toolbar = QHBoxLayout()
        self.adapter_count = QLabel("0 adapters detected")
        self.adapter_count.setObjectName("SectionTitle")
        refresh = QPushButton("Refresh adapter list")
        refresh.clicked.connect(self.refresh_live_overview)
        toolbar.addWidget(self.adapter_count)
        toolbar.addStretch()
        toolbar.addWidget(refresh)
        panel_layout.addLayout(toolbar)
        self.adapter_table = QTableWidget(0, 7)
        self.adapter_table.setHorizontalHeaderLabels(["Adapter", "Description", "Status", "IPv4", "Gateway", "DNS", "DHCP"])
        self.adapter_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.adapter_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.adapter_table.setSelectionMode(QTableWidget.SingleSelection)
        self.adapter_table.verticalHeader().setVisible(False)
        self.adapter_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.adapter_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        for col in range(2, 7):
            self.adapter_table.horizontalHeader().setSectionResizeMode(col, QHeaderView.ResizeToContents)
        self.adapter_table.setMinimumHeight(300)
        panel_layout.addWidget(self.adapter_table)
        layout.addWidget(panel)
        layout.addStretch()
        return page

    def toggle_monitoring(self):
        if self.monitor_timer.isActive():
            self.monitor_timer.stop()
            self.monitor_toggle.setText("Resume monitoring")
            self.monitor_state.setText("LIVE MONITORING  •  PAUSED")
            self.statusBar().showMessage("Live monitoring paused.")
        else:
            self.monitor_timer.start()
            self.monitor_toggle.setText("Pause monitoring")
            self.monitor_state.setText("LIVE MONITORING  •  ACTIVE  •  10s interval")
            self.refresh_live_overview()

    def refresh_live_overview(self):
        if self.worker and self.worker.isRunning():
            return
        self.start(net.network_overview, self.update_live_overview)

    def update_live_overview(self, data):
        adapters = data.get("adapters", [])
        if not isinstance(adapters, list):
            adapters = [adapters] if adapters else []
        self.adapter_table.setRowCount(len(adapters))
        for row, adapter in enumerate(adapters):
            values = [
                adapter.get("Name") or adapter.get("InterfaceAlias") or "Unknown",
                adapter.get("Description", ""),
                adapter.get("Status", "Unknown"),
                adapter.get("IPv4Address", ""),
                adapter.get("DefaultGateway", ""),
                adapter.get("DnsServers", ""),
                adapter.get("Dhcp", "Unknown"),
            ]
            for col, value in enumerate(values):
                item = QTableWidgetItem(str(value or "—"))
                item.setToolTip(str(value or "—"))
                self.adapter_table.setItem(row, col, item)
        self.adapter_count.setText(f"{len(adapters)} adapters detected")
        primary = data.get("primary_adapter") or {}
        primary_name = primary.get("Name") or primary.get("InterfaceAlias")
        signature = tuple((a.get("Name"), a.get("Status"), a.get("IPv4Address"), a.get("DefaultGateway")) for a in adapters)
        if self._last_live_signature is not None and signature != self._last_live_signature:
            self.add_activity("Network adapter change detected", "Adapter status or IP configuration changed")
            self.statusBar().showMessage("Network configuration changed • Live adapter list updated.")
        self._last_live_signature = signature
        if primary_name:
            self.cards["ethernet"].value.setText(primary_name)
            self.cards["ip"].value.setText(primary.get("IPv4Address") or "No IPv4 address")
            self.cards["gateway"].value.setText(primary.get("DefaultGateway") or "No gateway")
            self.cards["dns"].value.setText(primary.get("DnsServers") or "No DNS server")
            self.cards["dhcp"].value.setText(primary.get("Dhcp") or "Unknown")
        if self.monitor_timer.isActive():
            self.monitor_state.setText("LIVE MONITORING  •  ACTIVE  •  10s interval")

    def navigate(self, index):
        self.tabs.setCurrentIndex(index)
        for i, button in enumerate(self.nav_buttons):
            button.setChecked(i == index)
        titles = ["Network Overview", "Diagnostic Details", "Network Adapters", "Repair Center"]
        subtitles = [
            "Monitor your connection, inspect adapters and run guided repairs.",
            "Review adapter information, routes and connectivity test results.",
            "Inspect physical and virtual network interfaces and their live status.",
            "Run a specific repair with confirmation and administrator checks."
        ]
        self.page_title.setText(titles[index])
        self.page_subtitle.setText(subtitles[index])

    def start(self, fn, callback):
        if self.worker and self.worker.isRunning():
            return
        self.progress.show()
        self.statusBar().showMessage("Working…")
        self.worker = Worker(fn)
        self.worker.done.connect(lambda result: (self.progress.hide(), callback(result)))
        self.worker.failed.connect(lambda error: (
            self.progress.hide(),
            QMessageBox.critical(self, "Operation failed", error),
            self.statusBar().showMessage("Operation failed")
        ))
        self.worker.start()

    def refresh(self):
        self.start(net.diagnostics, self.show_diagnostics)

    def show_diagnostics(self, data):
        self.last = data
        adapters = data.get("adapters", [])
        if not isinstance(adapters, list):
            adapters = [adapters] if adapters else []
        primary = data.get("primary_adapter") or {}

        self.adapter.clear()
        for item in adapters:
            name = item.get("Name") or item.get("InterfaceAlias") or "Unknown adapter"
            status = item.get("Status", "Unknown")
            self.adapter.addItem(f"{name}   •   {status}", name)

        primary_name = primary.get("Name") or primary.get("InterfaceAlias")
        if primary_name:
            selected = self.adapter.findData(primary_name)
            if selected >= 0:
                self.adapter.setCurrentIndex(selected)
            self.cards["ethernet"].value.setText(primary_name)
            self.cards["ip"].value.setText(primary.get("IPv4Address") or "No IPv4 address")
            self.cards["gateway"].value.setText(primary.get("DefaultGateway") or "No gateway")
            self.cards["dns"].value.setText(primary.get("DnsServers") or "No DNS server")
            self.cards["dhcp"].value.setText(primary.get("Dhcp") or "Unknown")
        else:
            self.cards["ethernet"].value.setText("Not detected")
            self.cards["ip"].value.setText("—")
            self.cards["gateway"].value.setText("—")
            self.cards["dns"].value.setText("—")
            self.cards["dhcp"].value.setText("Unknown")

        online = bool(data.get("internet_ok"))
        self.cards["internet"].value.setText("Online" if online else "Needs attention")
        self.internet_badge.setText("●  ONLINE" if online else "●  NEEDS ATTENTION")
        self.internet_badge.setObjectName("StatusPill" if online else "StatusWarn")
        self.internet_badge.style().unpolish(self.internet_badge)
        self.internet_badge.style().polish(self.internet_badge)
        self.health_title.setText("Your network is connected" if online else "Network needs attention")
        self.health_subtitle.setText(
            f"Primary route detected through {primary_name}." if primary_name else "No active default-route adapter was detected."
        )
        self.report.setPlainText(json.dumps(data, indent=2, ensure_ascii=False, default=str))
        self.statusBar().showMessage(
            "Diagnostics complete • Primary adapter: " + (primary_name or "not detected")
        )
        self.add_activity("Diagnostics refreshed", "Connection is online" if online else "Network needs attention")
        self.update_live_overview({"adapters": adapters, "primary_adapter": primary, "routes": data.get("routes", [])})
        if not self.monitor_timer.isActive():
            self.monitor_timer.start()
            self.monitor_toggle.setText("Pause monitoring")
            self.monitor_state.setText("LIVE MONITORING  •  ACTIVE  •  10s interval")

    def add_activity(self, title, detail):
        stamp = datetime.now().strftime("%H:%M:%S")
        entry = f"{stamp}  •  {title} — {detail}"
        self.activity_items.insert(0, entry)
        self.activity_items = self.activity_items[:30]
        if hasattr(self, "activity_list"):
            if self.activity_list.count() == 1 and self.activity_list.item(0).text().startswith("Waiting for"):
                self.activity_list.clear()
            self.activity_list.insertItem(0, entry)
            while self.activity_list.count() > 8:
                self.activity_list.takeItem(self.activity_list.count() - 1)

    def require_admin(self):
        if not net.is_admin():
            QMessageBox.warning(
                self, "Administrator required",
                "This repair requires Administrator rights. Close DEV NETFIX and choose “Run as administrator”."
            )
            return False
        return True

    def confirm_auto_fix(self):
        if not self.require_admin():
            return
        msg = (
            "Create a network configuration backup, flush DNS, and renew DHCP-enabled adapters?\n\n"
            "Static IP adapters will not be changed. DHCP renewal can briefly disconnect the network."
        )
        if QMessageBox.question(self, "Confirm Auto Fix", msg) == QMessageBox.Yes:
            self.start(net.auto_fix, self.show_repair)

    def confirm_dns(self):
        if not self.require_admin():
            return
        if QMessageBox.question(self, "Flush DNS", "Flush the local DNS resolver cache?") == QMessageBox.Yes:
            self.start(net.flush_dns, self.show_repair)

    def confirm_renew(self):
        if not self.require_admin():
            return
        msg = "Release and renew DHCP leases? This can briefly disconnect the network."
        if QMessageBox.question(self, "DHCP Release / Renew", msg) == QMessageBox.Yes:
            self.start(net.renew_dhcp, self.show_repair)

    def confirm_enable_dhcp(self):
        if not self.require_admin():
            return
        alias = self.adapter.currentData()
        if not alias:
            QMessageBox.information(self, "No adapter", "No adapter is selected.")
            return
        msg = (
            f"Set IPv4 and DNS to automatic on “{alias}”?\n\n"
            "This overwrites manual IPv4/DNS settings on this adapter. A backup will be created first."
        )
        if QMessageBox.question(self, "Enable DHCP", msg) == QMessageBox.Yes:
            def action():
                backup = net.snapshot()
                return {"backup": backup, "result": net.enable_dhcp(alias)}
            self.start(action, self.show_repair)

    def confirm_winsock(self):
        if not self.require_admin():
            return
        msg = "Reset Winsock catalog? A Windows restart may be required."
        if QMessageBox.question(self, "Reset Winsock", msg) == QMessageBox.Yes:
            self.start(net.reset_winsock, self.show_repair)

    def confirm_tcp(self):
        if not self.require_admin():
            return
        msg = "Reset TCP/IP settings? This may affect custom network settings; a restart may be required."
        if QMessageBox.question(self, "Reset TCP/IP", msg) == QMessageBox.Yes:
            self.start(net.reset_tcpip, self.show_repair)

    def show_repair(self, result):
        self.report.setPlainText(json.dumps(result, indent=2, ensure_ascii=False, default=str))
        self.add_activity("Repair action completed", "Review diagnostic details for command output")
        self.navigate(1)
        self.statusBar().showMessage("Action finished • Refresh diagnostics to verify connectivity.")
        QMessageBox.information(
            self, "Operation finished",
            "The requested operation has finished. Refresh Diagnostics to verify the result."
        )


def main():
    if os.name != "nt":
        print("DEV NETFIX is designed for Windows 10/11.")
        sys.exit(1)
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLE)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
