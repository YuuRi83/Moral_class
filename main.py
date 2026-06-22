# ===============================================================
# 🧭 나의 가치관 유형 테스트 (MBTI 스타일)
# 대상: 중학교 도덕 수업 - 자아 정체성과 도덕성 발달 단원
# 데이터 저장: 로컬 CSV 파일 (responses.csv)
# ===============================================================

import os
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime

from questions import (
    VALUES, VALUE_TYPES, SURVEY_QUESTIONS, DILEMMA_QUESTIONS,
)

# ---------------------------------------------------------------
# 1. 페이지 설정
# ---------------------------------------------------------------
st.set_page_config(
    page_title="나의 가치관 유형 테스트",
    page_icon="🧭",
    layout="wide",
)

# 응답 저장 파일 경로
DATA_FILE = "responses.csv"

# ---------------------------------------------------------------
# 2. CSS 스타일
# ---------------------------------------------------------------
st.markdown("""
<style>
.block-container { padding-top: 1.5rem; padding-bottom: 2rem; }
.title-card {
    background: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 12px;
    padding: 22px 26px; margin-bottom: 16px;
}
.title-card h1 { margin: 0; font-size: 28px; color: #111827; }
.title-card p  { margin: 6px 0 0 0; color: #6B7280; font-size: 14px; }
.result-card {
    background: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 12px;
    padding: 22px; text-align: center;
}
.result-card .type-name { font-size: 30px; font-weight: 700; margin: 8px 0; }
.result-card .desc { color: #374151; font-size: 15px; line-height: 1.7; }
.info-box {
    background: #F0F9FF; border-left: 5px solid #38BDF8;
    padding: 12px 16px; border-radius: 8px; color: #075985;
}
.warn-box {
    background: #FEF3C7; border-left: 5px solid #F59E0B;
    padding: 12px 16px; border-radius: 8px; color: #78350F;
}
.dilemma-card {
    background: #FAFAFA; border: 1px solid #E5E7EB; border-radius: 10px;
    padding: 16px 18px; margin: 8px 0;
}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------
# 3. 데이터 저장/불러오기 (CSV 파일)
# ---------------------------------------------------------------
def save_response(row: dict) -> bool:
    """응답 한 줄을 CSV 파일에 추가해요."""
    try:
        df_new = pd.DataFrame([row])
        if os.path.exists(DATA_FILE):
            df_new.to_csv(DATA_FILE, mode="a", header=False, index=False, encoding="utf-8-sig")
        else:
            df_new.to_csv(DATA_FILE, mode="w", header=True, index=False, encoding="utf-8-sig")
        return True
    except Exception as e:
        st.error(f"저장 중 오류: {e}")
        return False


def load_all_responses() -> pd.DataFrame:
    """저장된 모든 응답을 불러와요."""
    if not os.path.exists(DATA_FILE):
        return pd.DataFrame()
    try:
        return pd.read_csv(DATA_FILE, encoding="utf-8-sig")
    except Exception:
        return pd.DataFrame()


# ---------------------------------------------------------------
# 4. 점수 계산 & 시각화 함수
# ---------------------------------------------------------------
def calc_scores(survey_answers: list, dilemma_answers: list) -> dict:
    """설문(1~5점) + 딜레마(가치당 +3점)로 가치별 점수를 계산해요."""
    scores = {v: 0 for v in VALUES}
    for q, ans in zip(SURVEY_QUESTIONS, survey_answers):
        scores[q["value"]] += ans
    for q, ans_idx in zip(DILEMMA_QUESTIONS, dilemma_answers):
        chosen = q["options"][ans_idx]["value"]
        scores[chosen] += 3
    return scores


def get_top_type(scores: dict) -> str:
    return max(scores, key=scores.get)


def make_radar(scores: dict, color: str = "#2563EB") -> go.Figure:
    """가치별 점수를 방사형 차트로 그려요."""
    cats = VALUES
    vals = [scores[c] for c in cats]
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=vals + [vals[0]],
        theta=cats + [cats[0]],
        line=dict(color=color, width=3),
        fill="toself",
        fillcolor="rgba(37,99,235,0.20)",
        name="나의 가치 점수",
    ))
    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, max(vals) + 3])),
        showlegend=False,
        margin=dict(l=30, r=30, t=20, b=20),
        height=380,
    )
    return fig


# ---------------------------------------------------------------
# 5. 헤더
# ---------------------------------------------------------------
st.markdown("""
<div class="title-card">
    <h1>🧭 나의 가치관 유형 테스트</h1>
    <p>도덕 가치(정의 · 배려 · 책임 · 정직 · 자율) 중 내가 가장 소중히 여기는 가치는 무엇일까요?<br>
       20개의 질문에 솔직하게 답해 보고, 나의 가치관 유형을 발견해 봐요!</p>
</div>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------
# 6. 사이드바: 메뉴
# ---------------------------------------------------------------
with st.sidebar:
    st.header("📚 메뉴")
    menu = st.radio(
        "이동하기",
        ["🧭 테스트 하기", "📊 우리 반 분포 보기", "🧑‍🏫 선생님 모드"],
        label_visibility="collapsed",
    )

    st.markdown("---")
    df_now = load_all_responses()
    st.metric("📥 현재까지 모인 응답", f"{len(df_now)}건")

    st.markdown("---")
    st.caption("ⓒ 중학교 도덕 수업용 학습 자료")


# ===============================================================
# 메뉴 ①: 테스트 화면
# ===============================================================
if menu == "🧭 테스트 하기":

    st.subheader("✏️ 먼저 나의 정보를 알려 주세요")
    c1, c2, c3 = st.columns(3)
    with c1:
        grade = st.selectbox("학년", ["1학년", "2학년", "3학년"])
    with c2:
        class_no = st.selectbox("반", [f"{i}반" for i in range(1, 11)])
    with c3:
        nickname = st.text_input("닉네임 또는 번호", placeholder="예: 15번 또는 별빛")

    st.markdown("---")

    # --- 설문형 15문항 ---
    st.subheader("📝 1단계 · 가치관 설문 (15문항)")
    st.markdown(
        '<div class="info-box">각 문장이 나와 얼마나 비슷한지 '
        '1점(전혀 아니다)~5점(매우 그렇다)으로 골라 주세요.</div>',
        unsafe_allow_html=True,
    )
    st.write("")

    survey_answers = []
    for i, q in enumerate(SURVEY_QUESTIONS):
        ans = st.radio(
            f"**Q{i+1}. {q['text']}**",
            options=[1, 2, 3, 4, 5],
            horizontal=True,
            index=2,
            key=f"survey_{i}",
            format_func=lambda x: {1: "1 전혀 아니다", 2: "2", 3: "3 보통", 4: "4", 5: "5 매우 그렇다"}[x],
        )
        survey_answers.append(ans)

    st.markdown("---")

    # --- 딜레마 5문항 ---
    st.subheader("⚖️ 2단계 · 가치 충돌 딜레마 (5문항)")
    st.markdown(
        '<div class="info-box">정답은 없어요. 내 마음에 가장 가까운 선택을 고르면 돼요.</div>',
        unsafe_allow_html=True,
    )
    st.write("")

    dilemma_answers = []
