# 토킹바 남성 손님 5인

**[PMX 5종 다운로드 · ZIP 3.69 MB](https://raw.githubusercontent.com/gpgpchan-svg/santa-trio-pmx/main/guests/TalkingBar-5-PMX-1K.zip)** · [측면 정렬 전후](preview/posture.png) · [반대쪽 비교](preview/posture-reverse.png) · [옆얼굴과 목](preview/profiles.png) · [상반신과 뒷모습](preview/back.png) · [머리와 몸 원화](preview/refs.png)

![Babylon-MMD에서 연 5명의 정면과 전신](preview/cast.png)

압축을 풀고 아래 표에서 원하는 캐릭터의 폴더를 통째로 복사하세요. 각 폴더의 `body.pmx`에 이미 머리와 몸이 들어 있습니다. `face.png`는 얼굴과 의상을 함께 담은 1,024 × 1,024 텍스처입니다. 캐릭터끼리 파일명이 같으므로 폴더를 합치면 안 됩니다.

| 캐릭터 | ZIP 폴더와 PMX 링크 | 정점 | 삼각형 | PMX + PNG | 목 혼합 정점 |
|---|---|---:|---:|---:|---:|
| 샘 올트먼 | [guest-mannequin](build/mannequin/) | 7,925 | 8,978 | 899,589 B | 214 |
| 도널드 트럼프 | [guest-gold-sweep](build/gold-sweep/) | 7,624 | 8,671 | 868,675 B | 150 |
| 빌 클린턴 | [guest-silver-suit](build/silver-suit/) | 7,363 | 8,957 | 859,700 B | 181 |
| 빌 게이츠 | [guest-round-glasses](build/round-glasses/) | 8,368 | 8,887 | 928,597 B | 130 |
| 일론 머스크 | [guest-black-jacket](build/black-jacket/) | 7,949 | 8,781 | 936,296 B | 113 |

## 제작과 리깅

1. [전신 원화 5장](art/)을 기준으로 [머리와 몸의 사방 시트 10장](sheets/)을 마련했습니다. 각 시트를 정면, 좌측, 후면, 우측으로 분할한 [40장](inputs/)을 Tripo Smart Mesh P1 Fast에 사용했습니다. [manifest.json](manifest.json)에 분할 좌표와 SHA-256이 있습니다.
2. 머리 3,500면, 몸 5,500면을 목표로 따로 만든 [원본 GLB 10개](raw/)를 보존했습니다. [build.py](build.py)에서 머리는 균일 확대와 이동만 적용합니다. 몸은 어깨 기준으로 소매 각도를 맞췄습니다. [neck.py](neck.py)에서 목 윗면을 제거하고 옷깃 위의 테두리와 머리의 열린 경계 사이에 71~121개의 삼각형을 연결했습니다. 한 PMX에 Head와 Body 재질을 유지하고 UV 경계에서 나뉜 정점은 좌표와 법선, 웨이트를 일치시켰습니다.
3. 골격은 [젠슨](../models/Jensen/)과 동일한 본 73개입니다. 원래 슬롯의 표면에서 삼각형 보간으로 얻은 몸 웨이트를 [bindings](bindings/)에 저장했습니다. 머리 정점은 頭 본에 100% 연결하고 목 윗부분은 首와 頭의 웨이트를 섞었습니다. 표의 마지막 열은 양쪽 가중치가 각각 0.001을 넘는 몸 정점 수입니다.
4. [bake.cjs](bake.cjs)로 각 파트의 변형 전 좌표에서 색상을 투영했습니다. [컬러 GLB](colored/)는 정적 확인용입니다. 본과 웨이트가 있는 파일은 [PMX](build/)입니다.

## 머리와 어깨의 측면 정렬

![같은 배율의 옆모습](preview/posture.png)

[반대쪽에서 보기](preview/posture-reverse.png) · [직전 버전](https://github.com/gpgpchan-svg/santa-trio-pmx/tree/99d9387899f151695cebd0a18f74c6b70ce698e8/guests)

초기 조립에서 머리를 앞으로 옮긴 값이 목 연결 뒤에도 남아 있었습니다. 아래 표의 전방 거리는 옷깃 쪽 목 단면의 중심보다 머리 쪽 단면의 중심이 얼마나 앞에 있는지를 나타냅니다. 각 단면의 앞뒤 끝점 중간을 사용했으며 단위는 PMX입니다. 마지막 열만 키 180 cm로 환산했습니다.

| 캐릭터 | 보정 전 전방 거리 | 보정 후 전방 거리 | 뒤로 이동 | 환산 거리 |
|---|---:|---:|---:|---:|
| 샘 올트먼 | 0.219 | 0.045 | 0.1745 | 1.4 cm |
| 도널드 트럼프 | 0.235 | 0.045 | 0.1898 | 1.5 cm |
| 빌 클린턴 | 0.231 | 0.077 | 0.1537 | 1.2 cm |
| 빌 게이츠 | 0.388 | 0.045 | 0.3433 | 2.8 cm |
| 일론 머스크 | 0.046 | 0.046 | 0.0000 | 유지 |

머리 전체를 뒤로 평행 이동하고 새 목 연결부에서만 이동량을 점차 줄였습니다. 귀 위치는 이전 620픽셀 측면 렌더에서 수동으로 짚었습니다. 귀가 양쪽 위팔 시작 본의 중간보다 뒤로 넘어가지 않게 이동량을 제한했습니다. 0.070 이내는 원래 위치를 유지했고 그 밖에는 0.045를 목표로 삼았습니다. 이 수치는 이 모델에서 자연스러운 자세를 잡기 위한 설정입니다.

[측면 검사](check_posture.py)는 기존 정렬 단계의 양쪽 측면 렌더와 정점을 먼저 대조합니다. 이어서 [목 보정](collar.py)을 같은 정점에 재적용해 최종 PMX의 위치, 법선, UV를 확인합니다. 옷깃과 목 경계의 음영을 부드럽게 하고 올트먼의 접힌 옷깃을 다듬었습니다. 삼각형 구성, 본, 웨이트, 1K PNG는 유지했습니다. 아래의 측면 비교와 저장된 엔진 기록은 목 보정 전 정렬 단계 기준입니다.

측면 비교를 다시 만들려면 이전 커밋이 있는 Git 체크아웃과 로컬 검증용 엔진을 준비하고 아래 명령을 실행하세요. 저장된 렌더와 파일을 대조하려면 마지막 명령만 실행하면 됩니다.

```bash
POSTURE_VARIANT=before node render.cjs
POSTURE_VARIANT=after node render.cjs
node posture-board.cjs
python3 check_posture.py
```

## 이전 단계의 목 연결부 보정

![옆모습의 턱과 목 연결 전후](preview/neck.png)

[초기 합본](https://github.com/gpgpchan-svg/santa-trio-pmx/tree/e3c28c3db7044a8d433bf0ce1a9d5b16fc044790/guests)은 머리 밑의 열린 가장자리와 몸의 막힌 목 끝이 겹치면서 옆에서 단차가 보였습니다. 새 연결부는 기존 UV의 빈 공간을 이용합니다. 윗부분은 해당 머리의 턱 밑 원화 색에서, 아래는 옷깃 표면 색에서 이어집니다. 이 단계에서는 원래 머리 정점과 UV 좌표를 유지했습니다.

검사 시 UV 경계에서 중복된 좌표를 합쳐 새 삼각형의 모든 변이 서로 반대 방향으로 정확히 한 번씩 짝을 이루는지 확인합니다. 경계 웨이트 불일치, 연결부의 열린 변, 정점 법선과 반대 방향을 향한 연결 삼각형은 각각 0개입니다. 이 검사는 새 목 연결부에 한정합니다.

## 검증 범위

- [검증 수치](verification.json)와 [렌더 이미지](preview/)는 토킹바 로컬 사본의 Babylon-MMD PMX 로더, PetMaterialBuilder, Babylon.js 9.18.0을 사용했습니다. 각 모델에서 렌더 메시 2개가 동일한 스켈레톤 객체 1개를 참조합니다. 모델마다 기본 자세 8개 시점을 기록했습니다.
- 본 블록과 본 이후 데이터가 젠슨과 일치하고 미할당 정점, 면적 0인 삼각형, UV 처리 누락이 각각 0개입니다. 정점별 웨이트 합 오차는 0.000001 미만입니다. 머리 원본과 배치한 정점의 최대 거리는 0.00001 PMX 단위 미만입니다. 몸의 양팔 바깥쪽과 무릎 아래를 포함하는 다리 영역에서 반대쪽 본으로 가중치가 넘어가는지도 검사합니다.
- 게이츠의 안경테와 일부 캐릭터의 목·옷깃 경계는 근접 시 거칠게 보입니다. 별도 얼굴 표정 모프나 전용 물리는 없습니다. 동작 중 변형과 OCI 운영 환경은 검증하지 않았습니다.

## 검증 및 재생성

저장소 전체를 받은 뒤 `guests` 폴더에서 실행하세요. 다음 두 명령은 배포 파일을 변경하지 않습니다. 첫 명령은 GNU coreutils, 두 번째는 Python과 NumPy를 사용합니다.

```bash
sha256sum -c SHA256SUMS
python3 check_rig.py
```

재생성은 별도 체크아웃에서 실행하세요. Python 3.12와 Node.js 24에서 확인했습니다. 생성 API나 게임 서버에 접속하지 않습니다. 기본 설정은 저장된 웨이트, 젠슨의 본, 기존 렌더 기록을 이용하고 새 PMX와 PNG를 배포 ZIP의 내용과 비교합니다.

`reproduce.sh`는 `PMX_REUSE_UV=1`로 기존 `build/*/body.pmx`의 UV 배치와 `verification.json`의 목 영역을 사용합니다. 원본 메시에서 위치와 웨이트를 다시 계산하고, 목 이외의 법선에서 float32 한 단계 이내의 반올림 차이만 보존합니다. 플랫폼에 따라 접합 전 xatlas 통계는 달라질 수 있습니다. 새 UV를 생성하려면 환경 변수 없이 `build.py`와 `neck.py`를 실행하세요.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
npm install
bash reproduce.sh
```

- `TALKING_BAR_CHECK_DIR`에 로컬 검사용 토킹바 사본의 절대 경로를 지정하면 [render.cjs](render.cjs)가 정지 화면과 엔진 기록을 다시 만듭니다. 이때는 해당 사본의 `roster.html`, `render/app.js`, 종속 파일과 `/usr/bin/chromium`이 필요합니다. 경로를 생략하면 저장된 엔진 기록을 대조합니다.
- `node boards.cjs`와 `node review.cjs`로 비교 이미지 및 오프라인 검토 페이지를 만들 수 있습니다. 검토 페이지 위치는 `release/TalkingBar-5-review.html`입니다.
- 웨이트를 새로 추출하는 경우에만 `PMX_DONOR_DIR`에 기존 슬롯별 PMX 폴더를 지정합니다. 파일명은 `mannequin.pmx`와 같이 ZIP 폴더명에서 `guest-`를 뺀 이름을 씁니다. 기존 슬롯 모델과 엔진 파일은 이 묶음에 포함하지 않습니다.

비공식 팬 모델입니다. 토킹바의 기존 골격 출처는 PMX 내 표기대로 fromNu의 MetaricMan 기반입니다.
