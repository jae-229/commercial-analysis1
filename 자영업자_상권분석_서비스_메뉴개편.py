# -*- coding: utf-8 -*-
"""
서울시 상권 유동인구 분석 대시보드 (개편 버전)
실행: streamlit run streamlit_app.py
"""

from pathlib import Path
import io

import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt
from matplotlib import font_manager

# -----------------------------
# 기본 설정
# -----------------------------
st.set_page_config(
    page_title="자영업자 상권 분석 서비스",
    page_icon="📊",
    layout="wide",
)

# Windows 한글 폰트 설정
font_path = "/usr/share/fonts/truetype/nanum/NanumGothic.ttf"

if Path(font_path).exists():
    font_manager.fontManager.addfont(font_path)
    font_name = font_manager.FontProperties(
        fname=font_path
    ).get_name()
    plt.rcParams["font.family"] = font_name
else:
    plt.rcParams["font.family"] = "DejaVu Sans"

plt.rcParams["axes.unicode_minus"] = False

DEFAULT_CSV = "서울시 상권분석서비스(길단위인구-상권).csv"
DAYS = ["월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일"]
DAYS_SHORT = ["월", "화", "수", "목", "금", "토", "일"]
TIME_SLOTS = ["00_06", "06_11", "11_14", "14_17", "17_21", "21_24"]
TIME_LABELS = {
    "00_06": "00~06시",
    "06_11": "06~11시",
    "11_14": "11~14시",
    "14_17": "14~17시",
    "17_21": "17~21시",
    "21_24": "21~24시",
}
AREA_TYPES_ORDER = ["관광특구", "발달상권", "전통시장", "골목상권"]

ID_COLS = ["상권_코드", "상권_코드_명", "상권_구분_코드_명"]
COUNT_COLS = (
        ["총_유동인구_수", "남성_유동인구_수", "여성_유동인구_수"]
        + [f"연령대_{a}_유동인구_수" for a in ["10", "20", "30", "40", "50", "60_이상"]]
        + [f"{d}_유동인구_수" for d in DAYS]
        + [f"시간대_{t}_유동인구_수" for t in TIME_SLOTS]
)


# -----------------------------
# 데이터 불러오기 / 전처리
# -----------------------------
@st.cache_data(show_spinner="CSV 데이터를 읽는 중입니다...")
def load_default_data() -> pd.DataFrame:
    default_path = Path(__file__).resolve().parent / DEFAULT_CSV
    if not default_path.exists():
        raise FileNotFoundError(f"기본 파일({DEFAULT_CSV})을 찾을 수 없습니다. 스크립트와 같은 폴더에 파일을 넣어주세요.")

    raw_bytes = default_path.read_bytes()
    errors = []
    for encoding in ("cp949", "utf-8-sig", "utf-8"):
        try:
            return pd.read_csv(io.BytesIO(raw_bytes), encoding=encoding)
        except Exception as exc:
            errors.append(f"{encoding}: {exc}")
    raise ValueError("CSV 파일을 읽지 못했습니다.\n" + "\n".join(errors))


def validate_columns(df: pd.DataFrame) -> None:
    required = ID_COLS + COUNT_COLS
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"CSV에 필요한 열이 없습니다: {', '.join(missing)}")


def build_population_profile(pop_df: pd.DataFrame) -> pd.DataFrame:
    validate_columns(pop_df)
    data = pop_df.copy()

    if "기준_년분기_코드" in data.columns:
        data["기준_년분기_코드"] = pd.to_numeric(data["기준_년분기_코드"], errors="coerce")
        latest_quarter = data["기준_년분기_코드"].max()
        data = data[data["기준_년분기_코드"] == latest_quarter].copy()

    for col in COUNT_COLS:
        data[col] = pd.to_numeric(data[col], errors="coerce")

    profile = data.groupby(ID_COLS, as_index=False)[COUNT_COLS].mean()

    day_cols = [f"{d}_유동인구_수" for d in DAYS]
    day_sum = profile[day_cols].sum(axis=1).replace(0, float("nan"))
    for day in DAYS:
        profile[f"{day}_혼잡지수"] = (profile[f"{day}_유동인구_수"] / day_sum) * 7

    time_cols = [f"시간대_{t}_유동인구_수" for t in TIME_SLOTS]
    time_sum = profile[time_cols].sum(axis=1).replace(0, float("nan"))
    for slot in TIME_SLOTS:
        profile[f"{TIME_LABELS[slot]}_혼잡지수"] = (profile[f"시간대_{slot}_유동인구_수"] / time_sum) * 6

    return profile


def fmt_number(value) -> str:
    if pd.isna(value):
        return "데이터 없음"
    return f"{value:,.0f}"


# 데이터 로드
try:
    raw_df = load_default_data()
    profile = build_population_profile(raw_df)
except Exception as exc:
    st.error(f"데이터를 불러오는 중 문제가 발생했습니다.\n\n{exc}")
    st.stop()

# -----------------------------
# 메인 화면: 깔끔한 상단 및 큰 버튼 선택지
# -----------------------------
st.title("📊 자영업자 상권 분석 서비스")
st.caption("원하는 분석 메뉴를 선택하여 상세 내용을 확인하세요.")

# 세션 스테이트를 이용한 메뉴 관리
if "selected_menu" not in st.session_state:
    st.session_state.selected_menu = None

st.markdown("### 🔍 무엇을 도와드릴까요?")
col1, col2, col3 = st.columns(3)

with col1:
    if st.button("📈 상권 현황 비교", use_container_width=True,
                 type="primary" if st.session_state.selected_menu == "상권 현황" else "secondary"):
        st.session_state.selected_menu = "상권 현황"
with col2:
    if st.button("📍 지역별 상세 분석", use_container_width=True,
                 type="primary" if st.session_state.selected_menu == "상권 분석" else "secondary"):
        st.session_state.selected_menu = "상권 분석"
with col3:
    if st.button("💡 창업 업종·입지 추천", use_container_width=True,
                 type="primary" if st.session_state.selected_menu == "창업 추천" else "secondary"):
        st.session_state.selected_menu = "창업 추천"

st.divider()

# 메뉴가 선택되지 않았을 때 안내 메시지
if st.session_state.selected_menu is None:
    st.info("👆 위 버튼 중 하나를 선택하면 해당 분석 내용이 화면에 나타납니다.")
    st.stop()

# -----------------------------
# 1. 상권 현황 메뉴
# -----------------------------
if st.session_state.selected_menu == "상권 현황":
    st.subheader("상권 유형별 평균 유동인구")
    st.write("상권 유형(관광특구, 발달상권, 전통시장, 골목상권)별 평균 유동인구와 특성을 비교합니다.")

    type_options = [t for t in AREA_TYPES_ORDER if t in profile["상권_구분_코드_명"].astype(str).unique()]
    type_summary = (
        profile.groupby("상권_구분_코드_명", as_index=False)
        .agg(
            평균_총_유동인구=("총_유동인구_수", "mean"),
            상권_수=("상권_코드", "nunique"),
            평균_남성_유동인구=("남성_유동인구_수", "mean"),
            평균_여성_유동인구=("여성_유동인구_수", "mean"),
        )
    )
    type_summary["정렬순서"] = type_summary["상권_구분_코드_명"].apply(
        lambda x: AREA_TYPES_ORDER.index(x) if x in AREA_TYPES_ORDER else len(AREA_TYPES_ORDER)
    )
    type_summary = type_summary.sort_values("정렬순서")

    left, right = st.columns(2)
    with left:
        fig, ax = plt.subplots(figsize=(8, 4.5))
        ax.bar(type_summary["상권_구분_코드_명"], type_summary["평균_총_유동인구"])
        ax.set_title("상권 유형별 평균 총 유동인구")
        ax.set_ylabel("평균 유동인구 수")
        fig.tight_layout()
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)
    with right:
        fig, ax = plt.subplots(figsize=(8, 4.5))
        ax.bar(type_summary["상권_구분_코드_명"], type_summary["상권_수"])
        ax.set_title("상권 유형별 상권 수")
        ax.set_ylabel("상권 수")
        fig.tight_layout()
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

    st.dataframe(
        type_summary[["상권_구분_코드_명", "상권_수", "평균_총_유동인구", "평균_남성_유동인구", "평균_여성_유동인구"]]
        .rename(columns={
            "상권_구분_코드_명": "상권 유형",
            "상권_수": "상권 수",
            "평균_총_유동인구": "평균 총 유동인구",
            "평균_남성_유동인구": "평균 남성 유동인구",
            "평균_여성_유동인구": "평균 여성 유동인구",
        })
        .style.format({
            "평균 총 유동인구": "{:,.0f}",
            "평균 남성 유동인구": "{:,.0f}",
            "평균 여성 유동인구": "{:,.0f}",
        }),
        use_container_width=True,
        hide_index=True,
    )

# -----------------------------
# 2. 상권 분석 메뉴
# -----------------------------
elif st.session_state.selected_menu == "상권 분석":
    st.subheader("지역별 상세 상권 분석")
    search_text = st.text_input("상권명 입력", placeholder="예: 홍대, 강남, 명동")

    if search_text.strip():
        matches = profile[profile["상권_코드_명"].astype(str).str.contains(search_text.strip(), case=False, na=False)]
    else:
        matches = profile.copy()

    matches = matches.sort_values("총_유동인구_수", ascending=False)
    if matches.empty:
        st.warning("검색어와 일치하는 상권이 없습니다.")
    else:
        options = matches["상권_코드_명"].astype(str).drop_duplicates().tolist()
        selected_name = st.selectbox("분석할 상권 선택", options=options)
        selected_row = matches[matches["상권_코드_명"].astype(str) == selected_name].iloc[0]

        c1, c2, c3 = st.columns(3)
        c1.metric("상권 유형", str(selected_row["상권_구분_코드_명"]))
        c2.metric("총 유동인구", fmt_number(selected_row["총_유동인구_수"]))
        c3.metric("상권 코드", str(selected_row["상권_코드"]))

        left, right = st.columns(2)
        day_counts = [selected_row[f"{day}_유동인구_수"] for day in DAYS]
        with left:
            fig, ax = plt.subplots(figsize=(7, 4))
            ax.bar(DAYS_SHORT, day_counts)
            ax.set_title("요일별 유동인구")
            fig.tight_layout()
            st.pyplot(fig, use_container_width=True)
            plt.close(fig)

        time_counts = [selected_row[f"시간대_{slot}_유동인구_수"] for slot in TIME_SLOTS]
        with right:
            fig, ax = plt.subplots(figsize=(7, 4))
            ax.bar([TIME_LABELS[s] for s in TIME_SLOTS], time_counts)
            ax.set_title("시간대별 유동인구")
            ax.tick_params(axis="x", rotation=15)
            fig.tight_layout()
            st.pyplot(fig, use_container_width=True)
            plt.close(fig)

        st.subheader("고객층 구성 (성별 및 연령대)")
        gender_labels = ["남성", "여성"]
        gender_values = [selected_row["남성_유동인구_수"], selected_row["여성_유동인구_수"]]
        age_labels = ["10대", "20대", "30대", "40대", "50대", "60대 이상"]
        age_columns = [f"연령대_{a}_유동인구_수" for a in ["10", "20", "30", "40", "50", "60_이상"]]
        age_values = [selected_row[col] for col in age_columns]

        g_col1, g_col2 = st.columns(2)
        with g_col1:
            fig, ax = plt.subplots(figsize=(6, 4))
            ax.bar(gender_labels, gender_values)
            ax.set_title("성별 유동인구")
            fig.tight_layout()
            st.pyplot(fig, use_container_width=True)
            plt.close(fig)
        with g_col2:
            fig, ax = plt.subplots(figsize=(6, 4))
            ax.bar(age_labels, age_values)
            ax.set_title("연령대별 유동인구")
            ax.tick_params(axis="x", rotation=15)
            fig.tight_layout()
            st.pyplot(fig, use_container_width=True)
            plt.close(fig)

# -----------------------------
# 3. 창업 추천 메뉴 (점수 제거 및 객관적 의견 제공)
# -----------------------------
elif st.session_state.selected_menu == "창업 추천":
    st.subheader("창업 업종·입지 객관적 분석 의견")
    st.write("선택한 업종과 지역의 유동인구 구조를 바탕으로, 추천하는 이유에 대한 객관적인 데이터를 제공합니다.")

    business_targets = {
        "카페·디저트": [0.08, 0.30, 0.28, 0.16, 0.11, 0.07],
        "음식점": [0.08, 0.20, 0.22, 0.20, 0.17, 0.13],
        "편의점·생활용품": [0.12, 0.20, 0.19, 0.17, 0.16, 0.16],
        "패션·잡화": [0.15, 0.30, 0.25, 0.14, 0.09, 0.07],
        "건강·운동": [0.05, 0.12, 0.18, 0.22, 0.22, 0.21],
        "교육·취미": [0.22, 0.24, 0.20, 0.15, 0.11, 0.08],
        "관광·기념품": [0.12, 0.24, 0.23, 0.18, 0.13, 0.10],
    }

    age_labels = ["10대", "20대", "30대", "40대", "50대", "60대 이상"]
    age_columns = [f"연령대_{a}_유동인구_수" for a in ["10", "20", "30", "40", "50", "60_이상"]]

    left, right = st.columns(2)
    with left:
        business_choice = st.selectbox("희망 업종 선택", list(business_targets.keys()))
    with right:
        area_keyword = st.text_input("희망 지역 또는 상권명 (선택)", placeholder="예: 강남, 홍대, 명동")

    recommendation_base = profile.copy()
    if area_keyword.strip():
        recommendation_base = recommendation_base[
            recommendation_base["상권_코드_명"].astype(str).str.contains(area_keyword.strip(), case=False, na=False)
        ].copy()

    if recommendation_base.empty:
        st.warning("입력한 지역과 일치하는 상권이 없습니다.")
    else:
        age_data = recommendation_base[age_columns].fillna(0).clip(lower=0)
        age_total = age_data.sum(axis=1).replace(0, float("nan"))
        age_share = age_data.div(age_total, axis=0).fillna(0)

        target = business_targets[business_choice]
        fit_score = age_share.apply(lambda row: sum(min(float(row.iloc[i]), target[i]) for i in range(len(target))),
                                    axis=1)

        recommendation_base["적합도"] = fit_score
        result = recommendation_base.sort_values(by="적합도", ascending=False).head(5)

        st.markdown(f"#### 🏷️ '{business_choice}' 업종에 주목할 만한 추천 상권 TOP 5")
        for rank, (_, row) in enumerate(result.iterrows(), start=1):
            total_pop = fmt_number(row["총_유동인구_수"])
            top_age_idx = int(
                row[age_columns].idxmax().replace("연령대_", "").replace("_유동인구_수", "").replace("60_이상", "60"))

            st.markdown(f"**{rank}위. {row['상권_코드_명']}** (`{row['상권_구분_코드_명']}`)")
            st.markdown(
                f"> **객관적 분석 의견:**\n"
                f"> - **총 유동인구 규모:** {total_pop}명을 기록하여 기본적인 상권 활성화 수준을 보이고 있습니다.\n"
                f"> - **고객층 구조:** 이 상권의 주요 유동인구 연령대는 **{row[age_columns].idxmax().replace('_유동인구_수', '').replace('연령대_', '').replace('60_이상', '60대 이상')}** 중심이며, "
                f"이는 선택하신 **{business_choice}** 업종의 주 소비층과 비교적 부합하는 양상을 보입니다.\n"
                f"> - **참고사항:** 유동인구 흐름은 양호하나 임대료 수준, 인근 경쟁 점포 수 및 실제 매출 전환율에 대한 현장 검토가 반드시 병행되어야 합니다."
            )
            st.write("")

st.divider()
st.caption("데이터 출처: 서울시 상권분석서비스 (길단위인구-상권)")