"""Draw scale-matched anatomy views and two actual X sections of the layout."""
from argparse import ArgumentParser
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
import numpy as np
import trimesh as tr
from trimesh.ray.ray_pyembree import RayMeshIntersector

plt.rcParams.update({"font.family": ["Malgun Gothic", "DejaVu Sans"], "font.size": 10,
                     "axes.unicode_minus": False, "axes.edgecolor": "#adbbc1",
                     "axes.labelcolor": "#344650", "text.color": "#183039"})
BONES = ("#bdb3a1", "#d5996b", "#bdb3a1")
COLORS = {"base": "#9faeb5", "frame": "#22818b", "motor": "#215064", "stock": "#668593",
          "eye": "#adc9cf", "iris": "#267f8c", "lid": "#85649c", "jaw": "#c3744a",
          "board": "#348c68", "bone": "#bdb3a1"}


def ortho(models, side, limits, alpha=1):
    left, right, low, high = limits
    h, z = np.meshgrid(np.arange(left, right, .6), np.arange(low, high, .6))
    far = np.full(h.size, 300. if side else -300.)
    origins = np.c_[far, h.ravel(), z.ravel()] if side else np.c_[h.ravel(), far, z.ravel()]
    view = np.array((-1., 0., 0.) if side else (0., 1., 0.))
    light = np.array((.85, -.3, .43) if side else (-.35, -.85, .4))
    directions = np.broadcast_to(view, origins.shape)
    depth = np.full(len(origins), np.inf)
    image = np.ones((len(origins), 3))
    for mesh, color in models:
        points, rays, faces = RayMeshIntersector(mesh).intersects_location(origins, directions,
                                                                          multiple_hits=False)
        distance = (points - origins[rays]) @ view
        better = distance < depth[rays]
        idx = rays[better]
        depth[idx] = distance[better]
        shade = np.clip(.79 + .21 * (mesh.face_normals[faces[better]] @ light), .6, 1.)
        image[idx] = (1 - alpha) + alpha * np.asarray(matplotlib.colors.to_rgb(color)) * shade[:, None]
    return image.reshape((*h.shape, 3))


def axes(ax, limits, horizontal):
    ax.set_xlim(limits[:2])
    ax.set_ylim(limits[2:])
    ax.set_aspect("equal")
    ax.set_xlabel(horizontal + " (mm)")
    ax.set_ylabel("Z (mm)")
    ax.tick_params(labelsize=8, length=2)
    ax.grid(alpha=.16)


def compare(old, new, out, revised):
    fig, panels = plt.subplots(2, 2, figsize=(12, 10), layout="constrained",
                               gridspec_kw={"width_ratios": [210, 292]})
    v2_label = "V2 · 1.30× 외피 시안" if revised else "V2 · 원본 스캔 1.30×"
    for row, (model, inputs) in enumerate((("B26", old), (v2_label, new))):
        for col, side in enumerate((False, True)):
            ax = panels[row, col]
            limits = (-146, 146, -52, 256) if side else (-105, 105, -52, 256)
            ax.imshow(ortho(list(zip(inputs, BONES)), side, limits), extent=limits, origin="lower")
            axes(ax, limits, "Y" if side else "X")
            ax.set_title(model + (" 정측면 (+X)" if side else " 정면"), loc="left", fontweight="bold")
    fig.suptitle("B26과 R5 V2의 닫힘 기준 외형", fontweight="bold", fontsize=17)
    fig.supxlabel("같은 좌표와 축척 · V2 출처 BoneHub / Alavi & Asseln (CC BY 4.0)",
                  fontsize=9, color="#50656e")
    fig.savefig(out, dpi=160, facecolor="white")
    plt.close(fig)


def section(ax, mesh, x, color, width=1.25, linestyle="-"):
    segments = tr.intersections.mesh_plane(mesh, (1, 0, 0), (x, 0, 0))
    ax.add_collection(LineCollection(segments[:, :, 1:], colors=color, linewidths=width,
                                     linestyles=linestyle, zorder=4))


def pin(ax, yz, label, offset, color="#126776"):
    ax.scatter(*yz, s=36, edgecolor=color, facecolor="white", lw=1.2, zorder=9)
    ax.annotate(label, xy=yz, xytext=offset, textcoords="offset points",
                arrowprops={"arrowstyle": "-", "color": color, "lw": .8},
                fontsize=8.4, color=color, zorder=10,
                bbox={"fc": "white", "ec": "none", "alpha": .87, "pad": 1.4})


def sections(meshes, data, out):
    fig, (front, centre, side) = plt.subplots(
        1, 3, figsize=(17, 8.6), layout="constrained",
        gridspec_kw={"width_ratios": [220, 302, 302]},
    )
    xmin = -108
    front_limits = (xmin, -xmin, -158, 254)
    limits = (-150, 152, -158, 254)
    shell = ("CraniumFront", "Mandible", "CraniumRear")
    if "CraniumFront" not in meshes:
        shell = ("Cranium", "Mandible")
    source = [(meshes[name], color) for name, color in zip(shell, (BONES[0], BONES[1], "#a5b0bb"))]
    front.imshow(ortho(source, False, front_limits, .58), extent=front_limits, origin="lower")
    ids = ("Base", "YawRotor", "Mast", "Yoke07", "ID4Yaw", "ID5Pitch", "YawBearing6816",
           "HubA5", "OpenRB", "VaultRail", "HeadSpine", "CrossHead", "OrbitSupportL",
           "OrbitSupportR", "ID1EyeYaw", "ID2EyePitch", "GlobeL", "GlobeR", "PupilL", "PupilR",
           "ID3Blink", "LidL", "LidR", "BlinkShaft4", "BlinkLidLinkL", "BlinkLidLinkR",
           "ID6Jaw", "JawBearing", "JawDriveLink", "JawMotorHorn", "NoseCameraLens", "NoseCameraBoard",
           "RearBolt1", "RearBolt2")
    ids = [name for name in ids if name in meshes]
    fills = [(meshes[name], COLORS[data["parts"][name]["color"]]) for name in ids]
    image = ortho(fills, False, front_limits)
    mask = (image != 1.).any(axis=2)
    front.imshow(np.dstack((image, mask.astype(float) * .88)), extent=front_limits, origin="lower")
    left_eye, right_eye = np.array(data["eye_centers"])
    front.plot([left_eye[0], right_eye[0]], [left_eye[2]] * 2, "--", lw=1, color="#006976")
    front.annotate(f'안구 Ø{data.get("eye_diameter_mm", 28):g} / 중심 간격 {right_eye[0]-left_eye[0]:g}',
                   xy=(0, left_eye[2]), xytext=(0, 142), ha="center",
                   arrowprops={"arrowstyle": "-", "color": "#126776"}, fontsize=8.5,
                   bbox={"fc": "white", "ec": "none", "alpha": .9, "pad": 2})
    pin(front, (0, data["camera_front"][2]), "코 카메라", (-40, -18), "#244b66")
    pin(front, (-42, data["neck_pitch_pivot"][2]), "XL430 목 상하축", (-27, -30))
    if "RearBolt2" in meshes:
        xyz = meshes["RearBolt2"].bounds.mean(axis=0)
        pin(front, xyz[[0, 2]], "뒤 덮개 노출 M3", (20, 14), "#a14b32")
    pin(front, (0, data["base_yaw_pivot"][2]), "XL430 목 좌우축 ±55°", (-60, 14))
    cut_x = right_eye[0]
    front.axvline(cut_x, ls=(0, (2, 3)), lw=.75, color="#6d657c", zorder=5)
    front.text(cut_x + 2, 213, "우측 단면", fontsize=8, color="#5b486d")
    axes(front, front_limits, "X")
    front.set_title("정면 배치 · 구매품, 축, 연결부", loc="left", fontweight="bold")
    for ax, x in ((centre, 0), (side, cut_x)):
        for mesh, color in source:
            section(ax, mesh, x, color, width=1.15)
        for name in ids:
            lo, hi = meshes[name].bounds[:, 0]
            if lo < x < hi:
                section(ax, meshes[name], x, COLORS[data["parts"][name]["color"]], width=1.35)
        axes(ax, limits, "Y (앞 ←)")
    jaw_open = tr.transformations.rotation_matrix(np.radians(13), data["jaw_axis"], data["jaw_pivot"])
    section(centre, meshes["Mandible"].copy().apply_transform(jaw_open), 0, "#9f4f2b", 1.4, "--")
    if "contents" in data:
        chin = data["contents"]["chin"]
        a = chin["closed_mm"][1:]
        b = chin["open_13_deg_mm"][1:]
        centre.annotate("", xy=b, xytext=a, arrowprops={"arrowstyle": "->", "color": "#9f4f2b"})
        pin(centre, b, f'턱 +13° · 끝점 {chin["drop_at_13_deg_mm"]:.1f} mm 하강', (-30, -19), "#9f4f2b")
    centre.set_title("중앙 종단면 · X = 0", loc="left", fontweight="bold")
    side.set_title(f"우측 종단면 · X = {cut_x:+g} mm", loc="left", fontweight="bold")
    if "CraniumRear" in meshes:
        split = data["rear_split_y_mm"]
        side.plot((split, split), (52., 241.), "--", lw=1, color="#65768c")
        side.text(split + 4, 238, f"뒤 덮개 분할 Y=+{split:g}", fontsize=8, color="#506279")
    pin(centre, np.array(data["camera_front"])[1:], "코 카메라 · 광축 -Y", (18, -16), "#244b66")
    cam = np.array(data["camera_front"])[1:]
    centre.annotate("", xy=cam - (36, 0), xytext=cam,
                    arrowprops={"arrowstyle": "->", "color": "#215064", "linewidth": 1.2})
    pin(centre, np.array(data["neck_pitch_pivot"])[1:], "목 -15°~+6°", (16, -17))
    pin(centre, (data["base_yaw_pivot"][1], data["base_yaw_pivot"][2]),
        "6816 베어링 / XL430", (-84, -16))
    pin(centre, (100, -138), "A5 허브 단면", (-10, -25), "#24754f")
    pin(side, right_eye[1:], "눈 상하 ±8° / 좌우 ±20°", (12, 21))
    if "contents" in data:
        gaps = data["contents"]["sampled_clearance"]
        row = next(r for r in gaps["M2"] if r["parts"] == ["OrbitSupportR", "Cranium"])
        p = np.mean(row["points_mm"], axis=0)
        if np.isfinite(p).all():
            pin(side, p[1:], f'우측 눈 받침과 외피 {row["min_mm"]:.2f} mm\n(최근접점의 YZ 투영)',
                (19, 35), "#a14b32")
        row = next(r for r in gaps["M5"] if r["parts"] == ["Mandible", "Cranium"])
        p = np.mean(row["points_mm"], axis=0)
        pin(side, p[1:], f'턱·두개골 {row["min_mm"]:.3f} mm\n(최근접점의 YZ 투영)',
            (20, 16), "#a14b32")
    fig.suptitle("R5 V2 1단계 배치와 가동 검토", fontweight="bold", fontsize=17)
    fig.supxlabel("정면은 구매품 투영 · 종단면은 표기한 X에서 자른 선 · 가동각은 설계 목표",
                  fontsize=9, color="#50656e")
    fig.savefig(out, dpi=165, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    parser.add_argument("baseline_world", type=Path)
    parser.add_argument("check", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    data = json.loads(args.check.read_text(encoding="utf-8"))
    meshes = {key: tr.load_mesh(args.export / f"{key}.stl") for key in data["parts"]}
    b26_export = json.loads((args.baseline_world.parent / "cad_parts.json").read_text(encoding="utf-8"))
    if b26_export["source_sha256"] != data["b26_sha256"]:
        raise ValueError("Wrong B26 comparison export")
    old = [tr.load_mesh(args.baseline_world / f"{key}.stl")
           for key in ("Part073", "Jaw_30_moving_jaw", "Part074")]
    candidates = [meshes[n] for n in ("CraniumFront", "Mandible", "CraniumRear") if n in meshes]
    revised = "CraniumFront" in meshes
    compare(old, candidates if revised else [meshes["Cranium"], meshes["Mandible"]],
            args.out / "layout-outline.png", revised)
    sections(meshes, data, args.out / "layout-sections.png")
