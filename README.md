# 서울 힐링스팟 매칭 지도

서울 스트레스 지표와 해결책 장소 CSV를 기반으로 지도 매핑, SUSI점수 대시보드, 힐링스팟 태그 매칭, 간단한 데이터 챗봇을 제공하는 Streamlit 앱입니다.

## 로컬 실행

```powershell
uv run --with streamlit --with pandas --with plotly --with folium --with streamlit-folium streamlit run app.py
```

또는 Python 환경이 준비되어 있다면:

```powershell
pip install -r requirements.txt
streamlit run app.py
```

## 기본 데이터

기본 힐링스팟 데이터는 `data/refined_healing_spots.csv`를 사용합니다. 현재 이 파일은 자치구 균등본인 `refined_healing_spots_자치구균등.csv`를 반영한 데이터입니다.

힐링스팟은 별도 점수로 줄 세우지 않고, 장소의 `스트레스분류`, `해결태그`, 카테고리와 자치구 스트레스 프로파일의 기본태그/클러스터 라벨을 매칭해 추천합니다.

사용하는 힐링스팟 파일:

- `data/refined_healing_spots.csv`

SUSI점수 지도와 대시보드는 아래 파일을 함께 사용합니다.

- `data/gu_susi_score_adjusted_by_year.csv`
- `data/gu_safety_burden_score_25_by_year_clean.csv`
- `data/noise_vibration_final_long_no_rank.csv`
- `data/교통_혼잡_스트레스_종합점수_통합_2022_2024.csv`
- `data/환경점수_가중치.csv`
- `data/work_alt_ranked_by_year.csv`

`work_alt_ranked_by_year.csv`는 자치구별 기본태그, 기본태그 유형, 클러스터 라벨을 이용해 자치구 맞춤 추천과 챗봇 답변에 사용합니다.

자치구 스트레스 프로파일과 힐링스팟 장소를 매칭한 산출물은 아래 파일입니다.

- `data/matched_healing_spots.csv`

매칭 CSV를 다시 만들 때는 다음 명령을 실행합니다.

```powershell
uv run --with pandas python build_matched_healing_spots.py
```

업로드 CSV의 지도 컬럼은 아래 이름을 자동 인식합니다.

- `좌표X(경도)`, `좌표Y(위도)`
- `좌표X`, `좌표Y`

## 배포 흐름

1. 이 폴더를 GitHub 저장소로 올립니다.
2. Streamlit Community Cloud에서 새 앱을 만듭니다.
3. Repository를 선택하고 main file path를 `app.py`로 지정합니다.
4. Deploy를 누릅니다.

현재 앱은 카카오 API 키를 사용하지 않고, CSV의 `플레이스URL` 또는 좌표 기반 카카오맵 링크를 사용합니다. API 키가 필요한 기능을 추가할 경우 GitHub에 키를 커밋하지 말고 Streamlit Secrets로 관리해야 합니다.

## 다음 확장 아이디어

- 서울 자치구 GeoJSON을 붙인 행정구 경계 choropleth 지도
- SUSI점수 산식 설명 페이지와 가중치 조정 시뮬레이터
- OpenAI API를 연결한 자연어 분석 챗봇
