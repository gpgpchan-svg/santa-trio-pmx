# 산타 3종 PMX 변환과 검증

기본 배포 파일 검사는 Python 3.12 표준 라이브러리만 사용합니다. 수치 검사와 전체 빌드에는 [설치 절차](../README.md#무결성-검사와-재생성)를 먼저 따르세요. 아래 명령은 저장소 최상위 폴더에서 실행합니다.

## 배포 파일 확인

```sh
python pipeline/verify.py
```

기본 대상은 `models/Gipi`, `models/Gemini`, `models/Claude`입니다. PMX 3개, 텍스처 55개, 초상화 3개를 읽어 `models.sha256`과 대조합니다. 파일이 누락되거나 내용이 다르면 종료 코드 1을 반환합니다.

## 잼짱 01 목 명암표 재생성

[설치 절차](../README.md#무결성-검사와-재생성)에 따라 Pillow를 설치한 뒤 실행합니다. 현재 잼짱 01 또는 목 명암표를 적용하기 직전의 같은 모델에서 시작할 수 있습니다. 원본을 유지하고 결과를 새 폴더에 저장합니다.

```sh
python pipeline/gemini_neck.py models/Gemini rebuilt-neck/Gemini
```

`NeckLight.png`는 목과 어깨를 포함한 두 피부 재질에만 연결합니다. [낮과 밤의 검수 화면](../docs/gemini01.png)에서 목 아래로 이어지는 그늘을 비교할 수 있습니다.

## Tripo 입력 24장 검사

```sh
(cd inputs/tripo && sha256sum -c SHA256SUMS)
python pipeline/measure_inputs.py
```

해시와 크기를 확인한 뒤 원화의 수동 기준점과 색상 마스크로 눈·속눈썹·소매·몸체 정렬을 다시 측정합니다. [방향과 기준점 의미](../inputs/tripo/)를 먼저 확인하세요. `--save 새파일.json`을 지정하면 별도 파일에 측정 결과를 씁니다. 네트워크 요청은 없습니다.

## R1G.1 출력에서 다시 만들기

```sh
python pipeline/build.py source/santa-restored/output --output rebuilt-base
python pipeline/verify.py --baseline rebuilt-base
python pipeline/refit.py rebuilt-base --output rebuilt-models --reports rebuilt-qa
python pipeline/verify.py rebuilt-models
```

첫 번째 인수에는 R1G.1의 중간 출력 폴더 또는 동일한 구조의 ZIP 파일을 지정합니다. 내부에 `GPT/GPT-Bar-R1.pmx`, `Gem/Gem-Bar-R1.pmx`, `Clo/Clo-Bar-R1.pmx`와 각 PMX의 참조 PNG가 있어야 합니다. 그 외 파일은 무시합니다. 원본 ZIP을 따로 보관 중이라면 다음처럼 파일을 쓰지 않고 검증할 수 있습니다.

```sh
python pipeline/build.py R1G.1.zip --check-only
```

기본 초상화는 기존 `models/<이름>/portrait.png`에서 가져옵니다. 동일한 초상화 세 장을 별도로 보관 중이라면 `--portraits`로 세 하위 폴더의 상위 경로를 지정합니다. 변환기는 원본과 초상화를 수정하지 않으며 새 출력 폴더에만 씁니다.

`build.py`는 [기존 호환판 49개](../source/BASELINE.sha256)를 구성합니다. `refit.py`가 이를 입력으로 받아 [R4 배포본 52개](../source/R4.sha256)와 검사 JSON 두 개를 만듭니다. `--check-only`로 호환판과 이미 만들어진 R4를 비교할 수 있습니다.

```sh
python pipeline/refit.py rebuilt-base --output models --reports recheck-qa --check-only
```

`rebuilt-base`, `rebuilt-models`, 보고서 출력 경로는 새 폴더를 사용합니다. 최종 R4를 다시 보정 입력으로 쓰면 49개 파일 검증에서 중단됩니다. PMX·PNG의 해시가 다르면 최초로 실패한 단계의 입력, 설치 버전과 CPU 환경을 확인하세요. PNG 압축과 부동소수점 계산 차이도 검출됩니다.

## 터치 호환판 변환 범위

- GPT, Gem, Clo의 파일명과 두 언어의 모델명을 각각 Gipi, Gemini, Claude 및 `Singularity <이름>` 형식으로 변경합니다.
- 기존 발음 모프 `あ`를 배율 1로 참조하는 그룹 모프 `BarSpeechA`를 추가합니다. 정점 변위를 복제하지 않습니다. 애플리케이션에서 두 모프를 동시에 구동하면 변위가 더해질 수 있습니다.
- 치마 강체 120개 중 앞과 옆의 8구역에서 각 3개를 선택합니다. 일부 행의 중심점이 겹쳐 인접 열을 교차 선택합니다. 강체명 24개를 `Skirt_0_0`부터 `Skirt_7_2`까지의 형식으로 바꾸고 기존 연결 본 이름과 인덱스를 유지합니다.
- 헤어 10개, 가슴 2개, 선택된 치마 24개의 물리 모드를 2에서 1로 전환합니다. 모드 1은 회전과 위치를 모두 반영합니다. 좌우 가슴의 접촉 마스크에는 이 모델에서 사용하지 않는 그룹 14를 지정합니다. 변환 전후에 모델 내부 강체 쌍의 충돌 허용 여부가 동일한지 검사합니다.

## R4 변환 범위

- [fit.py](r4/fit.py)의 `CONFIG`는 안으로 모으는 양, 앞으로 나오는 양, 받침 높이, 단면 기준 높이, 앞여밈 완화량 순입니다. 모델 원좌표에서 계산하고, 954단위를 1,700 mm로 환산합니다.
- [mesh.py](r4/mesh.py)는 PMX 정점과 재질별 삼각형을 읽고 수평 단면을 만듭니다. [atlas.cjs](r4/atlas.cjs)는 전환용 텍스처를 재배치하고 [yoke.cjs](r4/yoke.cjs)는 전용 피부 텍스처를 생성합니다.
- [check.py](r4/check.py)는 봉제선과 면적, UV, 전환 상태의 동일성, 본과 물리 데이터를 확인합니다. [clavicle.py](r4/clavicle.py)는 내보낸 모델의 실제 UV로 좌우 쇄골 높이를 측정합니다. 최적화 모드로 Python의 단언 검사를 끄면 진입점에서 중단합니다.
- [측정 결과와 남은 확인 사항](../docs/r4/)에 최초 시안의 문제와 검증 기준을 정리했습니다.

## 검증 범위

`pmx.py`는 이 배포본의 PMX 2.0 형식에 맞춰 UTF-8, 정점과 본에는 2·4바이트 인덱스, 나머지는 4바이트 인덱스, BDEF1·2·4를 읽습니다. 정점 수 12만 이하, 가중치 합 오차 0.00001 이하, 삼각형 인덱스 범위, 재질별 인덱스 합계, 본 계층과 IK 참조, 모프 대상, 강체와 조인트 연결을 검사합니다. 현재 01 세 모델은 각각 본 245개, 모프 15개, 강체 165개, 조인트 282개입니다. 두 대화용 눈썹 모프는 Santa.Brow.Native 재질에 속한 정점만 중복 없이 참조해야 합니다. 각 모델의 터치 대상 132개 모두 가중치가 있는 본에 연결되어야 합니다.

PNG는 청크 CRC, 압축 해제 결과, 행 필터와 크기를 확인합니다. 기본 텍스처는 1024×1024, 초상화는 645×760입니다. 지피 01의 별도 크기는 `verify.py`의 `BODY01_SIZES`에서 파일별로 검사합니다. 검증 대상은 배포 파일의 구조와 원본 일치 여부입니다. 실제 렌더링과 동작, 물리 안정성은 사용하는 엔진에서 별도로 확인해야 합니다.
