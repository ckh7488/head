# head V2 최종 검증 요약 (7단계 파이프라인 전원 PASS)

2026-12-28 기준, 두 차례의 독립 외부 CAD/조립/전장 감사 지적 사항을 전부 반영하고 아래 7단계 검증 스크립트를 연속 실행해 **전원 `EXIT 0` (`FAIL = 0`)**을 확인했습니다.

## 최종 산출물 SHA-256

| 대상 파일 | SHA-256 |
| --- | --- |
| `cad/head-v2-eyes.FCStd` | `B33073540B73122D8CE682618793CEC0A1238174F2D28C3C07D3BFB9D0905DC5` |
| `cad/head-v2-jaw.FCStd` | `13A627B61E1F2419FF08FD0B0DC456BE56213597A5A8A356A8384C543A30F522` |
| `cad/head-v2-full.FCStd` | `99194D28A1334C78C03132432D116C8FD98F2C974F6A379F7A6F6452CDEA970F` |
| `scripts/build_v21_eyes_step3.py` | `19F5C883BD00648B1BDF90736B969CEC863F75D66446A5FB847FF71D2FA14535` |
| `scripts/build_v21_jaw.py` | `36439173040724489477C90E28AA6E1C509DFB169B9E0C21AAD24A2CB32D1CF1` |
| `scripts/build_v21_neck.py` | `491D56D5610DD1DFC1C1A1F89FFCEB8AACEFD06E8B1E94BB14B649081B9A095A` |
| `scripts/sim_v21_6axis_mujoco.py` | `84BBD7E1D3B2D6481F8078C66F1A4D165E43837D3EDFFDBE7E3AD24DBD99FA87` |
| `scripts/export_v21_print_pack.py` | `E29CF3D239A04415389491698B03E5893F4F27607E212E9FF55C90EB5551E3D0` |
| `scripts/audit_v21_full_6axis_sweep.py` | `CDE23B5A7D0039A731160CB00528C97754CFADBCE52315B1388BA67E39BDCAB6` |

## 1. 기구·조립·공구 접근 검증 ([`측정-neck-v21.json`](../simulation/측정-neck-v21.json))

| 검사 항목 | 실측 결과 | 기준 / 판정 |
| --- | --- | --- |
| 실제 `ST3215.step` 포함 정적 BRep 41쌍 | 최대 겹침 **`0.0000 mm³`** | `≤ 0.05 mm³` PASS |
| 양축 알루미늄 혼 밀착 틈 (좌우 / 상하 좌·우) | **`0.0000 / 0.0000 / 0.0000 mm`** | `≤ 0.02 mm` PASS |
| 목 상하 `+1.0 mm` 이탈 시 L-캡 잠금 부피 | **`186.7 mm³`** | `> 50 mm³` LOCKED |
| 3단계 물리 조립 경로 (`21번` `45°` 슬라이드 / `19번` 수직 하강 / `20번` 후면 삽입) | **`0.200 / 0.188 / 0.188 mm`** | 전 구간 무충돌 PASS |
| `17번` `6×12 mm` 출구 `4.7×9.9 mm` 5264-03 플러그 Z 통과 | 최소 **`0.650 mm`** | `≥ 0.65 mm` PASS |
| Waveshare 공식 STEP `4× M2×5` 나사 머리 ↔ 온보드 부품 | 최소 **`0.950 mm`** | `≥ 0.90 mm` PASS |
| 직선 육각렌치 공구 탐침 16곳 (보드 M2 머리 개별 Ø1.52×4 포함) | **16/16 `0.00 mm³`** | PASS |
| 포획 육각너트 11곳 직선 삽입 (`0..8 mm`) | 최대 겹침 **`0.0000 mm³`** | PASS |
| `09번` 눈꺼풀 바이저 (`-1.1 mm`/측 트림) ↔ 앞해골 | `0°` **`1.747 mm`** · `54°` **`1.043 mm`** | `≥ 0.50 mm` PASS |
| 전 6축 33쌍 교차 스윕 ([`측정-full-6axis-sweep.json`](../simulation/측정-full-6axis-sweep.json)) | **`FAIL = 0`** (`PASS 27 / TIGHT 6`, 비베어링 최소 **`0.683 mm`**, `Eye ↔ Spine+M3×20` **`0.724 mm`**) | `≥ 0.50 mm` PASS |
| Bambu Lab P2S 출력용 STL 25개 ([`print_manifest.json`](../print/print_manifest.json)) | **25/25 `bed_ok=True, WT=True, Z0=0.00`** (`~633 g` PLA) | READY |

## 2. 전용 6.0V MuJoCo 4.2 6축 동시 동역학 ([`측정-mujoco-6axis-6V.json`](../simulation/측정-mujoco-6axis-6V.json))

공식 `STS3215-C001` 6.0V 사양(실속 `16.5 kg·cm = 1618.1 N·mm`, 무부하 `252.1°/s`)과 `SCS0009` 6.0V 사양(실속 `225.6 N·mm`, 무부하 `600°/s`) 기준, 프로젝트 5절 한계(피크 50%, 연속 RMS 20%) 대조 결과입니다.

| 시나리오 (4초 6축 동시 동작 · 폐루프 잔차 `≤ 0.0010 mm`) | 목 상하 피크 | 목 상하 RMS (연속 20% 대비) | 턱 피크 / RMS | 전 축 판정 |
| --- | ---: | ---: | ---: | --- |
| **정상 출력 (`582.2 g` 머리)** | `312.2 N·mm` (**19.3%**) | `184.4 N·mm` (**57.0%**) | `16.7%` / `30.8%` | **PASS** |
| **100% 솔리드 최악 (`909.7 g` + 2× 마찰)** | `465.6 N·mm` (**28.8%**) | `264.6 N·mm` (**81.8%**) | `27.6%` / `51.2%` | **PASS** |
| **정적 최악 유지 (`Pitch +20°, Yaw +45°, Jaw +18°`)** | 정상 `225.1` (**69.5%**) | 솔리드 `310.2` (**95.8%**) | — | **PASS** |

<p align="center">
  <img src="../docs/images/mujoco-6axis-6V.png" width="760" alt="6.0V 6축 MuJoCo 토크 그래프">
</p>
<p align="center">
  <img src="../docs/images/sweep-6axis-33pairs.png" width="760" alt="전 6축 33쌍 교차 스윕 검증 결과">
</p>

## 3. 실물 벤치에서 확정할 항목 (가상 검증 외)

- `00` 공차 게이지 실물 출력 후 `Ø5.20` 부싱 회전 및 `Ø1.95` `M2×5` 나사 물림 확인(일괄 XY 구멍 확대 금지).
- `STS3215-C001` 실물 양축 원판 혼 바깥 폭(`37.25` vs `36.4 mm`) 1회 실측 및 조립 후 목 유격 기준 초과 시 `0.1 mm` PET 시임 보정.
- `6.0V 5A` 시험 전원 기동 전류·말단 전압·리셋 실측 및 **ST 1대 + SC 1대 혼합 버스 읽기/쓰기 시험**(이상 시 `Port 2` 40 cm 머리선 별도 어댑터 분리).
- `17번` 바닥받침 외곽 `4× Ø4.5` 볼트 고정 시 5 N 정수리 밀기 전복 조건 충족.
