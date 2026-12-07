# 1차 시험 출력 · stage7

**4판 · 예상 6:40:31.** P2S 0.4 mm · PETG HF · 0.20 mm · 총한도 8시간.

| 출력판 | 실물 시험 | 예상 시간 | 3MF·기록 |
| --- | --- | ---: | --- |
| P07 | 턱 구동부 전체 8점 | 0:57:53 | [3MF](plates/P07-jaw-drive.3mf) · [슬라이스](plates/P07-jaw-drive.json) |
| T02 | FrameA/B 내부 M3 결합부 2점 | 0:32:49 | [3MF](trial-plates/T02-frame-joint.3mf) · [슬라이스](trial-plates/T02-frame-joint.json) |
| T03 | 크래들 R·가이드 R와 외피·FrameA 국부 시험편 | 0:57:21 | [3MF](trial-plates/T03-cradle-R-entry.3mf) · [슬라이스](trial-plates/T03-cradle-R-entry.json) |
| J01 | 실제 장착용 아래턱 1점 | 4:12:28 | [3MF](reprint/J01-mandible.3mf) · [슬라이스](reprint/J01-mandible.json) |

## 작업대에서 확인

1. **턱.** ID6 혼, 크랭크 2개, 연결봉, 아래턱 팔 2개, 좌우 핀 자리를 보유 Ø4 체결품과 MR104로 전원 없이 맞춘다. 약 13° 열림 자세에서 핀 받침을 고정하고 무하중 위치를 기록한다. 상부 크랭크 축 토크 0.1 N·m를 걸었을 때 하중 방향의 연결봉 핀 중심 이동량을 기록한다. 연결봉 단품을 시험할 때는 같은 핀 지지와 링크 작용선으로 6.19 N를 건다. 해석값 **1.481 mm**, 실물 비교 기준 **0.3392 mm**. 자중에서의 열림각과 닫힘 접촉점도 기록한다. [하중·자세 근거](../design/jaw/v7/stiffness.json)
2. **분할 결합부.** T02의 A/B 단면을 대고, B 아래 육각 홈에 일반 M3 너트 2개를 넣는다. 위에서 M3×12 2개를 손으로 먼저 물리고 맞댐 틈·너트 헛돎·2.5 mm 렌치 접근을 확인한다. [FrameA 단면](trial-coupons/Joint-A.stl) · [FrameB 단면](trial-coupons/Joint-B.stl)
3. **크래들 R.** T03의 실제 크래들·가이드로 외피 병목과 FrameA 근접부의 치수를 대조한다. 국부 시험편 두 점은 좌표 기록의 `local_to_assembly_translation_mm`만큼 옮기면 원래 자리와 맞는다. 전체 경로는 최종 외피와 뼈대로 02–04 순서를 따라 **0.30 mm** 여유를 확인한다. [외피 병목](trial-coupons/CradleR-shell-entry.json) · [FrameA 근접부](trial-coupons/CradleR-FrameA-seat.json) · [크래들 R의 7개 반입 자세](figures/02b-cradle-R-route.png) · [그림 조립 순서](ASSEMBLY.md)

Ø3 강선과 굽힘 지그는 실물 처짐 확인 후 소유자가 결정한다. [23절](../../history/instruction-motion-first.md#23-설계-종료-2026-12-07-작성자-판정)
