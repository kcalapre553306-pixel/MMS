from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QTableWidget, QTableWidgetItem,
    QHeaderView, QProgressBar, QAbstractItemView,
    QFileDialog, QMessageBox, QSizePolicy, QScrollArea,
    QLineEdit, QComboBox, QDateEdit, QSplitter
)
from PyQt6.QtCore import Qt, QDate
from PyQt6.QtGui import QColor, QCursor, QFont

import matplotlib
matplotlib.use("QtAgg")
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.pyplot as plt
import math

from controllers.report_controller import (
    controller_get_report,
    controller_export_csv,
    controller_export_excel,
    controller_export_pdf,
)
from utils.helpers import format_currency, format_date


class ChartCanvas(FigureCanvas):
    def __init__(self, width=4, height=2.4, dpi=90):
        self.fig = Figure(figsize=(width, height), dpi=dpi, facecolor="#FFFFFF")
        super().__init__(self.fig)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setContentsMargins(0, 0, 0, 0)


class ReportView(QWidget):
    def __init__(self, user_id=None):
        super().__init__()
        self.user_id = user_id
        self._all_audit = []
        self._apply_styles()
        self._build_ui()
        self._load_report()

    # ── STYLES ────────────────────────────────────────────────
    def _apply_styles(self):
        self.setStyleSheet("""
            QWidget { background-color: #F3F4F8; font-size: 13px; }

            QFrame#SummaryCard, QFrame#BreakdownCard,
            QFrame#AuditCard,  QFrame#ChartCard,
            QFrame#StatCard {
                background-color: #FFFFFF;
                border-radius: 10px;
            }
            QFrame#StatCardAlert {
                background-color: #FEF2F2;
                border-radius: 10px;
                border: 1px solid #FECACA;
            }
            QFrame#StatCardWarn {
                background-color: #FFFBEB;
                border-radius: 10px;
                border: 1px solid #FDE68A;
            }
            QFrame#FilterBar {
                background-color: #FFFFFF;
                border-radius: 8px;
            }

            QLabel#PageTitle {
                font-size: 18px;
                font-weight: 700;
                color: #1A1A2E;
            }
            QLabel#PageSubtitle {
                font-size: 12px;
                color: #6B7280;
            }
            QLabel#SectionTitle {
                font-size: 13px;
                font-weight: 600;
                color: #374151;
            }
            QLabel#StatKey      { font-size: 11px; color: #6B7280; }
            QLabel#StatKeyAlert { font-size: 11px; color: #DC2626; }
            QLabel#StatKeyWarn  { font-size: 11px; color: #D97706; }
            QLabel#StatVal      { font-size: 12px; font-weight: 600; color: #1F2937; }
            QLabel#StatValBig   { font-size: 20px; font-weight: 700; color: #4F46E5; }
            QLabel#StatValAlert { font-size: 20px; font-weight: 700; color: #EF4444; }
            QLabel#StatValWarn  { font-size: 20px; font-weight: 700; color: #F59E0B; }
            QLabel#CatLabel     { font-size: 12px; color: #374151; }
            QLabel#CatCount     {
                font-size: 12px; font-weight: 600;
                color: #4F46E5; min-width: 28px;
            }

            QPushButton#BtnExport {
                background-color: #EEF2FF; color: #1F2937;
                border: 1.5px solid #4F46E5; border-radius: 6px;
                font-size: 11px; font-weight: 600;
                padding: 4px 10px;
            }

            QPushButton#BtnExportGreen {
                background-color: #ECFDF5; color: #1F2937;
                border: 1.5px solid #059669; border-radius: 6px;
                font-size: 11px; font-weight: 600;
                padding: 4px 10px;
            }

            QPushButton#BtnExportRed {
                background-color: #FEF2F2; color: #1F2937;
                border: 1.5px solid #DC2626; border-radius: 6px;
                font-size: 11px; font-weight: 600;
                padding: 4px 10px;
            }

            QPushButton#BtnRefresh {
                background-color: #FFFFFF; color: #374151;
                border: 1px solid #E5E7EB; border-radius: 6px;
                font-size: 11px; padding: 4px 10px;
            }
            QPushButton#BtnRefresh:hover { background-color: #F3F4F6; }

            QPushButton#BtnClearFilter {
                background-color: #FFFFFF; color: #6B7280;
                border: 1px solid #E5E7EB; border-radius: 6px;
                font-size: 12px; padding: 5px 10px; min-height: 30px;
            }
            QPushButton#BtnClearFilter:hover { background-color: #F3F4F6; }

            QProgressBar {
                border: none; border-radius: 3px;
                background: #F3F4F6; height: 6px; text-align: right;
            }
            QProgressBar::chunk { background: #4F46E5; border-radius: 3px; }

            QTableWidget {
                background: #FFFFFF; border: none;
                font-size: 12px; gridline-color: #F3F4F6;
            }
            QTableWidget::item { padding: 8px 14px; color: #374151; }
            QTableWidget::item:selected {
                background-color: transparent; color: #374151;
            }
            QTableWidget::item:hover { background-color: transparent; }
            QHeaderView::section {
                background-color: #F9FAFB; color: #6B7280;
                font-size: 11px; font-weight: 600;
                padding: 7px 10px; border: none;
                border-bottom: 1px solid #E5E7EB;
            }

            QLineEdit#SearchInput {
                border: 1px solid #E5E7EB;
                border-radius: 6px;
                padding: 5px 10px;
                font-size: 12px;
                color: #1F2937;
                background: #FFFFFF;
                min-height: 30px;
            }
            QLineEdit#SearchInput:focus { border-color: #4F46E5; }

            QComboBox#FilterCombo {
                border: 1px solid #E5E7EB;
                border-radius: 6px;
                padding: 4px 8px;
                font-size: 12px;
                color: #111827;
                background: #FFFFFF;
                min-height: 30px;
                min-width: 110px;
            }
            QComboBox#FilterCombo:focus { border-color: #4F46E5; }
            QComboBox#FilterCombo::drop-down { border: none; }

            QDateEdit#DateInput {
                border: 1px solid #E5E7EB;
                border-radius: 6px;
                padding: 4px 8px;
                font-size: 12px;
                color: #111827;
                background: #FFFFFF;
                min-height: 30px;
            }
            QDateEdit#DateInput:focus { border-color: #4F46E5; }
            QDateEdit#DateInput::drop-down { border: none; }

            /* Calendar black text */
            QCalendarWidget QAbstractItemView {
                color: #000000;
                background: #FFFFFF;
                selection-background-color: #4F46E5;
                selection-color: #FFFFFF;
            }
            QCalendarWidget QAbstractItemView:disabled { color: #9CA3AF; }
            QCalendarWidget QToolButton { color: #000000; font-weight: 600; }
            QCalendarWidget QSpinBox { color: #000000; }
            QCalendarWidget QWidget#qt_calendar_navigationbar { background: #F3F4F8; }

            /* Combo dropdown black text */
            QComboBox QAbstractItemView {
                color: #000000;
                background: #FFFFFF;
                selection-background-color: #E5E7EB;
                selection-color: #000000;
            }
            QListView { color: #000000; background: #FFFFFF; }

            QScrollArea { border: none; }
            QScrollBar:vertical {
                width: 6px; background: transparent;
            }
            QScrollBar::handle:vertical {
                background: #D1D5DB; border-radius: 3px; min-height: 20px;
            }
        """)

    # ── UI BUILD ──────────────────────────────────────────────
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Header bar (fixed, not scrollable) ───────────────
        header_bar = QWidget()
        header_bar.setStyleSheet("background:#FFFFFF; border-bottom:1px solid #E5E7EB;")
        header_bar.setFixedHeight(80)
        hb_layout = QHBoxLayout(header_bar)
        hb_layout.setContentsMargins(20, 12, 20, 12)
        hb_layout.setSpacing(8)

        title_col = QVBoxLayout()
        title_col.setSpacing(1)
        title = QLabel("Generate Report")
        title.setObjectName("PageTitle")
        subtitle = QLabel("Overview of inventory, activity, and stock health")
        subtitle.setObjectName("PageSubtitle")
        title_col.addWidget(title)
        title_col.addWidget(subtitle)

        btn_refresh = QPushButton("⟳ Refresh")
        btn_refresh.setObjectName("BtnRefresh")
        btn_refresh.setFixedSize(90, 28)
        btn_refresh.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_refresh.clicked.connect(self._load_report)

        btn_csv = QPushButton("↓ CSV")
        btn_csv.setObjectName("BtnExport")
        btn_csv.setFixedSize(70, 28)
        btn_csv.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_csv.clicked.connect(self._handle_export)

        btn_xls = QPushButton("↓ Excel")
        btn_xls.setObjectName("BtnExportGreen")
        btn_xls.setFixedSize(75, 28)
        btn_xls.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_xls.clicked.connect(self._handle_export_excel)

        btn_pdf = QPushButton("↓ PDF")
        btn_pdf.setObjectName("BtnExportRed")
        btn_pdf.setFixedSize(70, 28)
        btn_pdf.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_pdf.clicked.connect(self._handle_export_pdf)

        hb_layout.addLayout(title_col)
        hb_layout.addStretch()
        hb_layout.addWidget(btn_refresh)
        hb_layout.addWidget(btn_csv)
        hb_layout.addWidget(btn_xls)
        hb_layout.addWidget(btn_pdf)
        root.addWidget(header_bar)

        # ── Scrollable body ───────────────────────────────────
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        # ── Stat cards ────────────────────────────────────────
        stat_row = QHBoxLayout()
        stat_row.setSpacing(8)
        self._stat_cards = {}
        card_defs = [
            ("total",           "Total Medicines",  "StatCard",      "StatValBig",   "StatKey"),
            ("inventory_value", "Inventory Value",  "StatCard",      "StatValBig",   "StatKey"),
            ("expired",         "Expired",          "StatCardAlert", "StatValAlert", "StatKeyAlert"),
            ("expiring_soon",   "Expiring Soon",    "StatCardWarn",  "StatValWarn",  "StatKeyWarn"),
            ("low_stock",       "Low Stock",        "StatCardWarn",  "StatValWarn",  "StatKeyWarn"),
        ]
        for key, label, card_obj, val_obj, key_obj in card_defs:
            card = QFrame()
            card.setObjectName(card_obj)
            card.setFixedHeight(76)
            c_layout = QVBoxLayout(card)
            c_layout.setContentsMargins(14, 10, 14, 10)
            c_layout.setSpacing(4)
            k_lbl = QLabel(label)
            k_lbl.setObjectName(key_obj)
            v_lbl = QLabel("—")
            v_lbl.setObjectName(val_obj)
            c_layout.addWidget(k_lbl)
            c_layout.addWidget(v_lbl)
            self._stat_cards[key] = v_lbl
            stat_row.addWidget(card, stretch=1)
        layout.addLayout(stat_row)

        # ── Filter bar ────────────────────────────────────────
        filter_bar = QFrame()
        filter_bar.setObjectName("FilterBar")
        filter_bar.setFixedHeight(62)
        filter_layout = QHBoxLayout(filter_bar)
        filter_layout.setContentsMargins(16, 0, 16, 0)
        filter_layout.setSpacing(6)

        filter_lbl = QLabel("Filter:")
        filter_lbl.setObjectName("StatKey")

        self.search_input = QLineEdit()
        self.search_input.setObjectName("SearchInput")
        self.search_input.setPlaceholderText("Search user or medicine…")
        self.search_input.textChanged.connect(self._apply_audit_filter)

        self.action_combo = QComboBox()
        self.action_combo.setObjectName("FilterCombo")
        self.action_combo.addItems(["All Actions", "Add", "Update", "Delete"])
        self.action_combo.view().setStyleSheet("color: #000000; background: #FFFFFF;")
        self.action_combo.setFixedWidth(110)
        self.action_combo.currentTextChanged.connect(self._apply_audit_filter)

        date_from_lbl = QLabel("From:")
        date_from_lbl.setObjectName("StatKey")
        self.date_from = QDateEdit()
        self.date_from.setObjectName("DateInput")
        self.date_from.setDate(QDate.currentDate().addMonths(-1))
        self.date_from.setCalendarPopup(True)
        self.date_from.setDisplayFormat("MM/dd/yy")
        self.date_from.setFixedWidth(90)

        date_to_lbl = QLabel("To:")
        date_to_lbl.setObjectName("StatKey")
        self.date_to = QDateEdit()
        self.date_to.setObjectName("DateInput")
        self.date_to.setDate(QDate.currentDate())
        self.date_to.setCalendarPopup(True)
        self.date_to.setDisplayFormat("MM/dd/yy")
        self.date_to.setFixedWidth(90)

        self.rows_combo = QComboBox()
        self.rows_combo.setObjectName("FilterCombo")
        self.rows_combo.addItems(["Show 25", "Show 50", "Show 100"])
        self.rows_combo.view().setStyleSheet("color: #000000; background: #FFFFFF;")
        self.rows_combo.setMaximumWidth(100)
        self.rows_combo.currentTextChanged.connect(self._apply_audit_filter)

        btn_clear = QPushButton("Clear")
        btn_clear.setObjectName("BtnClearFilter")
        btn_clear.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_clear.clicked.connect(self._clear_filters)

        filter_layout.addWidget(filter_lbl)
        filter_layout.addWidget(self.search_input, stretch=1)
        filter_layout.addWidget(self.action_combo)
        filter_layout.addWidget(date_from_lbl)
        filter_layout.addWidget(self.date_from)
        filter_layout.addWidget(date_to_lbl)
        filter_layout.addWidget(self.date_to)
        filter_layout.addWidget(self.rows_combo)
        filter_layout.addWidget(btn_clear)
        layout.addWidget(filter_bar)

        # ── Charts + Breakdown row ────────────────────────────
        mid_row = QHBoxLayout()
        mid_row.setSpacing(10)

        # Pie chart
        pie_card = QFrame()
        pie_card.setObjectName("ChartCard")
        pie_layout = QVBoxLayout(pie_card)
        pie_layout.setContentsMargins(14, 10, 14, 10)
        pie_layout.setSpacing(6)
        pie_title = QLabel("Medicines by Category")
        pie_title.setObjectName("SectionTitle")
        pie_layout.addWidget(pie_title)
        self._category_canvas = ChartCanvas(width=4, height=2.6)
        pie_layout.addWidget(self._category_canvas)
        mid_row.addWidget(pie_card, stretch=5)

        # Bar chart
        bar_card = QFrame()
        bar_card.setObjectName("ChartCard")
        bar_layout = QVBoxLayout(bar_card)
        bar_layout.setContentsMargins(14, 10, 14, 10)
        bar_layout.setSpacing(6)
        bar_title = QLabel("Stock Status Overview")
        bar_title.setObjectName("SectionTitle")
        bar_layout.addWidget(bar_title)
        self._status_canvas = ChartCanvas(width=3.5, height=2.6)
        bar_layout.addWidget(self._status_canvas)
        mid_row.addWidget(bar_card, stretch=4)

        # Category breakdown
        breakdown_card = QFrame()
        breakdown_card.setObjectName("BreakdownCard")
        self._breakdown_layout = QVBoxLayout(breakdown_card)
        self._breakdown_layout.setContentsMargins(14, 10, 14, 10)
        self._breakdown_layout.setSpacing(8)
        b_title = QLabel("Category Breakdown")
        b_title.setObjectName("SectionTitle")
        self._breakdown_layout.addWidget(b_title)
        self._breakdown_content_layout = QVBoxLayout()
        self._breakdown_content_layout.setSpacing(6)
        self._breakdown_layout.addLayout(self._breakdown_content_layout)
        self._breakdown_layout.addStretch()
        mid_row.addWidget(breakdown_card, stretch=3)

        layout.addLayout(mid_row)

        # ── Audit log ─────────────────────────────────────────
        audit_card = QFrame()
        audit_card.setObjectName("AuditCard")
        audit_layout = QVBoxLayout(audit_card)
        audit_layout.setContentsMargins(0, 0, 0, 12)
        audit_layout.setSpacing(0)

        audit_header = QHBoxLayout()
        audit_header.setContentsMargins(16, 14, 16, 10)
        a_title = QLabel("Recent Activity")
        a_title.setObjectName("SectionTitle")
        self.audit_count_lbl = QLabel("")
        self.audit_count_lbl.setObjectName("StatKey")
        audit_header.addWidget(a_title)
        audit_header.addStretch()
        audit_header.addWidget(self.audit_count_lbl)
        audit_layout.addLayout(audit_header)

        self.audit_table = QTableWidget()
        self.audit_table.setColumnCount(5)
        self.audit_table.setHorizontalHeaderLabels(["ID", "User", "Action", "Medicine", "When"])
        self.audit_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.audit_table.verticalHeader().setVisible(False)
        self.audit_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.audit_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.audit_table.setAlternatingRowColors(True)
        self.audit_table.setStyleSheet(
            "QTableWidget{alternate-background-color:#F9FAFB;}"
        )
        self.audit_table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.audit_table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        audit_layout.addWidget(self.audit_table)

        layout.addWidget(audit_card, stretch=1)

        scroll.setWidget(content)
        root.addWidget(scroll)

    # ── LOAD REPORT ───────────────────────────────────────────
    def _load_report(self):
        try:
            data = controller_get_report()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Could not load report:\n{e}")
            return

        stats     = data["stats"]
        breakdown = data.get("breakdown", [])
        audit     = data.get("audit_log", [])

        self._all_audit = audit
        self._populate_stat_cards(stats)
        self._populate_breakdown(breakdown)
        self._apply_audit_filter()
        self._draw_category_pie(breakdown)
        self._draw_status_bar(stats)

    # ── STAT CARDS ────────────────────────────────────────────
    def _populate_stat_cards(self, s):
        self._stat_cards["total"].setText(str(s.get("total", 0)))
        self._stat_cards["inventory_value"].setText(format_currency(s.get("inventory_value", 0)))
        self._stat_cards["expired"].setText(str(s.get("expired", 0)))
        self._stat_cards["expiring_soon"].setText(str(s.get("expiring_soon", 0)))
        self._stat_cards["low_stock"].setText(str(s.get("low_stock", 0)))

    # ── BREAKDOWN ─────────────────────────────────────────────
    def _populate_breakdown(self, breakdown):
        while self._breakdown_content_layout.count():
            item = self._breakdown_content_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not breakdown:
            lbl = QLabel("No category data available.")
            lbl.setObjectName("StatKey")
            self._breakdown_content_layout.addWidget(lbl)
            return

        max_count = max((r["count"] for r in breakdown), default=1)
        for row in breakdown:
            row_widget = QWidget()
            row_layout = QVBoxLayout(row_widget)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(3)

            label_row = QHBoxLayout()
            cat_lbl = QLabel(str(row["category"])[:24])
            cat_lbl.setObjectName("CatLabel")
            count_lbl = QLabel(str(row["count"]))
            count_lbl.setObjectName("CatCount")
            count_lbl.setAlignment(Qt.AlignmentFlag.AlignRight)
            label_row.addWidget(cat_lbl)
            label_row.addStretch()
            label_row.addWidget(count_lbl)

            bar = QProgressBar()
            bar.setRange(0, max_count)
            bar.setValue(row["count"])
            bar.setTextVisible(False)
            bar.setFixedHeight(6)

            row_layout.addLayout(label_row)
            row_layout.addWidget(bar)
            self._breakdown_content_layout.addWidget(row_widget)

    # ── AUDIT FILTER (client-side) ────────────────────────────
    def _apply_audit_filter(self):
        search = self.search_input.text().strip().lower()
        action_filter = self.action_combo.currentText()
        limit_map = {"Show 25": 25, "Show 50": 50, "Show 100": 100}
        limit = limit_map.get(self.rows_combo.currentText(), 25)

        filtered = []
        for log in self._all_audit:
            action = str(log.get("action", "")).lower()
            user   = str(log.get("username", "")).lower()
            med    = str(log.get("medicine_name", "")).lower()

            if action_filter != "All Actions" and action != action_filter.lower():
                continue
            if search and search not in user and search not in med:
                continue
            filtered.append(log)

        self._populate_audit(filtered[:limit])

    def _clear_filters(self):
        self.search_input.clear()
        self.action_combo.setCurrentIndex(0)
        self.rows_combo.setCurrentIndex(0)
        self.date_from.setDate(QDate.currentDate().addMonths(-1))
        self.date_to.setDate(QDate.currentDate())
        self._apply_audit_filter()

    # ── AUDIT TABLE ───────────────────────────────────────────
    def _populate_audit(self, audit):
        self.audit_table.setRowCount(0)
        self.audit_count_lbl.setText(f"Showing {len(audit)} entries")

        if not audit:
            self.audit_table.setRowCount(1)
            item = QTableWidgetItem("No activity matches the current filter.")
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setForeground(QColor("#9CA3AF"))
            self.audit_table.setItem(0, 0, item)
            self.audit_table.setSpan(0, 0, 1, 5)
            return

        self.audit_table.setSpan(0, 0, 1, 1)
        ACTION_COLORS = {
            "add":    {"text": "#166534", "bg": "#DCFCE7"},
            "update": {"text": "#1E40AF", "bg": "#DBEAFE"},
            "delete": {"text": "#991B1B", "bg": "#FEE2E2"},
        }
        for i, log in enumerate(audit):
            self.audit_table.insertRow(i)
            self.audit_table.setItem(i, 0, QTableWidgetItem(str(log["id"])))
            self.audit_table.setItem(i, 1, QTableWidgetItem(str(log.get("username", ""))))

            action_str = str(log.get("action", "")).lower()
            action_item = QTableWidgetItem(action_str.capitalize())
            action_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            colors = ACTION_COLORS.get(action_str, {"text": "#374151", "bg": "#F3F4F6"})
            action_item.setForeground(QColor(colors["text"]))
            action_item.setBackground(QColor(colors["bg"]))
            self.audit_table.setItem(i, 2, action_item)

            self.audit_table.setItem(i, 3, QTableWidgetItem(str(log.get("medicine_name", ""))))
            self.audit_table.setItem(i, 4, QTableWidgetItem(format_date(log.get("performed_at"))))
            self.audit_table.setRowHeight(i, 46)

    # ── CHARTS ────────────────────────────────────────────────
    def _draw_category_pie(self, breakdown):
        fig = self._category_canvas.fig
        fig.clear()
        ax = fig.add_subplot(111)
        ax.set_facecolor("#FFFFFF")
        fig.patch.set_facecolor("#FFFFFF")

        if not breakdown:
            ax.text(0.5, 0.5, "No data", ha="center", va="center",
                    color="#9CA3AF", fontsize=11, transform=ax.transAxes)
            ax.axis("off")
            self._category_canvas.draw()
            return

        rows = sorted(breakdown, key=lambda r: r.get("count", 0) or 0, reverse=True)[:8]
        cleaned = []
        for row in rows:
            try:
                value = float(row.get("count", 0))
            except (TypeError, ValueError):
                continue
            if not math.isfinite(value) or value <= 0:
                continue
            cleaned.append((str(row.get("category", "Unknown"))[:16], value))

        if not cleaned:
            ax.text(0.5, 0.5, "No data", ha="center", va="center",
                    color="#9CA3AF", fontsize=11, transform=ax.transAxes)
            ax.axis("off")
            self._category_canvas.draw()
            return

        labels, values = zip(*cleaned)
        colors = ["#4F46E5", "#6366F1", "#818CF8", "#A5B4FC",
                  "#C7D2FE", "#E0E7FF", "#F3F4F8", "#CBD5E1"][:len(values)]

        wedges, _, autotexts = ax.pie(
            values, labels=None, colors=colors, autopct="%1.0f%%",
            startangle=90, pctdistance=0.72,
            wedgeprops={"edgecolor": "white", "linewidth": 1.2}
        )
        for at in autotexts:
            at.set_fontsize(8)
            at.set_color("#1F2937")
            at.set_fontweight("bold")

        ax.legend(wedges, labels, loc="center left", bbox_to_anchor=(1.0, 0.5),
                  fontsize=8, frameon=False, labelcolor="#374151")
        ax.axis("equal")
        fig.tight_layout(pad=0.5)
        self._category_canvas.draw()

    def _draw_status_bar(self, stats):
        fig = self._status_canvas.fig
        fig.clear()
        ax = fig.add_subplot(111)
        ax.set_facecolor("#FFFFFF")
        fig.patch.set_facecolor("#FFFFFF")

        total    = stats.get("total", 0)
        expired  = stats.get("expired", 0)
        expiring = stats.get("expiring_soon", 0)
        low      = stats.get("low_stock", 0)
        normal   = max(total - expired - expiring - low, 0)

        values     = [normal, expiring, expired, low]
        labels     = ["Normal", "Expiring", "Expired", "Low Stock"]
        bar_colors = ["#4F46E5", "#F59E0B", "#EF4444", "#F97316"]

        if sum(values) == 0:
            ax.text(0.5, 0.5, "No data", ha="center", va="center",
                    color="#9CA3AF", fontsize=11, transform=ax.transAxes)
            ax.axis("off")
            self._status_canvas.draw()
            return

        bars = ax.bar(labels, values, color=bar_colors, width=0.5, zorder=3)
        max_val = max(values) if values else 1
        for bar, val in zip(bars, values):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + max_val * 0.03,
                str(val), ha="center", va="bottom",
                fontsize=8, color="#1F2937", fontweight="600"
            )

        ax.set_ylim(0, max_val * 1.3 if max_val else 1)
        ax.tick_params(colors="#6B7280", labelsize=9)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#E5E7EB")
        ax.spines["bottom"].set_color("#E5E7EB")
        ax.grid(axis="y", color="#E5E7EB", linestyle="--", linewidth=0.7, alpha=0.8, zorder=0)
        fig.tight_layout(pad=0.5)
        self._status_canvas.draw()

    # ── EXPORT ────────────────────────────────────────────────
    def _handle_export(self):
        filepath, _ = QFileDialog.getSaveFileName(
            self, "Export Inventory to CSV", "inventory_export.csv", "CSV Files (*.csv)")
        if not filepath:
            return
        try:
            result = controller_export_csv(filepath)
            if result:
                QMessageBox.information(self, "Export Successful", f"File saved to:\n{result}")
            else:
                msg = QMessageBox(self)
                msg.setIcon(QMessageBox.Icon.Warning)
                msg.setWindowTitle("Export Warning")
                msg.setText("<span style='color:#000000;'>Export completed but no data was written.</span>")
                msg.exec()
        except Exception as e:
            QMessageBox.critical(self, "Export Failed", str(e))

    def _handle_export_excel(self):
        filepath, _ = QFileDialog.getSaveFileName(
            self, "Export Inventory to Excel", "inventory_export.xls", "Excel Files (*.xls)")
        if not filepath:
            return
        try:
            result = controller_export_excel(filepath)
            if result:
                QMessageBox.information(self, "Export Successful", f"File saved to:\n{result}")
            else:
                msg = QMessageBox(self)
                msg.setIcon(QMessageBox.Icon.Warning)
                msg.setWindowTitle("Export Warning")
                msg.setText("<span style='color:#000000;'>Export completed but no data was written.</span>")
                msg.exec()
        except Exception as e:
            QMessageBox.critical(self, "Export Failed", str(e))

    def _handle_export_pdf(self):
        filepath, _ = QFileDialog.getSaveFileName(
            self, "Export Inventory to PDF", "inventory_export.pdf", "PDF Files (*.pdf)")
        if not filepath:
            return
        try:
            result = controller_export_pdf(filepath)
            if result:
                QMessageBox.information(self, "Export Successful", f"File saved to:\n{result}")
            else:
                msg = QMessageBox(self)
                msg.setIcon(QMessageBox.Icon.Warning)
                msg.setWindowTitle("Export Warning")
                msg.setText("<span style='color:#000000;'>Export completed but no data was written.</span>")
                msg.exec()
        except Exception as e:
            QMessageBox.critical(self, "Export Failed", str(e))


if __name__ == "__main__":
    import sys
    from PyQt6.QtWidgets import QApplication
    app = QApplication(sys.argv)
    win = ReportView(user_id=1)
    win.setWindowTitle("Generate Report")
    win.resize(1280, 800)
    win.show()
    sys.exit(app.exec())