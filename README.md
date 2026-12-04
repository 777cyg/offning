# OFF-NING

부산 원도심 빈집을 조건에 따라 탐색하는 Streamlit 데모입니다.

## 배포 (Streamlit Community Cloud)
1. 이 저장소를 GitHub에 푸시합니다.
2. [share.streamlit.io](https://share.streamlit.io/)에서 GitHub 계정으로 로그인하고 **Create app**을 선택합니다.
3. 저장소 `777cyg/offning`, 브랜치 `main`, 앱 파일 경로 `app.py`를 지정해 배포합니다.
4. 의존성은 루트 `requirements.txt`에서 자동 설치됩니다.

로컬 실행:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## 데이터 및 정확성 안내
`data/`의 주택 행은 UI 동작을 보여주기 위한 **합성 데모 데이터**이며 실제 빈집, 주소, 위치, 비용, 지원금 또는 소유자 정보를 나타내지 않습니다. 지도에는 동네 단위의 대략적인 데모 좌표가 사용됩니다. 계약·투자·공사·지원사업 신청 전에는 관할 구청과 공식 공고, 현장 실측으로 모든 내용을 확인해야 합니다.

관리자 API 입력은 HTTPS의 `data.go.kr` 또는 `odcloud.kr` 도메인으로 제한됩니다. 현재 API 응답은 `data/api_latest_raw.csv`에 참고용으로 저장될 뿐, 스키마 검증 및 매물 데이터 대체를 하지 않습니다. 실제 공공데이터를 연동하려면 API별 응답 매핑과 출처·갱신 정책을 별도로 구현해야 합니다.
