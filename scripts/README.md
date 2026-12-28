# Head V2 파일 확인과 재생성

출력하거나 조립할 때는 [출력·조립 ZIP](../download/Head-V2-P2S-PETG-HF.zip)을 풀고 `START.html`을 엽니다. 아래 명령은 파일을 검증하거나 새로 만들 때만 씁니다. 모두 저장소 최상위 폴더에서 실행합니다.

## 내려받은 파일 확인

전체 저장소와 Python 3을 사용합니다. 별도 패키지가 필요 없습니다.

```sh
python scripts/package_v21_print.py --check
```

[검사 기록](../print/3mf/manifest.json)의 SHA-256과 정식 3MF 28개 및 원본 STL 25개를 대조합니다. 권장 18판에 00~24가 한 번씩 포함되는지, ZIP의 파일이 배포본과 같은지도 확인합니다. 새로 슬라이스하는 과정은 포함하지 않습니다.

문서나 파일을 바꾼 뒤에는 `python scripts/package_v21_print.py`로 출력·조립 ZIP을 갱신합니다. 검증되지 않은 3MF나 STL이 섞이면 생성을 중단합니다. 형상이 바뀐 경우 먼저 프로젝트별 배치와 슬라이스를 재검증하고 매니페스트를 갱신하세요.

## 6 V 시뮬레이션 대조

Python 3.12 환경에서 아래 두 명령으로 기본 동작 4초와 보통 중량의 정적 유지 1초를 재실행합니다. 별도 가상환경을 권합니다.

```sh
python -m pip install numpy==2.5.5 mujoco==4.2.0
python -B scripts/verify_v21_simulation.py
```

저장소의 [6 V XML](../simulation/r5_v21_head_6axis_6V.xml)과 [기구 기준점](../cad/skull_meta_v2.json)을 읽습니다. 두 시나리오의 모든 결과가 [저장 보고서](../simulation/측정-mujoco-6axis-6V.json)의 반올림 수치와 일치하면 각각 `MATCH`가 나옵니다. 목 상하 RMS는 순서대로 187.0, 228.1 N·mm입니다. 불일치하면 종료 코드 1과 비교값을 표시합니다. 무거운 조건과 실제 모터의 동작은 이 명령의 확인 범위에 들어가지 않습니다.

## 조립본에서 STL 25개 내보내기

FreeCAD 모듈을 불러올 수 있는 Python에 NumPy와 trimesh가 필요합니다. 확인한 조합은 FreeCAD 1.0.2, Python 3.11, NumPy 1.26.4, trimesh 4.10.1입니다. 이 환경과 위의 시뮬레이션 환경은 분리합니다.

```sh
python scripts/export_v21_print_pack.py
```

[CAD 조립본 3개](../cad/README.md)와 스크립트에 정의된 공차 게이지로부터 STL 25개와 출력 목록을 새 `build/head-v2-stl-*` 폴더에 만듭니다. `--output-dir`로 새 경로를 지정할 수도 있습니다. 이미 존재하는 출력 폴더와 정식 배포본은 덮어쓰지 않습니다.

검사한 환경에서 25개 모두 체적·외곽 치수 등 출력 목록이 일치했습니다. 03·04는 각 12면, 09는 40면이 배포 STL보다 적었습니다. 정점·모서리 중점·면 중심을 양방향으로 비교한 표면 거리의 최댓값은 약 0.014 mm였습니다. 이는 표본 계산입니다. 다시 내보낸 STL의 해시가 배포본과 같다는 뜻은 아닙니다. 출력할 때는 [검증한 3MF](../print/3mf/README.md)를 사용하세요.

## 전체 설계를 다시 만들 때

위 세 작업 외에 CAD를 처음부터 생성하거나 해석 XML을 새로 추출하는 기존 스크립트에는 이전 작업 환경의 경로와 별도 원본 모델·캐시가 남아 있습니다. 저장소에 포함된 조립본, STL, 3MF, 해석 기록은 이 경로 없이 열 수 있습니다.
