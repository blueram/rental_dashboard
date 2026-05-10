import json
import html
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
import re
from io import StringIO
from pathlib import Path
from urllib.parse import urljoin

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

try:
    import requests
    from bs4 import BeautifulSoup
except Exception:
    requests = None
    BeautifulSoup = None


APP_TITLE = "렌탈 정보 대시보드"

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"
ASSETS_DIR = BASE_DIR / "assets"
CI_DIR = ASSETS_DIR / "ci"
CARD_DIR = ASSETS_DIR / "cards"

PRICE_FILE = DATA_DIR / "price_data.json"
BEST_FILE = DATA_DIR / "best_products.json"
CARD_DISCOUNT_FILE = DATA_DIR / "card_discount_data.json"
IMAGE_CACHE_FILE = DATA_DIR / "image_cache.json"

LG_CI_PATH = CI_DIR / "lghellovision_ci.png"
HELLO_RENTAL_CI_PATH = CI_DIR / "hello_rental_ci.png"

CARD_IMAGE_MAP = {
    "우리": CARD_DIR / "woori_card.png",
    "신한": CARD_DIR / "shinhan_card.png",
    "하나": CARD_DIR / "hana_card.png",
    "롯데": CARD_DIR / "lotte_card.png",
}

BASE_SEARCH_URL = "https://rental.lghellovision.net/search/list.do?searchValue="
CENTER_PHONE = "1855-1020"

DATA_DIR.mkdir(exist_ok=True)
ASSETS_DIR.mkdir(exist_ok=True)
CI_DIR.mkdir(exist_ok=True)
CARD_DIR.mkdir(exist_ok=True)

def get_query_param(name: str, default: str = "") -> str:
    try:
        value = st.query_params.get(name, default)
        if isinstance(value, list):
            return value[0] if value else default
        return value or default
    except Exception:
        try:
            params = st.experimental_get_query_params()
            value = params.get(name, [default])
            return value[0] if value else default
        except Exception:
            return default



st.set_page_config(
    page_title=APP_TITLE,
    page_icon="LG",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>
:root {
    --lg-red: #a50034;
    --lg-red-2: #c3003e;
    --soft-red: #fff1f5;
    --line: #e6e8ee;
    --text: #111827;
    --muted: #64748b;
}

.stApp { background: #ffffff; color: var(--text); }
.block-container { padding-top: 0.8rem; padding-left: 1.2rem; padding-right: 1.2rem; max-width: 1680px; margin: 0 auto; }
[data-testid="stSidebar"] { background: #ffffff; border-right: 1px solid var(--line); }
[data-testid="stSidebar"] > div:first-child { padding-top: 1.0rem; }

.lg-topbar {
    height: 70px; border-bottom: 1px solid var(--line); display: flex; align-items: center;
    justify-content: space-between; padding: 0 6px 0 0; background: #ffffff;
}
.lg-brand { display: flex; align-items: center; gap: 12px; font-weight: 900; font-size: 24px; }
.lg-logo {
    width: 40px; height: 40px; border-radius: 50%; background: var(--lg-red); color: white;
    display: flex; align-items: center; justify-content: center; font-weight: 900; letter-spacing: -1px;
}
.top-right { display:flex; align-items:center; gap:8px; font-weight:700; }
.menu-title { color: #6b7280; font-size: 13px; padding: 18px 10px 8px 10px; }
.menu-item {
    display:flex; align-items:center; gap:10px; padding: 13px 14px; border-radius: 9px;
    color: #111827; font-weight: 700; font-size: 15px; margin-bottom: 4px;
}
.menu-active { background: linear-gradient(135deg, #b0003a, #c90045); color: #ffffff; }
.side-card { border: 1px solid var(--line); border-radius: 14px; padding: 18px; margin-top: 16px; background: #ffffff; }
.side-phone { font-size: 28px; font-weight: 900; margin-top: 8px; }
.page-title { font-size: 28px; font-weight: 900; margin-top: 16px; }
.page-sub { color: #4b5563; font-size: 14px; margin-bottom: 16px; }
.card {
    border: 1px solid var(--line); background: #ffffff; border-radius: 14px; padding: 20px;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03);
}
.card-title { font-size: 19px; font-weight: 900; margin-bottom: 12px; }
.search-card { border: 1px solid var(--line); border-radius: 14px; padding: 22px; background: #ffffff; }
.ok-line { margin-top: 12px; color: #169b55; font-size: 14px; font-weight: 700; }
.product-card { border: 1px solid var(--line); border-radius: 14px; padding: 18px; background: #ffffff; }
.product-title { font-size: 25px; font-weight: 900; letter-spacing: -0.5px; margin-bottom: 16px; }
.badge {
    display:inline-block; border-radius: 999px; padding: 5px 10px; background: #f1f5f9;
    color:#475569; font-size: 13px; font-weight: 800; margin-bottom: 8px;
}
.info-grid { display:grid; grid-template-columns: 110px 1fr 110px 1fr; gap: 12px 18px; font-size: 15px; align-items:center; }
.info-label { color:#475569; font-weight:700; }
.info-value { color:#111827; font-weight:800; }
.right-card { border: 1px solid var(--line); border-radius: 14px; padding: 20px; background:#ffffff; margin-bottom: 16px; }
.right-title { font-size: 19px; font-weight:900; margin-bottom: 16px; }
.kv-row { display:flex; justify-content:space-between; gap:18px; font-size:14px; margin: 13px 0; }
.kv-row span:first-child { color:#475569; font-weight:700; }
.kv-row span:last-child { color:#111827; font-weight:800; text-align:right; }
.small-btn { border: 1px solid #cbd5e1; border-radius: 8px; padding: 10px 12px; text-align:center; font-weight:800; margin-top: 14px; }
.note { color:#64748b; font-size: 13px; }
.price-summary { border:1px solid var(--line); border-radius:14px; padding:20px; background:#ffffff; min-height: 154px; }
.price-big { color: var(--lg-red); font-size: 30px; font-weight: 1000; letter-spacing: -1px; }
.term-box { border-radius:12px; background:#f3f4f6; padding:18px 10px; text-align:center; font-weight:800; min-height:80px; }
.term-selected { background: linear-gradient(135deg, #b0003a, #c90045); color:#ffffff; }
.link-card { border: 2px solid #e01958; border-radius: 14px; padding: 20px; background:#ffffff; }
.link-box {
    border: 1px solid #f06292; border-radius: 9px; padding: 14px; color:#d00045;
    font-weight:800; word-break: break-all; background:#fff7fa; font-size: 14px;
}
.footer-note { text-align:center; color:#6b7280; font-size:13px; margin-top: 12px; }
.stButton > button { border-radius: 8px; border: 1px solid #d6dbe4; font-weight: 900; min-height: 42px; }
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #b0003a, #c90045); border: none; color: white;
}
[data-testid="stTextInput"] input { border-radius: 8px; min-height: 48px; font-weight: 800; font-size: 17px; }
[data-testid="stTextArea"] textarea { border-radius: 10px; font-size: 14px; }
[data-testid="stDataFrame"] { border: 1px solid var(--line); border-radius: 12px; overflow: hidden; }
hr { margin: 1rem 0; }
@media (max-width: 1000px) { .info-grid { grid-template-columns: 90px 1fr; } }

[data-testid="stHeader"] { display: none; }
[data-testid="stToolbar"] { display: none; }
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }

[data-testid="stTextArea"] textarea {
    background: #ffffff !important;
    color: #111827 !important;
    border: 1px solid #cbd5e1 !important;
}

[data-testid="stTextInput"] input {
    background: #ffffff !important;
    color: #111827 !important;
    border: 1px solid #cbd5e1 !important;
}

.stDownloadButton > button {
    background: #ffffff !important;
    color: #a50034 !important;
    border: 1px solid #e01958 !important;
    border-radius: 8px !important;
    font-weight: 900 !important;
    min-height: 42px !important;
}

.stLinkButton > a {
    background: linear-gradient(135deg, #b0003a, #c90045) !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 900 !important;
    min-height: 42px !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    text-decoration: none !important;
}

.price-table {
    width: 100%;
    border-collapse: separate;
    border-spacing: 0;
    overflow: hidden;
    border: 1px solid #e6e8ee;
    border-radius: 12px;
    font-size: 14px;
    background: #ffffff;
}

.price-table th {
    background: #f8fafc;
    color: #111827;
    font-weight: 900;
    padding: 12px 10px;
    border-bottom: 1px solid #e6e8ee;
    text-align: center;
}

.price-table td {
    color: #111827;
    font-weight: 800;
    padding: 12px 10px;
    border-bottom: 1px solid #eef2f7;
    text-align: center;
}

.price-table tr.selected-row td {
    background: #fff1f5;
}

.price-table .red-price {
    color: #a50034;
    font-weight: 1000;
}



/* 사이드 메뉴 글자 표시 */
[data-testid="stSidebar"] [role="radiogroup"] {
    gap: 6px !important;
}

[data-testid="stSidebar"] [role="radiogroup"] label {
    background: #ffffff !important;
    border: 1px solid transparent !important;
    min-height: 44px !important;
    display: flex !important;
    align-items: center !important;
}

[data-testid="stSidebar"] [role="radiogroup"] label p {
    color: #111827 !important;
    font-size: 15px !important;
    font-weight: 800 !important;
    opacity: 1 !important;
}

[data-testid="stSidebar"] [role="radiogroup"] label:hover {
    background: #f8fafc !important;
}

[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
    background: linear-gradient(135deg, #b0003a, #c90045) !important;
    border: none !important;
}

[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p {
    color: #ffffff !important;
}

/* 점(라디오버튼) 숨김 */
[data-testid="stSidebar"] input[type="radio"] {
    display: none !important;
}

/* 전체 화면 너무 넓어지는 문제 */
.main .block-container {
    max-width: 1680px !important;
}

/* 상담사 모니터 기준 카드 폭 안정화 */
.product-card,
.search-card,
.right-card,
.link-card,
.price-summary {
    width: 100%;
    box-sizing: border-box;
}

/* page navigation radio */
[data-testid="stSidebar"] [role="radiogroup"] label {
    border-radius: 9px !important;
    padding: 10px 12px !important;
    margin-bottom: 4px !important;
    font-weight: 800 !important;
}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
    background: linear-gradient(135deg, #b0003a, #c90045) !important;
    color: #ffffff !important;
}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p {
    color: #ffffff !important;
}


/* 상담사 모니터 기준 폭 고정 */
.main .block-container { max-width: 1680px !important; }

/* Streamlit 상단 기본바 숨김 */
[data-testid="stHeader"] { display: none; }
[data-testid="stToolbar"] { display: none; }
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }

/* 입력창/버튼 색상 보정 */
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea {
    background: #ffffff !important;
    color: #111827 !important;
    border: 1px solid #cbd5e1 !important;
}

/* 셀렉트/라디오 기본 글자 보정 */
[data-baseweb="select"] * { color: #111827 !important; }
[data-testid="stRadio"] label p { color: #111827 !important; font-weight: 800 !important; }

/* 가격 테이블 */
.price-table {
    width: 100%;
    border-collapse: separate;
    border-spacing: 0;
    overflow: hidden;
    border: 1px solid #e6e8ee;
    border-radius: 12px;
    font-size: 14px;
    background: #ffffff;
}
.price-table th {
    background: #f8fafc;
    color: #111827;
    font-weight: 900;
    padding: 12px 10px;
    border-bottom: 1px solid #e6e8ee;
    text-align: center;
}
.price-table td {
    color: #111827;
    font-weight: 800;
    padding: 12px 10px;
    border-bottom: 1px solid #eef2f7;
    text-align: center;
}
.price-table tr.selected-row td { background: #fff1f5; }
.price-table .red-price { color: #a50034; font-weight: 1000; }


/* 베스트 상품 모델코드 버튼 글자 보정 */
.stButton > button {
    background: #ffffff !important;
    color: #a50034 !important;
    border: 1px solid #e01958 !important;
}
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #b0003a, #c90045) !important;
    color: #ffffff !important;
    border: none !important;
}


/* 검색 입력창과 조회 버튼 높이 정렬 */
.search-row-align [data-testid="stTextInput"] input {
    height: 46px !important;
    min-height: 46px !important;
}
.search-row-align .stButton > button {
    height: 46px !important;
    min-height: 46px !important;
    margin-top: 0 !important;
}
.search-row-align [data-testid="stVerticalBlock"] {
    gap: 0 !important;
}


/* 가격 선택 selectbox 글자색 수정 */
div[data-baseweb="select"] > div {
    color: #ffffff !important;
    font-weight: 700 !important;
}
div[data-baseweb="select"] svg {
    fill: #ffffff !important;
}


/* 사이드 고객센터/공지 카드 글자 보정 */
.side-card,
.side-card div,
.side-card span {
    color: #111827 !important;
    opacity: 1 !important;
}
.side-card .side-phone {
    color: #a50034 !important;
}
.side-card div[style*="color:#64748b"],
.side-card div[style*="color: #64748b"] {
    color: #64748b !important;
}

/* 셀렉트 박스 글자/배경 보정 */
div[data-baseweb="select"] > div {
    background-color: #ffffff !important;
    color: #111827 !important;
    border: 1px solid #cbd5e1 !important;
}
div[data-baseweb="select"] span,
div[data-baseweb="select"] div,
div[data-baseweb="select"] input {
    color: #111827 !important;
    -webkit-text-fill-color: #111827 !important;
}
div[data-baseweb="select"] svg {
    fill: #111827 !important;
}

/* 검색 영역 입력창/버튼 줄맞춤 */
[data-testid="stTextInput"] input {
    height: 46px !important;
    min-height: 46px !important;
}
.stButton > button {
    min-height: 46px !important;
}


/* 약정 카드 안 작은 라디오 표시 */
.term-choice-grid {
    display: grid;
    grid-template-columns: 1fr 1fr 1fr;
    gap: 10px;
}
.term-choice-box {
    border: 1px solid #e6e8ee;
    border-radius: 12px;
    background: #f3f4f6;
    padding: 16px 10px;
    text-align: center;
    font-weight: 900;
    min-height: 86px;
    position: relative;
}
.term-choice-box.selected {
    border: 2px solid #c3003e;
    background: #ffffff;
}
.term-radio-dot {
    position: absolute;
    top: 15px;
    left: 16px;
    width: 15px;
    height: 15px;
    border-radius: 50%;
    border: 2px solid #cbd5e1;
    background: #ffffff;
    box-sizing: border-box;
}
.term-choice-box.selected .term-radio-dot {
    border: 5px solid #c3003e;
}
.term-choice-term {
    font-size: 15px;
    color: #111827;
}
.term-choice-price {
    font-size: 15px;
    color: #111827;
    margin-top: 8px;
}
.term-choice-box.selected .term-choice-price {
    color: #a50034;
    font-weight: 1000;
}


/* =========================
   LG 공식몰 Premium UI v32
   ========================= */
:root {
    --lg-main: #a50034;
    --lg-point: #c3003e;
    --lg-soft: #fff4f8;
    --lg-line: #e7eaf0;
    --lg-text: #111827;
    --lg-sub: #64748b;
}

.stApp {
    background: linear-gradient(180deg, #ffffff 0%, #fafbfe 100%) !important;
}

.block-container {
    max-width: 1680px !important;
    padding-top: 22px !important;
    padding-left: 26px !important;
    padding-right: 26px !important;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: #ffffff !important;
    border-right: 1px solid #e6e8ee !important;
}

[data-testid="stSidebar"] * {
    color: #111827 !important;
    opacity: 1 !important;
}

[data-testid="stSidebar"] [role="radiogroup"] label {
    border-radius: 14px !important;
    min-height: 48px !important;
    padding: 12px 14px !important;
    font-weight: 900 !important;
}

[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
    background: linear-gradient(180deg, #d1004a, #a50034) !important;
    color: #ffffff !important;
    box-shadow: 0 8px 18px rgba(165, 0, 52, 0.18) !important;
}

[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p {
    color: #ffffff !important;
}

.side-card {
    border-radius: 18px !important;
    border: 1px solid #e7eaf0 !important;
    background: #ffffff !important;
    box-shadow: 0 1px 3px rgba(15,23,42,0.04) !important;
}

.side-phone {
    color: var(--lg-point) !important;
    font-size: 30px !important;
    letter-spacing: -0.5px !important;
}

/* Top */
.lg-topbar {
    height: 72px !important;
    border-bottom: 1px solid #e7eaf0 !important;
}

.lg-logo {
    background: var(--lg-main) !important;
    box-shadow: 0 5px 14px rgba(165,0,52,0.22) !important;
}

.lg-brand {
    font-size: 26px !important;
    letter-spacing: -0.7px !important;
}

/* Titles */
.page-title {
    font-size: 31px !important;
    font-weight: 1000 !important;
    letter-spacing: -1px !important;
    color: #111827 !important;
}

.page-sub {
    font-size: 14px !important;
    color: #64748b !important;
    font-weight: 700 !important;
}

/* Cards */
.product-card,
.right-card,
.link-card,
.price-summary,
.search-card,
.card {
    border-radius: 22px !important;
    border: 1px solid #e7eaf0 !important;
    background: #ffffff !important;
    box-shadow: 0 1px 4px rgba(15, 23, 42, 0.04) !important;
}

.right-card,
.link-card {
    padding: 24px !important;
}

.right-title,
.card-title {
    font-size: 20px !important;
    font-weight: 1000 !important;
    color: #111827 !important;
    letter-spacing: -0.4px !important;
}

/* Inputs / Buttons */
[data-testid="stTextInput"] input {
    height: 52px !important;
    min-height: 52px !important;
    border-radius: 14px !important;
    border: 1px solid #d8dde7 !important;
    background: #ffffff !important;
    color: #111827 !important;
    font-size: 16px !important;
    font-weight: 800 !important;
    padding-left: 16px !important;
}

.stButton > button {
    min-height: 52px !important;
    border-radius: 14px !important;
    font-weight: 900 !important;
    transition: all 0.16s ease !important;
}

.stButton > button[kind="primary"] {
    background: linear-gradient(180deg, #d1004a, #a50034) !important;
    color: #ffffff !important;
    border: none !important;
}

.stButton > button:hover {
    transform: translateY(-1px) !important;
    box-shadow: 0 8px 20px rgba(165, 0, 52, 0.18) !important;
}

/* Product */
.product-title {
    font-size: 28px !important;
    font-weight: 1000 !important;
    letter-spacing: -0.8px !important;
    color: #111827 !important;
}

.badge {
    background: #f4f6f9 !important;
    color: #475569 !important;
    font-weight: 900 !important;
    border-radius: 999px !important;
}

.info-label {
    color: #64748b !important;
    font-weight: 800 !important;
}

.info-value {
    color: #111827 !important;
    font-weight: 1000 !important;
}

/* Price table */
.price-table {
    border-radius: 16px !important;
    border: 1px solid #e7eaf0 !important;
}

.price-table th {
    background: #f8fafc !important;
    color: #334155 !important;
    font-weight: 1000 !important;
    padding: 14px 10px !important;
}

.price-table td {
    padding: 15px 10px !important;
    color: #111827 !important;
    font-weight: 900 !important;
}

.price-table tr.selected-row td {
    background: #fff2f6 !important;
}

.price-table .red-price {
    color: var(--lg-point) !important;
    font-weight: 1000 !important;
}

/* Select */
div[data-baseweb="select"] > div {
    background: #ffffff !important;
    color: #111827 !important;
    border: 1px solid #d8dde7 !important;
    border-radius: 14px !important;
    min-height: 48px !important;
}

div[data-baseweb="select"] span,
div[data-baseweb="select"] div,
div[data-baseweb="select"] input {
    color: #111827 !important;
    -webkit-text-fill-color: #111827 !important;
    font-weight: 800 !important;
}

/* Term choice */
.term-choice-grid {
    display: grid !important;
    grid-template-columns: 1fr 1fr 1fr !important;
    gap: 14px !important;
}

.term-choice-box {
    border: 1px solid #e1e6ef !important;
    border-radius: 18px !important;
    background: #f7f8fb !important;
    padding: 22px 14px !important;
    text-align: center !important;
    font-weight: 900 !important;
    min-height: 104px !important;
    position: relative !important;
    transition: all 0.18s ease !important;
}

.term-choice-box.selected {
    background: linear-gradient(180deg, #d1004a, #a50034) !important;
    color: #ffffff !important;
    border: none !important;
    transform: scale(1.025) !important;
    box-shadow: 0 10px 24px rgba(165,0,52,0.22) !important;
}

.term-radio-dot {
    position: absolute !important;
    top: 16px !important;
    left: 16px !important;
    width: 17px !important;
    height: 17px !important;
    border-radius: 50% !important;
    border: 2px solid #cbd5e1 !important;
    background: #ffffff !important;
    box-sizing: border-box !important;
}

.term-choice-box.selected .term-radio-dot {
    border: 5px solid #ffffff !important;
    background: #d1004a !important;
}

.term-choice-term {
    font-size: 17px !important;
    color: #111827 !important;
    margin-top: 2px !important;
}

.term-choice-price {
    font-size: 19px !important;
    color: #111827 !important;
    margin-top: 10px !important;
    font-weight: 1000 !important;
}

.term-choice-box.selected .term-choice-term,
.term-choice-box.selected .term-choice-price {
    color: #ffffff !important;
}

/* Summary */
.price-big {
    font-size: 42px !important;
    color: var(--lg-point) !important;
    font-weight: 1000 !important;
    letter-spacing: -1.5px !important;
}

.kv-row {
    font-size: 14px !important;
    margin: 15px 0 !important;
}

.kv-row span:first-child {
    color: #64748b !important;
    font-weight: 800 !important;
}

.kv-row span:last-child {
    color: #111827 !important;
    font-weight: 1000 !important;
}

/* Message */
.link-card {
    border: 2px solid #f0b7ca !important;
    background: linear-gradient(180deg, #ffffff 0%, #fff7fa 100%) !important;
}

.link-box {
    border: 1px solid #f0c5d4 !important;
    border-radius: 14px !important;
    background: #ffffff !important;
    color: var(--lg-main) !important;
    font-weight: 900 !important;
}

/* Extra info cards */
.small-btn {
    border-radius: 12px !important;
    border: 1px solid #d8dde7 !important;
    background: #ffffff !important;
    font-weight: 900 !important;
}

/* Footer note */
.footer-note {
    color: #64748b !important;
    font-weight: 700 !important;
}


/* ===== v33 목표 디자인 보정 ===== */
[data-testid="stSidebar"] {
    min-width: 270px !important;
    max-width: 270px !important;
}
[data-testid="stSidebar"] .lg-brand {
    font-size: 20px !important;
    line-height: 1.15 !important;
    white-space: nowrap !important;
}
[data-testid="stSidebar"] .lg-logo {
    width: 36px !important;
    height: 36px !important;
    font-size: 14px !important;
}
.main .block-container {
    max-width: 1660px !important;
}
.product-card {
    padding: 28px !important;
}
.product-card img {
    max-height: 185px !important;
    object-fit: contain !important;
}
.right-card,
.link-card {
    margin-bottom: 18px !important;
}
.info-mini-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 18px;
    margin-top: 18px;
}
.info-mini-card {
    background: #ffffff;
    border: 1px solid #e7eaf0;
    border-radius: 22px;
    padding: 24px;
    box-shadow: 0 1px 4px rgba(15,23,42,0.04);
}
.info-mini-title {
    font-size: 20px;
    font-weight: 1000;
    color: #111827;
    margin-bottom: 18px;
}
.notice-help-card {
    background: #ffffff;
    border: 1px solid #e7eaf0;
    border-radius: 22px;
    padding: 24px;
    box-shadow: 0 1px 4px rgba(15,23,42,0.04);
}
.notice-help-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 12px;
    margin-top: 16px;
}
.notice-help-item {
    border-right: 1px solid #e7eaf0;
    text-align: center;
    padding: 14px 8px;
    font-weight: 900;
    color: #111827;
}
.notice-help-item:last-child {
    border-right: none;
}
.notice-help-icon {
    font-size: 26px;
    margin-bottom: 8px;
}


/* ===== 화면 폭 고정: 창 크기 변경 시 레이아웃 무너짐 방지 ===== */
.stApp {
    min-width: 1580px !important;
    overflow-x: auto !important;
}
[data-testid="stAppViewContainer"] {
    min-width: 1580px !important;
}
.main .block-container {
    width: 1320px !important;
    min-width: 1320px !important;
    max-width: 1320px !important;
    margin-left: auto !important;
    margin-right: auto !important;
}
[data-testid="stSidebar"] {
    width: 250px !important;
    min-width: 250px !important;
    max-width: 250px !important;
}

/* 약정 선택 라디오를 카드형 버튼처럼 표시 */
.term-radio-card [data-testid="stRadio"] > div {
    display: grid !important;
    grid-template-columns: repeat(3, 1fr) !important;
    gap: 14px !important;
}
.term-radio-card [data-testid="stRadio"] label {
    min-height: 106px !important;
    border: 1px solid #e1e6ef !important;
    border-radius: 18px !important;
    background: #f7f8fb !important;
    padding: 22px 14px !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    text-align: center !important;
    transition: all 0.18s ease !important;
    cursor: pointer !important;
    position: relative !important;
}
.term-radio-card [data-testid="stRadio"] label:hover {
    transform: translateY(-1px) !important;
    box-shadow: 0 6px 18px rgba(15, 23, 42, 0.08) !important;
}
.term-radio-card [data-testid="stRadio"] label:has(input:checked) {
    background: linear-gradient(180deg, #d1004a, #a50034) !important;
    border: none !important;
    box-shadow: 0 10px 24px rgba(165,0,52,0.22) !important;
}
.term-radio-card [data-testid="stRadio"] label p {
    color: #111827 !important;
    font-size: 15px !important;
    font-weight: 1000 !important;
    white-space: pre-line !important;
    line-height: 1.55 !important;
}
.term-radio-card [data-testid="stRadio"] label:has(input:checked) p {
    color: #ffffff !important;
}
.term-radio-card [data-testid="stRadio"] input[type="radio"] {
    accent-color: #c3003e !important;
    width: 16px !important;
    height: 16px !important;
    position: absolute !important;
    top: 16px !important;
    left: 16px !important;
}
.term-radio-card [data-testid="stRadio"] label:has(input:checked) input[type="radio"] {
    accent-color: #ffffff !important;
}
.term-radio-card [data-testid="stRadio"] > label {
    display: none !important;
}


/* 베스트 상품 목록 이미지/버튼 정렬 */
[data-testid="stImage"] img {
    object-fit: contain !important;
}
div[data-testid="stHorizontalBlock"] .stButton > button {
    min-height: 40px !important;
    height: 40px !important;
    font-size: 12px !important;
    padding: 0 8px !important;
}


/* ===== v46 가격표 붙여넣기/베스트 붙여넣기 탭 글자 보정 ===== */
[data-baseweb="tab-list"] button,
[data-baseweb="tab-list"] button p,
[data-baseweb="tab-list"] button div,
[data-baseweb="tab-list"] [data-testid="stMarkdownContainer"] p {
    color: #111827 !important;
    opacity: 1 !important;
    font-weight: 900 !important;
}

[data-baseweb="tab-list"] button[aria-selected="true"],
[data-baseweb="tab-list"] button[aria-selected="true"] p,
[data-baseweb="tab-list"] button[aria-selected="true"] div {
    color: #c3003e !important;
}

[data-testid="stTextArea"] textarea,
textarea {
    color: #111827 !important;
    -webkit-text-fill-color: #111827 !important;
    background-color: #ffffff !important;
    opacity: 1 !important;
    font-weight: 700 !important;
}

[data-testid="stTextArea"] textarea::placeholder,
textarea::placeholder,
input::placeholder {
    color: #94a3b8 !important;
    opacity: 1 !important;
}

[data-testid="stTextInput"] input {
    color: #111827 !important;
    -webkit-text-fill-color: #111827 !important;
    background-color: #ffffff !important;
}

.stTabs [data-baseweb="tab"] {
    color: #111827 !important;
}
.stTabs [aria-selected="true"] {
    color: #c3003e !important;
}


/* ===== v48 할인카드 입력창 클릭/입력 보정 ===== */
[data-testid="stTextArea"],
[data-testid="stTextArea"] textarea {
    position: relative !important;
    z-index: 20 !important;
    pointer-events: auto !important;
    user-select: text !important;
}
[data-testid="stTextArea"] textarea {
    caret-color: #111827 !important;
    color: #111827 !important;
    -webkit-text-fill-color: #111827 !important;
    background: #ffffff !important;
    opacity: 1 !important;
    font-size: 15px !important;
    line-height: 1.55 !important;
}
[data-testid="stTextArea"] textarea:focus {
    outline: 2px solid #c3003e !important;
    border-color: #c3003e !important;
    box-shadow: 0 0 0 3px rgba(195,0,62,0.08) !important;
}


/* ===== v52 전단 설정 글자/입력 가독성 보정 ===== */
.phone-control-box, .phone-control-box * {
    color:#111827 !important;
    opacity:1 !important;
}
.phone-control-box label,
.phone-control-box p,
.phone-control-box span,
.phone-control-box div {
    color:#111827 !important;
    opacity:1 !important;
}
.phone-control-guide {
    margin-top:8px;
    padding:10px 12px;
    border-radius:10px;
    background:#f8fafc;
    border:1px solid #e6e8ee;
    color:#475569 !important;
    font-size:12px;
    font-weight:800;
    line-height:1.55;
}
.phone-control-box input {
    color:#111827 !important;
    -webkit-text-fill-color:#111827 !important;
    font-weight:900 !important;
    background:#ffffff !important;
}
.phone-control-box input::placeholder {
    color:#94a3b8 !important;
    opacity:1 !important;
}
.phone-control-box [data-testid="stCheckbox"] label {
    border:1px solid #e6e8ee;
    border-radius:12px;
    padding:10px 12px;
    background:#ffffff;
}


/* ===== v56 전단 이미지 탭 가독성/공간 보정 ===== */
div, span, p, label, small, input, textarea, select {
    opacity: 1 !important;
}
[data-testid="stTextInput"] label,
[data-testid="stTextInput"] label p,
[data-testid="stCheckbox"] label,
[data-testid="stCheckbox"] label p,
[data-testid="stRadio"] label,
[data-testid="stRadio"] label p,
[data-testid="stSelectbox"] label,
[data-testid="stSelectbox"] label p {
    color:#111827 !important;
    opacity:1 !important;
}
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea {
    color:#111827 !important;
    -webkit-text-fill-color:#111827 !important;
    background:#ffffff !important;
    opacity:1 !important;
}
.phone-control-box {
    padding:12px 14px !important;
    margin:8px 0 12px 0 !important;
    border:1px solid #e6e8ee !important;
    border-radius:14px !important;
    background:#ffffff !important;
}
.phone-control-title {
    font-size:14px !important;
    font-weight:1000 !important;
    color:#111827 !important;
    margin-bottom:8px !important;
}
.phone-control-box [data-testid="stHorizontalBlock"] {
    gap:10px !important;
    align-items:flex-end !important;
}
.phone-control-box [data-testid="stCheckbox"] {
    margin-top:0 !important;
}
.phone-control-box [data-testid="stCheckbox"] label {
    height:42px !important;
    min-height:42px !important;
    display:flex !important;
    align-items:center !important;
    border:1px solid #f0b7ca !important;
    border-radius:10px !important;
    padding:6px 10px !important;
    background:#fff8fb !important;
}
.phone-control-guide {
    margin-top:8px !important;
    padding:9px 11px !important;
    border-radius:10px !important;
    background:#f8fafc !important;
    border:1px solid #e6e8ee !important;
    color:#475569 !important;
    font-size:12px !important;
    font-weight:800 !important;
    line-height:1.45 !important;
}
.card-discount-box * {
    color:#111827 !important;
    opacity:1 !important;
}


/* ===== v57 상품 선택 리스트/검색 결과 보정 ===== */
.flyer-thumb-img {
    width:52px !important;
    height:52px !important;
    object-fit:contain !important;
    display:block !important;
    border-radius:8px !important;
    background:#ffffff !important;
}
.flyer-thumb-empty {
    width:52px !important;
    height:52px !important;
    background:#f1f5f9 !important;
    border-radius:8px !important;
}


/* ===== v64 메인 가격조회 화면 개선 ===== */
.product-hero-card {
    border: 1px solid #e6e8ee;
    border-radius: 18px;
    padding: 26px 30px;
    background: #ffffff;
    box-shadow: 0 8px 24px rgba(15, 23, 42, 0.035);
    margin-top: 14px;
    display: grid;
    grid-template-columns: 320px 1fr;
    gap: 34px;
    align-items: center;
}
.product-hero-image-wrap {
    min-height: 260px;
    display: flex;
    align-items: center;
    justify-content: center;
}
.product-hero-image {
    width: 300px;
    height: 250px;
    object-fit: contain;
    display: block;
}
.product-hero-noimg {
    width: 280px;
    height: 230px;
    border-radius: 16px;
    background: #f3f4f6;
    color: #94a3b8;
    display:flex;
    align-items:center;
    justify-content:center;
    font-weight:900;
}
.product-hero-title {
    font-size: 27px;
    font-weight: 1000;
    color:#111827;
    letter-spacing:-0.6px;
    margin:8px 0 18px 0;
}
.product-hero-info-grid {
    display:grid;
    grid-template-columns: 110px 1fr 110px 1fr;
    gap: 14px 22px;
    font-size:15px;
    align-items:center;
}
.product-hero-info-grid .label {
    color:#475569;
    font-weight:800;
}
.product-hero-info-grid .value {
    color:#111827;
    font-weight:900;
}
.term-card-grid {
    display:grid;
    grid-template-columns: repeat(3, 1fr);
    gap:12px;
}
.term-card-btn {
    width:100%;
    min-height:92px;
    border:1px solid #dbe3ef;
    border-radius:14px;
    background:#ffffff;
    padding:14px 10px;
    text-align:center;
    font-weight:1000;
    color:#111827;
}
.term-card-btn-selected {
    border:2px solid #c3003e;
    background:linear-gradient(135deg,#fff7fa,#ffffff);
    box-shadow:0 6px 18px rgba(195,0,62,0.12);
}
.term-card-dot {
    width:16px;
    height:16px;
    border-radius:50%;
    border:1px solid #b8c2d2;
    display:inline-block;
    margin-bottom:8px;
}
.term-card-btn-selected .term-card-dot {
    background:#c3003e;
    border-color:#c3003e;
    box-shadow: inset 0 0 0 4px #ffffff;
}
.term-card-month {
    font-size:16px;
    margin-bottom:8px;
}
.term-card-price {
    font-size:15px;
    color:#111827;
}
.term-card-btn-selected .term-card-month,
.term-card-btn-selected .term-card-price {
    color:#a50034;
}
@media (max-width: 1100px) {
    .product-hero-card { grid-template-columns: 1fr; }
}


/* ===== v65 전체 화면 배치 보정 ===== */
/* 초광폭 모니터에서 본문이 오른쪽으로 치우치지 않도록 본문 폭과 위치를 고정 */
section.main > div,
[data-testid="stAppViewContainer"] .main .block-container {
    max-width: 1360px !important;
    margin-left: 48px !important;
    margin-right: auto !important;
    padding-left: 24px !important;
    padding-right: 24px !important;
}

/* 가격조회 화면의 좌우 컬럼이 과도하게 벌어지지 않도록 보정 */
[data-testid="stHorizontalBlock"] {
    column-gap: 24px !important;
}

/* 상품 카드와 우측 카드의 시각적 중심 정렬 */
.product-hero-card {
    max-width: 100% !important;
}

.right-card,
.link-card {
    max-width: 430px !important;
}


/* ===== v66 좌측 메뉴와 본문 간격 축소 ===== */
/* 사이드바 바로 옆으로 본문이 붙도록 Streamlit 기본 여백 보정 */
section.main > div,
[data-testid="stAppViewContainer"] .main .block-container {
    max-width: 1360px !important;
    margin-left: 0 !important;
    margin-right: auto !important;
    padding-left: 18px !important;
    padding-right: 24px !important;
}

/* 좌측 사이드바 폭이 과하게 넓어 보이지 않도록 보정 */
[data-testid="stSidebar"] {
    min-width: 250px !important;
    max-width: 250px !important;
    width: 250px !important;
}

/* 앱 전체 좌우 여백 최소화 */
.block-container {
    padding-left: 18px !important;
    padding-right: 18px !important;
}


/* ===== v67 전단 이미지 상품 선택 리스트 간격 복원 ===== */
.flyer-product-row {
    display:grid;
    grid-template-columns: 42px 62px minmax(0, 1fr) 92px;
    column-gap: 10px;
    align-items:center;
    padding: 8px 0;
    border-bottom:1px solid #eef2f7;
}
.flyer-product-check {
    display:flex;
    align-items:center;
    justify-content:flex-start;
}
.flyer-product-name {
    min-width:0;
}
.flyer-product-model {
    font-weight:1000;
    color:#111827;
    line-height:1.25;
}
.flyer-product-title {
    font-size:13px;
    color:#475569;
    font-weight:800;
    line-height:1.35;
    margin-top:3px;
}
.flyer-product-price {
    text-align:right;
    font-weight:1000;
    color:#a50034;
}
.flyer-product-term {
    text-align:right;
    font-size:12px;
    color:#64748b;
    margin-top:3px;
}


/* ===== v68 전단 상품선택 리스트 2칸 구조 + 베스트 상품 표 정리 ===== */
.flyer-row-compact {
    display:grid;
    grid-template-columns: 86px 1fr;
    gap:12px;
    align-items:center;
    padding:10px 0;
    border-bottom:1px solid #eef2f7;
}
.flyer-row-left {
    display:flex;
    align-items:center;
    gap:10px;
}
.flyer-row-info {
    min-width:0;
    display:grid;
    grid-template-columns: minmax(0, 1fr) 90px;
    gap:12px;
    align-items:center;
}
.flyer-row-title {
    font-size:14px;
    color:#111827;
    font-weight:1000;
    line-height:1.35;
    margin-bottom:3px;
}
.flyer-row-meta {
    font-size:12px;
    color:#64748b;
    font-weight:800;
    line-height:1.35;
}
.flyer-row-price {
    text-align:right;
    font-size:14px;
    font-weight:1000;
    color:#a50034;
}
.flyer-row-term {
    text-align:right;
    font-size:12px;
    color:#64748b;
    margin-top:3px;
}
.best-table-head {
    display:grid;
    grid-template-columns: 48px 74px 126px 86px minmax(240px,1fr) 150px 86px 86px 86px 130px;
    gap:12px;
    align-items:center;
    padding:12px 12px;
    border:1px solid #e6e8ee;
    border-radius:14px 14px 0 0;
    background:#f8fafc;
    color:#475569;
    font-size:13px;
    font-weight:1000;
}
.best-row-wrap {
    display:grid;
    grid-template-columns: 48px 74px 126px 86px minmax(240px,1fr) 150px 86px 86px 86px 130px;
    gap:12px;
    align-items:center;
    padding:12px 12px;
    border-left:1px solid #e6e8ee;
    border-right:1px solid #e6e8ee;
    border-bottom:1px solid #eef2f7;
    min-height:78px;
    background:#ffffff;
}
.best-row-wrap:hover { background:#fff8fb; }
.best-rank { font-weight:900; color:#111827; }
.best-img {
    width:54px;
    height:54px;
    object-fit:contain;
    border-radius:10px;
    background:#ffffff;
}
.best-img-empty {
    width:54px;
    height:54px;
    border-radius:10px;
    background:#f1f5f9;
    border:1px solid #e5e7eb;
}
.best-brand, .best-route, .best-price, .best-tag {
    font-size:13px;
    color:#111827;
    font-weight:800;
    line-height:1.35;
}
.best-title {
    font-size:13px;
    color:#111827;
    font-weight:800;
    line-height:1.45;
    word-break:keep-all;
}
.best-price-red {
    color:#a50034;
    font-weight:1000;
}
.best-model-btn > button {
    min-height:36px !important;
    border-radius:10px !important;
    border:1px solid #e01958 !important;
    color:#c3003e !important;
    background:#ffffff !important;
    font-size:12px !important;
    padding:4px 8px !important;
}

</style>
""",
    unsafe_allow_html=True,
)


def normalize_col(col: str) -> str:
    col = str(col).replace("\n", "").replace("\r", "").strip()
    col = re.sub(r"\s+", "", col)
    return col


def clean_value(value):
    if pd.isna(value):
        return ""
    text = str(value).strip()
    if text.lower() == "nan":
        return ""
    return text


def parse_price_text(text: str) -> pd.DataFrame:
    """
    엑셀 복사/붙여넣기 데이터를 안정적으로 읽는 함수입니다.
    탭 구분, 큰따옴표, 셀 안의 줄바꿈, 일부 깨진 따옴표를 최대한 허용합니다.
    """
    if not text or not text.strip():
        return pd.DataFrame()

    import csv

    text = text.strip("\ufeff").strip()

    # 1차: 표준 TSV reader로 시도
    try:
        rows = list(csv.reader(StringIO(text), delimiter="\t", quotechar='"', doublequote=True, strict=False))
        rows = [r for r in rows if any(str(x).strip() for x in r)]

        if rows:
            header = [normalize_col(c) for c in rows[0]]
            width = len(header)
            data = []

            for r in rows[1:]:
                if len(r) < width:
                    r = r + [""] * (width - len(r))
                elif len(r) > width:
                    r = r[: width - 1] + [" ".join(r[width - 1 :])]
                data.append(r[:width])

            df = pd.DataFrame(data, columns=header)
            df = fix_duplicate_columns(df)

            for col in df.columns:
                df[col] = df[col].map(clean_value)

            return df
    except Exception:
        pass

    # 2차: 줄 단위 보정 파싱
    lines = text.splitlines()
    if not lines:
        return pd.DataFrame()

    header = [normalize_col(c) for c in lines[0].split("\t")]
    width = len(header)
    records = []
    buf = ""

    def split_record(rec: str):
        try:
            parsed = next(csv.reader(StringIO(rec), delimiter="\t", quotechar='"', doublequote=True, strict=False))
        except Exception:
            parsed = rec.replace('""', '"').split("\t")

        if len(parsed) < width:
            parsed = parsed + [""] * (width - len(parsed))
        elif len(parsed) > width:
            parsed = parsed[: width - 1] + [" ".join(parsed[width - 1 :])]
        return parsed[:width]

    for line in lines[1:]:
        if not buf:
            buf = line
        else:
            buf += "\n" + line

        if buf.count("\t") >= width - 1:
            records.append(split_record(buf))
            buf = ""

    if buf.strip():
        records.append(split_record(buf))

    df = pd.DataFrame(records, columns=header)
    df = fix_duplicate_columns(df)

    for col in df.columns:
        df[col] = df[col].map(clean_value)

    return df


def fix_duplicate_columns(df: pd.DataFrame) -> pd.DataFrame:
    seen = {}
    new_cols = []

    for c in df.columns:
        if c not in seen:
            seen[c] = 0
            new_cols.append(c)
        else:
            seen[c] += 1
            new_cols.append(f"{c}_{seen[c]}")

    df.columns = new_cols
    return df


def to_int_price(value) -> int:
    try:
        text = str(value).replace(",", "").replace("원", "").strip()
        if text in ["", "-", "0", "nan", "None"]:
            return 0
        return int(float(text))
    except Exception:
        return 0


def save_price_data(df: pd.DataFrame):
    rows = []
    for _, row in df.iterrows():
        item = {c: clean_value(row.get(c, "")) for c in df.columns}
        for p_col in ["36개월", "48개월", "60개월"]:
            item[p_col] = to_int_price(item.get(p_col, 0))
        rows.append(item)

    payload = {
        "rows": rows,
        "columns": list(df.columns),
        "count": len(rows),
        "last_update": pd.Timestamp.now(tz="Asia/Seoul").strftime("%Y-%m-%d %H:%M:%S"),
    }
    PRICE_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def load_price_payload():
    if not PRICE_FILE.exists():
        return None
    try:
        return json.loads(PRICE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return None


def parse_card_discount_text(text: str) -> pd.DataFrame:
    """
    할인카드 혜택 붙여넣기 파싱.
    예)
    LG헬로비전 우리집엔 우리카드
    30만원 사용시 17,000원 할인
    70만원 사용시 20,000원 할인
    ※ 60개월까지 최대할인 적용
    카드혜택보기
    자세히보기
    """
    lines = [str(x).strip() for x in str(text).splitlines()]
    lines = [x for x in lines if x]

    rows = []
    current_card = ""
    note_buffer = []

    skip_words = {"카드혜택보기", "자세히보기"}

    for line in lines:
        if line in skip_words:
            continue

        m = re.search(r"(\d+)\s*만원\s*사용시\s*([\d,]+)\s*원\s*할인", line)
        if m and current_card:
            rows.append({
                "카드명": current_card,
                "사용금액": int(m.group(1)) * 10000,
                "사용금액표시": f"{int(m.group(1))}만원",
                "할인금액": to_int_price(m.group(2)),
                "할인금액표시": format_price(to_int_price(m.group(2))),
                "비고": " / ".join(note_buffer),
            })
            continue

        if line.startswith("※"):
            note_buffer.append(line)
            if rows and rows[-1].get("카드명") == current_card:
                rows[-1]["비고"] = " / ".join(note_buffer)
            continue

        # 할인 라인도 아니고 안내문도 아니면 카드명으로 판단
        current_card = line
        note_buffer = []

    return pd.DataFrame(rows)


def save_card_discount_data(df: pd.DataFrame):
    rows = []
    for _, row in df.iterrows():
        rows.append({
            "카드명": clean_value(row.get("카드명", "")),
            "사용금액": to_int_price(row.get("사용금액", 0)),
            "사용금액표시": clean_value(row.get("사용금액표시", "")),
            "할인금액": to_int_price(row.get("할인금액", 0)),
            "할인금액표시": format_price(row.get("할인금액", 0)),
            "비고": clean_value(row.get("비고", "")),
        })

    payload = {
        "rows": rows,
        "columns": ["카드명", "사용금액표시", "할인금액표시", "비고"],
        "count": len(rows),
        "card_count": len(set([r["카드명"] for r in rows if r.get("카드명")])),
        "last_update": pd.Timestamp.now(tz="Asia/Seoul").strftime("%Y-%m-%d %H:%M:%S"),
    }
    CARD_DISCOUNT_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def load_card_discount_payload():
    if not CARD_DISCOUNT_FILE.exists():
        return None
    try:
        return json.loads(CARD_DISCOUNT_FILE.read_text(encoding="utf-8"))
    except Exception:
        return None


def card_discount_payload_to_df(payload):
    if not payload:
        return pd.DataFrame()
    if isinstance(payload, list):
        return pd.DataFrame(payload)
    if isinstance(payload, dict):
        return pd.DataFrame(payload.get("rows", []))
    return pd.DataFrame()


def payload_to_df(payload):
    if not payload:
        return pd.DataFrame()

    # 예전 버전에서 price_data.json이 리스트 형태로 저장된 경우도 호환
    if isinstance(payload, list):
        return pd.DataFrame(payload)

    # 현재 버전 저장 구조
    if isinstance(payload, dict):
        rows = payload.get("rows", [])
        if isinstance(rows, list):
            return pd.DataFrame(rows)

    return pd.DataFrame()


def load_image_cache():
    if not IMAGE_CACHE_FILE.exists():
        return {}
    try:
        return json.loads(IMAGE_CACHE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_image_cache(cache):
    IMAGE_CACHE_FILE.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")


def search_url(model_code: str) -> str:
    return f"{BASE_SEARCH_URL}{model_code.strip()}"


def extract_image_url(model_code: str, product_name: str = ""):
    """
    모델코드 기준 공식몰 검색 결과에서 상품 이미지를 가져옵니다.
    기존 방식은 검색 결과 페이지의 첫 이미지가 섞이는 경우가 있어,
    v2에서는 모델코드/상품명과 같은 상품 카드 안의 이미지를 우선 매칭합니다.
    """
    model_code = str(model_code).strip()
    product_name = str(product_name).strip()

    if not model_code:
        return None

    cache = load_image_cache()

    # 기존 캐시가 잘못 저장되어 있을 수 있어 v2 키를 별도로 사용
    cache_key = f"v2::{model_code}"
    if cache_key in cache:
        return cache[cache_key]

    if requests is None or BeautifulSoup is None:
        return None

    url = search_url(model_code)
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Referer": "https://rental.lghellovision.net/",
    }

    def get_img_src(img):
        for attr in ["src", "data-src", "data-original", "data-lazy", "data-url"]:
            src = img.get(attr)
            if src:
                return urljoin(url, src)
        return None

    def text_score(text):
        t = str(text).lower()
        score = 0

        if model_code.lower() in t:
            score += 100

        # 상품명 토큰 일부 일치 시 가점
        tokens = re.split(r"[\s_/\[\]\(\)\-+,.]+", product_name.lower())
        tokens = [x for x in tokens if len(x) >= 2 and not x.isdigit()]
        for token in tokens[:8]:
            if token in t:
                score += 3

        # 너무 넓은 페이지 전체 영역 방지용
        if len(t) > 5000:
            score -= 30

        return score

    try:
        res = requests.get(url, headers=headers, timeout=8)
        res.raise_for_status()
        soup = BeautifulSoup(res.text, "html.parser")

        scored_images = []

        # 1순위: img가 포함된 부모 카드 단위에서 모델코드/상품명 점수 계산
        for img in soup.find_all("img"):
            src = get_img_src(img)
            if not src:
                continue

            best_score = 0
            parent = img.parent

            for depth in range(1, 8):
                if not parent:
                    break

                text = parent.get_text(" ", strip=True)
                score = text_score(text)

                # alt/title에도 모델명이 있으면 강한 가점
                alt_text = " ".join([
                    img.get("alt", ""),
                    img.get("title", ""),
                    img.get("aria-label", ""),
                ])
                score += text_score(alt_text)

                # 너무 큰 영역은 감점
                if len(parent.find_all("img")) > 8:
                    score -= 20

                best_score = max(best_score, score)
                parent = parent.parent

            # 이미지 파일명에 모델코드가 있으면 강한 가점
            if model_code.lower() in src.lower():
                best_score += 120

            # 의미 없는 아이콘/배너 제외
            lowered = src.lower()
            if any(x in lowered for x in ["icon", "logo", "banner", "sticker", "gift", "btn"]):
                best_score -= 80

            if best_score > 0:
                scored_images.append((best_score, src))

        if scored_images:
            scored_images.sort(key=lambda x: x[0], reverse=True)
            image_url = scored_images[0][1]
            cache[cache_key] = image_url
            save_image_cache(cache)
            return image_url

        # 2순위: 기존 fallback
        candidates = []
        text_nodes = soup.find_all(string=lambda s: s and model_code.lower() in str(s).lower())
        for node in text_nodes:
            parent = node.parent
            for _ in range(4):
                if not parent:
                    break
                imgs = parent.find_all("img")
                for img in imgs:
                    src = get_img_src(img)
                    if src:
                        candidates.append(src)
                parent = parent.parent

        if candidates:
            image_url = candidates[0]
            cache[cache_key] = image_url
            save_image_cache(cache)
            return image_url

    except Exception:
        return None

    return None


def format_price(value) -> str:
    value = to_int_price(value)
    if value <= 0:
        return "-"
    return f"{value:,}원"


def render_price_table(rows):
    html = """
<style>
body {
    margin: 0;
    background: #ffffff;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}
.price-table {
    width: 100%;
    border-collapse: separate;
    border-spacing: 0;
    overflow: hidden;
    border: 1px solid #e6e8ee;
    border-radius: 12px;
    font-size: 14px;
    background: #ffffff;
}
.price-table th {
    background: #f8fafc;
    color: #111827;
    font-weight: 900;
    padding: 12px 10px;
    border-bottom: 1px solid #e6e8ee;
    text-align: center;
}
.price-table td {
    color: #111827;
    font-weight: 800;
    padding: 12px 10px;
    border-bottom: 1px solid #eef2f7;
    text-align: center;
}
.price-table tr.selected-row td {
    background: #fff1f5;
}
.price-table .red-price {
    color: #a50034;
    font-weight: 1000;
}
</style>
<table class="price-table">
  <thead>
    <tr>
      <th>선택</th>
      <th>경로</th>
      <th>가격구분</th>
      <th>공급사</th>
      <th>36개월</th>
      <th>48개월</th>
      <th>60개월</th>
      <th>배송방식</th>
    </tr>
  </thead>
  <tbody>
"""
    for idx, r in enumerate(rows):
        tr_class = "selected-row" if idx == 0 else ""
        p36 = r.get("36개월", "-")
        p48 = r.get("48개월", "-")
        p60 = r.get("60개월", "-")
        html += f"""
    <tr class="{tr_class}">
      <td>{'●' if idx == 0 else '○'}</td>
      <td>{r.get('경로', '-')}</td>
      <td>{r.get('가격구분', '-')}</td>
      <td>{r.get('공급사', '-')}</td>
      <td>{p36}</td>
      <td class="red-price">{p48}</td>
      <td>{p60}</td>
      <td>{r.get('배송방식', '-')}</td>
    </tr>
"""
    html += """
  </tbody>
</table>
"""
    return html


def get_first(row, names, default=""):
    for name in names:
        if name in row and clean_value(row.get(name, "")) != "":
            return clean_value(row.get(name, ""))
    return default


def get_price_rows(df: pd.DataFrame, model_code: str) -> pd.DataFrame:
    if df.empty or "모델코드" not in df.columns:
        return pd.DataFrame()
    model_code = model_code.strip().upper()
    return df[df["모델코드"].astype(str).str.upper().str.strip() == model_code].copy()


def customer_message(model_code: str, product_name: str = "", term: str = "", price: int = 0) -> str:
    url = search_url(model_code)
    product_line = f"■ 상품명 : {product_name}" if product_name else f"■ 모델코드 : {model_code}"
    term_line = f"■ 약정/월렌탈료 : {term} / {format_price(price)}" if term and price else ""

    return f"""고객님 상담 드린 상품 링크와 함께
판매중인 우수 상품을 일부 포함해서 공유드립니다.

{product_line}
{term_line}

{url}"""



def parse_best_products_text(text: str) -> pd.DataFrame:
    """
    베스트 상품 영역 복붙 데이터를 브랜드/상품명/월요금/정상월요금/태그 형태로 정리합니다.
    """
    if not text or not text.strip():
        return pd.DataFrame()

    raw_lines = [line.strip() for line in text.splitlines() if line.strip()]
    skip_prefix = ("sticker", "gift")
    unit_words = {"원", "월"}
    tag_words = {
        "특가", "최저가", "NEW", "BEST", "사은품 증정", "셀프 케어",
        "빠른배송", "3일배송", "4개월 무료"
    }

    def is_price(s: str) -> bool:
        return bool(re.fullmatch(r"[0-9,]+", s))

    def is_rank(s: str) -> bool:
        return bool(re.fullmatch(r"\d{1,2}", s))

    def is_skip(s: str) -> bool:
        return s.startswith(skip_prefix) or s in unit_words

    products = []
    i = 0
    rank = 1

    while i < len(raw_lines):
        line = raw_lines[i]

        if is_skip(line) or is_rank(line):
            i += 1
            continue

        # 브랜드 후보
        brand = line
        if i + 1 >= len(raw_lines):
            break

        product_name = raw_lines[i + 1]
        if is_skip(product_name) or is_price(product_name) or is_rank(product_name):
            i += 1
            continue

        j = i + 2

        # 첫 번째 가격
        discount_price = ""
        while j < len(raw_lines):
            if is_price(raw_lines[j]):
                discount_price = raw_lines[j]
                j += 1
                break
            j += 1

        # 두 번째 가격
        normal_price = ""
        while j < len(raw_lines):
            if is_price(raw_lines[j]):
                normal_price = raw_lines[j]
                j += 1
                break
            j += 1

        tags = []
        while j < len(raw_lines):
            t = raw_lines[j]
            if is_rank(t):
                j += 1
                break
            if t.startswith(skip_prefix):
                break
            if t not in unit_words and not is_price(t):
                tags.append(t)
            j += 1

        if brand and product_name and (discount_price or normal_price):
            products.append(
                {
                    "순위": f"{rank:02d}",
                    "브랜드": brand,
                    "상품명": product_name,
                    "할인월요금": to_int_price(discount_price),
                    "정상월요금": to_int_price(normal_price),
                    "태그": " / ".join(tags),
                }
            )
            rank += 1
            i = j
        else:
            i += 1

    return pd.DataFrame(products)


def save_best_products(df: pd.DataFrame):
    rows = df.to_dict("records")
    payload = {
        "rows": rows,
        "count": len(rows),
        "last_update": pd.Timestamp.now(tz="Asia/Seoul").strftime("%Y-%m-%d %H:%M:%S"),
    }
    BEST_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def load_best_payload():
    if not BEST_FILE.exists():
        return None
    try:
        return json.loads(BEST_FILE.read_text(encoding="utf-8"))
    except Exception:
        return None


def best_payload_to_df(payload):
    if not payload:
        return pd.DataFrame()
    if isinstance(payload, dict):
        return pd.DataFrame(payload.get("rows", []))
    if isinstance(payload, list):
        return pd.DataFrame(payload)
    return pd.DataFrame()


def normalize_search_text(text: str) -> str:
    text = str(text).upper()
    text = re.sub(r"[^A-Z0-9가-힣]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def find_model_code_for_best_product(brand: str, product_name: str, price_df: pd.DataFrame) -> str:
    """
    베스트 상품명과 가격표 상품명을 비교해서 모델코드를 추정합니다.
    정확한 모델코드가 베스트 원문에 없는 경우를 위한 보조 로직입니다.
    """
    if price_df is None or price_df.empty or "모델코드" not in price_df.columns or "상품명" not in price_df.columns:
        return ""

    target = normalize_search_text(f"{brand} {product_name}")
    if not target:
        return ""

    best_score = 0
    best_model = ""

    target_tokens = set([t for t in target.split() if len(t) >= 2])

    for _, row in price_df.iterrows():
        row_name = normalize_search_text(f"{row.get('제조사', '')} {row.get('상품명', '')} {row.get('품목', '')}")
        row_tokens = set([t for t in row_name.split() if len(t) >= 2])

        if not row_tokens:
            continue

        score = len(target_tokens & row_tokens)

        # 상품명 일부가 서로 포함되면 가점
        if target and row_name and (target in row_name or row_name in target):
            score += 5

        if score > best_score:
            best_score = score
            best_model = str(row.get("모델코드", "")).strip()

    # 너무 낮은 점수는 오매칭 위험이 있어 제외
    return best_model if best_score >= 2 else ""


def enrich_best_with_price_data(best_df: pd.DataFrame, price_df: pd.DataFrame) -> pd.DataFrame:
    if best_df.empty:
        return best_df

    out = best_df.copy()

    if "모델코드" not in out.columns:
        out["모델코드"] = ""

    # 모델코드가 없으면 가격표 상품명 기준으로 추정
    for idx, row in out.iterrows():
        if not str(row.get("모델코드", "")).strip():
            out.at[idx, "모델코드"] = find_model_code_for_best_product(
                str(row.get("브랜드", "")),
                str(row.get("상품명", "")),
                price_df,
            )

    # 가격은 베스트 복붙 가격이 아니라 저장된 가격표 기준으로 다시 가져옴
    out["36개월"] = "-"
    out["48개월"] = "-"
    out["60개월"] = "-"
    out["가격경로"] = "-"

    if price_df is not None and not price_df.empty:
        for idx, row in out.iterrows():
            model = str(row.get("모델코드", "")).strip()
            matched = get_price_rows(price_df, model) if model else pd.DataFrame()

            if not matched.empty:
                first = matched.iloc[0].to_dict()
                out.at[idx, "36개월"] = format_price(first.get("36개월", 0))
                out.at[idx, "48개월"] = format_price(first.get("48개월", 0))
                out.at[idx, "60개월"] = format_price(first.get("60개월", 0))
                out.at[idx, "가격경로"] = f"{get_first(first, ['경로'], '-')} / {get_first(first, ['가격구분'], '-')}"

    return out


def render_best_products_table(best_df: pd.DataFrame) -> str:
    if best_df.empty:
        return ""

    html = """
<style>
body { margin:0; background:#ffffff; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; }
.best-table {
  width:100%;
  border-collapse:separate;
  border-spacing:0;
  border:1px solid #e6e8ee;
  border-radius:12px;
  overflow:hidden;
  font-size:14px;
}
.best-table th {
  background:#f8fafc;
  color:#111827;
  font-weight:900;
  padding:12px 10px;
  border-bottom:1px solid #e6e8ee;
  text-align:left;
}
.best-table td {
  color:#111827;
  font-weight:800;
  padding:12px 10px;
  border-bottom:1px solid #eef2f7;
  vertical-align:middle;
}
.best-table tr:nth-child(even) td { background:#fcfcfd; }
.model-link {
  color:#a50034;
  font-weight:1000;
  text-decoration:underline;
}
.price { color:#a50034; font-weight:1000; }
.tag {
  display:inline-block;
  padding:4px 8px;
  border-radius:999px;
  background:#fff1f5;
  color:#a50034;
  font-size:12px;
  font-weight:900;
  margin-right:4px;
}
</style>
<table class="best-table">
<thead>
<tr>
  <th>순위</th>
  <th>모델코드</th>
  <th>브랜드</th>
  <th>상품명</th>
  <th>가격경로</th>
  <th>36개월</th>
  <th>48개월</th>
  <th>60개월</th>
  <th>태그</th>
</tr>
</thead>
<tbody>
"""

    for _, row in best_df.iterrows():
        model = str(row.get("모델코드", "")).strip()
        if model:
            model_html = f'<a class="model-link" target="_top" href="?page=가격%20조회&model={model}">{model}</a>'
        else:
            model_html = '<span style="color:#94a3b8;">미매칭</span>'

        tags = str(row.get("태그", "")).strip()
        tag_html = ""
        if tags:
            for t in tags.split(" / "):
                if t.strip():
                    tag_html += f'<span class="tag">{t.strip()}</span>'

        html += f"""
<tr>
  <td>{row.get('순위', '')}</td>
  <td>{model_html}</td>
  <td>{row.get('브랜드', '')}</td>
  <td>{row.get('상품명', '')}</td>
  <td>{row.get('가격경로', '-')}</td>
  <td>{row.get('36개월', '-')}</td>
  <td class="price">{row.get('48개월', '-')}</td>
  <td>{row.get('60개월', '-')}</td>
  <td>{tag_html}</td>
</tr>
"""

    html += "</tbody></table>"
    return html



with st.sidebar:
    st.markdown(
        f"""
<div class="lg-brand" style="font-size:22px; margin-bottom:18px;">
  <div class="lg-logo" style="width:34px;height:34px;font-size:14px;">LG</div>
  <div>렌탈 정보 대시보드</div>
</div>
""",
        unsafe_allow_html=True,
    )

    menu_items = ["가격 조회", "상품 검색", "가격표 붙여넣기", "베스트 상품", "전단 이미지", "추천 조합 (8개)", "고객 링크 생성"]

    # 베스트 상품에서 모델코드 클릭 후 다음 실행 시, 라디오 위젯 생성 전에 이동값 반영
    if "pending_page" in st.session_state:
        st.session_state.nav_page = st.session_state.pop("pending_page")
        st.session_state.nav_model = st.session_state.pop("pending_model", st.session_state.get("nav_model", "CFD-C151MONW"))
        st.session_state.menu_radio = st.session_state.nav_page

    # URL query param이 있으면 우선 적용: 베스트 상품의 모델코드 링크 이동용
    query_page = get_query_param("page", "")
    query_model = get_query_param("model", "")
    if query_page in menu_items:
        requested_page = query_page
        st.session_state.nav_page = query_page
        st.session_state.menu_radio = query_page
        if query_model:
            st.session_state.nav_model = query_model
    else:
        requested_page = st.session_state.get("nav_page", "가격 조회")

    if requested_page not in menu_items:
        requested_page = "가격 조회"

    if st.session_state.get("menu_radio") not in menu_items:
        st.session_state.menu_radio = requested_page

    page = st.radio(
        "메뉴",
        menu_items,
        index=menu_items.index(st.session_state.menu_radio),
        label_visibility="collapsed",
        key="menu_radio",
    )
    st.session_state.nav_page = page

    st.markdown(
        f"""
<div class="menu-title">관리자 메뉴</div>
<div class="menu-item">▤ 가격 정보 관리</div>
<div class="menu-item">□ 상품 관리</div>
<div class="menu-item">? 사용 가이드</div>

<div class="side-card">
  <div style="font-weight:900;">☎ 주문확정센터 발신번호</div>
  <div class="side-phone">{CENTER_PHONE}</div>
  <div style="color:#64748b; font-size:13px; margin-top:8px;">평일 09:00 ~ 18:00</div>
</div>

<div class="side-card">
  <div style="display:flex; justify-content:space-between; font-weight:900;">공지사항 <span style="color:#64748b;">더보기 ›</span></div>
  <div style="font-size:13px;color:#475569;line-height:2;margin-top:10px;">
    · 5월 가격 정책 변경 안내<br>
    · 일부 모델 배송 정책 변경 안내<br>
    · A/S 번호 업데이트 안내
  </div>
</div>
<div style="position:fixed; bottom:16px; left:18px; color:#64748b; font-size:12px;">
© 2024 LG Electronics. All rights reserved.
</div>
""",
        unsafe_allow_html=True,
    )


st.markdown(
    """
<div class="lg-topbar">
  <div class="lg-brand">
    <div class="lg-logo">LG</div>
    <div>렌탈 정보 대시보드</div>
  </div>
  <div class="top-right">👤 상담사⌄</div>
</div>
""",
    unsafe_allow_html=True,
)

payload = load_price_payload()
price_df = payload_to_df(payload)
best_payload = load_best_payload()
best_df = best_payload_to_df(best_payload)
card_discount_payload = load_card_discount_payload()
card_discount_df = card_discount_payload_to_df(card_discount_payload)

if "nav_page" not in st.session_state:
    st.session_state.nav_page = get_query_param("page", "가격 조회")
if "nav_model" not in st.session_state:
    st.session_state.nav_model = get_query_param("model", "K7G777IA")
if "menu_radio" not in st.session_state:
    st.session_state.menu_radio = st.session_state.nav_page

if "selected_price_row_idx" not in st.session_state:
    st.session_state.selected_price_row_idx = 0
if "selected_term" not in st.session_state:
    st.session_state.selected_term = "48개월"


# =========================
# 페이지: 가격표 붙여넣기
# =========================
if page == "가격표 붙여넣기":
    st.markdown('<div class="page-title">가격표 붙여넣기</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="page-sub">엑셀에서 가격표 전체 영역을 복사한 뒤 아래 입력창에 붙여넣고 저장하세요.</div>',
        unsafe_allow_html=True,
    )

    paste_col, guide_col = st.columns([2.2, 1], gap="large")

    with paste_col:
        tab_price, tab_best, tab_card = st.tabs(["가격표 붙여넣기", "베스트 상품 붙여넣기", "할인카드 할인율 붙여넣기"])

        with tab_price:
            st.markdown('<div class="card-title">① 가격표 붙여넣기</div>', unsafe_allow_html=True)
            paste_text = st.text_area(
                "엑셀에서 전체 영역을 복사한 뒤 붙여넣어 주세요.",
                height=360,
                placeholder="모델코드\t가격구분\t경로\t...\nCFD-C151MONW\t수수료특가\t콜특가\t...",
                key="price_paste_area",
            )

            b1, b2 = st.columns([1, 1])
            with b1:
                preview_btn = st.button("가격표 미리보기", use_container_width=True)
            with b2:
                save_btn = st.button("가격표 저장", type="primary", use_container_width=True)

            if preview_btn:
                try:
                    preview_df = parse_price_text(paste_text)
                    if preview_df.empty:
                        st.warning("붙여넣은 데이터가 없습니다.")
                    else:
                        st.success(f"미리보기 성공: {len(preview_df):,}건")
                        st.dataframe(preview_df.head(30), use_container_width=True, hide_index=True)
                except Exception as e:
                    st.error(f"미리보기 실패: {e}")

            if save_btn:
                try:
                    save_df = parse_price_text(paste_text)
                    if save_df.empty:
                        st.warning("저장할 데이터가 없습니다.")
                    elif "모델코드" not in save_df.columns:
                        st.error("모델코드 컬럼을 찾을 수 없습니다. 헤더를 포함해서 붙여넣어 주세요.")
                    else:
                        payload = save_price_data(save_df)
                        st.success(f"가격표 저장 완료: {payload['count']:,}건 / {payload['last_update']}")
                        st.rerun()
                except Exception as e:
                    st.error(f"저장 실패: {e}")

        with tab_best:
            st.markdown('<div class="card-title">② 베스트 상품 붙여넣기</div>', unsafe_allow_html=True)
            best_text = st.text_area(
                "베스트 상품 영역을 그대로 복사해서 붙여넣어 주세요.",
                height=360,
                placeholder="sticker1\n브람스\n안마의자 올인\n13,900\n원\n월\n33,900\n원\n특가\n최저가",
                key="best_paste_area",
            )

            c1, c2 = st.columns([1, 1])
            with c1:
                best_preview_btn = st.button("베스트 미리보기", use_container_width=True)
            with c2:
                best_save_btn = st.button("베스트 저장", type="primary", use_container_width=True)

            if best_preview_btn:
                try:
                    temp_best_df = parse_best_products_text(best_text)
                    temp_best_df = enrich_best_with_price_data(temp_best_df, price_df)
                    if temp_best_df.empty:
                        st.warning("베스트 상품 데이터를 찾지 못했습니다.")
                    else:
                        st.success(f"베스트 상품 미리보기: {len(temp_best_df):,}건")
                        st.dataframe(temp_best_df, use_container_width=True, hide_index=True)
                except Exception as e:
                    st.error(f"베스트 미리보기 실패: {e}")

            if best_save_btn:
                try:
                    temp_best_df = parse_best_products_text(best_text)
                    temp_best_df = enrich_best_with_price_data(temp_best_df, price_df)
                    if temp_best_df.empty:
                        st.warning("저장할 베스트 상품 데이터가 없습니다.")
                    else:
                        best_payload = save_best_products(temp_best_df)
                        st.success(f"베스트 상품 저장 완료: {best_payload['count']:,}건 / {best_payload['last_update']}")
                        st.rerun()
                except Exception as e:
                    st.error(f"베스트 저장 실패: {e}")


        with tab_card:
            st.markdown('<div class="card-title">③ 할인카드 할인율 붙여넣기</div>', unsafe_allow_html=True)
            st.markdown(
                '<div class="page-sub">카드명과 사용금액별 할인금액을 그대로 복사해 붙여넣고 저장하세요.</div>',
                unsafe_allow_html=True,
            )

            sample_card_text = """LG헬로비전 우리집엔 우리카드
30만원 사용시 17,000원 할인
70만원 사용시 20,000원 할인
120만원 사용시 24,000원 할인
※ 60개월까지 최대할인 적용

카드혜택보기

자세히보기

LG헬로비전 신한카드
40만원 사용시 19,000원 할인
80만원 사용시 20,000원 할인

카드혜택보기

자세히보기"""

            if "card_discount_paste_area_v2" not in st.session_state:
                st.session_state.card_discount_paste_area_v2 = ""

            top_d1, top_d2, top_d3 = st.columns([1, 1, 3])
            with top_d1:
                if st.button("샘플 불러오기", use_container_width=True):
                    st.session_state.card_discount_paste_area_v2 = sample_card_text
                    st.rerun()
            with top_d2:
                if st.button("내용 지우기", use_container_width=True):
                    st.session_state.card_discount_paste_area_v2 = ""
                    st.rerun()

            card_text = st.text_area(
                "할인카드 혜택 내용을 붙여넣어 주세요.",
                height=360,
                placeholder="여기를 클릭한 뒤 Ctrl+V로 붙여넣어 주세요.\n\nLG헬로비전 우리집엔 우리카드\n30만원 사용시 17,000원 할인\n70만원 사용시 20,000원 할인\n120만원 사용시 24,000원 할인\n※ 60개월까지 최대할인 적용",
                key="card_discount_paste_area_v2",
            )

            d1, d2 = st.columns([1, 1])
            with d1:
                card_preview_btn = st.button("할인카드 미리보기", use_container_width=True)
            with d2:
                card_save_btn = st.button("할인카드 저장", type="primary", use_container_width=True)

            if card_preview_btn:
                try:
                    temp_card_df = parse_card_discount_text(card_text)
                    if temp_card_df.empty:
                        st.warning("할인카드 데이터를 찾지 못했습니다.")
                    else:
                        st.success(f"할인카드 미리보기: {temp_card_df['카드명'].nunique():,}개 카드 / {len(temp_card_df):,}개 할인구간")
                        show_cols = ["카드명", "사용금액표시", "할인금액표시", "비고"]
                        st.dataframe(temp_card_df[show_cols], use_container_width=True, hide_index=True)
                except Exception as e:
                    st.error(f"할인카드 미리보기 실패: {e}")

            if card_save_btn:
                try:
                    temp_card_df = parse_card_discount_text(card_text)
                    if temp_card_df.empty:
                        st.warning("저장할 할인카드 데이터가 없습니다.")
                    else:
                        card_payload = save_card_discount_data(temp_card_df)
                        st.success(
                            f"할인카드 저장 완료: {card_payload['card_count']:,}개 카드 / "
                            f"{card_payload['count']:,}개 할인구간 / {card_payload['last_update']}"
                        )
                        st.rerun()
                except Exception as e:
                    st.error(f"할인카드 저장 실패: {e}")

            if not card_discount_df.empty:
                st.markdown("#### 현재 저장된 할인카드")
                show_cols = ["카드명", "사용금액표시", "할인금액표시", "비고"]
                st.dataframe(card_discount_df[show_cols], use_container_width=True, hide_index=True)


    with guide_col:
        st.markdown(
            """
<div class="card" style="background:#0f172a;color:white;">
  <div style="font-size:22px;font-weight:900;margin-bottom:12px;">보안 저장 구조</div>
  <div style="font-size:14px;line-height:1.8;color:#dbe4f0;">
    저장 시 공급사, 담당MD, 반품계좌, 내부 비고, 공급사 프로모션 등 내부 컬럼은 상담사용 노출 화면에서 제외합니다.
  </div>
</div>
""",
            unsafe_allow_html=True,
        )

        st.markdown(
            f"""
<div class="right-card" style="margin-top:16px;">
  <div class="right-title">저장 상태</div>
  <div class="kv-row"><span>가격표 업데이트</span><span>{payload.get('last_update', '-') if payload else '-'}</span></div>
  <div class="kv-row"><span>가격표 건수</span><span>{payload.get('count', 0) if payload else 0:,}건</span></div>
  <div class="kv-row"><span>베스트 업데이트</span><span>{best_payload.get('last_update', '-') if best_payload else '-'}</span></div>
  <div class="kv-row"><span>베스트 건수</span><span>{best_payload.get('count', 0) if best_payload else 0:,}건</span></div>
  <div class="kv-row"><span>할인카드 업데이트</span><span>{card_discount_payload.get('last_update', '-') if card_discount_payload else '-'}</span></div>
  <div class="kv-row"><span>할인카드 구간</span><span>{card_discount_payload.get('count', 0) if card_discount_payload else 0:,}건</span></div>
</div>
""",
            unsafe_allow_html=True,
        )

# =========================
# 페이지: 가격 조회
# =========================
elif page == "가격 조회":
    main, right = st.columns([1.92, 1.08], gap="large")

    with main:
        st.markdown('<div class="page-title">가격 조회</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="page-sub">모델코드를 입력하면 판매 경로별 가격과 약정 기간별 월 렌탈료를 확인할 수 있습니다.</div>',
            unsafe_allow_html=True,
        )

        st.caption("모델코드 입력")
        s1, s2 = st.columns([4, 1.15], vertical_alignment="bottom")
        with s1:
            model_code = st.text_input(
                "모델코드 입력",
                value=st.session_state.get("nav_model", get_query_param("model", "K7G777IA")),
                label_visibility="collapsed",
            )
        with s2:
            st.button("조회하기", type="primary", use_container_width=True)

        model_code = model_code.strip()
        if not payload or price_df.empty:
            st.info("왼쪽 메뉴의 [가격표 붙여넣기]에서 가격표를 먼저 저장해 주세요.")
            result_df = pd.DataFrame()
        else:
            result_df = get_price_rows(price_df, model_code)

        if not result_df.empty:
            st.markdown(f'<div class="ok-line">● 모델코드 \'{model_code}\' 검색 결과입니다.</div>', unsafe_allow_html=True)

            first_row = result_df.iloc[0].to_dict()
            product_name = get_first(first_row, ["상품명"], model_code)
            maker = get_first(first_row, ["제조사"], "-")
            category = get_first(first_row, ["품목"], "-")
            spec = get_first(first_row, ["규격"], "-")
            color = get_first(first_row, ["색상"], "-")
            basic_as = get_first(first_row, ["기본as", "기본AS"], "-")
            as_no = get_first(first_row, ["A/S번호", "AS번호"], "-")
            energy = get_first(first_row, ["에너지효율등급"], "-")
            image_url = extract_image_url(model_code)

            img_html = (
                f'<img class="product-hero-image" src="{image_url}">'
                if image_url
                else '<div class="product-hero-noimg">이미지 없음</div>'
            )

            st.markdown(
                f"""
<div class="product-hero-card">
  <div class="product-hero-image-wrap">
    {img_html}
  </div>
  <div>
    <div class="badge">{category}</div>
    <div class="product-hero-title">{product_name}</div>
    <div class="product-hero-info-grid">
      <div class="label">제조사</div><div class="value">{maker}</div>
      <div class="label">규격</div><div class="value">{spec}</div>
      <div class="label">색상</div><div class="value">{color}</div>
      <div class="label">공급사</div><div class="value">(내부관리)</div>
      <div class="label">기본 AS</div><div class="value">{basic_as}</div>
      <div class="label">A/S 번호</div><div class="value">{as_no}</div>
      <div class="label">에너지효율등급</div><div class="value">{energy}</div>
      <div class="label"></div><div class="value"></div>
    </div>
  </div>
</div>
""",
                unsafe_allow_html=True,
            )

            st.markdown(
                '<div style="font-size:18px;font-weight:900;margin-top:16px;">판매 경로별 가격 <span class="note" style="margin-left:14px;">동일 모델이라도 판매 경로 / 가격구분에 따라 가격이 다를 수 있습니다.</span></div>',
                unsafe_allow_html=True,
            )

            display_rows = []
            for idx, row in result_df.reset_index(drop=True).iterrows():
                display_rows.append(
                    {
                        "선택": "●" if idx == 0 else "○",
                        "경로": get_first(row, ["경로"], "-"),
                        "가격구분": get_first(row, ["가격구분"], "-"),
                        "공급사": get_first(row, ["공급사"], "-"),
                        "36개월": format_price(row.get("36개월", 0)),
                        "48개월": format_price(row.get("48개월", 0)),
                        "60개월": format_price(row.get("60개월", 0)),
                        "배송방식": get_first(row, ["배송방식"], "-"),
                    }
                )

            components.html(render_price_table(display_rows), height=165, scrolling=False)
            st.caption("ⓘ 0원 또는 '-'는 판매하지 않는 약정 기간입니다.")

            option_labels = []
            option_map = {}
            for idx, row in result_df.reset_index(drop=True).iterrows():
                label = f"{idx + 1}. {get_first(row, ['경로'], '-')} / {get_first(row, ['가격구분'], '-')} / 36:{format_price(row.get('36개월', 0))} / 48:{format_price(row.get('48개월', 0))} / 60:{format_price(row.get('60개월', 0))}"
                option_labels.append(label)
                option_map[label] = idx

            selected_label = st.selectbox(
                "상담사가 적용할 가격 행을 선택하세요.",
                option_labels,
                index=min(st.session_state.selected_price_row_idx, len(option_labels) - 1),
            )
            selected_idx = option_map[selected_label]
            st.session_state.selected_price_row_idx = selected_idx

            selected_row = result_df.reset_index(drop=True).iloc[selected_idx].to_dict()
            prices = {
                "36개월": to_int_price(selected_row.get("36개월", 0)),
                "48개월": to_int_price(selected_row.get("48개월", 0)),
                "60개월": to_int_price(selected_row.get("60개월", 0)),
            }

            available_terms = [term for term, price in prices.items() if price > 0]
            if not available_terms:
                selected_term = "-"
                selected_price = 0
            else:
                # 헬로렌탈 기본 약정: 60개월이 있으면 60개월, 없으면 48개월, 그것도 없으면 첫 번째 가능 약정
                if "60개월" in available_terms:
                    default_term = "60개월"
                elif "48개월" in available_terms:
                    default_term = "48개월"
                else:
                    default_term = available_terms[0]

                # 모델/가격행이 바뀌면 기본 약정으로 재설정
                term_context = f"{model_code}_{selected_idx}"
                if st.session_state.get("last_term_context") != term_context:
                    st.session_state.selected_term = default_term
                    st.session_state.last_term_context = term_context

                if st.session_state.get("selected_term") not in available_terms:
                    st.session_state.selected_term = default_term

                selected_term = st.session_state.selected_term
                selected_price = prices[selected_term]

            term_html = ""
            for term in ["36개월", "48개월", "60개월"]:
                price = prices.get(term, 0)
                cls = "term-box term-selected" if term == selected_term else "term-box"
                term_html += f'<div class="{cls}"><div>{term}</div><div style="margin-top:8px;">{format_price(price)}</div></div>'

            selected_product_name_for_msg = product_name
            selected_term_for_msg = selected_term
            selected_price_for_msg = selected_price
            selected_prices_for_side = prices
            selected_row_for_side = selected_row

            st.markdown(
                """
<div class="info-mini-grid">
  <div class="info-mini-card">
    <div class="info-mini-title">추가 정보</div>
    <div class="kv-row"><span>기본 AS</span><span>1년</span></div>
    <div class="kv-row"><span>추가 AS</span><span>X</span></div>
    <div class="kv-row"><span>추가 발생 배송비 ⓘ</span><span>반품 배송비 : 11,000원<br>계좌 기업 986-018934-04-036<br>(주)엣홈</span></div>
    <div class="kv-row"><span>비고</span><span><div class="small-btn" style="margin:0;">자세히 보기 ›</div></span></div>
    <div class="kv-row"><span>공급사 프로모션</span><span>0</span></div>
  </div>

  <div class="info-mini-card">
    <div class="info-mini-title">배송 / 반품 안내</div>
    <div class="kv-row"><span>배송방식</span><span>택배배송</span></div>
    <div class="kv-row"><span>추가 발생 배송비</span><span>없음</span></div>
    <div class="kv-row"><span>미개봉 반품 기간</span><span>미개봉, 배송일로부터 7일 이내</span></div>
    <div class="small-btn">자세히 보기 ›</div>
  </div>
</div>
""",
                unsafe_allow_html=True,
            )


        elif payload and model_code:
            st.warning(f"'{model_code}' 모델코드를 가격표에서 찾지 못했습니다.")

    with right:
        # ===== 우측 상단 고정 영역 =====
        current_model = locals().get("model_code", "CFD-C151MONW")
        selected_product_name_for_msg = locals().get("selected_product_name_for_msg", locals().get("product_name", ""))
        selected_term_for_msg = locals().get("selected_term_for_msg", locals().get("selected_term", ""))
        selected_price_for_msg = locals().get("selected_price_for_msg", locals().get("selected_price", 0))
        selected_prices_for_side = locals().get("selected_prices_for_side", {"36개월": 0, "48개월": 0, "60개월": 0})
        selected_row_for_side = locals().get("selected_row_for_side", {})

        side_available_terms = [term for term in ["36개월", "48개월", "60개월"] if selected_prices_for_side.get(term, 0) > 0]
        if not side_available_terms:
            side_available_terms = ["36개월", "48개월", "60개월"]

        if selected_term_for_msg not in side_available_terms:
            selected_term_for_msg = side_available_terms[-1]
            st.session_state.selected_term = selected_term_for_msg

        st.markdown('<div class="right-card">', unsafe_allow_html=True)
        st.markdown('<div class="right-title">약정 기간 선택</div>', unsafe_allow_html=True)

        term_cols = st.columns(len(side_available_terms))
        for t_col, term in zip(term_cols, side_available_terms):
            price_text = format_price(selected_prices_for_side.get(term, 0))
            selected_cls = "term-card-btn term-card-btn-selected" if term == selected_term_for_msg else "term-card-btn"
            with t_col:
                st.markdown(
                    f"""
<div class="{selected_cls}">
  <span class="term-card-dot"></span>
  <div class="term-card-month">{term}</div>
  <div class="term-card-price">{price_text}</div>
</div>
""",
                    unsafe_allow_html=True,
                )
                if st.button("선택", key=f"term_box_btn_{current_model}_{term}", use_container_width=True):
                    st.session_state.selected_term = term
                    st.rerun()

        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown(
            f"""
<div class="right-card">
  <div class="right-title">선택 요약</div>
  <div class="kv-row"><span>모델명</span><span>{current_model}</span></div>
  <div class="kv-row"><span>경로 / 가격구분</span><span>{get_first(selected_row_for_side, ["경로"], "-")} / {get_first(selected_row_for_side, ["가격구분"], "-")}</span></div>
  <div class="kv-row"><span>약정 기간</span><span>{selected_term_for_msg if selected_term_for_msg else "-"}</span></div>
  <div style="display:flex;justify-content:space-between;align-items:end;margin-top:18px;">
    <div style="color:#64748b;font-size:13px;font-weight:800;">월 렌탈료</div>
    <div class="price-big">{format_price(selected_price_for_msg)}</div>
  </div>
</div>
""",
            unsafe_allow_html=True,
        )


        msg = customer_message(current_model, selected_product_name_for_msg, selected_term_for_msg, selected_price_for_msg)

        st.markdown(
            f"""
<div class="link-card">
  <div class="right-title">고객 안내 링크 / 문구</div>
  <div style="font-size:14px;line-height:1.7;font-weight:700;margin-bottom:12px;">
    고객님 상담 드린 상품 링크와 함께<br>
    판매중인 우수 상품을 일부 포함해서 공유드립니다.<br><br>
    ■ 상품명 : {selected_product_name_for_msg if selected_product_name_for_msg else current_model}<br>
    ■ 약정/월렌탈료 : {selected_term_for_msg if selected_term_for_msg else '-'} / {format_price(selected_price_for_msg)}
  </div>
  <div class="link-box">{search_url(current_model)}</div>
</div>
""",
            unsafe_allow_html=True,
        )
        # 클립보드 복사 + 상품 상세 정보 버튼
        copy_html = f"""
<style>
.btn-wrap {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
    margin-top: 10px;
}}
.copy-btn, .detail-btn {{
    height: 42px;
    border-radius: 8px;
    font-weight: 900;
    font-size: 14px;
    cursor: pointer;
    box-sizing: border-box;
}}
.copy-btn {{
    background: #ffffff;
    color: #a50034;
    border: 1px solid #e01958;
}}
.detail-btn {{
    background: linear-gradient(135deg, #b0003a, #c90045);
    color: #ffffff !important;
    border: none;
    display: flex;
    align-items: center;
    justify-content: center;
    text-decoration: none !important;
}}
.copy-done {{
    margin-top: 8px;
    font-size: 12px;
    color: #16a34a;
    font-weight: 800;
    display: none;
}}
</style>

<div class="btn-wrap">
  <button class="copy-btn" onclick="copyMessage()">문구 복사</button>
  <a class="detail-btn" href="{search_url(current_model)}" target="_blank">상품 상세 정보</a>
</div>
<div id="copyDone" class="copy-done">문구가 클립보드에 복사되었습니다.</div>

<script>
function copyMessage() {{
    const text = {json.dumps(msg, ensure_ascii=False)};
    navigator.clipboard.writeText(text).then(function() {{
        const done = document.getElementById("copyDone");
        done.style.display = "block";
        setTimeout(function() {{ done.style.display = "none"; }}, 1800);
    }}).catch(function() {{
        const textarea = document.createElement("textarea");
        textarea.value = text;
        document.body.appendChild(textarea);
        textarea.select();
        document.execCommand("copy");
        document.body.removeChild(textarea);
        const done = document.getElementById("copyDone");
        done.style.display = "block";
        setTimeout(function() {{ done.style.display = "none"; }}, 1800);
    }});
}}
</script>
"""
        components.html(copy_html, height=80, scrolling=False)

        st.markdown(
            """
<div class="notice-help-card">
  <div class="right-title">공지 및 도움말</div>
  <div class="notice-help-grid">
    <div class="notice-help-item">
      <div class="notice-help-icon">📋</div>
      <div>가격 정책 변경 안내</div>
    </div>
    <div class="notice-help-item">
      <div class="notice-help-icon">📦</div>
      <div>배송 정책 변경 안내</div>
    </div>
    <div class="notice-help-item">
      <div class="notice-help-icon">🎧</div>
      <div>A/S 번호 안내</div>
    </div>
  </div>
</div>
""",
            unsafe_allow_html=True,
        )


# =========================
# 페이지: 베스트 상품
# =========================
elif page == "베스트 상품":
    st.markdown('<div class="page-title">베스트 상품</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="page-sub">가격표 붙여넣기 탭에서 저장한 베스트 상품 목록입니다. 가격은 저장된 가격표 기준으로 표시합니다.</div>',
        unsafe_allow_html=True,
    )

    if best_df.empty:
        st.info("아직 저장된 베스트 상품이 없습니다. [가격표 붙여넣기] → [베스트 상품 붙여넣기]에서 먼저 저장해 주세요.")
    else:
        show_df = enrich_best_with_price_data(best_df, price_df)
        st.caption("※ 모델코드를 클릭하면 가격조회 화면으로 이동합니다.")

        best_html = """
<style>
.best-table-v71 {
    width:100%;
    border-collapse:separate;
    border-spacing:0;
    border:1px solid #e6e8ee;
    border-radius:14px;
    overflow:hidden;
    background:#ffffff;
    table-layout:fixed;
}
.best-table-v71 th {
    background:#f8fafc;
    color:#475569;
    font-size:13px;
    font-weight:1000;
    padding:12px 12px;
    border-bottom:1px solid #e6e8ee;
    text-align:left;
    white-space:nowrap;
}
.best-table-v71 td {
    color:#111827;
    font-size:13px;
    font-weight:850;
    padding:10px 12px;
    border-bottom:1px solid #eef2f7;
    vertical-align:middle;
    line-height:1.42;
}
.best-table-v71 tr:last-child td { border-bottom:none; }
.best-table-v71 tbody tr:hover td { background:#fff8fb; }
.best-table-v71 .rank { width:48px; text-align:center; font-weight:1000; }
.best-table-v71 .img { width:76px; text-align:center; }
.best-table-v71 .model { width:138px; text-align:center; }
.best-table-v71 .brand { width:88px; }
.best-table-v71 .name { width:auto; }
.best-table-v71 .route { width:145px; }
.best-table-v71 .price-col { width:86px; text-align:right; font-variant-numeric:tabular-nums; }
.best-table-v71 .tag-col { width:125px; }
.best-table-v71 .best-img {
    width:64px;
    height:64px;
    object-fit:contain;
    border-radius:12px;
    background:#fff;
    display:block;
    margin:0 auto;
}
.best-table-v71 .model-link {
    display:inline-block;
    min-width:104px;
    max-width:126px;
    padding:8px 10px;
    border:1px solid #f1b4c7;
    border-radius:10px;
    color:#c3003e;
    background:#ffffff;
    text-decoration:none;
    font-size:12px;
    font-weight:1000;
    text-align:center;
}
.best-table-v71 .model-link:hover {
    background:#fff5f8;
    border-color:#d7004b;
    color:#a50034;
}
.best-table-v71 .red-price {
    color:#a50034;
    font-weight:1000;
}
.best-table-v71 .tag {
    display:inline-block;
    padding:4px 7px;
    border-radius:999px;
    background:#fff1f5;
    color:#a50034;
    font-size:11px;
    font-weight:900;
    margin:2px 3px 2px 0;
}
.best-table-v71 .muted { color:#94a3b8; font-weight:800; }
</style>
<table class="best-table-v71">
<thead>
<tr>
  <th class="rank">순위</th>
  <th class="img">이미지</th>
  <th class="model">모델코드</th>
  <th class="brand">브랜드</th>
  <th class="name">상품명</th>
  <th class="route">가격경로</th>
  <th class="price-col">36개월</th>
  <th class="price-col">48개월</th>
  <th class="price-col">60개월</th>
  <th class="tag-col">태그</th>
</tr>
</thead>
<tbody>
"""

        for _, row in show_df.iterrows():
            model = str(row.get("모델코드", "")).strip()
            product_name = str(row.get("상품명", "")).strip()
            img_url = extract_image_url(model, product_name) if model else ""

            if img_url:
                img_html = f'<img class="best-img" src="{html.escape(img_url)}">'
            else:
                img_html = '<div style="width:64px;height:64px;border-radius:12px;background:#f1f5f9;border:1px solid #e5e7eb;margin:0 auto;"></div>'

            if model:
                model_q = html.escape(model)
                model_html = f'<a class="model-link" target="_self" href="?page=가격%20조회&model={model_q}">{model_q}</a>'
            else:
                model_html = '<span class="muted">미매칭</span>'

            tags = str(row.get("태그", "")).strip()
            tag_html = ""
            if tags:
                for t in tags.split(" / "):
                    t = t.strip()
                    if t:
                        tag_html += f'<span class="tag">{html.escape(t)}</span>'

            best_html += f"""
<tr>
  <td class="rank">{html.escape(str(row.get("순위", "")))}</td>
  <td class="img">{img_html}</td>
  <td class="model">{model_html}</td>
  <td class="brand">{html.escape(str(row.get("브랜드", "")))}</td>
  <td class="name">{html.escape(str(row.get("상품명", "")))}</td>
  <td class="route">{html.escape(str(row.get("가격경로", "-")))}</td>
  <td class="price-col">{html.escape(str(row.get("36개월", "-")))}</td>
  <td class="price-col red-price">{html.escape(str(row.get("48개월", "-")))}</td>
  <td class="price-col">{html.escape(str(row.get("60개월", "-")))}</td>
  <td class="tag-col">{tag_html}</td>
</tr>
"""

        best_html += "</tbody></table>"
        st.markdown(best_html, unsafe_allow_html=True)

# =========================
# 페이지: 전단 이미지
# =========================
elif page == "전단 이미지":
    st.markdown('<div class="page-title">렌탈 전단 생성기</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="page-sub">오른쪽 베스트 상품을 체크하면 왼쪽 전단 미리보기에 최대 8개까지 자동 반영됩니다.</div>',
        unsafe_allow_html=True,
    )

    if "flyer_selected_items" not in st.session_state:
        st.session_state.flyer_selected_items = []
    if "flyer_term" not in st.session_state:
        st.session_state.flyer_term = "60개월"
    if "flyer_card_discount_amt" not in st.session_state:
        st.session_state.flyer_card_discount_amt = 17000
    if "flyer_card_name" not in st.session_state:
        st.session_state.flyer_card_name = ""
    if "flyer_card_spend" not in st.session_state:
        st.session_state.flyer_card_spend = ""
    if "flyer_show_phone" not in st.session_state:
        st.session_state.flyer_show_phone = True
    if "flyer_phone" not in st.session_state:
        st.session_state.flyer_phone = CENTER_PHONE
    if "flyer_clear_search" not in st.session_state:
        st.session_state.flyer_clear_search = False
    if "flyer_default_loaded" not in st.session_state:
        st.session_state.flyer_default_loaded = False
    if "flyer_checkbox_version" not in st.session_state:
        st.session_state.flyer_checkbox_version = 0

    def get_best_price(row):
        # 전단 기본 약정은 60개월, 사용자가 36/48/60개월 중 선택 가능
        selected_term = st.session_state.get("flyer_term", "60개월")
        term_order = [selected_term] + [t for t in ["60개월", "48개월", "36개월"] if t != selected_term]

        for term in term_order:
            value = str(row.get(term, "-")).strip()
            if value and value != "-":
                return term, value
        return "-", "-"

    def discount_17000(price_text):
        # 전단에서 선택한 할인카드 할인금액 기준으로 계산
        # 할인 후 금액이 0 이하이면 '-'가 아니라 0원으로 표시
        price_num = to_int_price(price_text)
        discount_amt = int(st.session_state.get("flyer_card_discount_amt", 17000) or 17000)
        discounted = max(price_num - discount_amt, 0)
        return "0원" if discounted <= 0 else format_price(discounted)

    def get_selected_card_note():
        card_name = st.session_state.get("flyer_card_name", "")
        spend = st.session_state.get("flyer_card_spend", "")
        discount_amt = int(st.session_state.get("flyer_card_discount_amt", 17000) or 17000)
        if card_name and spend:
            return f"· {card_name} {spend} 사용 시 월 {format_price(discount_amt)} 할인"
        return f"· 제휴카드 할인 적용 시 월 {format_price(discount_amt)} 할인"

    def card_image_filename(card_name: str):
        name = str(card_name)
        if "우리" in name:
            return "woori_card.png"
        if "신한" in name:
            return "shinhan_card.png"
        if "하나" in name:
            return "hana_card.png"
        if "롯데" in name:
            return "lotte_card.png"
        return ""

    def load_local_asset_image(path_or_name, size=None):
        """
        CI/카드 등 로컬 이미지 자산을 불러옵니다.
        - Path 객체를 넘기면 해당 경로 우선
        - 파일명만 넘기면 assets/ci, assets/cards, assets, 앱 폴더 순으로 검색
        """
        candidates = []

        try:
            p = Path(path_or_name)
            if p.is_absolute():
                candidates.append(p)
            else:
                candidates += [
                    BASE_DIR / p,
                    CI_DIR / p.name,
                    CARD_DIR / p.name,
                    ASSETS_DIR / p.name,
                    BASE_DIR / "images" / p.name,
                    BASE_DIR / "data" / p.name,
                ]
        except Exception:
            pass

        for fp in candidates:
            try:
                if fp and fp.exists():
                    asset = Image.open(fp).convert("RGBA")
                    if size:
                        asset.thumbnail(size, Image.LANCZOS)
                    return asset
            except Exception:
                continue
        return None

    def resize_by_width(src_img, target_w):
        if src_img is None:
            return None
        w, h = src_img.size
        if w <= 0:
            return src_img
        target_h = max(1, int(h * target_w / w))
        return src_img.resize((target_w, target_h), Image.LANCZOS)

    def make_light_ci_visible(src_img, replace=(64, 64, 64)):
        """
        흰색 계열 CI가 흰 배경에서 안 보이는 문제를 보정합니다.
        밝은 픽셀만 진한 회색으로 바꾸고, 붉은 로고 색상은 유지합니다.
        """
        if src_img is None:
            return None
        out = src_img.copy().convert("RGBA")
        px = out.load()
        for y in range(out.height):
            for x in range(out.width):
                r, g, b, a = px[x, y]
                if a > 20 and r > 210 and g > 210 and b > 210:
                    px[x, y] = (replace[0], replace[1], replace[2], a)
        return out

    def load_local_card_image(filename_or_card_name, size=(120, 74)):
        """
        카드 이미지를 assets/cards 폴더에서 불러옵니다.
        filename_or_card_name에는 '우리', '신한', '하나', '롯데' 또는 파일명을 넣을 수 있습니다.
        """
        name = str(filename_or_card_name)

        path = None
        for key, mapped_path in CARD_IMAGE_MAP.items():
            if key in name:
                path = mapped_path
                break

        if path is None:
            path = CARD_DIR / name

        card_img = load_local_asset_image(path, size=size)

        if card_img is None:
            card_img = load_local_asset_image(name, size=size)

        return card_img

    def load_korean_font(size=28, bold=False):
        candidates = [
            "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf" if bold else "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "C:/Windows/Fonts/malgunbd.ttf" if bold else "C:/Windows/Fonts/malgun.ttf",
            "C:/Windows/Fonts/NanumGothicBold.ttf" if bold else "C:/Windows/Fonts/NanumGothic.ttf",
        ]
        for fp in candidates:
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
        return ImageFont.load_default()

    def draw_center_text(draw, box, text, font, fill):
        x1, y1, x2, y2 = box
        bbox = draw.textbbox((0, 0), text, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text((x1 + (x2 - x1 - tw) / 2, y1 + (y2 - y1 - th) / 2), text, font=font, fill=fill)

    def wrap_text_by_width(draw, text, font, max_width, max_lines=2):
        text = str(text)
        words = re.split(r"(\s+)", text)
        lines, current = [], ""
        for w in words:
            test = current + w
            bbox = draw.textbbox((0, 0), test, font=font)
            if bbox[2] - bbox[0] <= max_width:
                current = test
            else:
                if current.strip():
                    lines.append(current.strip())
                current = w.strip()
                if len(lines) >= max_lines:
                    break
        if current.strip() and len(lines) < max_lines:
            lines.append(current.strip())

        if len(lines) > max_lines:
            lines = lines[:max_lines]

        if len(lines) == max_lines:
            while lines[-1] and draw.textbbox((0, 0), lines[-1] + "...", font=font)[2] > max_width:
                lines[-1] = lines[-1][:-1]
            lines[-1] = lines[-1] + "..."
        return lines

    def fetch_product_image_for_png(model, name, max_size=(210, 170)):
        try:
            img_url = extract_image_url(model, name) if model else ""
            if not img_url or requests is None:
                return None
            r = requests.get(img_url, timeout=7, headers={"User-Agent": "Mozilla/5.0"})
            r.raise_for_status()
            img = Image.open(BytesIO(r.content)).convert("RGBA")
            img.thumbnail(max_size, Image.LANCZOS)
            return img
        except Exception:
            return None

    def build_flyer_png_bytes(selected_df, title, subtitle):
        """
        저장용 PNG 전단 v42.
        글자 겹침 방지:
        - 카드 세로 높이 확대
        - 이미지/상품명/모델명/가격/카드할인가 영역 완전 분리
        - 상품명 2줄 고정 + 말줄임
        - 카드할인가 영역 하단 고정
        """
        W, H = 1440, 2180
        bg = (255, 255, 255, 255)
        lg = (195, 0, 62, 255)
        lg_dark = (165, 0, 52, 255)
        soft = (255, 241, 246, 255)
        soft2 = (255, 248, 251, 255)
        line = (242, 183, 203, 255)
        dark = (17, 24, 39, 255)
        gray = (100, 116, 139, 255)
        light_line = (230, 232, 238, 255)

        img = Image.new("RGBA", (W, H), bg)
        draw = ImageDraw.Draw(img)

        f_logo = load_korean_font(42, True)
        f_header = load_korean_font(24, True)
        f_title = load_korean_font(54, True)
        f_sub = load_korean_font(25, True)
        f_card_title = load_korean_font(18, True)
        f_model = load_korean_font(14, False)
        f_label = load_korean_font(16, True)
        f_price = load_korean_font(30, True)
        f_sale_label = load_korean_font(16, True)
        f_sale = load_korean_font(34, True)
        f_tag = load_korean_font(15, True)
        f_small = load_korean_font(18, False)
        f_rank = load_korean_font(20, True)
        f_note = load_korean_font(21, False)

        def safe_text(text):
            return str(text).replace("\n", " ").replace("\r", " ").strip()

        def ellipsis_to_width(text, font, max_width):
            text = safe_text(text)
            if draw.textbbox((0, 0), text, font=font)[2] <= max_width:
                return text
            while text and draw.textbbox((0, 0), text + "...", font=font)[2] > max_width:
                text = text[:-1]
            return text + "..." if text else ""

        def wrap_two_lines(text, font, max_width):
            text = safe_text(text)
            words = re.split(r"(\s+|_|/)", text)
            lines = []
            cur = ""
            for w in words:
                trial = cur + w
                if draw.textbbox((0, 0), trial, font=font)[2] <= max_width:
                    cur = trial
                else:
                    if cur.strip():
                        lines.append(cur.strip())
                    cur = w.strip()
                    if len(lines) == 1:
                        continue
                    if len(lines) >= 2:
                        break
            if cur.strip() and len(lines) < 2:
                lines.append(cur.strip())
            if not lines:
                lines = [ellipsis_to_width(text, font, max_width)]
            if len(lines) > 2:
                lines = lines[:2]
            if len(lines) == 2:
                lines[1] = ellipsis_to_width(lines[1], font, max_width)
            return lines[:2]

        def draw_center_text_safe(box, text, font, fill):
            x1, y1, x2, y2 = box
            text = ellipsis_to_width(text, font, max(10, x2-x1-8))
            bbox = draw.textbbox((0, 0), text, font=font)
            tw, th = bbox[2]-bbox[0], bbox[3]-bbox[1]
            draw.text((x1 + (x2-x1-tw)/2, y1 + (y2-y1-th)/2), text, font=font, fill=fill)

        def draw_lines_center(lines, x1, y, x2, line_h, font, fill):
            for line in lines:
                draw_center_text_safe((x1, y, x2, y + line_h), line, font, fill)
                y += line_h
            return y

        def draw_icon_circle(cx, cy, icon_type):
            # 이모지 폰트 미지원 환경에서도 깨지지 않도록 직접 그리는 아이콘
            draw.ellipse((cx-23, cy-23, cx+23, cy+23), fill=soft, outline=(245, 205, 218, 255), width=2)

            if icon_type == "truck":
                draw.rectangle((cx-14, cy-5, cx+4, cy+7), outline=lg, width=3)
                draw.rectangle((cx+4, cy-1, cx+14, cy+7), outline=lg, width=3)
                draw.ellipse((cx-11, cy+6, cx-5, cy+12), fill=lg)
                draw.ellipse((cx+7, cy+6, cx+13, cy+12), fill=lg)
            elif icon_type == "shield":
                pts = [(cx, cy-15), (cx+13, cy-9), (cx+10, cy+8), (cx, cy+16), (cx-10, cy+8), (cx-13, cy-9)]
                draw.polygon(pts, outline=lg, fill=None)
                draw.line((cx-6, cy, cx-1, cy+6, cx+8, cy-7), fill=lg, width=3)
            elif icon_type == "card":
                draw.rounded_rectangle((cx-15, cy-10, cx+15, cy+10), radius=3, outline=lg, width=3)
                draw.line((cx-12, cy-2, cx+12, cy-2), fill=lg, width=2)
                draw.rectangle((cx-10, cy+4, cx-2, cy+7), fill=lg)
            elif icon_type == "headset":
                draw.arc((cx-15, cy-14, cx+15, cy+16), 200, 340, fill=lg, width=3)
                draw.rectangle((cx-16, cy, cx-10, cy+10), outline=lg, width=3)
                draw.rectangle((cx+10, cy, cx+16, cy+10), outline=lg, width=3)
                draw.line((cx+12, cy+10, cx+4, cy+16), fill=lg, width=3)
            else:
                draw.ellipse((cx-6, cy-6, cx+6, cy+6), fill=lg)

        # Outer
        draw.rounded_rectangle((18, 18, W - 18, H - 18), radius=30, outline=lg, width=4, fill=bg)

        # Header - 공식 CI 우선 적용
        lg_ci_img = load_local_asset_image(LG_CI_PATH)
        hello_ci_img = load_local_asset_image(HELLO_RENTAL_CI_PATH)

        if lg_ci_img:
            # LG HelloVision CI가 흰색 글자일 경우 흰 배경에서 보이도록 보정
            lg_ci_img = make_light_ci_visible(lg_ci_img)
            lg_ci_img = resize_by_width(lg_ci_img, 330)
            img.alpha_composite(lg_ci_img, (64, 58))
        else:
            draw.ellipse((64, 60, 124, 120), fill=lg)
            draw.text((82, 75), "LG", font=f_header, fill=(255, 255, 255, 255))
            draw.text((142, 70), "LG HelloVision", font=f_logo, fill=(64, 64, 64, 255))

        if hello_ci_img:
            hello_ci_img = resize_by_width(hello_ci_img, 260)
            img.alpha_composite(hello_ci_img, (W - 330, 62))
        else:
            draw.text((W - 260, 76), "HELLO RENTAL", font=f_header, fill=dark)

        # Hero panel
        hero = (60, 150, W - 60, 430)
        draw.rounded_rectangle(hero, radius=24, outline=light_line, width=2, fill=(255, 255, 255, 255))
        draw_center_text_safe((hero[0], hero[1] + 38, hero[2], hero[1] + 110), safe_text(title), f_title, lg)
        draw_center_text_safe((hero[0], hero[1] + 108, hero[2], hero[1] + 150), safe_text(subtitle), f_sub, dark)

        # Benefits
        benefits = [("truck", "전국 무료배송 & 설치"), ("shield", "정품 · 공식 보증"), ("card", "카드사 제휴 할인"), ("headset", "전문 상담 지원")]
        bx0, by0, bw, bh = 92, 342, 314, 62
        for i, (icon, text) in enumerate(benefits):
            x = bx0 + i * bw
            draw_icon_circle(x + 38, by0 + 31, icon)
            draw.text((x + 76, by0 + 20), text, font=load_korean_font(18, True), fill=lg_dark)
            if i < 3:
                draw.line((x + bw - 18, by0 + 8, x + bw - 18, by0 + bh - 8), fill=(236, 220, 227, 255), width=2)

        # Cards
        card_w, card_h = 310, 520
        gap_x, gap_y = 28, 28
        start_x, start_y = 60, 465
        data = selected_df.head(8).reset_index(drop=True)

        for i in range(8):
            r = i // 4
            c = i % 4
            x = start_x + c * (card_w + gap_x)
            y = start_y + r * (card_h + gap_y)

            draw.rounded_rectangle((x, y, x + card_w, y + card_h), radius=18, outline=line, width=2, fill=(255, 255, 255, 255))
            draw.rounded_rectangle((x + 18, y + 18, x + 64, y + 58), radius=8, fill=lg)
            draw_center_text_safe((x + 18, y + 18, x + 64, y + 58), f"{i+1:02d}", f_rank, (255, 255, 255, 255))

            if i < len(data):
                row = data.iloc[i]
                model = safe_text(row.get("모델코드", ""))
                name = safe_text(row.get("상품명", ""))
                brand = safe_text(row.get("브랜드", ""))
                tag = safe_text(row.get("태그", ""))
                term, price = get_best_price(row)
                sale = discount_17000(price)

                # 약정 개월수 배지: 카드 우측 상단 표시
                term_badge = str(term).replace("개월", "개월")
                draw.rounded_rectangle((x + card_w - 82, y + 20, x + card_w - 18, y + 50), radius=9, fill=soft, outline=line, width=1)
                draw_center_text_safe((x + card_w - 82, y + 20, x + card_w - 18, y + 50), term_badge, load_korean_font(15, True), lg)

                # fixed zones inside card
                image_zone = (x + 18, y + 64, x + card_w - 18, y + 222)
                badge_zone_y = y + 238
                name_zone = (x + 22, y + 280, x + card_w - 22, y + 336)
                model_zone = (x + 22, y + 342, x + card_w - 22, y + 363)
                label_zone = (x, y + 368, x + card_w, y + 390)
                price_zone = (x, y + 392, x + card_w, y + 430)
                sale_box = (x + 22, y + 438, x + card_w - 22, y + 506)

                pimg = fetch_product_image_for_png(model, name, (245, 150))
                if pimg:
                    img_x = image_zone[0] + ((image_zone[2]-image_zone[0]) - pimg.width) // 2
                    img_y = image_zone[1] + ((image_zone[3]-image_zone[1]) - pimg.height) // 2
                    img.alpha_composite(pimg, (img_x, img_y))
                else:
                    draw_center_text_safe(image_zone, "이미지 없음", f_small, (190, 200, 210, 255))

                # badges
                draw.rounded_rectangle((x + 54, badge_zone_y, x + 120, badge_zone_y + 30), radius=14, fill=soft)
                draw_center_text_safe((x + 54, badge_zone_y, x + 120, badge_zone_y + 30), brand[:8] if brand else "렌탈", f_tag, lg)
                draw.rounded_rectangle((x + 132, badge_zone_y, x + 238, badge_zone_y + 30), radius=14, fill=soft)
                draw_center_text_safe((x + 132, badge_zone_y, x + 238, badge_zone_y + 30), tag[:10] if tag else "추천", f_tag, lg)

                # name: strictly 2 lines
                name_lines = wrap_two_lines(name, f_card_title, card_w - 50)
                if len(name_lines) == 1:
                    draw_center_text_safe((name_zone[0], name_zone[1]+12, name_zone[2], name_zone[1]+36), name_lines[0], f_card_title, dark)
                else:
                    draw_lines_center(name_lines, name_zone[0], name_zone[1] + 2, name_zone[2], 27, f_card_title, dark)

                model_short = model[:24] + ("..." if len(model) > 24 else "")
                draw_center_text_safe(model_zone, f"({model_short})", f_model, gray)
                draw_center_text_safe(label_zone, "월 렌탈료", f_label, gray)
                draw_center_text_safe(price_zone, price, f_price, dark)

                # sale: no overlap, bigger but fixed box
                draw.rounded_rectangle(sale_box, radius=11, fill=soft2)
                draw_center_text_safe((sale_box[0], sale_box[1] + 6, sale_box[2], sale_box[1] + 27), "카드할인 시 월", f_sale_label, lg)
                draw_center_text_safe((sale_box[0], sale_box[1] + 28, sale_box[2], sale_box[3] - 3), sale, f_sale, lg)

        # Footer consultation
        footer_y = start_y + 2 * card_h + gap_y + 34
        footer = (60, footer_y, W - 60, footer_y + 250)
        draw.rounded_rectangle(footer, radius=20, outline=light_line, width=2, fill=(255, 255, 255, 255))

        # Footer consultation / card benefit area
        show_phone = bool(st.session_state.get("flyer_show_phone", True))
        flyer_phone = str(st.session_state.get("flyer_phone", CENTER_PHONE)).strip() or CENTER_PHONE
        selected_card_name = str(st.session_state.get("flyer_card_name", "")).strip()
        selected_spend = str(st.session_state.get("flyer_card_spend", "")).strip()
        selected_discount = int(st.session_state.get("flyer_card_discount_amt", 17000) or 17000)

        # 하단 영역을 넉넉하게 확보하여 카드 이미지/할인정보 겹침 방지
        footer_h = 430 if show_phone else 430
        footer = (60, footer_y, W - 60, footer_y + footer_h)
        draw.rounded_rectangle(footer, radius=20, outline=light_line, width=2, fill=(255, 255, 255, 255))

        if show_phone:
            # 좌측 상담 영역
            draw.text((98, footer_y + 88), "☎", font=load_korean_font(54, True), fill=dark)
            draw.text((158, footer_y + 76), "문의하시면 친절히 상담드립니다.", font=load_korean_font(22, True), fill=dark)
            draw.text((158, footer_y + 116), "LG 헬로비전 렌탈 전문 상담", font=load_korean_font(21, True), fill=dark)
            draw.text((158, footer_y + 176), flyer_phone, font=load_korean_font(44, True), fill=lg)
            draw.text((158, footer_y + 232), "평일 09:00 ~ 18:00", font=load_korean_font(20, False), fill=gray)

            # 세로 구분선 제거
            card_box = (660, footer_y + 38, W - 92, footer_y + 392)
            img_size = (112, 70)
            font_card = load_korean_font(14, True)
            font_benefit = load_korean_font(11, True)
        else:
            # 전화번호 미표시: 제휴카드 안내를 하단 전체 폭으로 확장
            card_box = (96, footer_y + 36, W - 96, footer_y + 385)
            img_size = (128, 78)
            font_card = load_korean_font(16, True)
            font_benefit = load_korean_font(13, True)

        # 제휴카드 안내 영역
        cbx1, cby1, cbx2, cby2 = card_box
        draw.rounded_rectangle(card_box, radius=16, outline=line, width=2, fill=(255, 248, 251, 255))
        draw.text((cbx1 + 24, cby1 + 20), "제휴카드 안내", font=load_korean_font(22, True), fill=dark)
        draw.text((cbx1 + 24, cby1 + 54), "제휴카드 신청은 상담사에게 요청해 주세요.", font=load_korean_font(18, True), fill=gray)

        card_display_names = [
            ("우리카드", "우리", "woori_card.png"),
            ("신한카드", "신한", "shinhan_card.png"),
            ("하나카드", "하나", "hana_card.png"),
            ("롯데카드", "롯데", "lotte_card.png"),
        ]

        card_area_x1 = cbx1 + 24
        card_area_y1 = cby1 + 98
        item_w = max(118, int((cbx2 - cbx1 - 48) / 4))

        for i, (label, key_word, fname) in enumerate(card_display_names):
            ix = card_area_x1 + i * item_w
            center_x = ix + item_w / 2

            ci = load_local_card_image(key_word, img_size)
            if ci:
                img_x = int(center_x - ci.width / 2)
                img_y = int(card_area_y1)
                img.alpha_composite(ci, (img_x, img_y))
            else:
                draw.rounded_rectangle(
                    (int(center_x - img_size[0] / 2), card_area_y1, int(center_x + img_size[0] / 2), card_area_y1 + img_size[1]),
                    radius=8,
                    fill=(236, 241, 245, 255),
                    outline=(210, 218, 226, 255),
                    width=1,
                )
                draw_center_text_safe(
                    (int(center_x - img_size[0] / 2), card_area_y1, int(center_x + img_size[0] / 2), card_area_y1 + img_size[1]),
                    label,
                    font_card,
                    gray,
                )

            # 카드명
            label_y = card_area_y1 + img_size[1] + 12
            draw_center_text_safe(
                (ix, label_y, ix + item_w, label_y + 24),
                label,
                font_card,
                dark,
            )

            # 해당 카드 할인구간 표시
            benefit_lines = []
            try:
                if not card_discount_df.empty:
                    temp = card_discount_df[card_discount_df["카드명"].astype(str).str.contains(key_word, na=False)].copy()
                    temp = temp.sort_values("사용금액")
                    for _, br in temp.head(3).iterrows():
                        benefit_lines.append(f"{br.get('사용금액표시', '')} {br.get('할인금액표시', '')}")
            except Exception:
                benefit_lines = []

            if not benefit_lines:
                benefit_lines = ["혜택 정보 없음"]

            by = label_y + 34
            for line_text in benefit_lines[:3]:
                draw_center_text_safe(
                    (ix + 4, by, ix + item_w - 4, by + 19),
                    line_text,
                    font_benefit,
                    lg_dark if "없음" not in line_text else gray,
                )
                by += 21

        # 유의문구는 카드박스 하단 안쪽에 고정
        draw.text(
            (cbx1 + 26, cby2 - 22),
            "※ 상기 이미지는 이해를 돕기 위한 예시이며, 실제 제공과 다를 수 있습니다.",
            font=load_korean_font(16, False),
            fill=gray,
        )

        final_note_y = footer_y + (450 if bool(st.session_state.get("flyer_show_phone", True)) else 445)
        draw_center_text_safe((60, final_note_y, W - 60, final_note_y + 42), "LG헬로비전 공식 렌탈 상담 안내", load_korean_font(22, True), gray)

        out = BytesIO()
        img.convert("RGB").save(out, format="PNG", optimize=True)
        return out.getvalue()


    def make_flyer_item_id(row, idx):
        rank = str(row.get("순위", idx + 1)).strip()
        model = str(row.get("모델코드", "")).strip()
        name = str(row.get("상품명", "")).strip()
        return f"{rank}|{model}|{name}"

    def toggle_flyer_item(item_id, checked):
        selected = list(st.session_state.flyer_selected_items)

        if checked and item_id not in selected:
            if len(selected) < 8:
                selected.append(item_id)
            else:
                st.toast("전단에는 최대 8개 상품까지만 선택할 수 있습니다.", icon="⚠️")
                return False

        if not checked and item_id in selected:
            selected.remove(item_id)

        st.session_state.flyer_selected_items = selected
        return True

    def flyer_price_value(row):
        """정렬용 가격: 48개월 우선, 없으면 36/60 중 가능한 가격"""
        for term in ["48개월", "36개월", "60개월"]:
            value = to_int_price(row.get(term, 0))
            if value > 0:
                return value
        return 999999999

    def brand_sort_rank(brand):
        brand = str(brand).upper()
        if "LG" in brand or "엘지" in brand:
            return 0
        if "삼성" in brand or "SAMSUNG" in brand:
            return 1
        return 2

    def category_group(prod_type, product_name):
        text = f"{prod_type} {product_name}"
        groups = {
            "생활가전": ["안마", "공기청정", "청소", "세탁", "건조", "의류", "스타일러", "제습", "펫", "비데"],
            "주방가전": ["냉장", "김치", "정수", "음식물", "밥솥", "식기", "인덕션", "전자레인지", "오븐", "커피"],
            "TV/영상": ["TV", "티비", "텔레비전", "모니터", "스탠바이미", "영상"],
            "계절가전": ["에어컨", "선풍", "온수", "전기요", "매트", "난방", "히터", "제습"],
        }
        for group, words in groups.items():
            if any(w.lower() in text.lower() for w in words):
                return group
        return "기타"

    def build_price_flyer_source(price_df):
        if price_df is None or price_df.empty:
            return pd.DataFrame()

        rows = []
        for idx, row in price_df.reset_index(drop=True).iterrows():
            model = str(row.get("모델코드", "")).strip()
            if not model:
                continue

            product_name = str(row.get("상품명", model)).strip()
            brand = str(row.get("제조사", "")).strip()
            prod_type = str(row.get("품목", "")).strip()

            rows.append({
                "순위": "",
                "모델코드": model,
                "브랜드": brand if brand else "-",
                "상품명": product_name,
                "가격경로": f"{get_first(row, ['경로'], '-')} / {get_first(row, ['가격구분'], '-')}",
                "36개월": format_price(row.get("36개월", 0)),
                "48개월": format_price(row.get("48개월", 0)),
                "60개월": format_price(row.get("60개월", 0)),
                "태그": prod_type,
                "품목": prod_type,
                "__brand_rank": brand_sort_rank(brand),
                "__price_rank": flyer_price_value(row),
                "__category": category_group(prod_type, product_name),
            })

        df = pd.DataFrame(rows)
        if df.empty:
            return df

        df["__item_id"] = [
            make_flyer_item_id(row, idx) for idx, row in df.reset_index(drop=True).iterrows()
        ]

        # 같은 모델/상품/가격경로 중복 정리
        df = df.drop_duplicates(subset=["모델코드", "상품명", "가격경로"], keep="first")
        return df

    # 전단 상품 소스 구성
    if best_df.empty:
        best_source_df = pd.DataFrame()
    else:
        best_source_df = enrich_best_with_price_data(best_df, price_df).copy()
        best_source_df = best_source_df.reset_index(drop=True)
        best_source_df["품목"] = best_source_df.get("태그", "")
        best_source_df["__brand_rank"] = best_source_df["브랜드"].map(brand_sort_rank)
        best_source_df["__price_rank"] = best_source_df.apply(flyer_price_value, axis=1)
        best_source_df["__category"] = best_source_df.apply(lambda r: category_group(r.get("품목", ""), r.get("상품명", "")), axis=1)
        best_source_df["__item_id"] = [
            make_flyer_item_id(row, idx) for idx, row in best_source_df.iterrows()
        ]

    price_source_df = build_price_flyer_source(price_df)

    if best_source_df.empty and price_source_df.empty:
        flyer_source_df = pd.DataFrame()
    else:
        flyer_source_df = pd.concat([best_source_df, price_source_df], ignore_index=True)
        flyer_source_df = flyer_source_df.drop_duplicates(subset=["__item_id"], keep="first")

    if "flyer_category" not in st.session_state:
        st.session_state.flyer_category = "베스트 20"

    # 최초 실행 시 베스트 상품 상위 8개를 기본 전단으로 표시
    if (
        not st.session_state.get("flyer_default_loaded", False)
        and len(st.session_state.get("flyer_selected_items", [])) == 0
        and not best_source_df.empty
    ):
        st.session_state.flyer_selected_items = best_source_df["__item_id"].head(8).astype(str).tolist()
        st.session_state.flyer_default_loaded = True

    flyer_left, flyer_right = st.columns([1.05, 1], gap="large")

    # =========================
    # 왼쪽: 전단 미리보기 + 복사/저장
    # =========================
    with flyer_left:
        st.markdown('<div style="font-size:16px;font-weight:900;margin-bottom:8px;">미리보기 <span style="color:#64748b;font-size:12px;">(고객 화면)</span></div>', unsafe_allow_html=True)

        preview_title = st.text_input("전단 제목", value="5월 인기 렌탈 추천상품", key="flyer_title")
        preview_subtitle = st.text_input("전단 부제", value="고객님께 딱 맞는 상품만 모았습니다", key="flyer_subtitle")

        st.markdown(
            """
<style>
.flyer-term-select [data-testid="stRadio"] > div {
    display: grid !important;
    grid-template-columns: repeat(3, 1fr) !important;
    gap: 8px !important;
}
.flyer-term-select [data-testid="stRadio"] label {
    border: 1px solid #f0b7ca !important;
    border-radius: 10px !important;
    background: #ffffff !important;
    padding: 9px 8px !important;
    justify-content: center !important;
    text-align: center !important;
    min-height: 42px !important;
}
.flyer-term-select [data-testid="stRadio"] label:has(input:checked) {
    background: linear-gradient(180deg,#d1004a,#a50034) !important;
    border: none !important;
}
.flyer-term-select [data-testid="stRadio"] label p {
    font-weight: 900 !important;
    color: #a50034 !important;
}
.flyer-term-select [data-testid="stRadio"] label:has(input:checked) p {
    color: #ffffff !important;
}
</style>
<div class="flyer-term-select">
""",
            unsafe_allow_html=True,
        )
        st.radio(
            "전단 표시 약정",
            ["36개월", "48개월", "60개월"],
            index=["36개월", "48개월", "60개월"].index(st.session_state.flyer_term),
            horizontal=True,
            key="flyer_term",
        )
        # 할인카드 선택 영역
        st.markdown(
            """
<style>
.card-discount-box {
    border:1px solid #f0b7ca;
    border-radius:14px;
    padding:12px 14px;
    margin:10px 0 14px 0;
    background:#fff8fb;
}
.card-discount-title {
    font-size:14px;
    font-weight:1000;
    color:#111827;
    margin-bottom:8px;
}
.card-discount-desc {
    font-size:12px;
    font-weight:800;
    color:#64748b;
    margin-top:6px;
    line-height:1.5;
}
</style>
""",
            unsafe_allow_html=True,
        )

        if not card_discount_df.empty:
            card_options = []
            for _, c_row in card_discount_df.iterrows():
                card_name = str(c_row.get("카드명", "")).strip()
                spend = str(c_row.get("사용금액표시", "")).strip()
                discount_text = str(c_row.get("할인금액표시", "")).strip()
                discount_amt = to_int_price(c_row.get("할인금액", 0))
                label = f"{card_name} / {spend} / {discount_text}"
                card_options.append((label, card_name, spend, discount_amt, str(c_row.get("비고", "")).strip()))

            current_label = None
            for label, card_name, spend, discount_amt, note in card_options:
                if (
                    card_name == st.session_state.get("flyer_card_name", "")
                    and spend == st.session_state.get("flyer_card_spend", "")
                    and discount_amt == int(st.session_state.get("flyer_card_discount_amt", 17000) or 17000)
                ):
                    current_label = label
                    break
            if current_label is None and card_options:
                current_label, first_card, first_spend, first_discount, first_note = card_options[0]
                if not st.session_state.get("flyer_card_name"):
                    st.session_state.flyer_card_name = first_card
                    st.session_state.flyer_card_spend = first_spend
                    st.session_state.flyer_card_discount_amt = first_discount

            st.markdown('<div class="card-discount-box"><div class="card-discount-title">할인카드 선택</div>', unsafe_allow_html=True)
            selected_card_label = st.selectbox(
                "전단에 적용할 할인카드",
                [x[0] for x in card_options],
                index=[x[0] for x in card_options].index(current_label) if current_label in [x[0] for x in card_options] else 0,
                label_visibility="collapsed",
                key="flyer_card_discount_select",
            )
            selected_tuple = next((x for x in card_options if x[0] == selected_card_label), None)
            if selected_tuple:
                _, card_name, spend, discount_amt, note = selected_tuple
                st.session_state.flyer_card_name = card_name
                st.session_state.flyer_card_spend = spend
                st.session_state.flyer_card_discount_amt = discount_amt
                st.markdown(
                    f'<div class="card-discount-desc">선택 적용: <b>{card_name}</b> · {spend} 사용 시 <b>{format_price(discount_amt)}</b> 할인'
                    + (f'<br>{note}' if note else '')
                    + '</div></div>',
                    unsafe_allow_html=True,
                )
        else:
            st.markdown(
                '<div class="card-discount-box"><div class="card-discount-title">할인카드 선택</div>'
                '<div class="card-discount-desc">아직 저장된 할인카드가 없습니다. 가격표 붙여넣기 메뉴에서 할인카드 할인율을 먼저 저장해 주세요.<br>'
                '현재는 기본 17,000원 할인이 전단에 적용됩니다.</div></div>',
                unsafe_allow_html=True,
            )

        # 상담 전화번호 표시 설정
        st.markdown(
            """
<style>
.phone-control-box {
    border:1px solid #e6e8ee;
    border-radius:14px;
    padding:12px 14px;
    margin:10px 0 14px 0;
    background:#ffffff;
}
.phone-control-title {
    font-size:14px;
    font-weight:1000;
    color:#111827;
    margin-bottom:8px;
}
</style>
""",
            unsafe_allow_html=True,
        )
        st.markdown('<div class="phone-control-box"><div class="phone-control-title">상담 전화번호 설정</div>', unsafe_allow_html=True)
        p1, p2, p3 = st.columns([0.62, 1.15, 0.55], gap="small")
        with p1:
            st.checkbox("전화번호 표시", key="flyer_show_phone")
        with p2:
            st.text_input(
                "전화번호 직접 입력",
                key="flyer_phone",
                placeholder="예: 1855-1020",
                help="전단 하단 상담 영역에 표시될 전화번호입니다.",
            )
        st.markdown(
            '<div class="phone-control-guide">체크 해제 시 전화번호 영역은 삭제되고, 제휴카드 안내가 하단 전체 폭으로 정리됩니다.</div></div>',
            unsafe_allow_html=True,
        )

        selected_ids = st.session_state.flyer_selected_items[:8]
        selected_df = flyer_source_df[flyer_source_df["__item_id"].isin(selected_ids)].copy() if not flyer_source_df.empty else pd.DataFrame()

        # 선택 순서 유지
        if not selected_df.empty:
            selected_df["__order"] = selected_df["__item_id"].map({m: i for i, m in enumerate(selected_ids)})
            selected_df = selected_df.sort_values("__order").drop(columns=["__order"])

        # 출력 PNG와 동일한 이미지를 미리보기로 표시
        png_bytes = build_flyer_png_bytes(selected_df, preview_title, preview_subtitle)
        st.image(png_bytes, use_container_width=True)

        img_btn1, img_btn2 = st.columns(2)
        with img_btn1:
            st.download_button(
                "이미지 저장 (PNG)",
                data=png_bytes,
                file_name="lg_hello_rental_flyer.png",
                mime="image/png",
                use_container_width=True,
            )
        with img_btn2:
            st.button("전단 새로고침", use_container_width=True)

        st.markdown('<div class="right-card" style="margin-top:12px;">', unsafe_allow_html=True)
        st.markdown('<div class="right-title">고객 전달 문구</div>', unsafe_allow_html=True)
        flyer_msg = f"""고객님 상담 드린 상품 링크와 함께 판매중인 우수 상품을 일부 포함해서 공유드립니다.

*링크: https://rental.lghellovision.net/flyer/sample
"""
        st.text_area("문구", value=flyer_msg, height=90, label_visibility="collapsed")
        copy_flyer_html = f"""
<button onclick="navigator.clipboard.writeText({json.dumps(flyer_msg, ensure_ascii=False)})"
style="width:100%;height:46px;border:1px solid #e01958;border-radius:10px;background:#fff;color:#a50034;font-weight:900;cursor:pointer;">
문구 + 링크 복사
</button>
"""
        components.html(copy_flyer_html, height=58, scrolling=False)
        st.markdown('</div>', unsafe_allow_html=True)

    # =========================
    # 오른쪽: 상품 검색 / 체크박스 선택
    # =========================
    with flyer_right:
        st.markdown('<div class="card-title">1. 상품 검색</div>', unsafe_allow_html=True)

        # 카테고리 버튼 클릭 후에는 이전 검색어를 비우고 해당 카테고리 결과를 보여줌
        if st.session_state.get("flyer_clear_search", False):
            st.session_state.flyer_search_q = ""
            st.session_state.flyer_clear_search = False

        search_col, btn_col = st.columns([4, 0.8])
        with search_col:
            q = st.text_input(
                "검색어",
                value="",
                placeholder="모델명 또는 상품명을 입력하세요. 예: 에어컨, S10 MaxV Ultra",
                label_visibility="collapsed",
                key="flyer_search_q",
            )
        with btn_col:
            st.button("검색", type="primary", use_container_width=True)

        category_cols = st.columns(6)
        categories = ["베스트 20", "생활가전", "주방가전", "TV/영상", "계절가전", "기타"]
        for c, cat in zip(category_cols, categories):
            btn_type = "primary" if st.session_state.flyer_category == cat else "secondary"
            if c.button(cat, use_container_width=True, key=f"flyer_cat_{cat}", type=btn_type):
                st.session_state.flyer_category = cat
                st.session_state.flyer_clear_search = True
                st.rerun()

        title_col, count_col, clear_col = st.columns([1.3, 0.7, 0.65])
        with title_col:
            st.markdown(
                '<div style="font-size:18px;font-weight:1000;margin-top:16px;margin-bottom:8px;">2. 상품 선택</div>',
                unsafe_allow_html=True,
            )
        with count_col:
            st.markdown(
                f'<div style="font-size:14px;font-weight:900;color:#a50034;text-align:right;margin-top:20px;">선택한 상품 {len(st.session_state.flyer_selected_items)} / 8</div>',
                unsafe_allow_html=True,
            )
        with clear_col:
            if st.button("선택 해제", use_container_width=True, key="flyer_clear_selected_btn"):
                st.session_state.flyer_selected_items = []
                st.session_state.flyer_default_loaded = True
                st.session_state.flyer_checkbox_version = st.session_state.get("flyer_checkbox_version", 0) + 1
                st.rerun()

        if len(st.session_state.flyer_selected_items) >= 8:
            st.info("최대 8개까지 선택되었습니다. 다른 상품을 넣으려면 먼저 기존 선택을 해제해 주세요.")

        if flyer_source_df.empty:
            st.info("상품 데이터가 없습니다. 먼저 베스트 상품 또는 가격표를 저장해 주세요.")
        else:
            selected_category = st.session_state.flyer_category
            q_text = q.strip()

            # 검색어가 있으면 베스트/생활가전 등 현재 탭 조건과 무관하게 전체 상품에서 검색
            if q_text:
                filtered = price_source_df.copy() if not price_source_df.empty else flyer_source_df.copy()
                q_norm = q_text.lower()
                filtered = filtered[
                    filtered["상품명"].astype(str).str.lower().str.contains(q_norm, na=False)
                    | filtered["브랜드"].astype(str).str.lower().str.contains(q_norm, na=False)
                    | filtered["모델코드"].astype(str).str.lower().str.contains(q_norm, na=False)
                    | filtered.get("품목", pd.Series("", index=filtered.index)).astype(str).str.lower().str.contains(q_norm, na=False)
                ]
                if not filtered.empty:
                    sort_cols = [c for c in ["__brand_rank", "__price_rank", "상품명"] if c in filtered.columns]
                    if sort_cols:
                        filtered = filtered.sort_values(sort_cols, ascending=[True] * len(sort_cols))
            else:
                if selected_category == "베스트 20":
                    filtered = best_source_df.copy() if not best_source_df.empty else pd.DataFrame()
                    filtered = filtered.head(20)
                else:
                    filtered = price_source_df.copy() if not price_source_df.empty else pd.DataFrame()
                    if not filtered.empty:
                        filtered = filtered[filtered["__category"] == selected_category]
                        filtered = filtered.sort_values(["__brand_rank", "__price_rank", "상품명"], ascending=[True, True, True])

            if filtered.empty:
                if q_text:
                    st.info(f"'{q_text}' 검색 결과가 없습니다.")
                else:
                    st.info(f"'{selected_category}' 조건에 맞는 상품이 없습니다.")
            else:

                # 우측 리스트: 2칸 구조(선택+이미지 / 상품정보+가격)로 정리
                st.markdown(
                    """
<div style="display:grid;grid-template-columns:86px 1fr;gap:12px;font-size:12px;color:#64748b;font-weight:900;border-bottom:1px solid #e6e8ee;padding-bottom:8px;">
  <div>선택 / 이미지</div><div style="display:flex;justify-content:space-between;"><span>상품명 / 모델코드</span><span>월 렌탈료</span></div>
</div>
""",
                    unsafe_allow_html=True,
                )

                for idx, row in filtered.head(30).reset_index(drop=True).iterrows():
                    item_id = str(row.get("__item_id", make_flyer_item_id(row, idx)))
                    model = str(row.get("모델코드", "")).strip()
                    name = str(row.get("상품명", "")).strip()
                    term, price = get_best_price(row)
                    img_url = extract_image_url(model, name) if model else ""
                    checked = item_id in st.session_state.flyer_selected_items

                    row_left, row_info = st.columns([0.42, 2.35], gap="small")
                    with row_left:
                        left_check, left_img = st.columns([0.35, 0.65], gap="small")
                        with left_check:
                            new_checked = st.checkbox(
                                "선택",
                                value=checked,
                                key=f"flyer_select_{st.session_state.get('flyer_checkbox_version', 0)}_{idx}_{item_id}",
                                label_visibility="collapsed",
                            )
                            if new_checked != checked:
                                toggle_flyer_item(item_id, new_checked)
                        with left_img:
                            if img_url:
                                st.markdown(
                                    f'<img class="flyer-thumb-img" src="{img_url}">',
                                    unsafe_allow_html=True,
                                )
                            else:
                                st.markdown(
                                    '<div class="flyer-thumb-empty"></div>',
                                    unsafe_allow_html=True,
                                )

                    with row_info:
                        st.markdown(
                            f"""
<div class="flyer-row-info">
  <div>
    <div class="flyer-row-title">{name}</div>
    <div class="flyer-row-meta">{model if model else '-'} · {str(row.get('품목', row.get('__category', ''))).strip()}</div>
  </div>
  <div>
    <div class="flyer-row-price">{price}</div>
    <div class="flyer-row-term">{term}</div>
  </div>
</div>
""",
                            unsafe_allow_html=True,
                        )

                    st.markdown("<hr style='margin:5px 0;border-color:#eef2f7;'>", unsafe_allow_html=True)
        st.markdown(
            """
<div class="right-card" style="margin-top:16px;">
  <div class="right-title">선택 안내</div>
  <div style="font-size:13px;color:#64748b;font-weight:700;line-height:1.8;">
    · 체크한 순서대로 전단에 좌→우, 상→하 순서로 배치됩니다.<br>
    · 최대 8개까지 선택 가능합니다.<br>
    · 카드할인가는 선택한 제휴카드 할인금액을 기준으로 표시합니다.
  </div>
</div>
""",
            unsafe_allow_html=True,
        )

# =========================
# 기타 페이지
# =========================
else:
    st.markdown(f'<div class="page-title">{page}</div>', unsafe_allow_html=True)
    st.info("이 메뉴는 다음 단계에서 연결할 예정입니다.")
