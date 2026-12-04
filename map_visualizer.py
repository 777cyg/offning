import folium
from folium.features import DivIcon

GU_CENTER = {
    "전체": ([35.1035, 129.0355], 13), "중구": ([35.1055, 129.0315], 15),
    "서구": ([35.0985, 129.0175], 14), "동구": ([35.1255, 129.0435], 14),
    "영도구": ([35.0845, 129.0535], 14),
}

INFRA_POINTS = [
    ("중구", "보수동 책방골목", "문화·관광", 35.1043, 129.0258, "책방·문화공간 예시 거점"),
    ("중구", "남포역 주변", "교통·상권", 35.1010, 129.0355, "교통·상권 예시 거점"),
    ("서구", "아미동 비석문화마을", "문화·관광", 35.0972, 129.0118, "역사·문화 예시 거점"),
    ("서구", "토성역 주변", "교통·상권", 35.1035, 129.0185, "교통·상권 예시 거점"),
    ("동구", "초량 이바구길", "문화·관광", 35.1182, 129.0365, "문화·관광 예시 거점"),
    ("동구", "부산역 주변", "교통·개발", 35.1152, 129.0422, "교통 예시 거점"),
    ("영도구", "흰여울문화마을", "문화·관광", 35.0788, 129.0442, "문화·관광 예시 거점"),
    ("영도구", "남항시장 주변", "상권·교통", 35.0868, 129.0422, "생활상권 예시 거점"),
]


def build_individual_houses_map(df_houses, selected_house_id=None, focus_gu="전체", map_style="일반 도로·건물 지도", show_infra=True):
    selected = df_houses[df_houses["매물ID"] == selected_house_id] if selected_house_id else df_houses.iloc[0:0]
    if not selected.empty:
        center, zoom = [float(selected.iloc[0]["위도"]), float(selected.iloc[0]["경도"])], 16
    elif not df_houses.empty:
        center, zoom = [float(df_houses["위도"].mean()), float(df_houses["경도"].mean())], 13
    else:
        center, zoom = GU_CENTER.get(focus_gu, GU_CENTER["전체"])
    m = folium.Map(location=center, zoom_start=zoom, tiles=None, control_scale=True)
    if "일반" in map_style:
        folium.TileLayer("OpenStreetMap", name="일반 지도").add_to(m)
    else:
        folium.TileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", attr="Tiles © Esri", name="위성 지도").add_to(m)
    for _, h in df_houses.iterrows():
        chosen = h["매���ID"] == selected_house_id
        color = "blue" if chosen else {"1등급": "green", "2등급": "orange", "3등급(보수활용형)": "red", "4등급": "gray"}.get(h["건물상태등급"], "orange")
        folium.Marker([h["위도"], h["경도"]], tooltip=f"{h['매물ID']} · {h['자치구']} {h['행정동']}", popup=f"{h['매물ID']} · {h['주택유형']} · {h['연면적_평']}평<br>데모 위치(실제 매물 아님)", icon=folium.Icon(color=color, icon="home", prefix="glyphicon")).add_to(m)
        if chosen:
            folium.Marker([h["위도"], h["경도"]], icon=DivIcon(icon_size=(120, 28), icon_anchor=(60, -8), html=f"<div style='background:#0f172a;color:#fff;padding:3px 8px;border-radius:8px;white-space:nowrap'>선택 · {h['매물ID']}</div>")).add_to(m)
    if show_infra:
        for gu, name, category, lat, lon, summary in INFRA_POINTS:
            if focus_gu != "전체" and gu != focus_gu:
                continue
            folium.CircleMarker([lat, lon], radius=8, color="white", weight=2, fill=True, fill_color="#9333ea", fill_opacity=.9, tooltip=f"[{category}] {name} · {summary}", popup=f"{name}<br>{summary} (예시 거점)").add_to(m)
    folium.LayerControl().add_to(m)
    return m
