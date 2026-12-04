import json
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from urllib.parse import urlparse

import pandas as pd
import streamlit as st

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
SYNC_META_PATH = os.path.join(DATA_DIR, "sync_status.json")


def read_csv_auto(path):
    for encoding in ("utf-8-sig", "cp949", "euc-kr"):
        try:
            return pd.read_csv(path, encoding=encoding)
        except UnicodeDecodeError:
            continue
    return pd.read_csv(path, encoding="utf-8", errors="replace")


def get_sync_status():
    try:
        with open(SYNC_META_PATH, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {
            "last_synced": "샘플 데이터",
            "auto_sync_interval": "수동 갱신 가능",
            "api_connected": False,
        }


def _allowed_api_url(endpoint_url):
    parsed = urlparse(endpoint_url.strip())
    host = (parsed.hostname or "").lower().rstrip(".")
    trusted = host in {"data.go.kr", "api.data.go.kr", "apis.data.go.kr", "odcloud.kr", "api.odcloud.kr"} or host.endswith(".data.go.kr") or host.endswith(".odcloud.kr")
    return parsed.scheme == "https" and trusted and parsed.port in (None, 443) and not parsed.username and not parsed.password


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def sync_public_vacant_house_api(api_key="", endpoint_url=""):
    """Fetch from a trusted Korean public-data API; never accepts arbitrary hosts."""
    os.makedirs(DATA_DIR, exist_ok=True)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    msg = "샘플 데이터가 유지되었습니다. API 키와 주소를 입력하면 갱신할 수 있습니다."
    connected = False
    if api_key.strip() and endpoint_url.strip():
        if not _allowed_api_url(endpoint_url):
            msg = "보안상 HTTPS 공공데이터포털(data.go.kr) 또는 odcloud.kr 주소만 사용할 수 있습니다."
        else:
            try:
                sep = "&" if "?" in endpoint_url else "?"
                url = f"{endpoint_url}{sep}serviceKey={urllib.parse.quote(api_key.strip())}&returnType=JSON&perPage=500"
                opener = urllib.request.build_opener(_NoRedirect)
                req = urllib.request.Request(url, headers={"User-Agent": "OFF-NING/1.0"})
                with opener.open(req, timeout=8) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                rows = payload.get("data", [])
                if rows:
                    pd.DataFrame(rows).to_csv(os.path.join(DATA_DIR, "api_latest_raw.csv"), index=False, encoding="utf-8-sig")
                    msg = f"API 응답 {len(rows)}건을 수신했습니다. 다만 매물 데이터 형식이 확인되기 전까지 데모 매물은 유지됩니다."
                    connected = True
                else:
                    msg = "API 응답은 정상이나 데이터 행이 비어 있습니다. 데모 매물을 유지합니다."
            except Exception as exc:
                msg = f"API 호출에 실패했습니다 ({type(exc).__name__}). 기존 데이터를 유지합니다."
    else:
        msg = "샘플 빈집 데이터가 준비되어 있습니다."

    status = {"last_synced": now, "auto_sync_interval": "수동 갱신", "api_connected": connected, "last_message": msg}
    with open(SYNC_META_PATH, "w", encoding="utf-8") as f:
        json.dump(status, f, ensure_ascii=False, indent=2)
    st.cache_data.clear()
    return status


@st.cache_data(ttl=3600)
def load_all_datasets():
    return (
        read_csv_auto(os.path.join(DATA_DIR, "houses.csv")),
        read_csv_auto(os.path.join(DATA_DIR, "purposes.csv")),
        read_csv_auto(os.path.join(DATA_DIR, "styles.csv")),
        pd.DataFrame(),
        pd.DataFrame(),
    )

EASY_GLOSSARY = {
    "햇살둥지 사업": "지원 대상과 지원액은 연도별 공고 및 관할 지자체 확인이 필요합니다. 이 데모의 금액은 실제 지원 확정액이 아닙니다.",
    "산복도로·경사지 할증": "경사지에서는 자재 운반과 장비 진입에 따라 공사비가 달라질 수 있습니다. 현장 실측 견적을 확인하세요.",
    "실제 내 부담금": "데모 계산값입니다. 실제 자부담은 공사 범위와 지원사업 선정 결과에 따라 달라집니다.",
    "빈집 노후등급": "표시된 등급은 샘플 분류이며 안전진단이나 건축물 상태를 대신하지 않습니다.",
}

GU_ACTION_GUIDE = {
    gu: {
        "dept": f"{gu}구청 빈집·건축 관련 담당 부서 (대표번호로 확인)",
        "phone": "구청 대표번호로 최신 담당 부서와 연락처 확인",
        "tips": "담당 부서, 지원사업 공고, 신청 자격과 예산은 수시로 바뀔 수 있으므로 계약이나 공사 전에 구청에 직접 확인하세요.",
    }
    for gu in ("중구", "서구", "동구", "영도구")
}


def resolve_custom_purpose(selected_purpose, custom_text, df_purposes):
    custom = selected_purpose == "기타 (직접 입력)" and bool(custom_text.strip())
    row = None
    if not custom:
        found = df_purposes[df_purposes["활용목적_카테고리"] == selected_purpose]
        row = found.iloc[0] if not found.empty else df_purposes.iloc[0]
    else:
        text = custom_text.lower()
        for _, candidate in df_purposes.iterrows():
            if any(k.strip().lower() in text for k in str(candidate["연관_키워드목록"]).split(",") if k.strip()):
                row = candidate
                break
        if row is None:
            row = df_purposes.iloc[0]
    return {
        "label": f"직접 입력: {custom_text.strip()}" if custom else row["활용목적_카테고리"],
        "matched_category": row["활용목적_카테고리"],
        "교통": float(row["가중치_교통"]), "평지": float(row["가중치_평지"]),
        "상권": float(row["가중치_상권"]), "관광": float(row["가중치_관광"]),
        "desc": row["쉬운설명"], "is_custom": custom,
    }


def resolve_custom_styles(selected_styles, custom_text, df_styles):
    categories = df_styles["주택유형_카테고리"].tolist()
    result = [s for s in selected_styles if s in categories]
    matched = []
    if "기타 (직접 입력)" in selected_styles and custom_text.strip():
        text = custom_text.lower()
        for _, row in df_styles.iterrows():
            kws = [k.strip().lower() for k in str(row["연관_키워드목록"]).split(",") if k.strip()]
            if any(k in text for k in kws):
                result.append(row["주택유형_카테고리"])
                matched.append(row["주택유형_카테고리"])
        if not matched:
            result = categories
            matched = ["전체 스타일 탐색"]
    return list(dict.fromkeys(result)), matched


def filter_and_rank_houses(df_houses, selected_gus, purpose_info, target_style_categories, grade_filters, flat_only, max_self_pay, pyeong_range):
    df = df_houses.copy()
    if selected_gus:
        df = df[df["자치구"].isin(selected_gus)]
    if target_style_categories:
        df = df[df["주택유형"].isin(target_style_categories)]
    if grade_filters:
        df = df[df["건물상태등급"].isin(grade_filters)]
    if flat_only:
        df = df[df["지형구분"] == "평지"]
    df = df[df["연면적_평"].between(pyeong_range[0], pyeong_range[1]) & (df["실제내부담금_만원"] <= max_self_pay)]
    if df.empty:
        return df
    raw = (df["교통접근점수"] * purpose_info["교통"] + df["평지보행점수"] * purpose_info["평지"] + df["상권인프라점수"] * purpose_info["상권"] + df["관광문화점수"] * purpose_info["관광"])
    max_w = 25 * purpose_info["교통"] + 20 * purpose_info["평지"] + 25 * purpose_info["상권"] + 20 * purpose_info["관광"]
    df["내조건_맞춤점수"] = ((raw / max_w) * 70 + df["입지종합점수"] * .3).round(1)
    df = df.sort_values(["내조건_맞춤점수", "실제내부담금_만원"], ascending=[False, True]).reset_index(drop=True)
    df["추천순위"] = df.index + 1
    return df
