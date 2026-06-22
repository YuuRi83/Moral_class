# ===============================================================
# 🧭 나의 가치관 유형 테스트 (MBTI 스타일)
# 대상: 중학교 도덕 수업 - 자아 정체성과 도덕성 발달 단원
# 환경: Streamlit Cloud + Google Sheets 연동
# ===============================================================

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
.stRadio > label { font-size: 14px; }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------
# 3. Google Sheets 연동 (선택적: secrets가 없으면 로컬 세션 모드)
# ---------------------------------------------------------------
SHEET_AVAILABLE = False
try:
    import gspread
    from google.oauth2.service_account import Credentials

    @st.cache_resource(show_spinner=False)
    def get_worksheet():
        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]
        creds = Credentials.from_service_account_info(
            st.secrets["gcp_service_account"], scopes=scopes
        )
        client = gspread.authorize(creds)
        sheet = client.open_by_key(st.secrets["sheet_id"])
        return sheet.sheet1

    # 시도해 보고 secrets에 키가 있으면 사용 가능
    if "gcp_service_account" in st.secrets and "sheet_id" in st.secrets:
        SHEET_AVAILABLE = True
except Exception:
    SHEET_AVAILABLE = False


def save_response(row: dict):
    """결과를 Google Sheet에 한 줄 추가해요."""
    if not SHEET_AVAILABLE:
        return False
    try:
        ws = get_worksheet()
        # 시트가 비어있다면 헤더 먼저 작성
        if not ws.get_all_values():
            ws.append_row(list(row.keys()))
        ws.append_row([str(row[k]) for k in row.keys()])
        return True
    except Exception as e:
        st.error(f"시트 저장 중 오류: {e}")
        return False


@st.cache_data(ttl=30, show_spinner=False)
def load_all_responses() -> pd.DataFrame:
    """전체 응답을 데이터프레임으로 가져와요. (30초 캐시)"""
    if not SHEET_AVAILABLE:
        return pd.DataFrame()
    try:
        ws = get_worksheet()
        records = ws.get_all_records()
        return pd.DataFrame(records)
    except Exception:
        return pd.DataFrame()


# ---------------------------------------------------------------
# 4. 세션 상태 초기화
# ---------------------------------------------------------------
if "page" not in st.session_state:
    st.session_state.page = "intro"  # intro → test → result
if "submitted" not in st.session_state:
    st.session_state.submitted = False


# ---------------------------------------------------------------
# 5. 점수 계산 & 유형 판정
# ---------------------------------------------------------------
def calc_scores(survey_answers: list, dilemma_answers: list) -> dict:
    """설문 + 딜레마 응답으로 5가지 가치 점수를 계산해요."""
    scores = {v: 0 for v in VALUES}
    # 설문형: 1~5점 → 그대로 합산
    for q, ans in zip(SURVEY_QUESTIONS, survey_answers):
        scores[q["value"]] += ans
    # 딜레마형: 선택한 보기의 가치에 +3점 가중치
    for q, ans_idx in zip(DILEMMA_QUESTIONS, dilemma_answers):
        chosen_value = q["options"][ans_idx]["value"]
        scores[chosen_value] += 3
    return scores


def get_top_type(scores: dict) -> str:
    """가장 점수가 높은 가치를 반환해요."""
    return max(scores, key=scores.get)


def make_radar(scores: dict, color: str = "#2563EB") -> go.Figure:
    """가치별 점수를 방사형 차트로 보여줘요."""
    cats = VALUES
    vals = [scores[c] for c in cats]
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=vals + [vals[0]],
        theta=cats + [cats[0]],
        line=dict(color=color, width=3),
        fill="toself",
        fillcolor=color.replace(")", ",0.25)").replace("rgb", "rgba")
                  if color.startswith("rgb") else "rgba(37,99,235,0.20)",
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
# 6. 헤더
# ---------------------------------------------------------------
st.markdown("""
<div class="title-card">
    <h1>🧭 나의 가치관 유형 테스트</h1>
    <p>도덕 가치(정의 · 배려 · 책임 · 정직 · 자율) 중 내가 가장 소중히 여기는 가치는 무엇일까요?<br>
       20개의 질문에 솔직하게 답해 보고, 나의 가치관 유형을 발견해 봐요!</p>
</div>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------
# 7. 사이드바: 메뉴 + 학생 정보
# ---------------------------------------------------------------
with st.sidebar:
    st.header("📚 메뉴")
    menu = st.radio(
        "이동하기",
        ["🧭 테스트 하기", "📊 우리 반 분포 보기"],
        label_visibility="collapsed",
    )

    st.markdown("---")
    st.markdown("#### 🔐 데이터 저장")
    if SHEET_AVAILABLE:
        st.success("✅ Google Sheets 연결됨")
    else:
        st.warning("⚠️ 시트 연결 안 됨\n(로컬 세션에만 저장)")

    st.markdown("---")
    st.caption("ⓒ 중학교 도덕 수업용 학습 자료")

# ===============================================================
# 메뉴 ①: 테스트 화면
# ===============================================================
if menu == "🧭 테스트 하기":

    # ----- 학생 기본 정보 -----
    st.subheader("✏️ 먼저 나의 정보를 알려 주세요")

    c1, c2, c3 = st.columns(3)
    with c1:
        grade = st.selectbox("학년", ["1학년", "2학년", "3학년"])
    with c2:
        class_no = st.selectbox(
            "반", [f"{i}반" for i in range(1, 11)]
        )
    with c3:
        nickname = st.text_input("닉네임 또는 번호", placeholder="예: 15번 또는 별빛")

    st.markdown("---")

    # ----- 설문형 문항 -----
    st.subheader("📝 1단계 · 가치관 설문 (15문항)")
    st.markdown(
        '<div class="info-box">각 문장이 나와 얼마나 비슷한지 1점(전혀 아니다)~5점(매우 그렇다)으로 골라 주세요.</div>',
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

    # ----- 딜레마형 문항 -----
    st.subheader("⚖️ 2단계 · 가치 충돌 딜레마 (5문항)")
    st.markdown(
        '<div class="info-box">정답은 없어요. 내 마음에 가장 가까운 선택을 고르면 돼요.</div>',
        unsafe_allow_html=True,
    )
    st.write("")

    dilemma_answers = []
    for i, q in enumerate(DILEMMA_QUESTIONS):
        st.markdown(
            f'<div class="dilemma-card"><b>상황 {i+1}.</b> {q["scene"]}</div>',
            unsafe_allow_html=True,
        )
        idx = st.radio(
            "내 선택은?",
            options=list(range(len(q["options"]))),
            format_func=lambda x, opts=q["options"]: opts[x]["text"],
            key=f"dilemma_{i}",
        )
        dilemma_answers.append(idx)

    st.markdown("---")

    # ----- 나의 다짐 -----
    st.subheader("✍️ 3단계 · 나의 다짐 한 줄")
    pledge = st.text_area(
        "테스트를 마치고 나의 가치관에 맞는 실천 다짐을 한 줄로 적어 보세요.",
        placeholder="예) 친구의 마음을 헤아리는 따뜻한 사람이 되겠습니다.",
        max_chars=200,
        height=80,
    )

    st.write("")

    # ----- 제출 -----
    if st.button("🎯 나의 가치관 유형 확인하기", type="primary", use_container_width=True):
        if not nickname.strip():
            st.error("닉네임 또는 번호를 입력해 주세요!")
        elif not pledge.strip():
            st.error("나의 다짐을 한 줄 적어 주세요!")
        else:
            # 점수 계산
            scores = calc_scores(survey_answers, dilemma_answers)
            top_value = get_top_type(scores)
            type_info = VALUE_TYPES[top_value]

            # 결과 저장 (시트)
            row = {
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "grade": grade,
                "class": class_no,
                "nickname": nickname.strip(),
                "type": top_value,
                "type_name": type_info["name"],
                **{f"score_{v}": scores[v] for v in VALUES},
                "pledge": pledge.strip(),
            }
            saved = save_response(row)

            # 결과 표시
            st.balloons()
            st.markdown("---")
            st.subheader("🎉 나의 가치관 유형 결과")

            col_a, col_b = st.columns([1.1, 1])
            with col_a:
                st.markdown(f"""
                <div class="result-card">
                    <div style="color:#6B7280;font-size:13px;">나의 핵심 가치는...</div>
                    <div class="type-name" style="color:{type_info['color']};">{type_info['name']}</div>
                    <div class="desc">{type_info['desc']}</div>
                    <br>
                    <div style="text-align:left;background:#F9FAFB;border-radius:8px;padding:12px;">
                        <b>💪 나의 강점</b> · {type_info['strength']}<br>
                        <b>🌱 성장 포인트</b> · {type_info['tip']}
                    </div>
                </div>
                """, unsafe_allow_html=True)

            with col_b:
                st.plotly_chart(
                    make_radar(scores, type_info["color"]),
                    use_container_width=True,
                )

            # 점수 표
            st.markdown("##### 📋 가치별 점수")
            score_df = pd.DataFrame({
                "가치": VALUES,
                "점수": [scores[v] for v in VALUES],
            }).sort_values("점수", ascending=False).reset_index(drop=True)
            st.dataframe(score_df, use_container_width=True, hide_index=True)

            if saved:
                st.success("✅ 응답이 우리 반 데이터에 안전하게 저장되었어요!")
            else:
                st.info("ℹ️ 현재는 시트 연결 없이 결과만 표시했어요. (선생님 안내 시 다시 제출)")


# ===============================================================
# 메뉴 ②: 학급 분포 대시보드
# ===============================================================
elif menu == "📊 우리 반 분포 보기":
    st.subheader("📊 실시간 학급 가치관 분포")
    st.markdown(
        '<div class="info-box">친구들의 응답이 모이면 자동으로 그래프가 그려져요. '
        '학년·반을 골라서 비교해 보세요!</div>',
        unsafe_allow_html=True,
    )
    st.write("")

    df = load_all_responses()

    if df.empty:
        st.markdown(
            '<div class="warn-box">아직 모인 응답이 없어요. 친구들이 테스트를 마치면 여기에 표시돼요!</div>',
            unsafe_allow_html=True,
        )
    else:
        # 필터
        f1, f2, f3 = st.columns(3)
        with f1:
            grade_list = ["전체"] + sorted(df["grade"].dropna().unique().tolist())
            sel_grade = st.selectbox("학년 선택", grade_list)
        with f2:
            class_list = ["전체"] + sorted(df["class"].dropna().unique().tolist())
            sel_class = st.selectbox("반 선택", class_list)
        with f3:
            if st.button("🔄 새로고침"):
                st.cache_data.clear()
                st.rerun()

        fdf = df.copy()
        if sel_grade != "전체":
            fdf = fdf[fdf["grade"] == sel_grade]
        if sel_class != "전체":
            fdf = fdf[fdf["class"] == sel_class]

        st.markdown(f"##### 📈 총 응답 수: **{len(fdf)}명**")

        if fdf.empty:
            st.info("선택한 조건에 해당하는 응답이 아직 없어요.")
        else:
            # ---- TOP 3 가치 (가치별 평균 점수 기준) ----
            score_cols = [f"score_{v}" for v in VALUES]
            avg_scores = fdf[score_cols].astype(float).mean()
            avg_scores.index = VALUES
            top3 = avg_scores.sort_values(ascending=False).head(3)

            st.markdown("##### 🏆 우리 반이 가장 중요하게 생각하는 가치 TOP 3")
            tc = st.columns(3)
            medals = ["🥇", "🥈", "🥉"]
            for col, (val, score), medal in zip(tc, top3.items(), medals):
                with col:
                    st.markdown(f"""
                    <div class="result-card">
                        <div style="font-size:32px;">{medal}</div>
                        <div style="font-size:22px;font-weight:700;color:{VALUE_TYPES[val]['color']};">
                            {val}
                        </div>
                        <div style="color:#6B7280;font-size:13px;">평균 점수 {score:.1f}점</div>
                    </div>
                    """, unsafe_allow_html=True)

            st.write("")

            # ---- 유형 분포 막대 그래프 ----
            colL, colR = st.columns(2)
            with colL:
                st.markdown("##### 🎯 유형별 분포")
                type_counts = fdf["type"].value_counts().reindex(VALUES, fill_value=0).reset_index()
                type_counts.columns = ["가치", "인원수"]
                bar = px.bar(
                    type_counts, x="가치", y="인원수",
                    text="인원수",
                    color="가치",
                    color_discrete_map={v: VALUE_TYPES[v]["color"] for v in VALUES},
                )
                bar.update_traces(textposition="outside")
                bar.update_layout(
                    showlegend=False, height=340,
                    margin=dict(l=20, r=20, t=20, b=20),
                    yaxis=dict(title=""),
                    xaxis=dict(title=""),
                )
                st.plotly_chart(bar, use_container_width=True)

            with colR:
                st.markdown("##### 🥧 비율 분포")
                pie = px.pie(
                    type_counts, names="가치", values="인원수",
                    color="가치",
                    color_discrete_map={v: VALUE_TYPES[v]["color"] for v in VALUES},
                    hole=0.4,
                )
                pie.update_layout(
                    height=340, margin=dict(l=20, r=20, t=20, b=20),
                )
                st.plotly_chart(pie, use_container_width=True)

            # ---- 평균 가치 점수 레이더 ----
            st.markdown("##### 🕸 우리 반 평균 가치 프로필")
            avg_dict = avg_scores.to_dict()
            st.plotly_chart(make_radar(avg_dict, "#10B981"), use_container_width=True)

            # ---- 친구들의 다짐 모아 보기 ----
            with st.expander("💌 친구들의 다짐 한 줄 모아 보기"):
                pledges = fdf[["nickname", "type", "pledge"]].tail(30).iloc[::-1]
                for _, r in pledges.iterrows():
                    st.markdown(
                        f"- **{r['nickname']}** ({r['type']}) — {r['pledge']}"
                    )
