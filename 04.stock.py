import sys
import os
import json
import datetime
import urllib.request
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame, QTableWidget, QTableWidgetItem,
    QHeaderView, QDoubleSpinBox, QSizePolicy
)
from PyQt6.QtCore import Qt, QTimer, QThread, pyqtSignal, QPointF
from PyQt6.QtGui import (
    QFont, QPainter, QPen, QColor, QBrush, QLinearGradient,
    QPainterPath, QMouseEvent
)

CONFIG_FILE = os.path.join(os.path.dirname(__file__), "stock_config.json")

class FetchStockThread(QThread):
    """테슬라(TSLA) 주가 및 실시간 원/달러 환율 비동기 수신 스레드"""
    data_fetched = pyqtSignal(dict)
    fetch_failed = pyqtSignal(str)

    def run(self):
        try:
            # 1. TSLA 주가 데이터 수신
            stock_url = 'https://query2.finance.yahoo.com/v8/finance/chart/TSLA?interval=1m&range=1d'
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            req_stock = urllib.request.Request(stock_url, headers=headers)
            res_stock = urllib.request.urlopen(req_stock, timeout=5)
            stock_data = json.loads(res_stock.read().decode('utf-8'))
            
            result = stock_data['chart']['result'][0]
            meta = result['meta']
            timestamps = result.get('timestamp', [])
            quote_close = result['indicators']['quote'][0].get('close', [])

            minute_data = []
            for ts, price in zip(timestamps, quote_close):
                if ts is not None and price is not None:
                    time_str = datetime.datetime.fromtimestamp(ts).strftime("%H:%M")
                    minute_data.append((time_str, round(price, 2)))

            current_price = meta.get('regularMarketPrice')
            if current_price is None and minute_data:
                current_price = minute_data[-1][1]

            prev_close = meta.get('previousClose', current_price)
            day_high = meta.get('regularMarketDayHigh', current_price)
            day_low = meta.get('regularMarketDayLow', current_price)

            # 2. 실시간 USD/KRW 환율 수신
            usd_krw_rate = 1475.0  # 기본값
            try:
                rate_url = 'https://open.er-api.com/v6/latest/USD'
                req_rate = urllib.request.urlopen(rate_url, timeout=3)
                rate_data = json.loads(req_rate.read().decode('utf-8'))
                usd_krw_rate = rate_data.get('rates', {}).get('KRW', 1475.0)
            except Exception:
                pass

            payload = {
                "symbol": "TSLA",
                "name": "Tesla, Inc.",
                "current_price": current_price,
                "prev_close": prev_close,
                "day_high": day_high,
                "day_low": day_low,
                "usd_krw_rate": usd_krw_rate,
                "minute_data": minute_data,
                "timestamp": datetime.datetime.now().strftime("%H:%M:%S")
            }
            self.data_fetched.emit(payload)
        except Exception as e:
            self.fetch_failed.emit(str(e))

class StockChartWidget(QWidget):
    """1분 단위 주가 등락 그래프 (QPainter 커스텀 렌더링 위젯)"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.minute_data = []
        self.hover_index = -1
        self.setMouseTracking(True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumHeight(220)

    def set_data(self, minute_data):
        self.minute_data = minute_data
        self.update()

    def mouseMoveEvent(self, event: QMouseEvent):
        if not self.minute_data:
            return
        x = event.position().x()
        w = self.width() - 80
        padding_left = 50
        
        if padding_left <= x <= padding_left + w and len(self.minute_data) > 1:
            ratio = (x - padding_left) / w
            idx = int(ratio * (len(self.minute_data) - 1))
            self.hover_index = max(0, min(idx, len(self.minute_data) - 1))
        else:
            self.hover_index = -1
        self.update()

    def leaveEvent(self, event):
        self.hover_index = -1
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        if h < 150:
            padding_top = 10
            padding_bottom = 20
            padding_left = 40
            padding_right = 15
        else:
            padding_top = 25
            padding_bottom = 35
            padding_left = 55
            padding_right = 25

        graph_w = w - padding_left - padding_right
        graph_h = h - padding_top - padding_bottom

        painter.fillRect(0, 0, w, h, QColor("#131722"))

        if not self.minute_data or len(self.minute_data) < 2:
            painter.setPen(QColor("#787b86"))
            painter.setFont(QFont("Malgun Gothic", 11))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "📊 1분 단위 실시간 주가 데이터 로딩 중...")
            return

        prices = [p[1] for p in self.minute_data]
        min_p = min(prices)
        max_p = max(prices)
        if min_p == max_p:
            max_p += 1.0
            min_p -= 1.0

        p_range = max_p - min_p

        is_up = prices[-1] >= prices[0]
        line_color = QColor("#089981") if is_up else QColor("#f23645")
        fill_color_top = QColor(8, 153, 129, 70) if is_up else QColor(242, 54, 69, 70)
        fill_color_bottom = QColor(8, 153, 129, 0) if is_up else QColor(242, 54, 69, 0)

        # 수평 그리드선
        painter.setPen(QPen(QColor("#2a2e39"), 1, Qt.PenStyle.DashLine))
        painter.setFont(QFont("Malgun Gothic", 9))

        for i in range(4):
            y = padding_top + (graph_h / 3) * i
            painter.drawLine(int(padding_left), int(y), int(w - padding_right), int(y))

            price_val = max_p - (p_range / 3) * i
            painter.setPen(QColor("#787b86"))
            painter.drawText(5, int(y + 4), f"${price_val:.2f}")
            painter.setPen(QPen(QColor("#2a2e39"), 1, Qt.PenStyle.DashLine))

        points = []
        n = len(prices)
        for i, price in enumerate(prices):
            x = padding_left + (i / (n - 1)) * graph_w
            y = padding_top + (1.0 - (price - min_p) / p_range) * graph_h
            points.append(QPointF(x, y))

        path_fill = QPainterPath()
        path_fill.moveTo(points[0].x(), padding_top + graph_h)
        for pt in points:
            path_fill.lineTo(pt)
        path_fill.lineTo(points[-1].x(), padding_top + graph_h)
        path_fill.closeSubpath()

        gradient = QLinearGradient(0, padding_top, 0, padding_top + graph_h)
        gradient.setColorAt(0.0, fill_color_top)
        gradient.setColorAt(1.0, fill_color_bottom)
        painter.fillPath(path_fill, QBrush(gradient))

        path_line = QPainterPath()
        path_line.moveTo(points[0])
        for pt in points[1:]:
            path_line.lineTo(pt)

        painter.setPen(QPen(line_color, 2.2))
        painter.drawPath(path_line)

        painter.setFont(QFont("Malgun Gothic", 9))
        painter.setPen(QColor("#787b86"))
        
        step = max(1, n // 5)
        for i in range(0, n, step):
            time_str = self.minute_data[i][0]
            x_pos = points[i].x()
            painter.drawText(int(x_pos - 20), int(h - 10), time_str)

        if 0 <= self.hover_index < n:
            hp = points[self.hover_index]
            htime, hprice = self.minute_data[self.hover_index]

            painter.setPen(QPen(QColor("#909090"), 1, Qt.PenStyle.DotLine))
            painter.drawLine(int(hp.x()), int(padding_top), int(hp.x()), int(padding_top + graph_h))
            painter.drawLine(int(padding_left), int(hp.y()), int(w - padding_right), int(hp.y()))

            painter.setBrush(QBrush(line_color))
            painter.setPen(QPen(QColor("#ffffff"), 2))
            painter.drawEllipse(hp, 5, 5)

            tooltip_text = f" ⏱️ {htime}  |  💵 ${hprice:.2f} "
            painter.setFont(QFont("Malgun Gothic", 10, QFont.Weight.Bold))
            
            box_w = 160
            box_h = 28
            box_x = min(max(hp.x() - box_w / 2, padding_left), w - padding_right - box_w)
            box_y = max(padding_top + 5, hp.y() - 35)

            painter.setBrush(QBrush(QColor("#2a2e39")))
            painter.setPen(QPen(QColor("#4c6ef5"), 1))
            painter.drawRoundedRect(int(box_x), int(box_y), box_w, box_h, 6, 6)

            painter.setPen(QColor("#ffffff"))
            painter.drawText(int(box_x), int(box_y), box_w, box_h, Qt.AlignmentFlag.AlignCenter, tooltip_text)

class TeslaStockApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.current_price = 0.0
        self.usd_krw_rate = 1475.0
        self.is_mini_mode = False

        self.initUI()

        # 설정 자동 로드 (기억해둔 보유주식수 불러오기)
        self.load_settings()

        # 5초마다 실시간 주가/환율 갱신 타이머
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh_stock_data)
        self.timer.start(5000)

        # 최초 1회 수신
        self.refresh_stock_data()

    def initUI(self):
        self.setWindowTitle("⚡ TESLA (TSLA) 실시간 주가 & 자산 평가 - Always on Top")
        self.resize(760, 800)
        self.setMinimumSize(600, 650)

        # 항상 창 최상단 고정 (Always on Top)
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)

        self.setStyleSheet("""
            QMainWindow {
                background-color: #131722;
            }
            QLabel {
                font-family: 'Malgun Gothic', 'Segoe UI', sans-serif;
                color: #d1d4dc;
            }
            QFrame#card {
                background-color: #1e222d;
                border-radius: 12px;
                border: 1px solid #2a2e39;
            }
            QDoubleSpinBox {
                background-color: #2a2e39;
                color: #30d158;
                border: 1px solid #3a3a3c;
                border-radius: 8px;
                padding: 6px 12px;
                font-size: 16px;
                font-weight: bold;
            }
            QDoubleSpinBox:focus {
                border: 1px solid #0a84ff;
            }
            QTableWidget {
                background-color: #1e222d;
                color: #d1d4dc;
                border: 1px solid #2a2e39;
                border-radius: 10px;
                gridline-color: #2a2e39;
            }
            QHeaderView::section {
                background-color: #2a2e39;
                color: #909090;
                padding: 6px;
                font-weight: bold;
                border: none;
            }
            QPushButton#refresh_btn {
                background-color: #2962ff;
                color: white;
                font-weight: bold;
                font-size: 13px;
                border: none;
                border-radius: 10px;
                padding: 8px 16px;
            }
            QPushButton#refresh_btn:hover {
                background-color: #1e53e5;
            }
        """)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(18, 18, 18, 18)
        main_layout.setSpacing(12)

        # 1. 헤더 카드 (종목명, 주가, 등락률)
        header_card = QFrame()
        header_card.setObjectName("card")
        header_layout = QVBoxLayout(header_card)
        header_layout.setContentsMargins(16, 14, 16, 14)

        top_row = QHBoxLayout()
        self.title_symbol = QLabel("⚡ TESLA, INC. (TSLA)  📌 [최상단 고정]")
        self.title_symbol.setFont(QFont("Malgun Gothic", 14, QFont.Weight.Bold))
        self.title_symbol.setStyleSheet("color: #ffffff;")

        self.status_pulse = QLabel("🟢 실시간 연동 중")
        self.status_pulse.setFont(QFont("Malgun Gothic", 10))
        self.status_pulse.setStyleSheet("color: #089981; font-weight: bold;")

        self.btn_mini = QPushButton("🔍 미니 모드")
        self.btn_mini.setObjectName("refresh_btn")
        self.btn_mini.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_mini.clicked.connect(self.toggle_mini_mode)

        self.btn_refresh = QPushButton("🔄 실시간 갱신")
        self.btn_refresh.setObjectName("refresh_btn")
        self.btn_refresh.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_refresh.clicked.connect(self.refresh_stock_data)

        top_row.addWidget(self.title_symbol)
        top_row.addStretch()
        top_row.addWidget(self.status_pulse)
        top_row.addWidget(self.btn_mini)
        top_row.addWidget(self.btn_refresh)
        header_layout.addLayout(top_row)

        price_row = QHBoxLayout()
        self.lbl_price = QLabel("$0.00")
        self.lbl_price.setFont(QFont("Segoe UI", 34, QFont.Weight.Bold))
        self.lbl_price.setStyleSheet("color: #ffffff;")

        self.lbl_change = QLabel("+$0.00 (+0.00%)")
        self.lbl_change.setFont(QFont("Segoe UI", 15, QFont.Weight.Bold))
        self.lbl_change.setStyleSheet("""
            background-color: #2a2e39; color: #089981; border-radius: 8px; padding: 5px 10px;
        """)

        price_row.addWidget(self.lbl_price)
        price_row.addWidget(self.lbl_change)
        price_row.addStretch()
        header_layout.addLayout(price_row)

        self.stats_widget = QWidget()
        stats_layout = QHBoxLayout(self.stats_widget)
        stats_layout.setContentsMargins(0, 0, 0, 0)
        self.lbl_high = QLabel("당일 최고: -")
        self.lbl_low = QLabel("당일 최저: -")
        self.lbl_prev = QLabel("전일 종가: -")
        self.lbl_rate_info = QLabel("실시간 환율: -")

        for lbl in [self.lbl_high, self.lbl_low, self.lbl_prev, self.lbl_rate_info]:
            lbl.setFont(QFont("Malgun Gothic", 9))
            lbl.setStyleSheet("color: #787b86;")
            stats_layout.addWidget(lbl)
        
        header_layout.addWidget(self.stats_widget)
        main_layout.addWidget(header_card)

        # 2. 보유 주식 및 평가액 계산 카드 (신규 기능!)
        self.asset_card = QFrame()
        self.asset_card.setObjectName("card")
        self.asset_card.setStyleSheet("""
            QFrame#card {
                background-color: #1a2238;
                border: 1px solid #0a84ff;
                border-radius: 12px;
            }
        """)
        asset_layout = QHBoxLayout(self.asset_card)
        asset_layout.setContentsMargins(16, 12, 16, 12)

        # 보유 주식 수 입력창
        shares_layout = QVBoxLayout()
        lbl_spin_title = QLabel("💰 보유 주식 수 (주)")
        lbl_spin_title.setFont(QFont("Malgun Gothic", 10, QFont.Weight.Bold))
        lbl_spin_title.setStyleSheet("color: #0a84ff;")

        self.spin_shares = QDoubleSpinBox()
        self.spin_shares.setRange(0, 1000000)
        self.spin_shares.setDecimals(2)
        self.spin_shares.setValue(10.0)
        self.spin_shares.valueChanged.connect(self.on_shares_changed)

        shares_layout.addWidget(lbl_spin_title)
        shares_layout.addWidget(self.spin_shares)
        asset_layout.addLayout(shares_layout, stretch=2)

        # 달러 평가액 표시
        val_usd_layout = QVBoxLayout()
        lbl_usd_title = QLabel("💵 총 평가액 (USD)")
        lbl_usd_title.setFont(QFont("Malgun Gothic", 10))
        lbl_usd_title.setStyleSheet("color: #8e8e93;")

        self.lbl_val_usd = QLabel("$0.00")
        self.lbl_val_usd.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        self.lbl_val_usd.setStyleSheet("color: #ffffff;")

        val_usd_layout.addWidget(lbl_usd_title)
        val_usd_layout.addWidget(self.lbl_val_usd)
        asset_layout.addLayout(val_usd_layout, stretch=3)

        # 한화 평가액 표시
        val_krw_layout = QVBoxLayout()
        lbl_krw_title = QLabel("🇰🇷 총 평가액 (KRW)")
        lbl_krw_title.setFont(QFont("Malgun Gothic", 10))
        lbl_krw_title.setStyleSheet("color: #8e8e93;")

        self.lbl_val_krw = QLabel("₩0")
        self.lbl_val_krw.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        self.lbl_val_krw.setStyleSheet("color: #30d158;")

        val_krw_layout.addWidget(lbl_krw_title)
        val_krw_layout.addWidget(self.lbl_val_krw)
        asset_layout.addLayout(val_krw_layout, stretch=4)

        main_layout.addWidget(self.asset_card)

        # 3. 1분 단위 등락 그래프 위젯
        graph_card = QFrame()
        graph_card.setObjectName("card")
        graph_layout = QVBoxLayout(graph_card)
        graph_layout.setContentsMargins(12, 10, 12, 10)

        self.graph_title = QLabel("📈 1분 단위 실시간 주가 등락 차트")
        self.graph_title.setFont(QFont("Malgun Gothic", 10, QFont.Weight.Bold))
        self.graph_title.setStyleSheet("color: #ffffff;")
        graph_layout.addWidget(self.graph_title)

        self.chart_widget = StockChartWidget()
        graph_layout.addWidget(self.chart_widget)
        main_layout.addWidget(graph_card)

        # 4. 1분 단위 주가 히스토리 표
        self.table_card = QFrame()
        self.table_card.setObjectName("card")
        table_layout = QVBoxLayout(self.table_card)
        table_layout.setContentsMargins(12, 10, 12, 10)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["시간", "주가 ($)", "전일대비 등락 ($)", "등락률 (%)"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setMaximumHeight(120)
        table_layout.addWidget(self.table)

        main_layout.addWidget(self.table_card)

    def toggle_mini_mode(self):
        self.is_mini_mode = not self.is_mini_mode
        if self.is_mini_mode:
            # 미니 모드 전환: 주요 패널 숨기기 및 레이아웃 축소
            self.stats_widget.hide()
            self.asset_card.hide()
            self.table_card.hide()
            self.graph_title.hide()
            self.status_pulse.hide()
            self.btn_refresh.hide()

            self.title_symbol.setText("⚡ TSLA")
            self.lbl_price.setFont(QFont("Segoe UI", 22, QFont.Weight.Bold))
            self.lbl_change.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
            self.btn_mini.setText("🖥️ 일반 모드")

            self.chart_widget.setMinimumHeight(90)
            self.centralWidget().layout().setContentsMargins(6, 6, 6, 6)
            self.centralWidget().layout().setSpacing(6)

            self.setMinimumSize(220, 160)
            self.resize(360, 240)
        else:
            # 일반 모드 전환: 패널 복원
            self.stats_widget.show()
            self.asset_card.show()
            self.table_card.show()
            self.graph_title.show()
            self.status_pulse.show()
            self.btn_refresh.show()

            self.title_symbol.setText("⚡ TESLA, INC. (TSLA)  📌 [최상단 고정]")
            self.lbl_price.setFont(QFont("Segoe UI", 34, QFont.Weight.Bold))
            self.lbl_change.setFont(QFont("Segoe UI", 15, QFont.Weight.Bold))
            self.btn_mini.setText("🔍 미니 모드")

            self.chart_widget.setMinimumHeight(220)
            self.centralWidget().layout().setContentsMargins(18, 18, 18, 18)
            self.centralWidget().layout().setSpacing(12)

            self.setMinimumSize(600, 650)
            self.resize(760, 800)

    def load_settings(self):
        """저장된 설정 파일(stock_config.json)에서 보유 주식 수 복원"""
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    shares = data.get("shares_owned", 10.0)
                    self.spin_shares.setValue(float(shares))
            except Exception:
                pass

    def save_settings(self):
        """현재 보유 주식 수를 설정 파일(stock_config.json)에 자동 저장"""
        try:
            data = {"shares_owned": self.spin_shares.value()}
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def on_shares_changed(self, value):
        """주식 수가 변경되면 즉시 평가액 재계산 및 설정 저장"""
        self.recalculate_valuation()
        self.save_settings()

    def recalculate_valuation(self):
        """현재가 & 실시간 환율을 반영하여 총 달러/한화 평가액 계산"""
        shares = self.spin_shares.value()
        val_usd = shares * self.current_price
        val_krw = val_usd * self.usd_krw_rate

        self.lbl_val_usd.setText(f"${val_usd:,.2f}")
        self.lbl_val_krw.setText(f"₩{val_krw:,.0f}")

    def refresh_stock_data(self):
        self.status_pulse.setText("⏳ 수신 중...")
        self.thread = FetchStockThread()
        self.thread.data_fetched.connect(self.on_data_fetched)
        self.thread.fetch_failed.connect(self.on_fetch_failed)
        self.thread.start()

    def on_data_fetched(self, data):
        self.current_price = data["current_price"]
        self.usd_krw_rate = data["usd_krw_rate"]
        prev_close = data["prev_close"]
        diff = self.current_price - prev_close
        rate = (diff / prev_close) * 100 if prev_close else 0.0

        # 헤더 표시
        self.lbl_price.setText(f"${self.current_price:,.2f}")
        
        sign = "+" if diff >= 0 else ""
        color = "#089981" if diff >= 0 else "#f23645"
        bg_color = "rgba(8, 153, 129, 0.15)" if diff >= 0 else "rgba(242, 54, 69, 0.15)"

        self.lbl_change.setText(f"{sign}${diff:,.2f} ({sign}{rate:.2f}%)")
        self.lbl_change.setStyleSheet(f"""
            background-color: {bg_color}; color: {color}; border-radius: 8px; padding: 5px 10px; font-weight: bold;
        """)

        self.lbl_high.setText(f"당일 최고: ${data['day_high']:,.2f}")
        self.lbl_low.setText(f"당일 최저: ${data['day_low']:,.2f}")
        self.lbl_prev.setText(f"전일 종가: ${prev_close:,.2f}")
        self.lbl_rate_info.setText(f"실시간 환율: 1 USD = {self.usd_krw_rate:,.2f} KRW")
        self.status_pulse.setText("🟢 실시간 연동 중")

        # 총 자산 평가액 업데이트
        self.recalculate_valuation()

        # 차트 갱신
        minute_data = data["minute_data"]
        self.chart_widget.set_data(minute_data)

        # 테이블 갱신
        self.table.setRowCount(0)
        recent_data = list(reversed(minute_data[-12:]))
        for row_idx, (t_str, p_val) in enumerate(recent_data):
            p_diff = p_val - prev_close
            p_rate = (p_diff / prev_close) * 100 if prev_close else 0.0
            p_sign = "+" if p_diff >= 0 else ""
            p_color = QColor("#089981") if p_diff >= 0 else QColor("#f23645")

            self.table.insertRow(row_idx)
            
            item_time = QTableWidgetItem(t_str)
            item_price = QTableWidgetItem(f"${p_val:,.2f}")
            item_diff = QTableWidgetItem(f"{p_sign}${p_diff:,.2f}")
            item_rate = QTableWidgetItem(f"{p_sign}{p_rate:.2f}%")

            item_diff.setForeground(p_color)
            item_rate.setForeground(p_color)

            for col, item in enumerate([item_time, item_price, item_diff, item_rate]):
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(row_idx, col, item)

    def on_fetch_failed(self, error_msg):
        self.status_pulse.setText("⚠️ 네트워크 확인")

def main():
    app = QApplication(sys.argv)
    window = TeslaStockApp()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
