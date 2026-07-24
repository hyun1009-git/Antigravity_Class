import sys
import random
import datetime
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout,
    QLabel, QTextEdit, QPushButton, QProgressBar, QTableWidget,
    QTableWidgetItem, QHeaderView, QFrame, QMessageBox
)
from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtGui import QFont

class MealPickerApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.initUI()
        
    def initUI(self):
        self.setWindowTitle("오늘 밥 쏠 사람은?! 💸 - PyQt6 Desktop App")
        self.resize(650, 750)
        self.setMinimumSize(500, 600)
        
        # 기본 스타일시트 (QSS) 설정
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f8f9fa;
            }
            QLabel {
                font-family: 'Malgun Gothic', sans-serif;
                color: #212529;
            }
            QTextEdit {
                border: 2px solid #dee2e6;
                border-radius: 10px;
                padding: 10px;
                background-color: #ffffff;
                font-size: 14px;
                font-family: 'Malgun Gothic';
            }
            QTextEdit:focus {
                border: 2px solid #4c6ef5;
            }
            QPushButton {
                background-color: #4c6ef5;
                color: white;
                font-weight: bold;
                font-size: 16px;
                border: none;
                border-radius: 12px;
                padding: 14px;
            }
            QPushButton:hover {
                background-color: #3b5bdb;
            }
            QPushButton:pressed {
                background-color: #364fc7;
            }
            QProgressBar {
                border: none;
                border-radius: 8px;
                background-color: #e9ecef;
                height: 16px;
                text-align: center;
            }
            QProgressBar::chunk {
                background-color: #4c6ef5;
                border-radius: 8px;
            }
            QTableWidget {
                border: 1px solid #dee2e6;
                border-radius: 8px;
                background-color: white;
                gridline-color: #f1f3f5;
            }
            QHeaderView::section {
                background-color: #f1f3f5;
                padding: 8px;
                font-weight: bold;
                border: none;
            }
        """)

        # 메인 위젯 및 레이아웃
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(25, 25, 25, 25)

        # 1. 헤더 타이틀
        title_label = QLabel("💸 오늘 밥값 낼 사람 추첨기 🍕")
        title_label.setFont(QFont("Malgun Gothic", 20, QFont.Weight.Bold))
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(title_label)

        sub_label = QLabel("고민은 배고픔만 늘릴 뿐! 운명에 맡기고 즐겁게 식사하세요 😋")
        sub_label.setFont(QFont("Malgun Gothic", 10))
        sub_label.setStyleSheet("color: #6c757d;")
        sub_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(sub_label)

        # 구분선
        line1 = QFrame()
        line1.setFrameShape(QFrame.Shape.HLine)
        line1.setStyleSheet("color: #dee2e6;")
        main_layout.addWidget(line1)

        # 2. 명단 입력 레이블 & 에디터
        input_title = QLabel("👥 후보 명단 입력 (콤마로 구분):")
        input_title.setFont(QFont("Malgun Gothic", 11, QFont.Weight.Bold))
        main_layout.addWidget(input_title)

        self.name_input = QTextEdit()
        self.name_input.setPlaceholderText("예시: 김철수, 이영희, 박민수, 정수진, 홍길동")
        self.name_input.setText("김철수, 이영희, 박민수, 정수진, 홍길동")
        self.name_input.setMaximumHeight(80)
        main_layout.addWidget(self.name_input)

        # 3. 추첨 버튼
        self.draw_btn = QPushButton("🎲 운명의 밥값 쏘기 추첨!")
        self.draw_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.draw_btn.clicked.connect(self.start_drawing)
        main_layout.addWidget(self.draw_btn)

        # 4. 서스펜스 루렛 애니메이션 박스
        self.roulette_frame = QFrame()
        self.roulette_frame.setStyleSheet("""
            QFrame {
                background-color: #edf2ff;
                border: 2px dashed #bac8ff;
                border-radius: 14px;
                padding: 15px;
            }
        """)
        roulette_layout = QVBoxLayout(self.roulette_frame)
        
        self.status_label = QLabel("준비 완료! 추첨 버튼을 눌러주세요.")
        self.status_label.setFont(QFont("Malgun Gothic", 11))
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setStyleSheet("color: #495057;")
        roulette_layout.addWidget(self.status_label)

        self.candidate_label = QLabel("❓")
        self.candidate_label.setFont(QFont("Malgun Gothic", 26, QFont.Weight.Bold))
        self.candidate_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.candidate_label.setStyleSheet("color: #364fc7; margin: 10px 0;")
        roulette_layout.addWidget(self.candidate_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        roulette_layout.addWidget(self.progress_bar)

        main_layout.addWidget(self.roulette_frame)

        # 5. 당첨 결과 카드
        self.result_label = QLabel("")
        self.result_label.setFont(QFont("Malgun Gothic", 12))
        self.result_label.setWordWrap(True)
        self.result_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.result_label.hide()
        main_layout.addWidget(self.result_label)

        # 6. 이전 추첨 기록 테이블
        history_title = QLabel("📜 이전 추첨 기록")
        history_title.setFont(QFont("Malgun Gothic", 11, QFont.Weight.Bold))
        main_layout.addWidget(history_title)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["시간", "당첨자 🏆", "참여 인원"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setMaximumHeight(160)
        main_layout.addWidget(self.table)

        # 타이머 초기화 (서스펜스 애니메이션용)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_roulette)
        self.thinking_phrases = [
            "🔍 후보자들의 지갑 두께 측정 중...",
            "💳 오늘의 지출 운세를 분석하는 중...",
            "🎲 운명의 주사위를 힘차게 굴리는 중...",
            "⚡ 영광의 결제자를 가려내는 중...",
            "✨ 최종 운명의 당첨자 결정 직전...!"
        ]

    def start_drawing(self):
        input_text = self.name_input.toPlainText()
        self.names = [name.strip() for name in input_text.split(",") if name.strip()]

        if len(self.names) < 2:
            QMessageBox.warning(self, "경고", "최소 2명 이상의 이름을 입력해야 추첨할 수 있습니다!")
            return

        # UI 상태 업데이트 (비활성화 및 초기화)
        self.draw_btn.setEnabled(False)
        self.name_input.setEnabled(False)
        self.result_label.hide()
        
        self.total_steps = 25
        self.current_step = 0
        self.delay = 50  # ms
        self.progress_bar.setValue(0)

        # 타이머 시작
        self.timer.start(self.delay)

    def update_roulette(self):
        self.current_step += 1
        
        # 고민 상태 문구 및 무작위 후보 이름 업데이트
        phrase_idx = min(self.current_step // 5, len(self.thinking_phrases) - 1)
        self.status_label.setText(self.thinking_phrases[phrase_idx])
        
        random_candidate = random.choice(self.names)
        self.candidate_label.setText(f"👉 {random_candidate} 👈")
        
        progress_val = int((self.current_step / self.total_steps) * 100)
        self.progress_bar.setValue(progress_val)

        # 딜레이를 점점 늘려 긴장감 형성
        self.timer.stop()
        if self.current_step < self.total_steps:
            self.delay = int(50 + (self.current_step / self.total_steps) * 180)
            self.timer.start(self.delay)
        else:
            self.finish_drawing()

    def finish_drawing(self):
        winner = random.choice(self.names)
        
        self.status_label.setText("🎉 추첨 완료!")
        self.candidate_label.setText(f"🏆 {winner} 🏆")
        
        congratulations = [
            f"🎉 축하합니다! 오늘 맛있는 밥은 <b>{winner}</b> 님이 쏩니다! 💳✨",
            f"🥳 영광의 결제 주인공은 <b>{winner}</b> 님으로 확정되었습니다! 잘 먹겠습니다! 🙏",
            f"💸 지갑이 열리는 환상의 순간! <b>{winner}</b> 님의 은혜에 감사드립니다! 👏",
            f"🍕 멋짐 폭발! 오늘 점심의 지휘자 <b>{winner}</b> 님, 감사합니다! 😋"
        ]
        chosen_msg = random.choice(congratulations)

        # 결과 레이블 표시
        self.result_label.setText(
            f"<div style='background-color: #d3f9d8; border: 2px solid #2b8a3e; border-radius: 10px; padding: 12px; color: #2b8a3e;'>"
            f"<h2>🏆 당첨자: {winner} 님!</h2>"
            f"<p style='font-size: 14px;'>{chosen_msg}</p>"
            f"</div>"
        )
        self.result_label.show()

        # 테이블에 결과 기록 추가
        now_str = datetime.datetime.now().strftime("%H:%M:%S")
        row_position = self.table.rowCount()
        self.table.insertRow(row_position)
        self.table.setItem(row_position, 0, QTableWidgetItem(now_str))
        self.table.setItem(row_position, 1, QTableWidgetItem(winner))
        self.table.setItem(row_position, 2, QTableWidgetItem(f"{len(self.names)}명"))

        # UI 복원
        self.draw_btn.setEnabled(True)
        self.name_input.setEnabled(True)

def main():
    app = QApplication(sys.argv)
    window = MealPickerApp()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
