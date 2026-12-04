import streamlit as st
from streamlit_folium import st_folium

from data_loader import EASY_GLOSSARY, GU_ACTION_GUIDE, filter_and_rank_houses, get_sync_status, load_all_datasets, resolve_custom_purpose, resolve_custom_styles, sync_public_vacant_house_api
from map_visualizer import build_individual_houses_map

st.set_page_config(page_title="OFF-NING | 빈집 공간 매칭", page_icon="🚪", layout="wide")
st.title("🚪 OFF-NING")
st.caption("꺼져 있던 부산의 빈집에 새로운 시작을 여는 맞춤형 공간 매칭 데모")
st.warning("현재 저장소의 매물·위치·견적은 화면 시연을 위한 예시 데이터입니다. 실제 빈집 정보, 주소, 지원금 또는 공사비가 아니며 계약·투자 판단에 사용하지 마세요. 구청과 현장 실측을 통해 반드시 확인해야 합니다.")

df_houses, df_purposes, df_styles, _, _ = load_all_datasets()
sync = get_sync_status()
with st.expander("데이터 갱신 및 쉬운 용어 안내"):
    st.caption(f"마지막 갱신: {sync['last_synced']} · {sync['auto_sync_interval']}")
    if st.button("샘플 데이터 상태 갱신"):
        st.toast(sync_public_vacant_house_api().get("last_message", "완료"))
    for term, desc in EASY_GLOSSARY.items():
        st.markdown(f"**{term}** — {desc}")

if "page_step" not in st.session_state:
    st.session_state.page_step = "checklist"
if "selected_house_id" not in st.session_state:
    st.session_state.selected_house_id = None

with st.sidebar:
    st.header("공간 조건")
    gus = st.multiselect("희망 자치구", ["중구", "서구", "동구", "영도구"], default=["중구", "서구", "동구", "영도구"])
    purpose_options = df_purposes["활용목적_카테고리"].tolist() + ["기타 (직접 입력)"]
    purpose = st.selectbox("활용 목적", purpose_options)
    purpose_text = st.text_input("목적 직접 입력", placeholder="예: 도예 공방, 북카페") if purpose.startswith("기타") else ""
    style_options = df_styles["주택유형_카테고리"].tolist() + ["기타 (직접 입력)"]
    styles = st.multiselect("빈집 스타일", style_options, default=df_styles["주택유형_카테고리"].tolist())
    style_text = st.text_input("스타일 직접 입력", placeholder="예: 마당이 있는 작업실") if "기타 (직접 입력)" in styles else ""
    grades = st.multiselect("건물 상태", ["1등급", "2등급", "3등급(보수활용형)", "4등급"], default=["1등급", "2등급", "3등급(보수활용형)"])
    flat = st.checkbox("평지만 보기")
    budget = st.slider("예시 자부담 상한 (만원)", 0, 8000, 2500, 100)
    size = st.slider("크기 범위 (평)", 10, 40, (12, 36), 2)

purpose_info = resolve_custom_purpose(purpose, purpose_text, df_purposes)
target_styles, custom_styles = resolve_custom_styles(styles, style_text, df_styles)
results = filter_and_rank_houses(df_houses, gus, purpose_info, target_styles, grades, flat, budget, size)
st.subheader("맞춤 빈집 추천")
st.caption(f"목적 매핑: {purpose_info['matched_category']} · 스타일 매핑: {', '.join(custom_styles) if custom_styles else ', '.join(target_styles)}")
if results.empty:
    st.info("조건에 맞는 데모 매물이 없습니다. 지역·예산·스타일 조건을 넓혀보세요.")
else:
    st.success(f"조건에 맞는 예시 매물 {len(results)}건")
    labels = {r["매물ID"]: f"{int(r['추천순위'])}위 · {r['자치구']} {r['행정동']} · {r['주택유형']} · {r['연면적_평']}평 · 예시 자부담 {int(r['실제내부담금_만원']):,}만원" for _, r in results.head(10).iterrows()}
    chosen = st.selectbox("상세 매물 선택", list(labels), format_func=lambda x: labels[x])
    st.dataframe(results[["추천순위", "매물ID", "자치구", "행정동", "주택유형", "연면적_평", "건물상태등급", "실제내부담금_만원", "내조건_맞춤점수"]], use_container_width=True, hide_index=True)
    house = results[results["매물ID"] == chosen].iloc[0]
    left, right = st.columns([1.2, 1])
    with left:
        st.markdown("#### 지도 · 보라색 점은 주변 예시 거점")
        map_mode = st.radio("지도 유형", ["일반 도로·건물 지도", "위성 항공사진"], horizontal=True)
        show_infra = st.checkbox("주변 예시 거점 표시", value=True)
        st_folium(build_individual_houses_map(results.head(10), chosen, house["자치구"], map_mode, show_infra), height=460, returned_objects=[])
    with right:
        st.markdown("#### 예시 수리비")
        st.metric("예시 전체 수리비", f"{int(house['총예상수리비_만원']):,}만원")
        st.metric("예시 지원금", f"-{int(house['지자체지원금_만원']):,}만원")
        st.metric("예시 자부담", f"{int(house['실제내부담금_만원']):,}만원")
        st.write(f"주요 수리 예시: {house['주요수리내용']}")
        st.write(f"추천 활용 예시: {house['추천활용용도']}")
    if st.button("🤝 다음 단계 실행 가이드 보기", type="primary"):
        st.session_state.show_guide = True
    if st.session_state.get("show_guide"):
        guide = GU_ACTION_GUIDE[house["자치구"]]
        st.markdown("### 실행 전 확인 사항")
        st.info(guide["tips"])
        st.write(f"담당 부서: {guide['dept']} · 연락처: {guide['phone']}")
        st.checkbox("건축물대장·등기부등본 및 권리관계 확인")
        st.checkbox("지원사업 공고·자격·예산을 관할 구청에 확인")
        st.checkbox("현장 안전점검 및 시공업체 복수 견적 확보")
        draft = f"OFF-NING 데모 사전 상담 메모\n자치구: {house['자치구']}\n예시 매물 ID: {house['매물ID']}\n활용 목적: {purpose_info['label']}\n주의: 실제 매물 또는 지원 확정 정보가 아닙니다.\n문의: {guide['dept']} / {guide['phone']}\n"
        st.download_button("상담 메모 다운로드", draft, file_name=f"OFF-NING_demo_{house['매물ID']}.txt")

with st.expander("관리자용 공공데이터 API 연결 (선택)"):
    st.caption("현재 API 응답은 보관만 하며, 매물 데이터 자동 대체/검증은 하지 않습니다. 신뢰 가능한 HTTPS data.go.kr/odcloud.kr 엔드포인트만 허용합니다.")
    api_key = st.text_input("API ServiceKey", type="password")
    endpoint = st.text_input("공공데이터 API URL")
    if st.button("API 연결 테스트"):
        st.info(sync_public_vacant_house_api(api_key, endpoint)["last_message"])
