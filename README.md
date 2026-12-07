# R5 V2 로봇 헤드

**설계 완료, 시험 출력 1차 대기.** R5 V2는 원본 해골을 1.30배로 키운 외형 안에서 눈·눈꺼풀·목·턱을 움직이는 6축 전시 로봇입니다. 코의 USB 카메라로 사람을 보고 OpenRB-150이 모터를 제어합니다.

**[ATLAS에서 R5 조립·구동·배선·회로 열기](https://ckh7488.github.io/showcase/reports/r5-head/)**

<img src="mechanical/revisions/v2/release/review/views/01-front.png" width="420" alt="R5 V2 최종 CAD 전시 시점 정면">

[3D 뷰어와 조립 순서](mechanical/revisions/v2/release/viewer.html) · [장면 영상](web/v2/index.html#scenes) · [최종 통합 검사](mechanical/revisions/v2/release/review/FINAL-3.md)

## 제작 순서

| 단계 | 확인할 자료 |
| --- | --- |
| 1. 출력 | [출력판과 3MF](mechanical/revisions/v2/release/print/PLATES.md) · [부품 파일과 해시](mechanical/revisions/v2/release/manifest.json) |
| 2. 조립 | [그림 조립 순서](mechanical/revisions/v2/release/print/ASSEMBLY.md) · [체결재와 보유품](mechanical/revisions/v2/release/print/HARDWARE.md) |
| 3. 펌웨어 | [6축 환산표](mechanical/revisions/v2/release/firmware/firmware-table.md) · [OpenRB 변경안과 실측 가드](mechanical/revisions/v2/release/firmware/openrb-calibration-changes.md) |
| 4. 벤치 시험 | [1차 출력과 작업대 시험](mechanical/revisions/v2/release/print/TRIALS.md) |

1차 시험은 **턱 구동부와 아래턱**, **FrameA/B 내부 M3 결합부**, **오른쪽 크래들 반입부**를 확인합니다. 최종 CAD 검사에는 실패 0쌍과 **판정 미확인 2쌍**이 기록돼 있습니다. [시험 절차](mechanical/revisions/v2/release/print/TRIALS.md) · [실측 위치](mechanical/revisions/v2/release/review/remaining-details.md)

[제작 자료 전체](mechanical/revisions/v2/release/README.md) · [V2 완료 기준](spec/v2.md) · [설계 입력과 모델](mechanical/revisions/v2/release/design/README.md)

## 이전 판

- **B25** · [제작 자료](mechanical/revisions/b25/) · [B25 웹 화면](web/b25/index.html) · [초도 제작 태그](https://github.com/ckh7488/head/tree/r5-b25-a5-prototype)
- **B26** · [제작 자료](mechanical/revisions/b26/) · [오프라인 3D 조립](web/b26/R5-B26-assembly.html)
- **B24** · [B24·A1 검토 안내](REVIEW.md) · [B24 기구 자료](mechanical/revisions/b24/) · [기구 이력](mechanical/revisions/)
