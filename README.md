# Santa Trio PMX

토킹바의 지피짱, 잼짱, 클로짱 01입니다. 아래 사진은 세 캐릭터를 라군바에서 직접 촬영한 게임 화면입니다. 사진을 누르면 1,440 × 1,860 크기로 볼 수 있습니다.

| 지피짱 · Gipi | 잼짱 · Gemini | 클로짱 · Claude |
|:---:|:---:|:---:|
| [![지피짱 01 · 라군바 낮 장면](docs/trio01/Gipi.webp)](docs/trio01/Gipi.webp) | [![잼짱 01 · 라군바 낮 장면](docs/trio01/Gemini.webp)](docs/trio01/Gemini.webp) | [![클로짱 01 · 라군바 낮 장면](docs/trio01/Claude.webp)](docs/trio01/Claude.webp) |
| [모델 폴더](models/Gipi/) · [머리](inputs/tripo/Gipi/head/) · [몸체](inputs/tripo/Gipi/body/) | [모델 폴더](models/Gemini/) · [머리](inputs/tripo/Gemini/head/) · [몸체](inputs/tripo/Gemini/body/) | [모델 폴더](models/Claude/) · [머리](inputs/tripo/Claude/head/) · [몸체](inputs/tripo/Claude/body/) |

**[공용 바디 01 제작 스킬](.agents/skills/trio-body-01/SKILL.md)** · 이 저장소에서 Codex에 `$trio-body-01`을 불러 새 캐릭터를 만듭니다. 지피·잼·클로 중 하나를 골라 작업본을 만들고 Tripo P2 원화, A 자세, 관절 웨이트와 표정을 검수할 수 있습니다.

**[이용 조건](LICENSE.md)** · 트리오와 공용 바디를 쓰는 게임 한 편의 누적 총매출이 미화 10,000달러 미만이면 무엇을 하든 자유입니다. 10,000달러 이상인 게임에서 사용하려면 별도 허가가 필요합니다.

**토킹바 배포본** · [지피짱 01](models/Gipi/) · [잼짱 01](models/Gemini/) · [클로짱 01](models/Claude/) · [젠슨](models/Jensen/) · [아모데이](models/Amodei/) · [버전 목록과 캐릭터별 수정 요청](docs/character-feedback.ko.md)

**[기존 손님 5인 · 올트먼, 트럼프, 클린턴, 게이츠, 머스크](guests/)** · [리깅된 PMX 5종 ZIP 받기](https://raw.githubusercontent.com/gpgpchan-svg/santa-trio-pmx/main/guests/TalkingBar-5-PMX-1K.zip)

[세 명 체형 비교](docs/trio01.png) · 작은 수정은 각 01 폴더에 반영한다. 직전 세대인 [지피 R5](versions/Gipi/R5/), [잼 R5](versions/Gemini/R5/), [클로 R5](versions/Claude/R5/)를 별도로 보관한다.

**업데이트할 때는 해당 모델 폴더 전체를 교체하세요.** 지피짱 01에는 공용 바디와 새 산타복, 모자 및 입가 보정이 포함됩니다. 토킹바에서 모자를 제외한 정수리 높이는 지피짱과 클로짱 170cm, 잼짱 166cm입니다. 키 설정과 손 입력 처리는 게임에서 적용됩니다.

**[전체 ZIP 받기](https://github.com/gpgpchan-svg/santa-trio-pmx/archive/refs/heads/main.zip)** · [Tripo 원화와 생성 설정](inputs/tripo/) · [R4 수정 전후와 게임 화면](docs/r4/) · [제작 과정](docs/production.ko.md) · [재생성 방법](pipeline/)

## 모델 열기

ZIP을 풀고 `models`에서 원하는 캐릭터의 **폴더 전체**를 복사하세요. PMX와 PNG는 같은 폴더에 있어야 합니다. 잼짱 01에는 목과 어깨의 툰 명암표 `NeckLight.png`도 포함됩니다. 기본 복장은 산타 유니폼이며 성인 캐릭터의 의상 전환용 대체 표면이 포함되어 있습니다.

| PMX 파일 | 정점 | 삼각형 | 재질 | 텍스처 |
|---|---:|---:|---:|---:|
| [Gipi.pmx](models/Gipi/Gipi.pmx) | 63,475 | 100,372 | 58 | 19 |
| [Gemini.pmx](models/Gemini/Gemini.pmx) | 74,566 | 100,164 | 55 | 20 |
| [Claude.pmx](models/Claude/Claude.pmx) | 62,960 | 98,672 | 56 | 19 |

01 모델을 업데이트할 때는 각 PMX와 같은 폴더의 `Body01.png`를 함께 교체하세요. 세 모델은 새 UV 영역을 공유합니다.

R4는 착용 시 앞판과 옆선이 몸을 받치도록 조정하고, 목 아래 피부의 UV를 분리해 쇄골과 중앙 음영을 정리했습니다. [이전 호환판](https://github.com/gpgpchan-svg/santa-trio-pmx/tree/2b4c143491a184c6bc4cf207eee375664947014d)에서 교체한다면 캐릭터별 PMX와 `Folded.png`, 새 `Yoke.png`를 함께 적용하세요. 오프라인 비교는 내려받은 폴더에서 `docs/r4/compare/index.html`을 엽니다.

- 세 모델은 각각 본 245개, 모프 15개, 강체 165개, 조인트 282개입니다. 겉눈썹은 미소(BrowSmile)와 집중(BrowFocus)을 눈웃음·입 모양과 따로 조절할 수 있습니다. 물리를 켠 뒤 기본 자세와 중력 방향을 확인하세요.
- 발화용 그룹 모프 `BarSpeechA`는 `あ`를 참조합니다. 둘을 동시에 최대로 적용하면 입이 과하게 벌어질 수 있습니다.
- 헤어 10개, 가슴 2개, 치마 120개가 동적 강체입니다. 기존 잡기 지점 이름을 유지하면서 치마 강체 120개가 함께 반응하도록 변경했습니다. [기존 입력 규격](docs/touch.ko.md)은 R4 기준입니다.
- 토킹바의 격리된 게임 빌드에서 세 명의 착용 상태와 물리 초기화를 확인했습니다. [검증 범위와 남은 과제](docs/r4/#토킹바의-낮-장면)에 촬영 환경과 각 상태별 검사 내용을 기록했습니다.

## 원화에서 PMX까지

1. [Tripo 입력](inputs/tripo/)은 캐릭터마다 머리 네 장과 몸체 네 장입니다. 각각 정면, 화면 왼쪽을 보는 측면, 후면, 화면 오른쪽을 보는 측면 순입니다. [작업 설정](inputs/tripo/manifest.json)과 [수치 검사](inputs/tripo/measurements.json)를 함께 제공합니다.
2. Smart Mesh P2로 얻은 형상을 [조립 메시와 고정 UV 자료](source/)로 정리했습니다. 서비스 추론 결과는 실행마다 달라질 수 있어 조립된 형상을 보존했습니다.
3. [제작 기록](docs/production.ko.md)에 얼굴 비율, 목과 헤어 접합, 관절과 착석, 물리, 재작업 원인을 담았습니다. [R4 기록](docs/r4/)에는 옷의 단면 변화와 어깨 본 대비 쇄골 높이가 있습니다.

## 무결성 검사와 재생성

모델만 확인할 때는 저장소 루트에서 Python 3.12 표준 라이브러리로 실행할 수 있습니다. PMX 3개, 참조 텍스처 58개와 초상화 3개를 [배포 목록](models.sha256)과 대조합니다.

```sh
python pipeline/verify.py
```

아래 재생성 절차는 R4까지의 제작 과정을 보존합니다. R4의 기준 해시는 `source/R4.sha256`에 있습니다. 최신 배포본은 `models/`에서 받아 위 명령으로 검증하세요. 전체 빌드는 새 작업 사본에서 진행하세요. Linux x86-64, Python 3.12, Node.js 24, GCC, Bash, GNU coreutils 기준입니다.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
npm install --ignore-scripts --no-audit --no-fund
bash rebuild.sh
```

원화 24장 검사 → 조립 결과 46개 → 터치 호환판 49개 → R4 결과 52개 순으로 검사합니다. `rebuilt-models/`에 최종 파일을, `rebuilt-qa/`에 측정 보고서를 씁니다. 의존성을 설치한 뒤에는 외부 서비스, 계정과 크레딧 없이 재생성할 수 있습니다. 원화 생성, Tripo 추론, 게임 서버와 게임 전용 자세 보정은 빌드 범위에서 제외합니다.

## 사용 및 출처

초기 3D 형상 제작에는 Tripo를 이용했습니다. 조립과 리깅, 표면 보정, PMX 출력에는 모델별 스크립트를 사용합니다. [이용 허락](LICENSE.md)은 지피짱·잼짱·클로짱과 공용 바디, 제작 코드·스킬과 그 수정본에 적용합니다. 다른 손님 캐릭터와 제3자의 상표 등은 제외합니다.
