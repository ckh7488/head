"""Build or verify the offline print kit from the checked-in 3MF files."""

import argparse
import hashlib
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
PROJECTS = ROOT / "print/3mf"
ARCHIVE = ROOT / "download/Head-V2-P2S-PETG-HF.zip"
GUIDES = (
    "START.html", "docs/assembly.md", "docs/assembly-wiring-guide.html",
    "print/README.md", "print/fasteners.csv", "print/3mf/README.md",
    "print/3mf/index.html", "print/3mf/manifest.json",
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def contents():
    manifest = json.loads((PROJECTS / "manifest.json").read_text(encoding="utf-8"))
    jobs = {job["id"]: job for job in manifest["jobs"]}
    names = [f"{i:02d}" for i in range(25)]
    require(len(manifest["jobs"]) == 28 and set(jobs) == set(names + list("ABC")),
            "Expected 25 singles and three grouped projects")
    order = manifest["recommended_order"]
    parts = [part for key in order for part in jobs[key]["parts"]]
    require(len(order) == 18 and sorted(parts) == names, "Incorrect quantities on recommended plates")
    require(all(jobs[k]["parts"] == [k] for k in names), "Mislabeled single project")
    expected = {job["file"] for job in jobs.values()}
    found = {p.relative_to(PROJECTS).as_posix() for p in PROJECTS.rglob("*.3mf")}
    require(len(expected) == 28 and expected == found, "3MF file list differs from manifest")
    sources = {p.name: p for p in (ROOT / "print/stl").glob("*.stl")}
    require(len(sources) == 25, "Expected 25 source STLs")
    result = {}
    for job in jobs.values():
        p = PROJECTS / job["file"]
        data = p.read_bytes()
        require(hashlib.sha256(data).hexdigest() == job["sha256"], f"Changed 3MF: {p.name}")
        require([m["no"] for m in job["meshes"]] == job["parts"], f"Part list: {p.name}")
        for mesh in job["meshes"]:
            src = sources[mesh["stl"]]
            require(src.name.startswith(mesh["no"] + "_") and
                    hashlib.sha256(src.read_bytes()).hexdigest() == mesh["stl_sha256"],
                    f"Changed STL: {src.name}")
        result[p.relative_to(ROOT).as_posix()] = data

    for name in GUIDES:
        # Preserve the CSV byte-order mark but normalize Git checkout line endings.
        text = (ROOT / name).read_text(encoding="utf-8")
        if name.endswith(".md"):
            # CAD and raw STLs are only in the full repository.
            text = re.sub(r"\[([^\]]+)\]\((?:stl/[^)]*|\.\./cad/README\.md)\)", r"\1", text)
        result[name] = text.encode("utf-8")
    result["시작하기.txt"] = (
        "압축을 모두 풀고 START.html을 여세요.\n"
        "첫 출력은 00 게이지입니다. Bambu Studio에서 프로젝트로 열고 기종과 재료를 확인하세요.\n"
        "P2S · 0.4 mm 노즐 · 텍스처 PEI · Bambu PETG HF 기준입니다.\n"
        "18판 순서에 게이지가 포함됩니다. 묶음판과 해당 단품을 중복 출력하지 마세요.\n"
        "출력 체크리스트는 print/3mf/index.html, 그림과 배선도는 docs/assembly-wiring-guide.html입니다.\n"
        "실물 검증은 진행 전입니다. 출력 기록과 모델 출처는 print/3mf/README.md에 있습니다.\n"
    ).encode("utf-8-sig")
    return result


def verify(path, files):
    with ZipFile(path) as archive:
        require(sorted(archive.namelist()) == sorted(files), "Unexpected archive contents")
        for name, data in files.items():
            require(archive.read(name) == data, f"Stale archive member: {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify without writing anything")
    args = parser.parse_args()
    files = contents()
    if args.check:
        verify(ARCHIVE, files)
    else:
        ARCHIVE.parent.mkdir(exist_ok=True)
        with TemporaryDirectory(dir=ARCHIVE.parent) as tmp:
            candidate = Path(tmp) / ARCHIVE.name
            with ZipFile(candidate, "w") as archive:
                for name, data in files.items():
                    archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
            verify(candidate, files)
            candidate.replace(ARCHIVE)
    print(f"Verified {ARCHIVE.name}: 28 projects, 25 source meshes, 18 recommended plates")


if __name__ == "__main__":
    main()
