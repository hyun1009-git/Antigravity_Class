import random
import streamlit as st

# 페이지 기본 설정
st.set_page_config(
    page_title="숫자 맞추기 게임",
    page_icon="🎮",
    layout="centered"
)

# 세션 상태 초기화 함수
def init_game():
    st.session_state.target_number = random.randint(1, 100)
    st.session_state.attempts = 0
    st.session_state.game_over = False
    st.session_state.history = []
    st.session_state.message = None
    st.session_state.message_type = None

# 게임 세션 상태 세팅
if "target_number" not in st.session_state:
    init_game()

if "best_score" not in st.session_state:
    st.session_state.best_score = None

# 제목 및 설명
st.title("🎮 1부터 100 사이 숫자 맞추기 게임")
st.caption("컴퓨터가 생각한 1~100 사이의 숫자를 최소한의 시도로 맞춰보세요!")

# 상단 스탯 (대시보드 형태)
col1, col2 = st.columns(2)
with col1:
    st.metric(label="현재 시도 횟수 📊", value=f"{st.session_state.attempts}회")
with col2:
    best_str = f"{st.session_state.best_score}회" if st.session_state.best_score is not None else "-"
    st.metric(label="최고 기록 🏆", value=best_str)

st.divider()

# 숫자 추측 폼
with st.form(key="guess_form", clear_on_submit=True):
    guess_input = st.number_input(
        "1부터 100 사이의 숫자를 입력하세요:",
        min_value=1,
        max_value=100,
        value=50,
        step=1,
        disabled=st.session_state.game_over
    )
    submit_button = st.form_submit_button(label="숫자 제출 🚀", disabled=st.session_state.game_over)

if submit_button and not st.session_state.game_over:
    st.session_state.attempts += 1
    guess = int(guess_input)
    
    if guess < st.session_state.target_number:
        st.session_state.message = f"📈 UP! {guess}보다 큰 숫자입니다."
        st.session_state.message_type = "info"
        st.session_state.history.append({"시도": st.session_state.attempts, "입력값": guess, "결과": "UP 📈"})
    elif guess > st.session_state.target_number:
        st.session_state.message = f"📉 DOWN! {guess}보다 작은 숫자입니다."
        st.session_state.message_type = "warning"
        st.session_state.history.append({"시도": st.session_state.attempts, "입력값": guess, "결과": "DOWN 📉"})
    else:
        st.session_state.message = f"🎉 정답입니다! 컴퓨터가 생각한 숫자는 {st.session_state.target_number}입니다."
        st.session_state.message_type = "success"
        st.session_state.game_over = True
        st.session_state.history.append({"시도": st.session_state.attempts, "입력값": guess, "결과": "정답 🎉"})
        
        # 최고 기록 업데이트
        if st.session_state.best_score is None or st.session_state.attempts < st.session_state.best_score:
            st.session_state.best_score = st.session_state.attempts
            st.toast(f"🏆 신기록 달성! ({st.session_state.attempts}회)", icon="🎉")

# 메시지 출력
if st.session_state.message:
    if st.session_state.message_type == "info":
        st.info(st.session_state.message)
    elif st.session_state.message_type == "warning":
        st.warning(st.session_state.message)
    elif st.session_state.message_type == "success":
        st.success(st.session_state.message)
        st.balloons()

# 컨트롤 버튼
col_restart, _ = st.columns([1, 1])
with col_restart:
    if st.button("🔄 새로운 게임 시작", use_container_width=True):
        init_game()
        st.rerun()

# 히스토리 표시
if st.session_state.history:
    with st.expander("📜 이전 추측 기록 보기", expanded=True):
        st.dataframe(
            st.session_state.history,
            use_container_width=True,
            hide_index=True
        )
