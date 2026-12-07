# R5 V2 설계 입력

눈 v6은 [눈 v4의 동결 기구학](eyes/v4/params.toml)에 [v6 장착 치수](eyes/v6/params.toml)를 더했다. [턱 v7 치수](jaw/v7/params.toml)는 v7 부품 인벤토리의 크랭크 반지름, 핀 좌표, 연결봉 단면과 기존 1:1 구동값을 담고 있다. [축 방향과 운용값](spec/axes.toml)

[눈 CAD 생성기](eyes/v6/gen_cad.py)와 [분할 전 섀시 생성기](chassis/gen_chassis.py)는 FreeCAD용이다. 분할 형상은 [FrameA](../parts/FrameA.stl), [FrameB](../parts/FrameB.stl)와 [결합 기록](chassis/v7/candidate.json)을 사용한다. 역사적 라우팅·검사 스크립트의 원본 입력은 `archive:` 식별자로 표시했다.

[장면 합격표](scenes-v3/STATUS.md)와 [MuJoCo 모델](scenes-v3/assembly.xml)은 단계 4의 동결 자료다. XML의 메쉬 경로는 이 패키지 기준으로 바꿨다. `scenes-v3/traces/`에 저장 자세가 있고, 최종 CAD 등록과 반입 경로는 [통합 검사](../review/FINAL-3.md)에 있다.

[공간 지도 설명](spec/space-map.json) · [공간 지도 배열](spec/space-map.npz) · [정면](spec/figures/space-map-front.png) · [측면](spec/figures/space-map-side.png) · [위](spec/figures/space-map-top.png). 공간 지도는 단계 1 기록이며 최종 CAD 간섭 판정은 통합 검사에서 확인한다.
