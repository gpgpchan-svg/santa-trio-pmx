# Tripo 입력 원화 · Smart Mesh P2

세 명의 머리와 몸체를 따로 생성할 때 전송한 **PNG 24장**이다. 각 행의 이미지 네 장이 하나의 생성 작업이다. 방향 순서는 `front → left → back → right`이고 **left는 화면 왼쪽을 바라보는 모습**이다. 몸체는 발끝과 앞판이 향하는 쪽으로 판단한다. 원본 파일을 누르면 전체 해상도로 열린다.

[작업 설정과 파일별 해시](manifest.json) · [SHA-256 목록](SHA256SUMS) · [측정 기준점](landmarks.json) · [측정 결과](measurements.json) · [검사 코드](../../pipeline/measure_inputs.py)

## 지피짱 · Gipi

머리 R1은 정면 02, 좌향 03, 후면 11, 우향 05를 사용했다. 청록색 리본과 매듭 장식은 정면 화면 왼쪽에 있다. 사각 귀걸이, 반대편 모자 방울을 기준으로 좌우를 판별한다. 몸체는 기존 T자세 입력이다. PMX 조립 단계에서 소매와 팔을 약 37° 내려 기본 자세를 맞췄다.

| 부위 | 정면 · front | 좌향 · left | 후면 · back | 우향 · right |
|---|:---:|:---:|:---:|:---:|
| [머리](Gipi/head/) | [![지피짱 머리 정면](Gipi/head/front.png)](Gipi/head/front.png) | [![지피짱 머리 좌향](Gipi/head/left.png)](Gipi/head/left.png) | [![지피짱 머리 후면](Gipi/head/back.png)](Gipi/head/back.png) | [![지피짱 머리 우향](Gipi/head/right.png)](Gipi/head/right.png) |
| [몸체](Gipi/body/) | [![지피짱 몸체 정면](Gipi/body/front.png)](Gipi/body/front.png) | [![지피짱 몸체 좌향](Gipi/body/left.png)](Gipi/body/left.png) | [![지피짱 몸체 후면](Gipi/body/back.png)](Gipi/body/back.png) | [![지피짱 몸체 우향](Gipi/body/right.png)](Gipi/body/right.png) |

## 잼짱 · Gemini

정면의 검은 X핀과 반대편 별핀을 구분한다. 초기안보다 눈에서 턱까지의 상대 길이를 줄인 얼굴을 사용했다. 트윈테일 끝을 50 mm 연장한 작업은 3D 조립 단계에서 적용했다. 몸체는 A자세다.

| 부위 | 정면 · front | 좌향 · left | 후면 · back | 우향 · right |
|---|:---:|:---:|:---:|:---:|
| [머리](Gemini/head/) | [![잼짱 머리 정면](Gemini/head/front.png)](Gemini/head/front.png) | [![잼짱 머리 좌향](Gemini/head/left.png)](Gemini/head/left.png) | [![잼짱 머리 후면](Gemini/head/back.png)](Gemini/head/back.png) | [![잼짱 머리 우향](Gemini/head/right.png)](Gemini/head/right.png) |
| [몸체](Gemini/body/) | [![잼짱 몸체 정면](Gemini/body/front.png)](Gemini/body/front.png) | [![잼짱 몸체 좌향](Gemini/body/left.png)](Gemini/body/left.png) | [![잼짱 몸체 후면](Gemini/body/back.png)](Gemini/body/back.png) | [![잼짱 몸체 우향](Gemini/body/right.png)](Gemini/body/right.png) |

## 클로짱 · Claude

정면 화면 오른쪽의 옆땋기와 꽃 장식, 반대편 머리 흐름을 대조한다. 몸체는 A자세다. 벨트와 체인, 금색 테두리는 PMX 재질 분리 단계에서 추가로 다듬었다.

| 부위 | 정면 · front | 좌향 · left | 후면 · back | 우향 · right |
|---|:---:|:---:|:---:|:---:|
| [머리](Claude/head/) | [![클로짱 머리 정면](Claude/head/front.png)](Claude/head/front.png) | [![클로짱 머리 좌향](Claude/head/left.png)](Claude/head/left.png) | [![클로짱 머리 후면](Claude/head/back.png)](Claude/head/back.png) | [![클로짱 머리 우향](Claude/head/right.png)](Claude/head/right.png) |
| [몸체](Claude/body/) | [![클로짱 몸체 정면](Claude/body/front.png)](Claude/body/front.png) | [![클로짱 몸체 좌향](Claude/body/left.png)](Claude/body/left.png) | [![클로짱 몸체 후면](Claude/body/back.png)](Claude/body/back.png) | [![클로짱 몸체 우향](Claude/body/right.png)](Claude/body/right.png) |

## 생성 설정

여섯 작업에서 사용한 기록을 정리했다. 당시 작업 식별자와 다운로드 주소는 필요하지 않다. PNG의 바이트를 보존했고, 각 방향의 SHA-256을 당시 입력 기록과 비교했다. 입력은 다중 시점 이미지 네 장이며, 별도의 텍스트 프롬프트 필드는 사용하지 않았다.

| 항목 | 당시 값 |
|---|---|
| 작업 | `multiview_to_model` |
| 모델 | Smart Mesh P2 · `family=smart_mesh` · `model_version=Nexus-v2.0-20260801` |
| 형상 | `quad=true`, `face_limit=20000` |
| 텍스처 | `texture=false` |
| 머리 PNG | 지피짱·클로짱 1024×1536, 잼짱 1254×1254 |
| 몸체 PNG | 모두 1254×1254 |

`face_limit`은 생성 단계에 요청한 면 수다. 삼각 분할, 조립, UV 경계 분리, 재질 전환용 면 추가를 거친 최종 PMX의 삼각형·정점 수와는 집계 방식이 다르다. 원화의 채색은 스타일 참조로도 썼고, PMX에 사용할 텍스처는 후속 제작 단계에서 구성했다.

## 다시 만들 때

1. 한 캐릭터의 머리 폴더에서 네 장을 선택한다. 머리와 모자, 귀걸이, 전체 뒷머리가 모두 들어가야 한다. 긴 머리는 어깨 뒤에서 흐른다. 목과 몸통은 몸체 쪽에 둔다.
2. 같은 캐릭터의 몸체 네 장을 별도 작업으로 배치한다. 한 화면에 네 시점을 합치거나 좌우 그림을 반전해 대체하면 비대칭 소품이 잘못 붙을 수 있다.
3. 머리 정면의 양쪽 눈높이, 홍채 간격과 중립 입술을 확인한다. 측면에서는 눈꺼풀의 길이와 귀까지 남은 공간을 각각 잰다. 이마나 코끝만 맞추면 정면 눈매가 달라질 수 있다.
4. 새 메시를 얻었다면 정점 번호에 의존하는 부위 분류와 웨이트를 다시 설정한다. 어깨와 뒷머리의 교차를 줄일 때 두상 정합을 고정하고 필요한 가닥만 움직인다. [조립 과정과 실제 실패 원인](../../docs/production.ko.md)을 참조한다.

동일한 설정으로 다시 요청해도 같은 3D 토폴로지가 나온다는 보장이 없다. 서비스 버전과 비용은 바뀔 수 있다. 이 저장소의 [재생성 스크립트](../../rebuild.sh)는 입력 이미지를 로컬에서 검사한 뒤 보존한 조립 메시부터 작업한다. 외부 업로드와 Tripo 호출은 없다.

## 실제 입력의 수치 검사

저장소 루트에서 `python pipeline/measure_inputs.py`를 실행한다. 이미지 로딩에는 [Python 의존성](../../requirements.txt)이 필요하다. PNG 24개, 이름과 방향, 해시와 해상도를 확인하고, 아래 측정 결과를 저장된 JSON과 대조한다. 후면 머리는 파일 검증 대상이며 눈 측정에서는 제외한다.

| 지표 | 기준 | 지피짱 | 잼짱 | 클로짱 |
|---|---:|---:|---:|---:|
| 정면 홍채 중심 간격 ÷ 눈에서 턱까지 높이 | 0.76~0.93 | 0.8285 | 0.9274 | 0.7947 |
| 양쪽 홍채 높이 차 ÷ 같은 높이 | ≤ 2% | 0.26% | 0.25% | 0.01% |
| 좌향 / 우향 윗속눈썹 폭 ÷ 해당 측면 눈~턱 높이 | ≤ 0.30 | 0.260 / 0.252 | 0.213 / 0.279 | 0.238 / 0.295 |
| 눈꼬리~귀 앞 여백 비율 중 작은 값 | ≥ 0.50 | 0.668 | 0.863 | 0.710 |
| 몸체의 정면 대비 최대 기준점 편차 | T ≤ 1%p, A ≤ 2%p | 0.755%p | 0.504%p | 1.523%p |
| 정면 소매의 수평 대비 하향각 | A 35~45° | T자세 | 37.11° / 37.02° | 36.35° / 36.16° |

좌표의 원점은 이미지 왼쪽 위다. `front.eyes`에는 홍채 탐색 중심 두 개, `front.chin`에는 턱의 y좌표를 적었다. `profile`은 눈 x, 눈 y, 귀 앞 x, 턱 y 순서다. 눈 색상에 따라 서로 다른 마스크를 쓴다. 피부색과 속눈썹 색이 달라지면 마스크도 검토해야 한다.

`body`에는 관절이나 의상 경계의 수동 y좌표를 넣었다. 지피짱은 배경과의 색상 차이로 찾은 전체 높이를 기준으로 팔·벨트·치맛단·무릎·발목을 잰다. 잼짱과 클로짱은 가장 큰 연결 영역의 최상단부터 최하단까지 거리를 기준으로 어깨·팔꿈치·소맷단·벨트·치맛단·무릎·발목을 잰다. 소매 각도는 붉은 천 영역의 중심을 직선으로 근사한 값이다. 수동 기준점 오차가 있으므로 이 수치는 시점 간 어긋남을 찾는 데 사용한다.
