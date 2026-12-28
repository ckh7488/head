# head V2 CAD 조립본 (`cad/`)

head V2의 FreeCAD 조립본 3종입니다. [조립 순서](../docs/assembly.md) · [검수와 실물 확인 항목](../spec/v2-audit-summary.md) · [STL 다시 내보내기](../scripts/README.md)

| 파일 | 구성 | SHA-256 (앞 8자리) |
| --- | --- | --- |
| [`head-v2-eyes.FCStd`](head-v2-eyes.FCStd) | 눈 좌우 평행사변형 + 눈상하 요람 + 동축 눈꺼풀 바이저(`-1.1 mm`/측) + 32×32 카메라 | `03D25BA0` |
| [`head-v2-jaw.FCStd`](head-v2-jaw.FCStd) | 동일 평면 4절 링크 턱 구동부 + 가공 아래턱 외피 + 눈 모듈 참조 | `A802BEDB` |
| [`head-v2-full.FCStd`](head-v2-full.FCStd) | **전체 6축 완성 조립본** (`2× STS3215` 목 + `21번` 척추 + `Waveshare Adapter (A)` + 앞/뒤/턱 외피 + 배선) | `3A32EB7A` |
| [`skull_meta_v2.json`](skull_meta_v2.json) | 균일 1.15배 해골 안와·턱관절 기준 좌표 메타데이터 | — |

**세 조립본의 눈 모듈은 동일합니다.** 02번 가로보 양끝에 여유 홈을 냈고 06번은 모터 위치와 출력 반경 13.50 mm를 유지한 채 순정 혼만 얼굴 쪽(−Y)으로 돌렸습니다. 05번 양끝 너트는 스패너가 뒤로 들어가도록 돌려 두었습니다. 06번 실물 혼의 치수와 중심 고정 여부는 [1단계](../docs/assembly-wiring-guide.html)에서 확인합니다.

전체 조립본의 18·20·21·23번은 육각홈 M3×12 접시머리 11개용입니다. 20번을 조인 뒤 목 상하 모터선을 배치하고 21번은 세 자리별로 나사를 선별합니다. [체결품과 실물 확인](../print/README.md)

최종 [22번 출력 파일](../print/stl/22_앞해골_풀가공.stl)은 전체 조립본의 `Shell_Front_Full`과 같은 양쪽 눈 홈 보강본입니다. 눈·턱 단독 파일의 `Shell_Front`는 척추와 덮개 체결부를 가공하기 전의 참조 형상입니다. [조립 가이드](../docs/assembly-wiring-guide.html) 7단계에서 진입 순서를 확인하세요.

배선은 위치를 보여 주는 참조입니다. 전체 조립본에서 머리 서보선이 19·23과 일부 겹치고, 턱 단독 파일에는 예전 직렬 연결이 남아 있습니다. 실제 분배기 위치와 선 경로는 [조립절차서 8단계](../docs/assembly-wiring-guide.html)에서 확인하세요.

## 외피 원천 및 라이선스

- 앞해골·뒤해골·아래턱 외피는 BoneHub의 *Visible Human Full-Skeleton 3D Bone Models*를 균일 1.15배로 정합한 뒤 내부 카메라 보스(4곳), 척추 3점 포획 너트 보스, 뒤덮개 4점 측면 볼트 자리, 아래턱 뺨 체결면을 가공한 단일 방수 메쉬입니다.
- 원본: <https://doi.org/10.57967/hf/10464> · 라이선스: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- 출력용으로 배치한 [STL 25개](../print/stl/)와 부품별 서포트를 설정한 [Bambu Studio 프로젝트](../print/3mf/README.md)가 있습니다.
