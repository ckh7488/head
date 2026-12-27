# head V2 CAD 조립본 (`cad/`)

FreeCAD 26.3에서 바로 열어 볼 수 있는 **head V2 최종 검증 CAD** 3종입니다.

| 파일 | 구성 | SHA-256 (앞 8자리) |
| --- | --- | --- |
| [`head-v2-eyes.FCStd`](head-v2-eyes.FCStd) | 눈 좌우 평행사변형 + 눈상하 요람 + 동축 눈꺼풀 바이저(`-1.1 mm`/측) + 32×32 카메라 | `B3307354` |
| [`head-v2-jaw.FCStd`](head-v2-jaw.FCStd) | 동일 평면 4절 링크 턱 구동부 + 가공 아래턱 외피 + 눈 모듈 참조 | `13A627B6` |
| [`head-v2-full.FCStd`](head-v2-full.FCStd) | **전체 6축 완성 조립본** (`2× STS3215` 목 + `21번` 척추 + `Waveshare Adapter (A)` + 앞/뒤/턱 외피 + 배선) | `99194D28` |
| [`skull_meta_v2.json`](skull_meta_v2.json) | 균일 1.15배 해골 안와·턱관절 기준 좌표 메타데이터 | — |

## 외피 원천 및 라이선스

- 앞해골·뒤해골·아래턱 외피는 BoneHub의 *Visible Human Full-Skeleton 3D Bone Models*를 균일 1.15배로 정합한 뒤 내부 카메라 보스(4곳), 척추 3점 포획 너트 보스, 뒤덮개 4점 측면 볼트 자리, 아래턱 뺨 체결면을 가공한 단일 방수 메쉬입니다.
- 원본: <https://doi.org/10.57967/hf/10464> · 라이선스: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- 바로 출력할 수 있는 바닥 밀착 STL 25개는 [`../print/stl/`](../print/stl/)에 들어 있습니다.
