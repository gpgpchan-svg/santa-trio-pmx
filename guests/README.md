# 토킹바 남성 손님 5인

**[PMX 5종 다운로드 · ZIP 3.69 MB](https://raw.githubusercontent.com/gpgpchan-svg/santa-trio-pmx/main/guests/TalkingBar-5-PMX-1K.zip)** · [옆얼굴과 목](preview/profiles.png) · [상반신과 뒷모습](preview/back.png) · [머리와 몸 원화](preview/refs.png)

![Babylon-MMD에서 연 5명의 정면과 전신](preview/cast.png)

압축을 풀고 아래 표에서 원하는 캐릭터의 폴더를 통째로 복사하세요. 각 폴더의 `body.pmx`에 이미 머리와 몸이 들어 있습니다. `face.png`는 얼굴과 의상을 함께 담은 1,024 × 1,024 텍스처입니다. 캐릭터끼리 파일명이 같으므로 폴더를 합치면 안 됩니다.

| 캐릭터 | ZIP 폴더와 PMX 링크 | 정점 | 삼각형 | PMX + PNG | 목 혼합 정점 |
|---|---|---:|---:|---:|---:|
| 샘 올트먼 | [guest-mannequin](build/mannequin/) | 7,882 | 8,915 | 898,060 B | 165 |
| 도널드 트럼프 | [guest-gold-sweep](build/gold-sweep/) | 7,631 | 8,673 | 870,088 B | 122 |
| 빌 클린턴 | [guest-silver-suit](build/silver-suit/) | 7,363 | 8,932 | 861,066 B | 158 |
| 빌 게이츠 | [guest-round-glasses](build/round-glasses/) | 8,343 | 8,852 | 932,682 B | 99 |
| 일론 머스크 | [guest-black-jacket](build/black-jacket/) | 7,945 | 8,770 | 931,794 B | 84 |

## 제작과 리깅

1. [전신 원화 5장](art/)을 기준으로 [머리와 몸의 사방 시트 10장](sheets/)을 마련했습니다. 각 시트를 정면, 좌측, 후면, 우측으로 분할한 [40장](inputs/)을 Tripo Smart Mesh P1 Fast에 사용했습니다. [manifest.json](manifest.json)에 분할 좌표와 SHA-256이 있습니다.
2. 머리 3,500면, 몸 5,500면을 목표로 따로 만든 [원본 GLB 10개](raw/)를 보존했습니다. [build.py](build.py)에서 머리는 균일 확대와 이동만 적용합니다. 몸은 어깨 기준으로 소매 각도를 맞추고 목 끝을 머리 안으로 넣습니다. 두 메시를 목에서 용접하지 않고 한 PMX 안에서 Head와 Body 재질로 구분했습니다.
3. 골격은 [젠슨](../models/Jensen/)과 동일한 본 73개입니다. 원래 슬롯의 표면에서 삼각형 보간으로 얻은 몸 웨이트를 [bindings](bindings/)에 저장했습니다. 머리 정점은 頭 본에 100% 연결하고 목 윗부분은 首와 頭의 웨이트를 섞었습니다. 표의 마지막 열은 양쪽 가중치가 각각 0.001을 넘는 몸 정점 수입니다.
4. [bake.cjs](bake.cjs)로 각 파트의 변형 전 좌표에서 색상을 투영했습니다. [컬러 GLB](colored/)는 정적 확인용입니다. 본과 웨이트가 있는 파일은 [PMX](build/)입니다.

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
