# head V2 · 6축 해골 로봇

코 안쪽에 숨긴 USB 카메라로 사람을 보고 눈이 먼저 움직인 뒤 목이 따라가는 **6축 해골 로봇(`head V2`)**입니다. 외주 금속 가공·맞춤 PCB 발주 없이 **3D 프린트 + 기성 Feetech 직렬 서보 6개 + Waveshare 어댑터 + 육각홈 나사 5종(1.3 / 2.0 mm 렌치)**만으로 조립할 수 있게 처음부터 다시 설계했습니다.

**[조립 순서 바로 보기](docs/assembly.md) · [18판 출력 순서](print/3mf/README.md) · [출력·조립 ZIP](download/Head-V2-P2S-PETG-HF.zip) · [부품 구매표](print/README.md)**

ZIP을 선택해 내려받고 압축을 모두 푼 뒤 **`START.html`**을 엽니다. 그림이 있는 조립절차서와 출력 체크리스트를 오프라인으로 쓸 수 있습니다. CAD까지 필요하면 이 저장소의 **Code → Download ZIP**을 선택하세요.

**첫 출력은 00 게이지 한 판입니다.** P2S · 0.4 mm 노즐 · 텍스처 PEI · Bambu PETG HF 기준입니다. 권장 18판에 게이지가 포함되며 한 세트에 약 1.02 kg이 듭니다. 실물 검증은 아직 남아 있습니다.

확인할 항목은 [출력과 지지물 #3](https://github.com/ckh7488/head/issues/3), [눈과 나사 #4](https://github.com/ckh7488/head/issues/4), [배선 #5](https://github.com/ckh7488/head/issues/5), [전원과 통신 #6](https://github.com/ckh7488/head/issues/6)에 나눠 기록했습니다.

> [ATLAS 보고서와 3D 뷰어](https://ckh7488.github.io/showcase/reports/r5-head/)와 아래 렌더링은 최신 head V2 개정본(`01·09` D자 무응력 결합 · `22` 보스 3곳 관통 및 하부 혀 상승)을 반영했습니다. 조립은 [현행 절차](docs/assembly.md)를 따르세요.

<p align="center">
  <img src="docs/images/01-front.png" width="380" alt="head V2 정면 스튜디오 렌더링">
  <img src="docs/images/03-right-45.png" width="380" alt="head V2 우측 앞 45° 반투명 구조 렌더링">
</p>

## 핵심 변경점 (이전 B25 대비)

| 항목 | 이전 B25 (아카이브) | 현재 **head V2** (`main`) |
| --- | --- | --- |
| **구동 아키텍처** | 5V XL330 + 12V XL430, OpenRB-150 + 커스텀 A5 PCBA | **6.0V 단일 계통** · `SCS0009` ×4 + `STS3215-C001` ×2 + **기성 Waveshare Adapter (A)** |
| **눈 기구** | 바닥 고정 모터 + 긴 수직핀 | **윌 코글리 요람 탑재형** 평행사변형 좌우 + 동축 3층 눈상하/눈꺼풀 |
| **턱 기구** | 복잡한 측면 연결부 | **동일 평면 4절 링크** (`X=±36.8`, 13·14번 너트 홈에 서포트 적용) + 대칭 지지암 |
| **출력 부품** | 18판 · 57개 | **본체 24개 (고유 형상 22종)** + 공차 게이지 1개 = **단품 25개** · STL 및 [3MF](print/3mf/README.md), 소형 부품 묶음 3판 별도 |
| **체결품** | 다규격 핀·베어링·외주축 | **육각홈 나사 5종 64개** (`M2×5` ~ `M3×20`) + 기성 M3 원통 부싱 11개 |
| **외피 크기** | 비균일 변형 | 원본 해골 **균일 1.15배** · 앞해골 외면 구멍 0개 · 뒤해골 4볼트 정비 덮개 |

## 바로 시작하기

| 순서 | 문서 · 파일 |
| --- | --- |
| **1. 웹 3D & 보고서** | [ATLAS head V2 보고서](https://ckh7488.github.io/showcase/reports/r5-head/) · [실시간 6축 3D 뷰어](https://ckh7488.github.io/showcase/reports/r5-head/v2/viewer.html) |
| **2. 출력 & 구매** | [00 게이지](print/3mf/00_Gauge.3mf) · [출력 순서와 파일](print/3mf/README.md) · [구매표](print/README.md) · [STL](print/stl/) |
| **3. 조립 & 배선** | [웹에서 읽기](docs/assembly.md) · [오프라인 그림·배선도](docs/assembly-wiring-guide.html) |
| **4. CAD & 검증** | [FreeCAD 조립본 (`cad/`)](cad/README.md) · [6.0V MuJoCo & 33쌍 간섭 검증 요약](spec/v2-audit-summary.md) |

## 저장소 구조

- [`cad/`](cad/) — 최종 FreeCAD 조립본 (`head-v2-eyes.FCStd`, `head-v2-jaw.FCStd`, `head-v2-full.FCStd`) 및 외피 메타데이터
- [`print/`](print/) — Bambu Studio 프로젝트 25개와 묶음 3판, 원본 STL 25개, 출력 안내 및 구매표
- [`scripts/`](scripts/) — CAD 생성기, 6.0V MuJoCo 6축 동역학 검증, STL 익스포터, 전 6축 33쌍 스윕 감사 스크립트
- [`simulation/`](simulation/) — 전용 6.0V / 7.4V MuJoCo MJCF 모델과 JSON 계산 결과
- [`spec/`](spec/) — 1층 사람 요구사항(`user-spec.md`), 2층 수치 기준(`conditions.md`), FDM 실수 모음집(`fdm-pitfalls.md`), V2 최종 감사 요약
- [`docs/`](docs/) — 오프라인 조립·배선 HTML 가이드 및 스튜디오/검증 렌더링 이미지

출력과 조립에는 스크립트가 필요 없습니다. [파일 확인과 재생성](scripts/README.md)에서 3MF·원본 STL 대조, CAD로부터 STL 내보내기, 6 V 시뮬레이션 재검증 방법을 확인할 수 있습니다.

## 검증 상태와 실물 확인 항목

**01·09번 D자 열쇠구멍 무응력 결합(PLA·PETG 공용), 02번·06번 개정, 22번 내부 보스 3곳 관통 및 하부 혀 +0.8 mm 상승, 나사 5종 통합을 CAD와 출력본에 반영했습니다.** 02번은 +20°에서 프레임 첫 접촉까지 3.84°가 남습니다. 06번은 모터를 중립에 두고 순정 혼만 얼굴 쪽으로 180° 돌립니다. 18·20·21·23번을 함께 바꿔 M3×12는 육각홈 접시머리만 20개 쓰며, 22번 보스 3곳이 관통되어 별도 나사 선별이 불필요합니다. 총 장착 수량은 64개입니다.

> **실물 확인 전입니다.** 06번 중앙 고정과 눈 총유격, 01·09·22번 3MF 슬라이스 미리보기를 확인하세요. [조립절차서](docs/assembly-wiring-guide.html)에 09번 +90° 무응력 결합, 10·11 체결 자세(25°), 15·16 선조립, 13·14 뺨 육각 포획 홈과 배선 확인을 반영했습니다. 00 게이지와 너트 홈을 먼저 확인하고, 무전원 가동과 개별 시험을 마친 뒤 6축 동시 구동을 검토하세요. [검수 결과와 이력](spec/v2-audit-summary.md)

### 이전 7단계 검증 이력

- **가상 검증 완료 (전 7단계 PASS):** 눈 `재검사.py` · 턱 · 목(실제 `ST3215.step` 41쌍 `0.0000 mm³`) · 전용 **6.0V MuJoCo 4.2** (정상 `582 g` 목 상하 피크 `19.3%` / RMS `57.0%`, 100% 솔리드 `910 g`+2×마찰도 피크 `28.8%` / RMS `81.8%` PASS) · **25/25 STL 방수·바닥면적 검사** · **전 6축 33쌍 교차 스윕 `FAIL = 0`** (최소 비베어링 `0.683 mm`).
- **실물 출력·통전 전 남은 벤치 확인:**
  1. `00` 공차 게이지(PETG HF, 약 23분)에서 `Ø5.2` 부싱·`Ø1.95` `M2×5` 직접 체결 먼저 확인 *(일괄 XY 구멍 확대 금지)*.
  2. `STS3215-C001` 양축 혼 바깥 폭 실측(`37.25` vs `36.4 mm`) 및 조립 후 목 유격 기준 초과 시 `0.1 mm` PET 시임 보정.
  3. **ST + SC 혼합 통신 사전 시험:** 두 계열을 한 버스에 연결하므로 ID를 각각 설정한 뒤 ST 1대 + SC 1대 혼합 읽기/쓰기와 `6.0V 5A` 기동 전류·말단 전압을 벤치에서 먼저 확인합니다. 분리 구성 시 두 번째 어댑터의 전원·통신 연결과 소프트웨어 포트를 따로 설정하고 재시험합니다.

## 이전 버전 (아카이브)

- **B25 + A5 서보 허브 (다이나믹셀 초도 시안):** [`legacy/r5-b25` 브랜치](https://github.com/ckh7488/head/tree/legacy/r5-b25) · [`r5-b25-a5-prototype` 태그](https://github.com/ckh7488/head/tree/r5-b25-a5-prototype)
- **이전 Codex R5 V2 시안 (1.30× 다이나믹셀):** [`codex/r5-v2` 브랜치](https://github.com/ckh7488/head/tree/codex/r5-v2)

## 모델 출처 및 라이선스

- 해골 외피·아래턱 메쉬는 BoneHub의 *Visible Human Full-Skeleton 3D Bone Models* 두개골·아래턱 스캔을 균일 1.15배 정합 및 내부 가공한 파생물입니다. ([원본 DOI](https://doi.org/10.57967/hf/10464) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/))
- `STS3215` 외형 검증에는 Waveshare / FEETECH 공식 STEP 및 `STS3215-C001` / `SCS0009` 사양서를 참조했습니다.
