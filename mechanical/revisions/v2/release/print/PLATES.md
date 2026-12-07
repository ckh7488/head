# R5 V2 최종 출력판 · stage7

**신규 출력 7판 · 36점.** P2S 0.4 mm · Bambu PETG HF · 0.20 mm · 예상 11:34:28.

기존 출력물을 다시 만들 때 쓰는 선택 배치 12판도 함께 제공한다. 모든 판은 최대 **14:34:35**, 슬라이서 판 경고 0건이다.

CAD 간섭 판정 실패 0쌍, 미확인 2쌍. 턱 연결봉은 0.1 N·m 해석에서 **1.481 mm / 한도 0.3392 mm**여서 1차 출력에서 확인한다. [통합 판정](../review/FINAL-3.md)

[그림 조립 순서](ASSEMBLY.md) · [체결재](HARDWARE.md) · [1차 시험](TRIALS.md) · [판과 해시](plate-index.json)

## 신규 출력

| 판 | 부품 | 예상 시간 | 재료 | 파일 |
| --- | --- | ---: | ---: | --- |
| P01 왼쪽 본체 | 1점 · FrameA | 4:09:00 | 63.4 g | [3MF](plates/P01-frame-A.3mf) · [기록](plates/P01-frame-A.json) |
| P02 오른쪽 뼈대 | 1점 · FrameB | 1:15:53 | 12.0 g | [3MF](plates/P02-frame-B.3mf) · [기록](plates/P02-frame-B.json) |
| P03 좌우 크래들·ID1 브리지·가이드 | 5점 · PitchCradle_L, PitchCradle_R, PitchCradleBridge, PitchGuide_L, PitchGuide_R | 1:17:51 | 13.1 g | [3MF](plates/P03-cradles.3mf) · [기록](plates/P03-cradles.json) |
| P04 안구 암·좌우/상하 구동 | 7점 · GlobeYawArm_L, GlobeYawArm_R, YawTie, ID1_Horn, ID2_Horn, ID2_MotorMount, PitchLink | 1:44:22 | 23.7 g | [3MF](plates/P04-eye-drive.3mf) · [기록](plates/P04-eye-drive.json) |
| P05 눈꺼풀 링크·C3 구동 | 8점 · BlinkLink_L, BlinkLink_R, BlinkCentralLink, C3Crank_C, C3Crank_L, C3Crank_R, ID3_Horn, ID3_MotorMount | 1:04:09 | 11.5 g | [3MF](plates/P05-blink-drive.3mf) · [기록](plates/P05-blink-drive.json) |
| P06 눈꺼풀 크랭크·핀/베어링 받침 | 6점 · LidCrank_L, LidCrank_R, LidPinSeat_L, LidPinSeat_R, MR104Seat_L, MR104Seat_R | 1:05:21 | 10.3 g | [3MF](plates/P06-blink-seats.3mf) · [기록](plates/P06-blink-seats.json) |
| P07 턱 구동부 전체 | 8점 · ID6Horn, ID6UpperCrank, TMJLowerCrank, JawBentPushrod, MandibleArmL, MandibleArmR, JawPinSeatL, JawPinSeatR | 0:57:53 | 11.3 g | [3MF](plates/P07-jaw-drive.3mf) · [기록](plates/P07-jaw-drive.json) |

## 기존 형상 재출력용

| 판 | 부품 | 예상 시간 | 재료 | 파일 |
| --- | --- | ---: | ---: | --- |
| F01 외피 relieved-v2 | 1점 · Cranium | 14:34:35 | 298.0 g | [외피 STL](../parts/CraniumBodyB-relieved-v2.stl) · 3MF 55.94 MB 별도 보관 · [기록](reprint/F01-shell-relieved-v2.json) |
| F02 정수리 뚜껑 B | 1점 · CraniumCap | 9:46:39 | 212.1 g | [3MF](reprint/F02-cap-B.3mf) · [기록](reprint/F02-cap-B.json) |
| F03 홈 TopDeck | 1점 · TopDeck | 1:06:31 | 40.0 g | [3MF](reprint/F03-TopDeck-groove.3mf) · [기록](reprint/F03-TopDeck-groove.json) |
| F04 목 기둥·고정 스토퍼 | 2점 · Mast, StopFixed | 6:03:09 | 168.7 g | [3MF](reprint/F04-neck-mast-stop.3mf) · [기록](reprint/F04-neck-mast-stop.json) |
| F05 목 좌우 고정축 받침 | 3점 · BearingSeat, YawBracketL, YawBracketR | 2:13:49 | 62.0 g | [3MF](reprint/F05-neck-yaw-fixed.3mf) · [기록](reprint/F05-neck-yaw-fixed.json) |
| F06 로터·요크·상하축 결합부 | 4점 · YawRotor, Yoke07, ID5PlugGuide, PitchCoupling | 5:34:47 | 101.5 g | [3MF](reprint/F06-neck-yaw-pitch.3mf) · [기록](reprint/F06-neck-yaw-pitch.json) |
| S01 받침 하부 | 1점 · Base | 7:33:31 | 233.9 g | [3MF](reprint/S01-base-cup.3mf) · [기록](reprint/S01-base-cup.json) |
| S02 카메라 받침·케이블 덮개 | 2점 · NoseCameraCarrier, CameraCableCover | 0:58:57 | 10.3 g | [3MF](reprint/S02-camera-carrier-cover.3mf) · [기록](reprint/S02-camera-carrier-cover.json) |
| S03 외피 보스 | 3점 · BossLeft, BossRight, BossRear | 0:29:38 | 10.5 g | [3MF](reprint/S03-shell-bosses.3mf) · [기록](reprint/S03-shell-bosses.json) |
| O02 좌우 홍채 | 2점 · IrisL, IrisR | 0:09:03 | 0.2 g | [3MF](reprint/O02-irises.3mf) · [기록](reprint/O02-irises.json) |
| O03 좌우 동공 | 2점 · PupilL, PupilR | 0:07:47 | 0.1 g | [3MF](reprint/O03-pupils.3mf) · [기록](reprint/O03-pupils.json) |
| J01 장착부가 있는 아래턱 | 1점 · Mandible | 4:12:28 | 89.6 g | [3MF](reprint/J01-mandible.3mf) · [기록](reprint/J01-mandible.json) |

P04의 `GlobeYawArm_L/R`은 안구가, P06의 `LidCrank_L/R`은 눈꺼풀이 한 몸으로 들어 있다. 홍채와 동공은 별도 선택 출력이다. [눈 출력 형상](../design/eyes/v6/other_parts.py)

stage7에 `retained`로 등록된 모터·PCB·케이블·금속 축·베어링·볼트/너트는 조립품으로 사용한다. 외피·뚜껑·홈 TopDeck 및 유지할 출력 형상은 원본 STL 해시를 대조했다. [확정 부품 인벤토리](../manifest.json)

F01 원본 3MF의 파일명과 해시는 [누락 목록](../manifest.json)에 있다. 재출력에는 위 외피 STL과 슬라이스 기록을 사용한다.
