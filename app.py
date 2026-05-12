from __future__ import annotations

import base64
import html
import math
import re
from functools import lru_cache
from pathlib import Path

import folium
import pandas as pd
import plotly.express as px
import streamlit as st
from folium.plugins import MarkerCluster
from streamlit_folium import st_folium


APP_DIR = Path(__file__).parent
SUSI_DATA = APP_DIR / "data" / "gu_susi_score_adjusted_by_year.csv"
SAFETY_DATA = APP_DIR / "data" / "gu_safety_burden_score_25_by_year_clean.csv"
NOISE_DATA = APP_DIR / "data" / "noise_vibration_final_long_no_rank.csv"
TRAFFIC_DATA = APP_DIR / "data" / "교통_혼잡_스트레스_종합점수_통합_2022_2024.csv"
ENVIRONMENT_DATA = APP_DIR / "data" / "환경점수_가중치.csv"
WORK_ALT_DATA = APP_DIR / "data" / "work_alt_ranked_by_year.csv"
MATCHED_HEALING_DATA = APP_DIR / "data" / "matched_healing_spots.csv"
REFINED_HEALING_DATA = APP_DIR / "data" / "refined_healing_spots.csv"
SUSHI_MARKER_IMAGE = APP_DIR / "data" / "assets" / "susi_marker_cutout.png"

SEOUL_CENTER = [37.5665, 126.9780]
GU_CENTERS = {
    "강남구": [37.5172, 127.0473],
    "강동구": [37.5301, 127.1238],
    "강북구": [37.6396, 127.0257],
    "강서구": [37.5509, 126.8495],
    "관악구": [37.4784, 126.9516],
    "광진구": [37.5384, 127.0823],
    "구로구": [37.4955, 126.8877],
    "금천구": [37.4569, 126.8955],
    "노원구": [37.6542, 127.0568],
    "도봉구": [37.6688, 127.0471],
    "동대문구": [37.5744, 127.0396],
    "동작구": [37.5124, 126.9393],
    "마포구": [37.5663, 126.9019],
    "서대문구": [37.5791, 126.9368],
    "서초구": [37.4836, 127.0326],
    "성동구": [37.5633, 127.0369],
    "성북구": [37.5894, 127.0167],
    "송파구": [37.5145, 127.1059],
    "양천구": [37.5169, 126.8664],
    "영등포구": [37.5264, 126.8962],
    "용산구": [37.5326, 126.9900],
    "은평구": [37.6176, 126.9227],
    "종로구": [37.5735, 126.9788],
    "중구": [37.5636, 126.9976],
    "중랑구": [37.6063, 127.0925],
}
TAG_TO_STRESS = {
    "환경취약": ["환경"],
    "안전취약": ["안전"],
    "소음취약": ["소음"],
    "교통취약": ["교통"],
}
TAG_TO_SOLUTION_KEYWORDS = {
    "환경취약": ["공원", "숲", "산책", "한강", "정원"],
    "안전취약": ["사람", "쉼터", "경찰", "지구대", "안심", "도서관"],
    "소음취약": ["조용한 카페", "도서관", "공원", "숲", "산책"],
    "교통취약": ["공원", "산책", "역", "주차", "자전거", "한강"],
}
CLUSTER_TO_SOLUTION_KEYWORDS = {
    "소음+교통 취약형": ["조용한 카페", "도서관", "공원", "산책", "역"],
    "안전+교통 취약형": ["사람", "쉼터", "경찰", "지구대", "공원", "역"],
    "환경+소음 취약형": ["공원", "숲", "한강", "조용한 카페", "도서관"],
    "환경+교통 취약형": ["공원", "산책", "한강", "자전거", "역"],
}
STRESS_COLORS = {
    "교통": "#1976d2",
    "소음": "#e53935",
    "안전": "#fb8c8c",
    "환경": "#26a69a",
    "교통소음": "#64b5f6",
    "환경교통": "#66bb6a",
    "환경소음": "#fb8c00",
    "환경교통소음": "#7e57c2",
    "소음안전": "#90a4ae",
    "안전교통": "#1e88e5",
    "안전환경교통": "#42a5f5",
    "안전환경": "#ef5350",
    "소음안전교통": "#ef9a9a",
    "안전소음": "#26a69a",
}
SUSI_DISCRETE_COLORS = [
    "#f2a28c",
    "#c46f61",
    "#2b6f9e",
    "#78a7b8",
    "#f6c77b",
    "#8fbf9f",
    "#b89acb",
    "#d9b6ad",
]
SUSI_CONTINUOUS_SCALE = [
    [0.0, "#f7eee9"],
    [0.35, "#f2c5b8"],
    [0.7, "#e58f77"],
    [1.0, "#b85f55"],
]


st.set_page_config(
    page_title="서울 힐링스팟 매칭 지도",
    page_icon="🗺️",
    layout="wide",
)


def apply_design_tokens() -> None:
    st.markdown(
        """
        <style>
        :root {
          --susi-bg: #fbfaf7;
          --susi-surface: #ffffff;
          --susi-surface-soft: #fff4f0;
          --susi-line: #e8e2dc;
          --susi-line-strong: #d9b6ad;
          --susi-text: #26313d;
          --susi-muted: #8a939e;
          --susi-salmon: #f2a28c;
          --susi-coral: #c46f61;
          --susi-blue: #2b6f9e;
        }

        .stApp {
          background: var(--susi-bg);
          color: var(--susi-text);
        }

        h1, h2, h3, h4, h5, h6,
        [data-testid="stMarkdownContainer"] {
          color: var(--susi-text);
        }

        .susi-brand-header {
          display: flex;
          align-items: center;
          gap: 16px;
          padding: 14px 0 10px 0;
          margin-bottom: 8px;
          border-bottom: 1px solid var(--susi-line);
        }

        .susi-brand-logo {
          width: 66px;
          height: 46px;
          object-fit: contain;
          flex: 0 0 auto;
        }

        .susi-brand-title {
          margin: 0;
          color: var(--susi-text);
          font-size: 2.15rem;
          line-height: 1.08;
          font-weight: 800;
          letter-spacing: 0;
        }

        .susi-brand-subtitle {
          margin-top: 5px;
          color: var(--susi-muted);
          font-size: 0.86rem;
          font-weight: 700;
          letter-spacing: 0.08em;
          text-transform: uppercase;
        }

        .susi-brand-copy {
          margin-top: 8px;
          color: #6f7882;
          font-size: 0.92rem;
        }

        [data-testid="stSidebar"] {
          background: #f2f5f7;
          border-right: 1px solid var(--susi-line);
        }

        [data-testid="stSidebar"] > div:first-child {
          padding-top: 24px;
        }

        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3 {
          color: var(--susi-text);
          font-size: 1.02rem;
          letter-spacing: 0;
          margin: 0 0 8px 0;
        }

        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] [data-testid="stWidgetLabel"] {
          color: var(--susi-text);
          font-weight: 650;
          font-size: 0.9rem;
        }

        [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
          color: var(--susi-muted);
          line-height: 1.45;
        }

        [data-testid="stSidebar"] hr {
          margin: 18px 0;
          border-color: var(--susi-line);
        }

        [data-testid="stSidebar"] .stMultiSelect,
        [data-testid="stSidebar"] .stTextInput,
        [data-testid="stSidebar"] .stSlider {
          margin-bottom: 10px;
        }

        [data-testid="stMetric"] {
          background: var(--susi-surface);
          border: 1px solid var(--susi-line);
          border-radius: 6px;
          padding: 14px 16px;
          min-height: 112px;
          height: 112px;
          box-shadow: 0 2px 10px rgba(38, 49, 61, 0.04);
          display: flex;
          flex-direction: column;
          justify-content: center;
        }

        [data-testid="stMetricLabel"] {
          color: var(--susi-muted);
          font-size: 0.82rem;
          min-height: 20px;
          white-space: nowrap;
        }

        [data-testid="stMetricValue"] {
          color: var(--susi-text);
          font-weight: 700;
          line-height: 1.15;
          min-height: 42px;
          display: flex;
          align-items: center;
        }

        [data-testid="stMetricDelta"] {
          min-height: 22px;
          display: flex;
          align-items: center;
        }

        .policy-card {
          background: linear-gradient(135deg, #fff7f3 0%, #ffffff 58%);
          border: 1px solid var(--susi-line-strong);
          border-radius: 8px;
          padding: 18px 20px;
          margin: 16px 0 18px 0;
          box-shadow: 0 4px 18px rgba(196, 111, 97, 0.08);
        }

        .policy-card-title {
          color: var(--susi-coral);
          font-weight: 800;
          font-size: 1rem;
          margin-bottom: 8px;
        }

        .policy-card-summary {
          color: var(--susi-text);
          font-weight: 700;
          margin-bottom: 10px;
        }

        .policy-card-section-title {
          color: var(--susi-text);
          font-weight: 800;
          font-size: 0.9rem;
          margin-top: 12px;
          margin-bottom: 4px;
        }

        .policy-card ul {
          margin: 0.35rem 0 0 1.1rem;
          padding: 0;
        }

        .policy-card li {
          margin: 0.25rem 0;
          color: #40505f;
          line-height: 1.45;
        }

        .policy-card-note {
          margin-top: 10px;
          color: var(--susi-muted);
          font-size: 0.84rem;
        }

        .spot-card {
          background: var(--susi-surface);
          border: 1px solid var(--susi-line);
          border-radius: 8px;
          overflow: hidden;
          height: 430px;
          box-shadow: 0 2px 12px rgba(38, 49, 61, 0.055);
          display: flex;
          flex-direction: column;
        }

        .spot-card-thumb {
          height: 104px;
          padding: 12px 16px;
          background:
            linear-gradient(135deg, rgba(242, 162, 140, 0.95), rgba(43, 111, 158, 0.78)),
            radial-gradient(circle at 20% 20%, rgba(255, 255, 255, 0.45), transparent 30%);
          color: #ffffff;
          display: flex;
          flex-direction: column;
          justify-content: space-between;
        }

        .spot-card-thumb-label {
          font-size: 0.78rem;
          font-weight: 800;
          letter-spacing: 0.08em;
          text-transform: uppercase;
          opacity: 0.86;
        }

        .spot-card-thumb-tag {
          font-size: 1.05rem;
          font-weight: 850;
          line-height: 1.25;
        }

        .spot-card-body {
          padding: 12px 16px 14px 16px;
          display: flex;
          flex-direction: column;
          flex: 1;
          min-height: 0;
        }

        .spot-card-title {
          color: var(--susi-text);
          font-weight: 850;
          font-size: 1.02rem;
          line-height: 1.3;
          margin-bottom: 4px;
          min-height: 42px;
          display: -webkit-box;
          -webkit-line-clamp: 2;
          -webkit-box-orient: vertical;
          overflow: hidden;
        }

        .spot-card-meta {
          color: #6f7882;
          font-size: 0.84rem;
          margin-bottom: 8px;
          line-height: 1.4;
          min-height: 38px;
          display: -webkit-box;
          -webkit-line-clamp: 2;
          -webkit-box-orient: vertical;
          overflow: hidden;
        }

        .spot-card-chip-group {
          min-height: 58px;
          overflow: hidden;
        }

        .spot-card-chip {
          display: inline-block;
          background: #fff4f0;
          border: 1px solid var(--susi-line);
          color: var(--susi-coral);
          border-radius: 999px;
          padding: 3px 8px;
          margin: 0 4px 5px 0;
          font-size: 0.76rem;
          font-weight: 700;
        }

        .spot-card-reason {
          color: #40505f;
          font-size: 0.84rem;
          line-height: 1.45;
          min-height: 54px;
          margin: 4px 0 10px 0;
          display: -webkit-box;
          -webkit-line-clamp: 3;
          -webkit-box-orient: vertical;
          overflow: hidden;
        }

        .spot-card-link {
          display: inline-block;
          align-self: flex-start;
          margin-top: auto;
          color: #ffffff !important;
          background: var(--susi-blue);
          border-radius: 6px;
          padding: 8px 12px;
          font-weight: 800;
          font-size: 0.84rem;
          text-decoration: none !important;
        }

        .insight-card {
          background: var(--susi-surface);
          border: 1px solid var(--susi-line);
          border-radius: 8px;
          padding: 18px 20px;
          box-shadow: 0 2px 10px rgba(38, 49, 61, 0.04);
          min-height: 360px;
        }

        .insight-card-title {
          color: var(--susi-blue);
          font-weight: 800;
          font-size: 1rem;
          margin-bottom: 10px;
        }

        .insight-card-main {
          color: var(--susi-text);
          font-weight: 700;
          line-height: 1.55;
          margin-bottom: 12px;
        }

        .insight-card ul {
          margin: 0.4rem 0 0 1.1rem;
          padding: 0;
        }

        .insight-card li {
          margin: 0.35rem 0;
          color: #40505f;
          line-height: 1.5;
        }

        .compact-insight {
          background: rgba(255, 244, 240, 0.72);
          border: 1px solid var(--susi-line);
          border-left: 4px solid var(--susi-salmon);
          border-radius: 6px;
          padding: 10px 14px;
          margin: 4px 0 14px 0;
          color: #40505f;
          line-height: 1.5;
          font-size: 0.92rem;
        }

        .compact-insight strong {
          color: var(--susi-coral);
        }

        button[kind="primary"],
        div.stButton > button {
          border-radius: 4px;
          border: 1px solid var(--susi-line-strong);
          background: var(--susi-surface-soft);
          color: var(--susi-coral);
          font-weight: 600;
        }

        div.stButton > button:hover {
          border-color: var(--susi-coral);
          color: #9f5147;
          background: #fde9e3;
        }

        .stTabs [data-baseweb="tab-list"] {
          gap: 4px;
          border-bottom: 1px solid var(--susi-line);
        }

        .stTabs [data-baseweb="tab"] {
          color: var(--susi-muted);
          border-radius: 4px 4px 0 0;
          padding: 10px 12px;
        }

        .stTabs [aria-selected="true"] {
          color: var(--susi-blue);
          border-bottom: 2px solid var(--susi-blue);
          background: rgba(255, 255, 255, 0.72);
        }

        [data-testid="stDataFrame"],
        .js-plotly-plot,
        iframe {
          border-radius: 6px;
        }

        [data-testid="stDataFrame"] {
          border: 1px solid var(--susi-line);
          overflow: hidden;
          background: var(--susi-surface);
          box-shadow: 0 2px 10px rgba(38, 49, 61, 0.035);
        }

        [data-testid="stDataFrame"] div[role="toolbar"] {
          background: rgba(255, 255, 255, 0.78);
          border-radius: 6px;
        }

        [data-testid="stDataFrame"] button {
          color: var(--susi-muted);
        }

        [data-testid="stDataFrame"] canvas {
          border-radius: 6px;
        }

        [data-testid="stDataFrame"] + div {
          color: var(--susi-muted);
        }

        .stDataFrame {
          background: var(--susi-surface);
        }

        div[data-baseweb="select"] > div,
        div[data-baseweb="input"] > div {
          background: var(--susi-surface);
          border-color: var(--susi-line);
          border-radius: 6px;
        }

        [data-testid="stSidebar"] div[data-baseweb="select"] > div,
        [data-testid="stSidebar"] div[data-baseweb="input"] > div {
          background: rgba(255, 255, 255, 0.86);
          border: 1px solid var(--susi-line);
          box-shadow: 0 1px 4px rgba(38, 49, 61, 0.03);
        }

        [data-testid="stSidebar"] div[data-baseweb="tag"] {
          background: #fde9e3;
          color: var(--susi-coral);
          border-radius: 4px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_brand_header() -> None:
    st.markdown(
        f"""
        <div class="susi-brand-header">
          <img class="susi-brand-logo" src="{sushi_marker_data_uri()}" alt="" />
          <div>
            <div class="susi-brand-title">서울 힐링스팟 매칭 지도</div>
            <div class="susi-brand-subtitle">Seoul Urban Stress Index · Healing Spot Matching</div>
            <div class="susi-brand-copy">자치구 스트레스 프로파일과 해결 태그를 연결해 서울의 힐링스팟을 탐색합니다.</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data
def load_csv(path_or_file) -> pd.DataFrame:
    return pd.read_csv(path_or_file, encoding="utf-8-sig")


def healing_file_signature() -> tuple[float, ...]:
    return (REFINED_HEALING_DATA.stat().st_mtime,)


def data_file_signature() -> tuple[float, ...]:
    files = [SUSI_DATA, SAFETY_DATA, NOISE_DATA, TRAFFIC_DATA, ENVIRONMENT_DATA, WORK_ALT_DATA, MATCHED_HEALING_DATA]
    return tuple(path.stat().st_mtime for path in files)


@st.cache_data
def load_healing_solution_places(_signature: tuple[float, ...]) -> pd.DataFrame:
    df = pd.read_csv(REFINED_HEALING_DATA, encoding="utf-8-sig")
    return normalize_refined_healing_spots(df)


@st.cache_data
def load_susi_bundle(_signature: tuple[float, ...]) -> dict[str, pd.DataFrame]:
    susi = pd.read_csv(SUSI_DATA, encoding="utf-8-sig")
    safety = pd.read_csv(SAFETY_DATA, encoding="utf-8-sig")
    noise = pd.read_csv(NOISE_DATA, encoding="utf-8-sig")
    traffic = pd.read_csv(TRAFFIC_DATA, encoding="utf-8-sig")
    environment = pd.read_csv(ENVIRONMENT_DATA, encoding="utf-8-sig")
    work_alt = pd.read_csv(WORK_ALT_DATA, encoding="utf-8-sig")
    matched_healing = pd.read_csv(MATCHED_HEALING_DATA, encoding="utf-8-sig")

    for frame in [susi, safety, noise, traffic, environment, work_alt, matched_healing]:
        frame.columns = [str(col).strip() for col in frame.columns]
        if "연도" in frame.columns:
            frame["연도"] = pd.to_numeric(frame["연도"], errors="coerce").astype("Int64")

    matched_healing = normalize_refined_healing_spots(matched_healing)

    susi = susi.dropna(subset=["자치구", "연도"]).copy()
    if "교통점수" not in susi.columns and "교통점수_25점" in susi.columns:
        susi["교통점수"] = susi["교통점수_25점"]

    for col in ["환경점수", "안전점수", "소음점수", "교통점수", "스시점수"]:
        susi[col] = pd.to_numeric(susi[col], errors="coerce")

    susi["lat"] = susi["자치구"].map(lambda gu: GU_CENTERS.get(gu, [None, None])[0])
    susi["lon"] = susi["자치구"].map(lambda gu: GU_CENTERS.get(gu, [None, None])[1])
    susi["스시순위"] = susi.groupby("연도")["스시점수"].rank(method="min", ascending=False).astype(int)

    environment_yearly = (
        environment.groupby(["연도", "자치구"], as_index=False)
        .agg(
            강수량점수=("강수량점수", "mean"),
            대기오염점수=("대기오염점수", "mean"),
            불쾌지수점수=("불쾌지수점수", "mean"),
            쓰레기점수=("쓰레기점수", "mean"),
            이상기온점수=("이상기온점수", "mean"),
            환경원점수=("환경원점수", "mean"),
            환경점수=("환경점수", "mean"),
        )
    )

    return {
        "susi": susi,
        "safety": safety,
        "noise": noise,
        "traffic": traffic,
        "environment": environment,
        "environment_yearly": environment_yearly,
        "work_alt": work_alt,
        "matched_healing": matched_healing,
    }


def infer_stress_from_filename(filename: str) -> str:
    for stress in ["소음", "안전", "환경", "교통"]:
        if stress in filename:
            return stress
    return "기타"


def normalize_bool(value) -> bool:
    return str(value).strip().lower() in {"true", "1", "yes", "y"}


def normalize_refined_healing_spots(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    df.columns = [str(col).strip() for col in df.columns]
    df["lat"] = pd.to_numeric(df["lat"], errors="coerce").astype(float)
    df["lon"] = pd.to_numeric(df["lon"], errors="coerce").astype(float)
    district_source = df.get("대표자치구", df.get("힐링스팟자치구", "")).fillna("").astype(str)
    df["대표자치구"] = district_source.str.split("|").str[0].str.strip()
    df["자치구"] = df["대표자치구"]
    df["스트레스분류"] = df.get("장소_스트레스분류", "").fillna("").astype(str)
    df["해결태그"] = df.get("장소_해결태그", "").fillna("").astype(str)

    if "데이터출처" not in df.columns:
        df["데이터출처"] = "정제 힐링스팟"
    else:
        df["데이터출처"] = df["데이터출처"].fillna("정제 힐링스팟")

    if "대분류" not in df.columns:
        df["대분류"] = df["카테고리"].astype(str).str.split(">").str[0].str.strip()
    if "리뷰수" not in df.columns:
        df["리뷰수"] = 0
    if "평점" not in df.columns:
        df["평점"] = math.nan
    df["리뷰수"] = pd.to_numeric(df["리뷰수"], errors="coerce").fillna(0)
    df["평점"] = pd.to_numeric(df["평점"], errors="coerce")
    if "매칭가능여부" not in df.columns:
        df["매칭가능여부"] = True
    df["매칭키워드수"] = pd.to_numeric(
        df["매칭키워드수"] if "매칭키워드수" in df.columns else 0,
        errors="coerce",
    ).fillna(0).astype(int)
    return df.dropna(subset=["lat", "lon"]).sort_values(
        ["자치구", "스트레스분류", "해결태그", "장소명"]
    ).reset_index(drop=True)


def standardize_solution_places(raw: pd.DataFrame, filename: str) -> pd.DataFrame:
    df = raw.copy()
    df.columns = [str(col).strip() for col in df.columns]

    rename_map = {
        "좌표X": "lon",
        "좌표Y": "lat",
        "경도": "lon",
        "위도": "lat",
        "링크": "플레이스URL",
        "검색키워드": "해결태그",
    }
    df = df.rename(columns={key: value for key, value in rename_map.items() if key in df.columns})

    source = "카카오" if "카카오" in filename else "네이버" if "네이버" in filename else "기타"
    stress = infer_stress_from_filename(filename)

    defaults = {
        "자치구": "미상",
        "스트레스분류": stress,
        "해결태그": stress,
        "장소명": "이름 없음",
        "카테고리": "기타",
        "주소": "",
        "도로명주소": "",
        "전화번호": "",
        "플레이스URL": "",
        "리뷰수": 0,
        "평점": math.nan,
        "영업시간": "",
        "_global_excluded": False,
        "_tag_match": True,
    }
    for col, default in defaults.items():
        if col not in df.columns:
            df[col] = default

    df["lat"] = pd.to_numeric(df.get("lat"), errors="coerce").astype(float)
    df["lon"] = pd.to_numeric(df.get("lon"), errors="coerce").astype(float)
    df.loc[df["lon"].abs() > 1000, "lon"] = df.loc[df["lon"].abs() > 1000, "lon"] / 10_000_000
    df.loc[df["lat"].abs() > 1000, "lat"] = df.loc[df["lat"].abs() > 1000, "lat"] / 10_000_000

    df["스트레스분류"] = df["스트레스분류"].fillna(stress).astype(str).str.strip()
    df.loc[df["스트레스분류"].eq("") | df["스트레스분류"].eq("nan"), "스트레스분류"] = stress
    df["해결태그"] = (
        df["해결태그"]
        .fillna(stress)
        .astype(str)
        .str.replace("키워드:", "", regex=False)
        .str.strip()
    )
    df["검색카테고리"] = df["스트레스분류"] + " · " + df["해결태그"]
    df["대분류"] = df["카테고리"].astype(str).str.split(">").str[0].str.strip()
    df["리뷰수"] = pd.to_numeric(df["리뷰수"], errors="coerce").fillna(0)
    df["평점"] = pd.to_numeric(df["평점"], errors="coerce")
    df["데이터출처"] = source
    df["_global_excluded"] = df["_global_excluded"].apply(normalize_bool)
    df["_tag_match"] = df["_tag_match"].apply(lambda value: True if pd.isna(value) else normalize_bool(value))

    df = df[~df["_global_excluded"]]
    df = df.dropna(subset=["lat", "lon"])
    df = df[df["lat"].between(37.35, 37.75) & df["lon"].between(126.75, 127.25)]
    return df.reset_index(drop=True)


def standardize_hotplaces(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    df.columns = [str(col).strip() for col in df.columns]

    rename_map = {
        "검색유형": "검색카테고리",
        "좌표X(경도)": "lon",
        "좌표Y(위도)": "lat",
        "좌표X": "lon",
        "좌표Y": "lat",
        "플레이스URL": "링크",
    }
    df = df.rename(columns={key: value for key, value in rename_map.items() if key in df.columns})

    required_defaults = {
        "자치구": "미상",
        "스트레스분류": "핫플",
        "해결태그": "핫플레이스",
        "검색카테고리": "기타",
        "장소명": "이름 없음",
        "카테고리": "기타",
        "주소": "",
        "도로명주소": "",
        "전화번호": "",
        "링크": "",
        "리뷰수": 0,
        "평점": math.nan,
        "영업시간": "",
        "데이터출처": "업로드",
        "_tag_match": True,
    }
    for col, default in required_defaults.items():
        if col not in df.columns:
            df[col] = default

    df["lat"] = pd.to_numeric(df.get("lat"), errors="coerce").astype(float)
    df["lon"] = pd.to_numeric(df.get("lon"), errors="coerce").astype(float)

    # Naver-style exported coordinates can arrive as 1270274938 / 374996548.
    df.loc[df["lon"].abs() > 1000, "lon"] = df.loc[df["lon"].abs() > 1000, "lon"] / 10_000_000
    df.loc[df["lat"].abs() > 1000, "lat"] = df.loc[df["lat"].abs() > 1000, "lat"] / 10_000_000

    df["검색카테고리"] = (
        df["검색카테고리"].astype(str).str.replace("키워드:", "", regex=False).str.strip()
    )
    df["대분류"] = df["카테고리"].astype(str).str.split(">").str[0].str.strip()
    df["리뷰수"] = pd.to_numeric(df["리뷰수"], errors="coerce").fillna(0)
    df["평점"] = pd.to_numeric(df["평점"], errors="coerce")

    df = df.dropna(subset=["lat", "lon"])
    df = df[df["lat"].between(37.35, 37.75) & df["lon"].between(126.75, 127.25)]
    return df.reset_index(drop=True)


def filter_places(df: pd.DataFrame) -> pd.DataFrame:
    with st.sidebar:
        st.header("필터")
        districts = st.multiselect("자치구", sorted(df["자치구"].dropna().unique()))
        stress_types = st.multiselect("스트레스 분류", sorted(df["스트레스분류"].dropna().unique()))
        search_types = st.multiselect("해결 태그", sorted(df["해결태그"].dropna().unique()))
        major_types = st.multiselect("대분류", sorted(df["대분류"].dropna().unique()))
        keyword = st.text_input("장소/주소 검색")

    filtered = df.copy()
    if districts:
        filtered = filtered[filtered["자치구"].isin(districts)]
    if stress_types:
        filtered = filtered[filtered["스트레스분류"].isin(stress_types)]
    if search_types:
        filtered = filtered[filtered["해결태그"].isin(search_types)]
    if major_types:
        filtered = filtered[filtered["대분류"].isin(major_types)]
    if keyword.strip():
        pattern = re.escape(keyword.strip())
        text_cols = ["장소명", "주소", "도로명주소", "카테고리"]
        mask = filtered[text_cols].astype(str).apply(
            lambda col: col.str.contains(pattern, case=False, na=False)
        ).any(axis=1)
        filtered = filtered[mask]
    return filtered


@lru_cache(maxsize=1)
def sushi_marker_data_uri() -> str:
    encoded = base64.b64encode(SUSHI_MARKER_IMAGE.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def sushi_marker_html(score: float, label: str) -> str:
    size = int(24 + score / 100 * 44)
    width = int(size * 1.57)
    return f"""
    <div class="sushi-marker" title="{label}" style="width:{width}px;height:{size}px;">
      <img src="{sushi_marker_data_uri()}" alt="" width="{width}" height="{size}"
           style="display:block;width:{width}px;height:{size}px;object-fit:contain;" />
    </div>
    """


def popup_html(row: pd.Series) -> str:
    link = row.get("링크", "")
    if not isinstance(link, str) or not link:
        link = row.get("플레이스URL", "")
    link_html = f"<a href='{link}' target='_blank'>지도 링크</a>" if isinstance(link, str) and link else ""
    return f"""
    <b>{row['장소명']}</b><br>
    {row['자치구']} · {row.get('스트레스분류', '기타')} · {row.get('해결태그', '')}<br>
    {row['카테고리']}<br>
    주소: {row.get('도로명주소') or row.get('주소') or ''}<br>
    {link_html}
    """


def stress_color(value: str) -> str:
    raw = str(value).strip()
    tokens = {item.strip() for item in raw.split("|") if item.strip() and item.strip() != "nan"}
    if {"환경", "교통", "소음"}.issubset(tokens):
        return STRESS_COLORS["환경교통소음"]
    if {"안전", "환경", "교통"}.issubset(tokens):
        return STRESS_COLORS["안전환경교통"]
    if {"소음", "안전", "교통"}.issubset(tokens):
        return STRESS_COLORS["소음안전교통"]
    if {"교통", "소음"}.issubset(tokens):
        return STRESS_COLORS["교통소음"]
    if {"환경", "교통"}.issubset(tokens):
        return STRESS_COLORS["환경교통"]
    if {"환경", "소음"}.issubset(tokens):
        return STRESS_COLORS["환경소음"]
    if {"소음", "안전"}.issubset(tokens):
        return STRESS_COLORS["소음안전"]
    if {"안전", "교통"}.issubset(tokens):
        return STRESS_COLORS["안전교통"]
    if {"안전", "환경"}.issubset(tokens):
        return STRESS_COLORS["안전환경"]
    compact = "".join(tokens) or raw.replace("|", "").replace(" ", "")
    return STRESS_COLORS.get(compact, STRESS_COLORS.get(raw, "#607d8b"))


def style_plotly(fig):
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#26313d", family="Arial, sans-serif"),
        title=dict(font=dict(color="#26313d", size=17)),
        legend=dict(
            title_font=dict(color="#8a939e"),
            font=dict(color="#26313d"),
            bgcolor="rgba(255,255,255,0)",
        ),
        margin=dict(l=24, r=24, t=56, b=32),
        colorway=SUSI_DISCRETE_COLORS,
    )
    fig.update_xaxes(
        gridcolor="#eee8e2",
        zerolinecolor="#e8e2dc",
        linecolor="#e8e2dc",
        tickfont=dict(color="#6f7882"),
        title_font=dict(color="#6f7882"),
    )
    fig.update_yaxes(
        gridcolor="#eee8e2",
        zerolinecolor="#e8e2dc",
        linecolor="#e8e2dc",
        tickfont=dict(color="#6f7882"),
        title_font=dict(color="#6f7882"),
    )
    return fig


def display_metric_name(name: str) -> str:
    return str(name).replace("스시", "SUSI")


def make_point_map(df: pd.DataFrame, mode: str) -> folium.Map:
    center = [df["lat"].mean(), df["lon"].mean()] if not df.empty else SEOUL_CENTER
    m = folium.Map(location=center, zoom_start=11, tiles="CartoDB positron")

    if mode == "SUSI 수치 마커":
        for _, row in df.iterrows():
            folium.Marker(
                [row["lat"], row["lon"]],
                icon=folium.DivIcon(
                    html=sushi_marker_html(70, row["장소명"]),
                    icon_size=(86, 54),
                    icon_anchor=(43, 27),
                ),
                popup=folium.Popup(popup_html(row), max_width=320),
            ).add_to(m)
    elif mode == "클러스터":
        cluster = MarkerCluster(name="hotplaces").add_to(m)
        for _, row in df.iterrows():
            folium.CircleMarker(
                [row["lat"], row["lon"]],
                radius=6,
                fill=True,
                color="#267ea4",
                fill_color="#f29d7e",
                fill_opacity=0.78,
                popup=folium.Popup(popup_html(row), max_width=320),
            ).add_to(cluster)
    else:
        for _, row in df.iterrows():
            folium.CircleMarker(
                [row["lat"], row["lon"]],
                radius=8,
                fill=True,
                color="#2e6f88",
                fill_color="#f29d7e",
                fill_opacity=0.62,
                weight=1,
                popup=folium.Popup(popup_html(row), max_width=320),
            ).add_to(m)

    return m


def make_healing_score_map(df: pd.DataFrame, mode: str) -> folium.Map:
    plot_df = df.dropna(subset=["lat", "lon"]).copy()
    center = [plot_df["lat"].mean(), plot_df["lon"].mean()] if not plot_df.empty else SEOUL_CENTER
    m = folium.Map(location=center, zoom_start=11, tiles="CartoDB positron")

    if plot_df.empty:
        return m

    target = MarkerCluster(name="healing-score").add_to(m) if mode == "클러스터" else m

    for _, row in plot_df.iterrows():
        color = stress_color(row.get("스트레스분류", ""))
        folium.CircleMarker(
            [row["lat"], row["lon"]],
            radius=7,
            fill=True,
            color="#34404a",
            fill_color=color,
            fill_opacity=0.72,
            weight=1,
            popup=folium.Popup(popup_html(row), max_width=320),
            tooltip=f"{row['장소명']} · {row.get('스트레스분류', '')}",
        ).add_to(target)

    return m


def susi_popup_html(row: pd.Series, metric: str) -> str:
    return f"""
    <b>{row['자치구']}</b><br>
    연도: {int(row['연도'])}<br>
    {display_metric_name(metric)}: <b>{row[metric]:.2f}</b><br>
    SUSI점수: <b>{row['스시점수']:.2f}</b><br>
    순위: {int(row['스시순위'])}위<br>
    환경 {row['환경점수']:.2f} · 안전 {row['안전점수']:.2f}<br>
    소음 {row['소음점수']:.2f} · 교통 {row['교통점수']:.2f}
    """


def make_susi_map(df: pd.DataFrame, metric: str, marker_style: str) -> folium.Map:
    m = folium.Map(location=SEOUL_CENTER, zoom_start=11, tiles="CartoDB positron")
    plot_df = df.dropna(subset=["lat", "lon", metric])

    if plot_df.empty:
        return m

    min_value = float(plot_df[metric].min())
    max_value = float(plot_df[metric].max())
    spread = max(max_value - min_value, 1)

    for _, row in plot_df.iterrows():
        normalized = (float(row[metric]) - min_value) / spread
        visual_score = 8 + (normalized ** 0.85) * 92

        if marker_style == "SUSI 마커":
            folium.Marker(
                [row["lat"], row["lon"]],
                icon=folium.DivIcon(
                    html=sushi_marker_html(visual_score, row["자치구"]),
                    icon_size=(108, 68),
                    icon_anchor=(54, 34),
                ),
                popup=folium.Popup(susi_popup_html(row, metric), max_width=300),
            ).add_to(m)
        else:
            color = "#e98167" if normalized >= 0.66 else "#f0bd64" if normalized >= 0.33 else "#5d9aa6"
            folium.CircleMarker(
                [row["lat"], row["lon"]],
                radius=9 + normalized * 22,
                fill=True,
                color="#34404a",
                fill_color=color,
                fill_opacity=0.72,
                weight=1,
                popup=folium.Popup(susi_popup_html(row, metric), max_width=300),
                tooltip=f"{row['자치구']} {display_metric_name(metric)}: {row[metric]:.2f}",
            ).add_to(m)

    return m


def susi_metric_cards(df: pd.DataFrame, metric: str) -> None:
    top = df.sort_values(metric, ascending=False).head(1)
    bottom = df.sort_values(metric, ascending=True).head(1)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("평균", f"{df[metric].mean():.2f}")
    c2.metric("최고 자치구", f"{top.iloc[0]['자치구']}", f"{top.iloc[0][metric]:.2f}")
    c3.metric("최저 자치구", f"{bottom.iloc[0]['자치구']}", f"{bottom.iloc[0][metric]:.2f}")
    c4.metric("자치구 수", f"{df['자치구'].nunique()}")


def render_susi_score_map(susi: pd.DataFrame) -> None:
    years = sorted(susi["연도"].dropna().astype(int).unique())
    metrics = ["스시점수", "환경점수", "안전점수", "소음점수", "교통점수"]
    current_year = int(st.session_state.get("susi_map_year", years[-1]))
    if current_year not in years:
        current_year = years[-1]
    st.subheader(f"{current_year}년 SUSI점수 지도")
    c1, c2, c3 = st.columns([1, 1, 1])
    year = c1.selectbox("연도", years, index=years.index(current_year), key="susi_map_year")
    metric = c2.selectbox("지도 지표", metrics, key="susi_map_metric", format_func=display_metric_name)
    marker_style = c3.radio("표현 방식", ["SUSI 마커", "원형 수치"], horizontal=True)

    year_df = susi[susi["연도"] == year].copy().sort_values(metric, ascending=False)
    susi_metric_cards(year_df, metric)
    top = year_df.iloc[0]
    bottom = year_df.iloc[-1]
    top_three = ", ".join(year_df.head(3)["자치구"].tolist())

    left, right = st.columns([1.45, 1])
    with left:
        st_folium(
            make_susi_map(year_df, metric, marker_style),
            height=680,
            use_container_width=True,
            key="susi_score_map",
        )
    with right:
        st.markdown(
            f"""
            <div class="compact-insight">
              <strong>해석 요약</strong> · {year}년 {display_metric_name(metric)} 기준 상위 자치구는 {top_three}입니다.
              최고는 {top['자치구']}({top[metric]:.2f}점), 최저는 {bottom['자치구']}({bottom[metric]:.2f}점)입니다.
              지도에서는 값이 클수록 마커가 더 크게 표시됩니다.
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.dataframe(
            year_df[
                [
                    "스시순위",
                    "자치구",
                    "스시점수",
                    "환경점수",
                    "안전점수",
                    "소음점수",
                    "교통점수",
                ]
            ],
            use_container_width=True,
            hide_index=True,
            column_config={
                "스시순위": st.column_config.NumberColumn("순위", width="small"),
                "자치구": st.column_config.TextColumn("자치구", width="small"),
                "스시점수": st.column_config.NumberColumn("SUSI점수", format="%.2f"),
                "환경점수": st.column_config.NumberColumn("환경", format="%.2f"),
                "안전점수": st.column_config.NumberColumn("안전", format="%.2f"),
                "소음점수": st.column_config.NumberColumn("소음", format="%.2f"),
                "교통점수": st.column_config.NumberColumn("교통", format="%.2f"),
            },
        )


def render_susi_dashboard(bundle: dict[str, pd.DataFrame]) -> None:
    susi = bundle["susi"]
    years = sorted(susi["연도"].dropna().astype(int).unique())
    year = st.selectbox("대시보드 연도", years, index=len(years) - 1, key="susi_dashboard_year")
    year_df = susi[susi["연도"] == year].sort_values("스시점수", ascending=False)
    top = year_df.iloc[0]
    bottom = year_df.iloc[-1]
    component_means = year_df[["환경점수", "안전점수", "소음점수", "교통점수"]].mean().sort_values(ascending=False)
    lead_component = component_means.index[0].replace("점수", "")
    top_three = ", ".join(year_df.head(3)["자치구"].tolist())
    relation_focus = (
        year_df.assign(교통소음합=year_df["교통점수"] + year_df["소음점수"])
        .sort_values("교통소음합", ascending=False)
        .head(3)["자치구"]
        .tolist()
    )
    relation_focus_text = ", ".join(relation_focus)
    lead_component_col = f"{lead_component}점수"
    lead_component_focus = ", ".join(
        year_df.sort_values(lead_component_col, ascending=False).head(3)["자치구"].tolist()
    )

    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(
            style_plotly(px.bar(
                year_df,
                x="자치구",
                y="스시점수",
                color="스시점수",
                color_continuous_scale=SUSI_CONTINUOUS_SCALE,
                title=f"{year}년 자치구별 SUSI점수",
                labels={"스시점수": "SUSI점수"},
            )),
            use_container_width=True,
        )
        st.markdown(
            f"""
            <div class="compact-insight">
              <strong>해석 요약</strong> · {year}년 평균 SUSI점수는 {year_df['스시점수'].mean():.2f}점입니다.
              최고 자치구는 {top['자치구']}({top['스시점수']:.2f}점), 최저 자치구는 {bottom['자치구']}({bottom['스시점수']:.2f}점)입니다.
              상위권인 {top_three}를 우선 비교해볼 만합니다.
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c2:
        st.plotly_chart(
            style_plotly(px.scatter(
                year_df,
                x="교통점수",
                y="소음점수",
                size="스시점수",
                color="환경점수",
                color_continuous_scale=SUSI_CONTINUOUS_SCALE,
                hover_name="자치구",
                title="교통·소음·환경 관계",
                labels={"스시점수": "SUSI점수"},
            )),
            use_container_width=True,
        )
        st.markdown(
            f"""
            <div class="compact-insight">
              <strong>해석 요약</strong> · x축은 교통, y축은 소음, 색은 환경, 점 크기는 SUSI점수를 뜻합니다.
              교통·소음 부담을 함께 볼 때는 {relation_focus_text}를 눈여겨볼 만합니다.
            </div>
            """,
            unsafe_allow_html=True,
        )

    component_df = year_df.melt(
        id_vars=["자치구"],
        value_vars=["환경점수", "안전점수", "소음점수", "교통점수"],
        var_name="구성요소",
        value_name="점수",
    )
    st.plotly_chart(
        style_plotly(px.bar(
            component_df,
            x="자치구",
            y="점수",
            color="구성요소",
            color_discrete_sequence=SUSI_DISCRETE_COLORS,
            title="SUSI점수 구성요소 비교",
        )),
        use_container_width=True,
    )
    st.markdown(
        f"""
        <div class="compact-insight">
          <strong>해석 요약</strong> · {year}년 구성요소 평균은 {lead_component} 점수가 가장 높습니다.
          이 그래프는 자치구별 SUSI점수가 환경·안전·소음·교통 중 어떤 요인에 의해 커지는지 비교하기 위한 그래프입니다.
          {lead_component} 점수가 높은 {lead_component_focus}를 우선 확인해볼 만합니다.
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_susi_detail(bundle: dict[str, pd.DataFrame]) -> None:
    susi = bundle["susi"]
    gu = st.selectbox("자치구", sorted(susi["자치구"].unique()), key="detail_gu")
    detail = susi[susi["자치구"] == gu].sort_values("연도")

    st.plotly_chart(
        style_plotly(px.line(
            detail,
            x="연도",
            y=["스시점수", "환경점수", "안전점수", "소음점수", "교통점수"],
            markers=True,
            color_discrete_sequence=SUSI_DISCRETE_COLORS,
            title=f"{gu} 연도별 SUSI점수와 구성 점수",
            labels={"스시점수": "SUSI점수"},
        )),
        use_container_width=True,
    )

def get_profile(bundle: dict[str, pd.DataFrame], year: int, gu: str) -> pd.Series | None:
    profile = bundle["work_alt"]
    matched = profile[(profile["연도"].astype(int) == year) & (profile["자치구"] == gu)]
    if matched.empty:
        return None
    return matched.iloc[0]


def profile_keywords(profile: pd.Series | None) -> list[str]:
    if profile is None:
        return []

    base_tag = str(profile.get("기본태그", ""))
    cluster_label = str(profile.get("cluster_label_alt", ""))
    keywords = []
    keywords.extend(TAG_TO_SOLUTION_KEYWORDS.get(base_tag, []))
    keywords.extend(CLUSTER_TO_SOLUTION_KEYWORDS.get(cluster_label, []))

    for part in cluster_label.replace(" 취약형", "").split("+"):
        stress_tag = f"{part.strip()}취약"
        keywords.extend(TAG_TO_SOLUTION_KEYWORDS.get(stress_tag, []))

    return list(dict.fromkeys([keyword for keyword in keywords if keyword]))


def profile_stresses(profile: pd.Series | None) -> list[str]:
    if profile is None:
        return []

    stresses = []
    base_tag = str(profile.get("기본태그", ""))
    stresses.extend(TAG_TO_STRESS.get(base_tag, []))

    cluster_label = str(profile.get("cluster_label_alt", ""))
    for stress in ["환경", "안전", "소음", "교통"]:
        if stress in cluster_label:
            stresses.append(stress)

    return list(dict.fromkeys(stresses))


def matched_recommendations(bundle: dict[str, pd.DataFrame], year: int, gu: str, limit: int = 50) -> pd.DataFrame:
    profile = get_profile(bundle, int(year), gu)
    matched = bundle["matched_healing"].copy()
    if profile is None or matched.empty:
        return matched.head(0)

    stresses = profile_stresses(profile)
    keywords = profile_keywords(profile)
    base_tag = str(profile.get("기본태그", ""))
    cluster_label = str(profile.get("cluster_label_alt", ""))
    comprehensive = base_tag.replace("취약", "") not in cluster_label and "전반 안정" not in str(profile.get("기본태그_유형", ""))

    def split_values(value) -> set[str]:
        return {item for item in str(value).split("|") if item and item != "nan"}

    rows = []
    for _, row in matched.iterrows():
        place_stresses = split_values(row.get("매칭가능_스트레스분류", ""))
        place_basic_tags = split_values(row.get("매칭가능_기본태그", ""))
        place_clusters = split_values(row.get("매칭가능_cluster_label_alt", ""))
        place_keywords = split_values(row.get("추천_크롤링태그", ""))

        stress_hit = sorted(place_stresses.intersection(stresses))
        keyword_hit = sorted(place_keywords.intersection(keywords))
        profile_hit = base_tag in place_basic_tags or cluster_label in place_clusters
        if not stress_hit or not (keyword_hit or profile_hit):
            continue

        same_gu = gu in split_values(row.get("힐링스팟자치구", ""))
        record = row.to_dict()
        record["연도"] = int(year)
        record["스트레스자치구"] = gu
        record["매칭_스트레스분류"] = "|".join(stress_hit)
        record["해결태그"] = row.get("장소_해결태그", "")
        record["추천_크롤링태그"] = "|".join(keyword_hit or sorted(place_keywords))
        record["스트레스_기본태그"] = base_tag
        record["기본태그_유형"] = profile.get("기본태그_유형", "")
        record["cluster_label_alt"] = cluster_label
        record["종합스트레스구역"] = comprehensive
        record["종합힐링태그"] = "종합힐링" if comprehensive else ""
        record["같은자치구여부"] = same_gu
        record["매칭태그수"] = len(keyword_hit or place_keywords)
        record["매칭사유"] = (
            f"{base_tag} / {cluster_label} → "
            f"{record['매칭_스트레스분류']} 태그({record['추천_크롤링태그']})"
        )
        rows.append(record)

    if not rows:
        return matched.head(0)
    result = pd.DataFrame(rows)
    return result.sort_values(["같은자치구여부", "매칭태그수", "장소명"], ascending=[False, False, True]).head(limit).reset_index(drop=True)


def matched_for_map(matched: pd.DataFrame) -> pd.DataFrame:
    mapped = matched.copy()
    mapped["자치구"] = mapped.get("대표자치구", mapped["힐링스팟자치구"])
    mapped["스트레스분류"] = mapped["매칭_스트레스분류"]
    mapped["해결태그"] = mapped["추천_크롤링태그"].fillna(mapped.get("해결태그", ""))
    mapped["lat"] = pd.to_numeric(mapped["lat"], errors="coerce")
    mapped["lon"] = pd.to_numeric(mapped["lon"], errors="coerce")
    return mapped


def top_component_scores(profile: pd.Series, limit: int = 2) -> list[tuple[str, float]]:
    scores = []
    for stress in ["환경", "안전", "소음", "교통"]:
        value = pd.to_numeric(profile.get(f"{stress}점수"), errors="coerce")
        if pd.notna(value):
            scores.append((stress, float(value)))
    return sorted(scores, key=lambda item: item[1], reverse=True)[:limit]


def policy_cluster_theme(cluster: str, top_stresses: list[str]) -> tuple[str, list[str]]:
    normalized = cluster.replace(" ", "")
    scenario_map = {
        "환경+안전취약형": (
            "생활환경 개선과 안심 체류를 함께 설계하는 유형",
            [
                "녹지·쉼터 확충만으로 끝내기보다 야간 이용, 조명, 보행 시야, 공공시설 접근성을 함께 점검합니다.",
                "공원·도서관·공공시설 주변을 안심 회복 거점으로 묶어 체류 가능한 장소를 먼저 정비합니다.",
            ],
        ),
        "안전+교통취약형": (
            "이동 과정의 불안과 혼잡 피로를 동시에 낮추는 유형",
            [
                "역세권, 환승 지점, 통학·통근 동선처럼 사람이 몰리는 축에서 안전한 대기·휴식 공간을 우선 확인합니다.",
                "보행 동선 개선, 안심 귀가 동선, 짧은 휴식 장소 안내를 하나의 이동 지원 패키지로 묶는 방식이 적합합니다.",
            ],
        ),
        "환경+소음취약형": (
            "시끄럽고 답답한 생활권에서 조용한 회복 공간을 확보하는 유형",
            [
                "도로·상업지 주변의 소음 노출을 줄이기 위해 숲, 산책로, 도서관, 조용한 실내 공간을 대체 회복지로 연결합니다.",
                "녹지축과 저소음 체류 장소를 같이 보여주어 외부 환경 부담을 피할 수 있는 선택지를 넓힙니다.",
            ],
        ),
        "소음+교통취약형": (
            "혼잡한 이동축의 소음과 피로를 완충하는 유형",
            [
                "환승·간선도로 주변에서는 빠르게 벗어나 쉴 수 있는 근거리 회복 장소를 먼저 안내합니다.",
                "조용한 카페, 도서관, 공원처럼 짧은 체류가 가능한 장소를 통근·방문 동선과 함께 연결합니다.",
            ],
        ),
    }
    if normalized in scenario_map:
        return scenario_map[normalized]

    primary = top_stresses[0] if top_stresses else ""
    fallback = {
        "환경": "체감 환경 부담을 낮추는 생활권 회복 유형",
        "안전": "안심하고 머무를 수 있는 회복 거점 강화 유형",
        "소음": "저소음 체류 공간 안내 강화 유형",
        "교통": "이동 피로를 줄이는 근거리 휴식 연결 유형",
    }.get(primary, "스트레스 유형에 맞춘 생활권 회복 유형")
    return fallback, []


def healing_keyword_focus(keywords: list[str]) -> str:
    text = " ".join(keywords)
    if any(word in text for word in ["도서관", "카페", "쉼터"]):
        return "실내형 회복 장소를 함께 제시해 날씨나 시간대에 덜 흔들리는 선택지를 확보합니다."
    if any(word in text for word in ["공원", "숲", "산책", "한강"]):
        return "녹지·산책형 장소를 중심으로 일상적인 회복 동선을 만들 수 있습니다."
    if any(word in text for word in ["경찰", "지구대", "안심", "사람"]):
        return "사람의 체류와 공공 안전 자원이 있는 장소를 우선 안내해 심리적 안정감을 높입니다."
    if any(word in text for word in ["자전거", "주차", "역"]):
        return "이동 동선과 바로 이어지는 장소를 우선 보여주어 접근 부담을 줄입니다."
    return "추천 태그가 붙은 장소를 지도와 표에서 함께 확인하게 해 탐색 흐름을 단순화합니다."


def split_pipe_values(value) -> list[str]:
    return [item.strip() for item in str(value).split("|") if item.strip() and item.strip() != "nan"]


def top_values_from_pipe(df: pd.DataFrame, column: str, limit: int = 3) -> list[str]:
    if df.empty or column not in df.columns:
        return []
    values = []
    for value in df[column].dropna():
        values.extend(split_pipe_values(value))
    if not values:
        return []
    return pd.Series(values).value_counts().head(limit).index.tolist()


def recommendation_linkage_items(recommendations: pd.DataFrame, gu: str) -> list[str]:
    if recommendations.empty:
        return ["지역 배치: 현재 조건에서는 매칭 장소가 적어, 필터를 넓혀 후보지를 추가 확인하는 방식이 적합합니다."]

    same_count = int(recommendations.get("같은자치구여부", pd.Series(dtype=bool)).sum())
    total_count = len(recommendations)
    same_ratio = same_count / total_count if total_count else 0

    district_col = "대표자치구" if "대표자치구" in recommendations.columns else "힐링스팟자치구"
    district_series = recommendations[district_col].fillna("").map(lambda value: split_pipe_values(value)[0] if split_pipe_values(value) else "")
    top_districts = [district for district in district_series.value_counts().head(3).index.tolist() if district]
    outside_districts = [district for district in top_districts if district != gu]
    top_tags = top_values_from_pipe(recommendations, "추천_크롤링태그", limit=3)
    top_places = recommendations["장소명"].dropna().head(2).tolist() if "장소명" in recommendations.columns else []

    if same_ratio >= 0.35:
        district_text = f"지역 배치: {gu} 내부 추천지가 충분하므로 자치구 내 생활권 안내를 먼저 구성하고, 필요할 때 주변 구 후보를 보조로 붙입니다."
    elif outside_districts:
        district_text = f"지역 배치: {gu} 내부 후보만으로 제한하지 말고 {', '.join(outside_districts[:2])} 등 연결 자치구의 회복 자원까지 함께 제시합니다."
    else:
        district_text = f"지역 배치: {gu} 내부 후보가 제한적이므로 같은 스트레스 유형의 서울권 힐링스팟을 보완 후보로 함께 봅니다."

    tag_text = (
        f"추천 기준: 실제 매칭 결과에서 {', '.join(top_tags)} 태그가 많이 나타나므로 이 태그를 우선 필터로 사용합니다."
        if top_tags
        else "추천 기준: 실제 매칭 결과에서 반복되는 힐링태그를 우선 필터로 사용합니다."
    )
    place_text = (
        f"활용 방식: 예시 장소로 {', '.join(top_places)} 등을 먼저 보여주면 정책 제언과 추천 결과가 자연스럽게 이어집니다."
        if top_places
        else "활용 방식: 표와 지도에서 대표 장소를 함께 보여주어 정책 제언과 추천 결과가 이어지도록 합니다."
    )

    return [district_text, tag_text, place_text]


def policy_summary_text(profile: pd.Series, year: int, gu: str, top_stresses: list[str]) -> str:
    base_tag = str(profile.get("기본태그", ""))
    cluster = str(profile.get("cluster_label_alt", ""))
    stress_text = ", ".join(top_stresses) if top_stresses else base_tag

    return (
        f"{gu}는 {int(year)}년 기준 {base_tag} · {cluster}이며, "
        f"{stress_text} 관련 스트레스 대응을 우선 검토할 수 있습니다."
    )


def policy_direction_items(top_stresses: list[str], base_type: str, cluster: str) -> list[str]:
    _, scenario_items = policy_cluster_theme(cluster, top_stresses)
    if scenario_items:
        return scenario_items[:3]

    direction_map = {
        "환경": "녹지, 그늘, 실내 쉼터, 수변 보행축처럼 체감 환경 부담을 낮추는 회복 공간 접근성을 우선 점검합니다.",
        "안전": "야간 보행, 귀가 동선, 공공시설 주변 체류 공간을 함께 살펴 안심하고 머물 수 있는 회복 장소를 확보합니다.",
        "소음": "상업지, 간선도로, 역세권 주변의 소음 민감 구간에는 조용한 실내·녹지형 회복 장소 안내를 강화합니다.",
        "교통": "혼잡한 환승·통근 동선 주변에는 짧게 쉬어갈 수 있는 공원, 카페, 산책로 접근성을 높이는 방향이 적합합니다.",
    }
    items = [direction_map[stress] for stress in top_stresses if stress in direction_map]

    if len(top_stresses) >= 2:
        pair_text = " + ".join(top_stresses[:2])
        items.append(f"복합 요인({pair_text})이 나타나는 구역은 부서별 단일 사업보다 보행·안전·휴식 자원을 묶은 패키지형 대응이 적합합니다.")
    elif "전반 안정" in base_type:
        items.append("전반 안정형은 신규 확충보다 기존 힐링스팟의 접근성, 안내성, 이용 편의성을 유지하는 관리형 정책이 어울립니다.")

    return items[:4]


def policy_action_items(
    top_stresses: list[str],
    base_type: str,
    cluster: str,
    keywords: list[str],
    recommendations: pd.DataFrame,
    gu: str,
) -> list[str]:
    primary = top_stresses[0] if top_stresses else ""
    theme, _ = policy_cluster_theme(cluster, top_stresses)
    primary_action = {
        "환경": "공원·숲·산책로·실내 쉼터를 생활권 회복 후보지로 우선 배치합니다.",
        "안전": "사람의 체류가 있고 접근이 쉬운 공원·도서관·공공시설형 장소를 안심 회복 거점으로 묶습니다.",
        "소음": "도서관·숲·조용한 카페처럼 체류 소음이 낮은 장소를 별도 추천군으로 분리합니다.",
        "교통": "역세권과 통근 동선 주변에서 짧게 접근 가능한 공원·산책로·쉼터를 먼저 노출합니다.",
    }.get(primary, "선택 자치구의 스트레스 유형과 맞는 힐링스팟을 생활권 안내 자원으로 묶습니다.")

    if len(top_stresses) >= 2:
        operation = f"추천 기준은 단일 태그보다 복합 요인({'+'.join(top_stresses[:2])})과 동시에 맞물리는 힐링태그를 우선합니다."
    elif "한가지" in base_type:
        operation = f"{primary or '주요'} 스트레스가 뚜렷한 유형이므로 관련 힐링태그는 기본 추천으로, 보조 태그는 선택 필터로 둡니다."
    elif "전반 안정" in base_type:
        operation = "추천 기준은 취약 대응보다 이용 목적별 탐색에 가깝게 두고, 자치구 내 균등한 장소 분포를 유지합니다."
    else:
        operation = "추천 범위는 자치구 내부에만 고정하지 않고 인접 자치구 장소까지 열어 실제 이동 가능한 선택지를 넓힙니다."

    return [
        f"지도 운영: {theme}에 맞춰 {primary_action}",
        operation,
        *recommendation_linkage_items(recommendations, gu),
        healing_keyword_focus(keywords),
    ][:5]


def policy_recommendations(
    profile: pd.Series,
    year: int,
    gu: str,
    keywords: list[str],
    recommendations: pd.DataFrame,
) -> tuple[str, list[str], list[str]]:
    stresses = profile_stresses(profile)
    top_scores = top_component_scores(profile, limit=2)
    top_stresses = list(dict.fromkeys([stress for stress, _ in top_scores] + stresses))[:3]
    base_type = str(profile.get("기본태그_유형", ""))
    cluster = str(profile.get("cluster_label_alt", ""))
    summary = policy_summary_text(profile, year, gu, top_stresses)
    directions = policy_direction_items(top_stresses, base_type, cluster)
    actions = policy_action_items(top_stresses, base_type, cluster, keywords, recommendations, gu)
    return summary, directions[:4], actions


def render_policy_card(profile: pd.Series, year: int, gu: str, keywords: list[str], recommendations: pd.DataFrame) -> None:
    summary, directions, actions = policy_recommendations(profile, year, gu, keywords, recommendations)
    direction_items = "".join(f"<li>{item}</li>" for item in directions)
    action_items = "".join(f"<li>{item}</li>" for item in actions)
    keyword_text = ", ".join(keywords[:8]) if keywords else "연계 태그 없음"
    st.markdown(
        f"""
        <div class="policy-card">
          <div class="policy-card-title">정책적 제언</div>
          <div class="policy-card-summary">{summary}</div>
          <div class="policy-card-section-title">정책 방향</div>
          <ul>{direction_items}</ul>
          <div class="policy-card-section-title">실행·힐링스팟 연계</div>
          <ul>{action_items}</ul>
          <div class="policy-card-note">힐링스팟 연계 태그: {keyword_text}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def safe_html(value) -> str:
    if pd.isna(value):
        return ""
    return html.escape(str(value))


def place_url(row: pd.Series) -> str:
    for col in ["플레이스URL", "place_url", "장소URL", "url"]:
        value = row.get(col, "")
        if pd.notna(value) and str(value).strip() and str(value).strip().lower() != "nan":
            return str(value).strip()
    lat = row.get("lat")
    lon = row.get("lon")
    if pd.notna(lat) and pd.notna(lon):
        return f"https://map.kakao.com/link/map/{row.get('장소명', 'place')},{lat},{lon}"
    return "https://map.kakao.com/"


def best_spot_cards(df: pd.DataFrame, limit: int = 5) -> pd.DataFrame:
    if df.empty:
        return df

    scored = df.copy()
    scored["_score"] = 0
    if "매칭태그수" in scored.columns:
        scored["_score"] += pd.to_numeric(scored["매칭태그수"], errors="coerce").fillna(0) * 10
    if "매칭키워드수" in scored.columns:
        scored["_score"] += pd.to_numeric(scored["매칭키워드수"], errors="coerce").fillna(0) * 5
    if "같은자치구여부" in scored.columns:
        scored["_score"] += scored["같은자치구여부"].fillna(False).astype(bool).astype(int) * 4
    if "추천_크롤링태그" in scored.columns:
        scored["_score"] += scored["추천_크롤링태그"].fillna("").astype(str).str.count(r"\|") + 1

    sort_cols = ["_score"]
    ascending = [False]
    for col in ["장소명", "자치구"]:
        if col in scored.columns:
            sort_cols.append(col)
            ascending.append(True)

    return (
        scored.sort_values(sort_cols, ascending=ascending)
        .drop_duplicates(subset=["장소명"], keep="first")
        .head(limit)
        .drop(columns=["_score"], errors="ignore")
    )


def render_spot_recommendation_cards(df: pd.DataFrame, title: str = "최적 추천 장소") -> None:
    cards = best_spot_cards(df, limit=5)
    st.markdown(f"#### {title}")
    if cards.empty:
        st.info("조건에 맞는 추천 장소가 없습니다.")
        return

    cols = st.columns(len(cards))
    for col, (_, row) in zip(cols, cards.iterrows()):
        district = row.get("힐링스팟자치구", row.get("자치구", ""))
        stress = row.get("매칭_스트레스분류", row.get("스트레스분류", ""))
        crawl_tags = row.get("추천_크롤링태그", row.get("해결태그", ""))
        healing_tag = row.get("해결태그", "")
        category = row.get("카테고리", row.get("대분류", ""))
        reason = row.get("매칭사유", "")
        if not reason:
            reason = f"{safe_html(stress)} 스트레스에 맞는 {safe_html(healing_tag or crawl_tags)} 계열 장소입니다."
        chips = "".join(
            f"<span class='spot-card-chip'>{safe_html(tag)}</span>"
            for tag in split_pipe_values(crawl_tags)[:3]
        )
        if healing_tag and str(healing_tag) not in str(crawl_tags):
            chips += f"<span class='spot-card-chip'>{safe_html(healing_tag)}</span>"

        with col:
            st.markdown(
                f"""
                <div class="spot-card">
                  <div class="spot-card-thumb">
                    <div class="spot-card-thumb-label">Healing Spot</div>
                    <div class="spot-card-thumb-tag">{safe_html(stress or healing_tag or category)}</div>
                  </div>
                  <div class="spot-card-body">
                    <div class="spot-card-title">{safe_html(row.get('장소명', '추천 장소'))}</div>
                    <div class="spot-card-meta">{safe_html(district)} · {safe_html(category)}</div>
                    <div class="spot-card-chip-group">{chips}</div>
                    <div class="spot-card-reason">{safe_html(reason)}</div>
                    <a class="spot-card-link" href="{safe_html(place_url(row))}" target="_blank" rel="noopener noreferrer">카카오맵에서 보기</a>
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_healing_dashboard_insight(summary: pd.DataFrame, total_places: int) -> None:
    gu_count = int(summary["자치구"].nunique())
    min_row = summary.sort_values("장소수", ascending=True).iloc[0]
    max_row = summary.sort_values("장소수", ascending=False).iloc[0]
    min_count = int(min_row["장소수"])
    max_count = int(max_row["장소수"])
    spread = max_count - min_count

    if spread == 0:
        main = f"{gu_count}개 자치구가 모두 {max_count}개씩 동일하게 분포합니다."
        note = "자치구별 힐링스팟을 균등하게 추출했다는 점을 가장 직접적으로 보여주는 상태입니다."
    elif spread <= 2:
        main = f"현재 필터 기준 자치구별 장소 수는 {min_count}~{max_count}개로, 거의 균등한 분포를 보입니다."
        note = "일부 차이는 있지만 특정 자치구에 추천 장소가 과도하게 몰리는 구조는 아닙니다."
    else:
        main = f"현재 필터 기준 장소 수는 {min_count}~{max_count}개로 차이가 있습니다."
        note = "필터 적용 후에는 특정 스트레스/힐링태그 조건 때문에 자치구별 분포가 달라질 수 있습니다."

    st.markdown(
        f"""
        <div class="insight-card">
          <div class="insight-card-title">그래프 해석</div>
          <div class="insight-card-main">{main}</div>
          <ul>
            <li>전체 힐링스팟 수는 {total_places:,}개입니다.</li>
            <li>{note}</li>
          </ul>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_work_profile(bundle: dict[str, pd.DataFrame], places: pd.DataFrame) -> None:
    profile = bundle["work_alt"]
    years = sorted(profile["연도"].dropna().astype(int).unique())
    c1, c2 = st.columns(2)
    year = c1.selectbox("연도", years, index=len(years) - 1, key="profile_year")
    year_profiles = profile[profile["연도"].astype(int) == year].copy()
    gu = c2.selectbox("자치구", sorted(year_profiles["자치구"].unique()), key="profile_gu")
    row = get_profile(bundle, year, gu)

    if row is None:
        st.info("선택한 자치구의 프로파일 데이터가 없습니다.")
        return

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("기본태그", row["기본태그"])
    c2.metric("기본태그 유형", row["기본태그_유형"])
    c3.metric("클러스터", row["cluster_label_alt"])
    c4.metric("SUSI점수", f"{row['스시점수']:.2f}")

    keywords = profile_keywords(row)

    all_recommendations = matched_recommendations(bundle, year, gu, limit=100_000)
    recommendations = all_recommendations.head(40)
    c1, c2, c3 = st.columns(3)
    c1.metric("매칭 힐링스팟", f"{len(all_recommendations):,}")
    c2.metric("같은 자치구 추천", f"{int(all_recommendations['같은자치구여부'].sum()):,}" if not all_recommendations.empty else "0")
    c3.metric("평균 매칭태그 수", f"{all_recommendations['매칭태그수'].mean():.1f}" if not all_recommendations.empty else "-")

    render_policy_card(row, year, gu, keywords, all_recommendations)

    st.dataframe(
        recommendations[
            [
                "장소명",
                "힐링스팟자치구",
                "매칭_스트레스분류",
                "추천_크롤링태그",
                "해결태그",
                "매칭태그수",
                "매칭사유",
            ]
        ].rename(
            columns={
                "매칭_스트레스분류": "스트레스태그",
                "추천_크롤링태그": "추천_해시태그",
                "해결태그": "힐링태그",
            }
        ),
        use_container_width=True,
        hide_index=True,
    )

    if not recommendations.empty:
        st_folium(
            make_point_map(matched_for_map(recommendations), "원형 점수"),
            height=520,
            use_container_width=True,
            key="profile_recommendation_map",
        )

    st.plotly_chart(
        style_plotly(px.bar(
            year_profiles.sort_values("스시점수", ascending=False),
            x="자치구",
            y="스시점수",
            color="cluster_label_alt",
            color_discrete_sequence=SUSI_DISCRETE_COLORS,
            hover_data=["기본태그", "기본태그_유형"],
            title=f"{year}년 자치구별 스트레스 프로파일",
            labels={"스시점수": "SUSI점수"},
        )),
        use_container_width=True,
    )
    profile_rank = int(year_profiles["스시점수"].rank(method="min", ascending=False)[year_profiles["자치구"] == gu].iloc[0])
    top_profile = year_profiles.sort_values("스시점수", ascending=False).iloc[0]
    cluster_counts = year_profiles["cluster_label_alt"].value_counts()
    common_cluster = cluster_counts.index[0]
    common_cluster_count = int(cluster_counts.iloc[0])
    st.markdown(
        f"""
        <div class="compact-insight">
          <strong>해석 요약</strong> · {year}년 {gu}의 SUSI점수는 {row['스시점수']:.2f}점으로 25개 자치구 중 {profile_rank}위입니다.
          같은 연도 최고 자치구는 {top_profile['자치구']}({top_profile['스시점수']:.2f}점)이며,
          가장 많이 나타나는 스트레스 유형은 {common_cluster}({common_cluster_count}개 자치구)입니다.
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_metrics(df: pd.DataFrame) -> None:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("장소 수", f"{len(df):,}")
    c2.metric("자치구", f"{df['자치구'].nunique():,}")
    c3.metric("스트레스 분류", f"{df['스트레스분류'].nunique():,}")
    c4.metric("해결 태그", f"{df['해결태그'].nunique():,}")


def render_overview_metrics(hotplaces: pd.DataFrame, susi: pd.DataFrame, kpi_year: int) -> None:
    year_susi = susi[susi["연도"] == int(kpi_year)].sort_values("스시점수", ascending=False)
    if year_susi.empty:
        year_susi = susi[susi["연도"] == susi["연도"].max()].sort_values("스시점수", ascending=False)
        kpi_year = int(year_susi["연도"].iloc[0])
    top_susi = year_susi.iloc[0]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("핫플 장소 수", f"{len(hotplaces):,}")
    c2.metric("분석 자치구", f"{susi['자치구'].nunique():,}")
    c3.metric(f"{int(kpi_year)} 평균 SUSI점수", f"{year_susi['스시점수'].mean():.2f}")
    c4.metric(f"{int(kpi_year)} SUSI 1위", top_susi["자치구"], f"{top_susi['스시점수']:.2f}")


def district_summary(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.groupby("자치구", as_index=False)
        .agg(
            장소수=("장소명", "count"),
            평균평점=("평점", "mean"),
            총리뷰수=("리뷰수", "sum"),
            해결태그수=("해결태그", "nunique"),
        )
        .sort_values(["장소수", "해결태그수"], ascending=False)
    )


def parse_year(question: str, years: list[int]) -> int:
    found = re.search(r"20\d{2}", question)
    if found:
        year = int(found.group())
        if year in years:
            return year
    return max(years)


def find_gu(question: str, gu_names: list[str]) -> str | None:
    return next((gu for gu in gu_names if gu in question), None)


def find_susi_metric(question: str) -> str:
    metric_aliases = {
        "환경": "환경점수",
        "안전": "안전점수",
        "소음": "소음점수",
        "진동": "소음점수",
        "교통": "교통점수",
        "혼잡": "교통점수",
        "스트레스": "교통점수",
        "스시": "스시점수",
        "SUSI": "스시점수",
        "susi": "스시점수",
        "종합": "스시점수",
    }
    return next((metric for key, metric in metric_aliases.items() if key in question), "스시점수")


def format_susi_rank(df: pd.DataFrame, metric: str, ascending: bool = False, limit: int = 5) -> str:
    ranked = df.sort_values(metric, ascending=ascending).head(limit)
    direction = "낮은" if ascending else "높은"
    return f"{display_metric_name(metric)} 기준 {direction} 자치구는 " + ", ".join(
        f"{row.자치구}({getattr(row, metric):.2f})" for row in ranked.itertuples()
    ) + "입니다."


def answer_susi_question(question: str, bundle: dict[str, pd.DataFrame]) -> str:
    susi = bundle["susi"]
    years = sorted(susi["연도"].dropna().astype(int).unique())
    year = parse_year(question, years)
    metric = find_susi_metric(question)
    gu = find_gu(question, sorted(susi["자치구"].unique()))
    year_df = susi[susi["연도"] == year].copy()

    if gu and ("추이" in question or "변화" in question or "연도별" in question):
        rows = susi[susi["자치구"] == gu].sort_values("연도")
        return gu + "의 SUSI점수 추이는 " + ", ".join(
            f"{int(row.연도)}년 {row.스시점수:.2f}점" for row in rows.itertuples()
        ) + "입니다."

    if gu:
        row = year_df[year_df["자치구"] == gu]
        if row.empty:
            return f"{year}년 {gu} 데이터가 없습니다."
        r = row.iloc[0]
        return (
            f"{year}년 {gu}의 SUSI점수는 {r['스시점수']:.2f}점입니다. "
            f"구성은 환경 {r['환경점수']:.2f}, 안전 {r['안전점수']:.2f}, "
            f"소음 {r['소음점수']:.2f}, 교통 {r['교통점수']:.2f}점이고 "
            f"전체 순위는 {int(r['스시순위'])}위입니다."
        )

    if "낮" in question or "최저" in question or "하위" in question:
        return f"{year}년 기준, " + format_susi_rank(year_df, metric, ascending=True)

    if "평균" in question:
        return f"{year}년 {display_metric_name(metric)} 평균은 {year_df[metric].mean():.2f}점입니다."

    if "1위" in question or "순위" in question or "높" in question or "최고" in question or "좋" in question:
        return f"{year}년 기준, " + format_susi_rank(year_df, metric, ascending=False)

    top = year_df.sort_values("스시점수", ascending=False).head(3)
    return f"{year}년 SUSI점수 상위 3개 자치구는 " + ", ".join(
        f"{row.자치구}({row.스시점수:.2f})" for row in top.itertuples()
    ) + "입니다."


def answer_profile_question(question: str, df: pd.DataFrame, bundle: dict[str, pd.DataFrame]) -> str:
    profile = bundle["work_alt"]
    years = sorted(profile["연도"].dropna().astype(int).unique())
    year = parse_year(question, years)
    gu = find_gu(question, sorted(profile["자치구"].unique()))

    if gu is None:
        cluster_counts = profile[profile["연도"].astype(int) == year]["cluster_label_alt"].value_counts()
        return f"{year}년 자치구 스트레스 유형은 " + ", ".join(
            f"{label} {count}개" for label, count in cluster_counts.items()
        ) + "로 나뉩니다. 특정 자치구를 함께 물어보면 맞춤 추천까지 답할 수 있어요."

    row = get_profile(bundle, year, gu)
    if row is None:
        return f"{year}년 {gu} 프로파일 데이터가 없습니다."

    keywords = profile_keywords(row)
    stresses = profile_stresses(row)
    if "추천" in question or "장소" in question or "힐링" in question:
        recommendations = matched_recommendations(bundle, year, gu, limit=5)
        return (
            f"{year}년 {gu}는 {row['기본태그']} / {row['cluster_label_alt']}입니다. "
            f"추천 태그는 {', '.join(keywords[:6])}이고, 추천 장소는 "
            + ", ".join(
                f"{place.장소명}({place.힐링스팟자치구}, 태그 {place.매칭태그수}개)"
                for place in recommendations.itertuples()
            )
            + "입니다."
        )

    return (
        f"{year}년 {gu}의 기본태그는 {row['기본태그']}, 유형은 {row['기본태그_유형']}, "
        f"클러스터는 {row['cluster_label_alt']}입니다. 주요 스트레스 분류는 "
        f"{', '.join(stresses) if stresses else '없음'}이고 추천 해결 태그는 "
        f"{', '.join(keywords[:8]) if keywords else '없음'}입니다."
    )


def answer_question(question: str, df: pd.DataFrame, bundle: dict[str, pd.DataFrame]) -> str:
    q = question.strip()
    if not q:
        return "질문을 입력해 주세요."

    profile_terms = ["기본태그", "클러스터", "유형", "맞춤", "취약형"]
    if any(term in q for term in profile_terms):
        return answer_profile_question(q, df, bundle)

    gu_names = sorted(bundle["work_alt"]["자치구"].unique())
    if "추천" in q and any(gu in q for gu in gu_names):
        return answer_profile_question(q, df, bundle)

    susi_terms = ["스시", "SUSI", "susi", "수치", "환경", "안전", "소음", "진동", "교통", "혼잡", "스트레스", "순위", "2022", "2023", "2024"]
    if any(term in q for term in susi_terms):
        return answer_susi_question(q, bundle)

    if "몇" in q and ("개" in q or "장소" in q):
        return f"현재 필터 기준으로 {len(df):,}개 장소가 있습니다."
    if "자치구" in q and ("많" in q or "순위" in q):
        top = df["자치구"].value_counts().head(5)
        return "장소가 많은 자치구는 " + ", ".join(f"{k} {v:,}개" for k, v in top.items()) + "입니다."
    if "추천" in q or "힐링" in q or "좋" in q:
        top = df.sort_values(["자치구", "스트레스분류", "해결태그", "장소명"]).head(5)
        return "추천 장소는 " + ", ".join(
            f"{row.장소명}({row.자치구}, {row.스트레스분류}/{row.해결태그})" for row in top.itertuples()
        ) + "입니다."
    if "카페" in q:
        cafes = df[df["카테고리"].astype(str).str.contains("카페|디저트|베이커리", na=False)]
        top = cafes.sort_values(["자치구", "장소명"]).head(5)
        return "카페/디저트 추천은 " + ", ".join(
            f"{row.장소명}({row.자치구})" for row in top.itertuples()
        ) + "입니다."

    return (
        "예: '힐링스팟 추천해줘', '카페 추천해줘', "
        "'2024년 SUSI점수 1위는?', '강남구 SUSI점수 추이 알려줘', "
        "'환경점수 높은 자치구는?'처럼 물어보세요."
    )


apply_design_tokens()

render_brand_header()

susi_bundle = load_susi_bundle(data_file_signature())
susi_years = sorted(susi_bundle["susi"]["연도"].dropna().astype(int).unique())
places = load_healing_solution_places(healing_file_signature())
marker_slider_max = max(50, len(places))
marker_slider_default = min(450, marker_slider_max)

with st.sidebar:
    kpi_year = st.selectbox("KPI 기준 연도", susi_years, index=len(susi_years) - 1)
    st.divider()
    st.header("지도 설정")
    st.caption("기본 데이터: 정제 힐링스팟 자치구 균등 데이터")
    marker_limit = st.slider("지도 표시 최대 개수", 50, marker_slider_max, marker_slider_default, step=50)
    st.divider()

filtered = filter_places(places)
map_df = filtered.sort_values(["자치구", "스트레스분류", "해결태그", "장소명"]).head(marker_limit)

render_overview_metrics(filtered, susi_bundle["susi"], kpi_year)

tab_map, tab_susi_map, tab_susi_dashboard, tab_profile, tab_match, tab_dashboard, tab_chat = st.tabs(
    ["힐링스팟 지도", "SUSI점수 지도", "SUSI 대시보드", "자치구 맞춤 추천", "힐링 매칭", "힐링 대시보드", "챗봇"]
)

with tab_map:
    st.subheader("스트레스 해결책 기반 힐링 스팟 지도")
    score_mode = st.radio("지도 표현", ["클러스터", "원형 점수"], horizontal=True, key="healing_score_map_mode")
    if map_df.empty:
        st.info("조건에 맞는 장소가 없습니다.")
    else:
        map_col, legend_col = st.columns([4.6, 1])
        stress_options = [
            str(value).strip()
            for value in sorted(map_df["스트레스분류"].dropna().unique())
            if str(value).strip() and str(value).strip() != "nan"
        ]
        selected_stresses = []
        with legend_col:
            st.markdown("**스트레스분류**")
            stress_keys = []
            for idx, stress in enumerate(stress_options):
                stress_key = re.sub(r"[^0-9A-Za-z가-힣_]+", "_", stress)
                stress_keys.append(f"healing_stress_filter_{idx}_{stress_key}")

            b1, b2 = st.columns(2)
            if b1.button("전체 선택", use_container_width=True, key="select_all_healing_stress"):
                for key in stress_keys:
                    st.session_state[key] = True
            if b2.button("전체 해제", use_container_width=True, key="clear_all_healing_stress"):
                for key in stress_keys:
                    st.session_state[key] = False

            for idx, stress in enumerate(stress_options):
                count = int((map_df["스트레스분류"].astype(str).str.strip() == stress).sum())
                stress_key = re.sub(r"[^0-9A-Za-z가-힣_]+", "_", stress)
                checkbox_key = f"healing_stress_filter_{idx}_{stress_key}"
                dot_col, check_col = st.columns([0.12, 0.88])
                dot_col.markdown(
                    f"<span style='color:{stress_color(stress)};font-size:26px;line-height:1.25;'>●</span>",
                    unsafe_allow_html=True,
                )
                if check_col.checkbox(f"{stress} ({count})", value=True, key=checkbox_key):
                    selected_stresses.append(stress)

        filtered_map_df = map_df[map_df["스트레스분류"].astype(str).str.strip().isin(selected_stresses)]
        with map_col:
            if filtered_map_df.empty:
                st.info("선택한 스트레스분류에 해당하는 장소가 없습니다.")
            else:
                st_folium(
                    make_healing_score_map(filtered_map_df, score_mode),
                    height=680,
                    use_container_width=True,
                    key="healing_score_map",
                )
with tab_susi_map:
    render_susi_score_map(susi_bundle["susi"])

with tab_susi_dashboard:
    st.subheader("SUSI점수 대시보드")
    render_susi_dashboard(susi_bundle)

with tab_profile:
    st.subheader("자치구 스트레스 프로파일 기반 맞춤 추천")
    render_work_profile(susi_bundle, filtered)

with tab_match:
    st.subheader("조건 기반 힐링스팟 매칭")
    profile_mode = st.toggle("선택한 자치구의 스트레스 프로파일 적용", value=True)
    if profile_mode:
        profile_years = sorted(susi_bundle["work_alt"]["연도"].dropna().astype(int).unique())
        p1, p2 = st.columns(2)
        profile_year = p1.selectbox("프로파일 연도", profile_years, index=len(profile_years) - 1, key="match_profile_year")
        year_profiles = susi_bundle["work_alt"][susi_bundle["work_alt"]["연도"].astype(int) == profile_year]
        profile_gu = p2.selectbox("프로파일 자치구", sorted(year_profiles["자치구"].unique()), key="match_profile_gu")
        selected_profile = get_profile(susi_bundle, profile_year, profile_gu)
        if selected_profile is not None:
            st.caption(
                f"{profile_gu} · {int(profile_year)}년 · {selected_profile['기본태그']} · "
                f"{selected_profile['cluster_label_alt']}"
            )
            matched = matched_recommendations(susi_bundle, profile_year, profile_gu, limit=40)
            render_spot_recommendation_cards(matched, "최적 추천 장소 5")
            with st.expander("전체 매칭 결과 표 보기"):
                st.dataframe(
                    matched[
                        [
                            "장소명",
                            "힐링스팟자치구",
                            "매칭_스트레스분류",
                            "추천_크롤링태그",
                            "해결태그",
                            "매칭태그수",
                            "매칭사유",
                        ]
                    ].rename(
                        columns={
                            "매칭_스트레스분류": "스트레스태그",
                            "추천_크롤링태그": "추천_해시태그",
                            "해결태그": "힐링태그",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "장소명": st.column_config.TextColumn("장소명", width="medium"),
                        "힐링스팟자치구": st.column_config.TextColumn("힐링스팟자치구", width="small"),
                        "스트레스태그": st.column_config.TextColumn("스트레스태그", width="small"),
                        "추천_해시태그": st.column_config.TextColumn("추천_해시태그", width="medium"),
                        "힐링태그": st.column_config.TextColumn("힐링태그", width="medium"),
                        "매칭태그수": st.column_config.NumberColumn("매칭태그수", width="small"),
                        "매칭사유": st.column_config.TextColumn("매칭사유", width="large"),
                    },
                )
            if not matched.empty:
                st_folium(
                    make_point_map(matched_for_map(matched), "원형 점수"),
                    height=520,
                    use_container_width=True,
                    key="match_profile_map",
                )
    else:
        c1, c2, c3 = st.columns(3)
        target_stress = c1.multiselect(
            "해결하고 싶은 스트레스",
            sorted(filtered["스트레스분류"].dropna().unique()),
            default=list(sorted(filtered["스트레스분류"].dropna().unique())),
        )
        prefer_nature = c2.checkbox("공원/산책/숲 선호", value=True)
        avoid_drink = c3.checkbox("술집/유흥 제외", value=True)

        matched = filtered.copy()
        if target_stress:
            matched = matched[matched["스트레스분류"].isin(target_stress)]
        if prefer_nature:
            nature_mask = matched[["해결태그", "카테고리", "장소명"]].astype(str).apply(
                lambda col: col.str.contains("공원|산책|숲|한강|도서관|조용한 카페", na=False)
            ).any(axis=1)
            matched = matched[nature_mask]
        else:
            matched = matched.copy()
        if avoid_drink:
            matched = matched[~matched[["카테고리", "장소명"]].astype(str).apply(
                lambda col: col.str.contains("술집|포차|호프|유흥", na=False)
            ).any(axis=1)]

        matched = matched.sort_values(["자치구", "스트레스분류", "해결태그", "장소명"]).head(20)
        render_spot_recommendation_cards(matched, "최적 추천 장소 5")
        with st.expander("전체 매칭 결과 표 보기"):
            st.dataframe(
                matched[["장소명", "자치구", "스트레스분류", "해결태그", "카테고리", "데이터출처"]].rename(
                columns={"스트레스분류": "스트레스태그", "해결태그": "힐링태그"}
                ),
                use_container_width=True,
                hide_index=True,
                column_config={
                    "장소명": st.column_config.TextColumn("장소명", width="medium"),
                    "자치구": st.column_config.TextColumn("자치구", width="small"),
                    "스트레스태그": st.column_config.TextColumn("스트레스태그", width="small"),
                    "힐링태그": st.column_config.TextColumn("힐링태그", width="medium"),
                    "카테고리": st.column_config.TextColumn("카테고리", width="medium"),
                    "데이터출처": st.column_config.TextColumn("데이터출처", width="small"),
                },
            )
        if not matched.empty:
            st_folium(
                make_point_map(matched, "원형 점수"),
                height=520,
                use_container_width=True,
                key="manual_match_map",
            )

with tab_dashboard:
    st.subheader("분석 대시보드")
    dashboard_df = filtered.copy()
    if "힐링스팟자치구" in dashboard_df.columns:
        dashboard_df["자치구"] = dashboard_df["힐링스팟자치구"].fillna("").astype(str).str.split("|").str[0].str.strip()
    elif "대표자치구" in dashboard_df.columns:
        dashboard_df["자치구"] = dashboard_df["대표자치구"].fillna("").astype(str).str.split("|").str[0].str.strip()
    else:
        dashboard_df["자치구"] = dashboard_df["자치구"].fillna("").astype(str).str.split("|").str[0].str.strip()
    summary = district_summary(dashboard_df)
    target_per_gu = summary["장소수"].median()
    min_count = int(summary["장소수"].min())
    max_count = int(summary["장소수"].max())
    c1, c2, c3 = st.columns(3)
    c1.metric("분석 자치구", f"{summary['자치구'].nunique():,}")
    c2.metric("자치구별 중앙 장소 수", f"{target_per_gu:.0f}")
    c3.metric("전체 힐링스팟 수", f"{len(dashboard_df):,}")

    donut = px.pie(
        summary.sort_values("자치구"),
        names="자치구",
        values="장소수",
        hole=0.58,
        color_discrete_sequence=SUSI_DISCRETE_COLORS,
        title="자치구별 힐링스팟 장소 수 비중",
    )
    donut.update_traces(textposition="inside", textinfo="percent", hovertemplate="%{label}<br>장소 수: %{value}<br>비중: %{percent}<extra></extra>")
    donut.update_layout(showlegend=True, legend_title_text="자치구")
    donut = style_plotly(donut)
    chart_col, insight_col = st.columns([2.2, 1])
    with chart_col:
        st.plotly_chart(donut, use_container_width=True)
    with insight_col:
        render_healing_dashboard_insight(summary, len(dashboard_df))

    top_healing_tag = filtered["해결태그"].value_counts().head(1)
    top_tag_text = f"{top_healing_tag.index[0]}({int(top_healing_tag.iloc[0])}개)" if not top_healing_tag.empty else "없음"
    stress_tag_summary = (
        filtered.groupby("스트레스분류")["해결태그"]
        .agg(lambda values: values.value_counts().index[0] if not values.empty else "")
        .head(3)
    )
    stress_tag_text = ", ".join(f"{stress}: {tag}" for stress, tag in stress_tag_summary.items() if tag)

    st.plotly_chart(
        style_plotly(px.histogram(
            filtered,
            x="스트레스분류",
            color="해결태그",
            color_discrete_sequence=SUSI_DISCRETE_COLORS,
            title="스트레스분류별 힐링태그 분포",
        )),
        use_container_width=True,
    )
    st.markdown(
        f"""
        <div class="compact-insight">
          <strong>해석 요약</strong> · 이 그래프는 스트레스분류별로 어떤 힐링태그가 많이 연결되었는지 보여줍니다.
          현재 필터 기준 가장 많이 선정된 힐링태그는 {top_tag_text}입니다.
          {f"주요 스트레스분류별 대표 힐링태그는 {stress_tag_text}입니다." if stress_tag_text else ""}
        </div>
        """,
        unsafe_allow_html=True,
    )

with tab_chat:
    st.subheader("데이터 챗봇")
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {
                "role": "assistant",
                "content": "힐링스팟과 SUSI점수 데이터에 대해 물어보세요. 예: 2024년 SUSI점수 1위는?",
            }
        ]

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.write(message["content"])

    question = st.chat_input("예: 2024년 SUSI점수 1위는?")
    if question:
        st.session_state.messages.append({"role": "user", "content": question})
        st.session_state.messages.append(
            {"role": "assistant", "content": answer_question(question, filtered, susi_bundle)}
        )
        st.rerun()
