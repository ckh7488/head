# head V2 · 6축 해골 로봇

코 안쪽에 숨긴 USB 카메라로 사람을 보고 눈이 먼저 움직인 뒤 목이 따라가는 **6축 해골 로봇(`head V2`)**입니다. 외주 금속 가공·맞춤 PCB 발주 없이 **3D 프린트 + 기성 Feetech 직렬 서보 6개 + Waveshare 어댑터 + 표준 육각볼트 6종(1.3 / 2.0 mm 렌치)**만으로 조립할 수 있게 처음부터 다시 설계했습니다.

**[ATLAS에서 head V2 보고서 · 실시간 3D 6축 뷰어 · 조립·배선 절차서 열기 ↗](https://ckh7488.github.io/showcase/reports/r5-head/)**

<p align="center">
  <img src="docs/images/01-front.png" width="380" alt="head V2 정면 스튜디오 렌더링">
  <img src="docs/images/03-right-45.png" width="380" alt="head V2 우측 앞 45° 반투명 구조 렌더링">
</p>

## 핵심 변경점 (이전 B25 대비)

| 항목 | 이전 B25 (아카이브) | 현재 **head V2** (`main`) |
| --- | --- | --- |
| **구동 아키텍처** | 5V XL330 + 12V XL430, OpenRB-150 + 커스텀 A5 PCBA | **6.0V 단일 계통** · `SCS0009` ×4 + `STS3215-C001` ×2 + **기성 Waveshare Adapter (A)** |
| **눈 기구** | 바닥 고정 모터 + 긴 수직핀 | **윌 코글리 요람 탑재형** 평행사변형 좌우 + 동축 3층 눈상하/눈꺼풀 |
| **턱 기구** | 복잡한 측면 연결부 | **동일 평면 4절 링크** (`X=±36.8`, 서포트 0 출력) + 대칭 지지암 |
| **출력 부품** | 18판 · 57개 | **본체 24개 (고유 형상 22종)** + 공차 게이지 1개 = **25개 STL (~633 g)** |
| **체결품** | 다규격 핀·베어링·외주축 | **표준 육각볼트 6종 64개** (`M2×5` ~ `M3×20`) + 기성 M3 원통 부싱 11개 |
| **외피 크기** | 비균일 변형 | 원본 해골 **균일 1.15배** · 앞해골 외면 구멍 0개 · 뒤해골 4볼트 정비 덮개 |

## 바로 시작하기

| 순서 | 문서 · 파일 |
| --- | --- |
| **1. 웹 3D & 보고서** | [ATLAS head V2 보고서](https://ckh7488.github.io/showcase/reports/r5-head/) · [실시간 6축 3D 뷰어](https://ckh7488.github.io/showcase/reports/r5-head/v2/viewer.html) |
| **2. 출력 & 구매** | [Bambu Lab P2S 출력 가이드 & 전체 BOM](print/README.md) · [25개 STL 폴더](print/stl/) |
| **3. 조립 & 배선** | [ATLAS 인터랙티브 조립·배선 절차서](https://ckh7488.github.io/showcase/reports/r5-head/v2/assembly-guide.html) · [오프라인 HTML](docs/assembly-wiring-guide.html) |
| **4. CAD & 검증** | [FreeCAD 조립본 (`cad/`)](cad/README.md) · [6.0V MuJoCo & 33쌍 간섭 검증 요약](spec/v2-audit-summary.md) |

## 저장소 구조

- [`cad/`](cad/) — 최종 FreeCAD 조립본 (`head-v2-eyes.FCStd`, `head-v2-jaw.FCStd`, `head-v2-full.FCStd`) 및 외피 메타데이터
- [`print/`](print/) — Bambu Lab P2S 바로 슬라이싱 가능한 방수 단일 STL 25개(`Zmin=0.00 mm`), 출력 가이드, 매니페스트
- [`scripts/`](scripts/) — CAD 생성기, 6.0V MuJoCo 6축 동역학 검증, STL 익스포터, 전 6축 33쌍 스윕 감사 스크립트
- [`simulation/`](simulation/) — 전용 6.0V / 7.4V MuJoCo MJCF 모델과 JSON 실측 결과
- [`spec/`](spec/) — 1층 사람 요구사항(`user-spec.md`), 2층 수치 기준(`conditions.md`), FDM 실수 모음집(`fdm-pitfalls.md`), V2 최종 감사 요약
- [`docs/`](docs/) — 오프라인 조립·배선 HTML 가이드 및 스튜디오/검증 렌더링 이미지

## 검증 상태와 실물 확인 항목

- **가상 검증 완료 (전 7단계 PASS):** 눈 `재검사.py` · 턱 · 목(실제 `ST3215.step` 41쌍 `0.0000 mm³`) · 전용 **6.0V MuJoCo 4.2** (정상 `582 g` 목 상하 피크 `19.3%` / RMS `57.0%`, 100% 솔리드 `910 g`+2×마찰도 피크 `28.8%` / RMS `81.8%` PASS) · **25/25 STL 방수·바닥면적 검사** · **전 6축 33쌍 교차 스윕 `FAIL = 0`** (최소 비베어링 `0.683 mm`).
- **실물 출력·통전 전 남은 벤치 확인:**
  1. `00` 공차 게이지(20분)에서 `Ø5.2` 부싱·`Ø1.95` `M2×5` 직접 체결 먼저 확인 *(일괄 XY 구멍 확대 금지)*.
  2. `STS3215-C001` 양축 혼 바깥 폭 실측(`37.25` vs `36.4 mm`) 및 조립 후 목 유격 기준 초과 시 `0.1 mm` PET 시임 보정.
  3. **ST + SC 혼합 통신 사전 시험:** Waveshare 공식 안내상 ST·SC 혼용을 권장하지 않으므로, 개별 ID 세팅 후 ST 1대 + SC 1대 혼합 읽기/쓰기와 `6.0V 5A` 기동 전류·말단 전압을 벤치에서 먼저 확인합니다(오류 시 `Port 2` 40 cm 머리선 1개만 별도 어댑터로 분리).

## 이전 버전 (아카이브)

- **B25 + A5 서보 허브 (다이나믹셀 초도 시안):** [`legacy/r5-b25` 브랜치](https://github.com/ckh7488/head/tree/legacy/r5-b25) · [`r5-b25-a5-prototype` 태그](https://github.com/ckh7488/head/tree/r5-b25-a5-prototype)
- **이전 Codex R5 V2 시안 (1.30× 다이나믹셀):** [`codex/r5-v2` 브랜치](https://github.com/ckh7488/head/tree/codex/r5-v2)

## 모델 출처 및 라이선스

- 해골 외피·아래턱 메쉬는 BoneHub의 *Visible Human Full-Skeleton 3D Bone Models* 두개골·아래턱 스캔을 균일 1.15배 정합 및 내부 가공한 파생물입니다. ([원본 DOI](https://doi.org/10.57967/hf/10464) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/))
- `STS3215` 외형 검증에는 Waveshare / FEETECH 공식 STEP 및 `STS3215-C001` / `SCS0009` 사양서를 참조했습니다.
