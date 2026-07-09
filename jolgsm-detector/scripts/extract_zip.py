"""
AI-Hub 통제환경 bbox zip 4개를 D:\\ 안에서 CP949 명시로 해제.

Windows 기본 압축해제 및 zipfile 기본 UTF-8 디코딩은 파일명이 CP949로 저장된
한국 데이터셋에서 파일명이 깨질 수 있으므로, 각 엔트리 이름을 명시적으로
cp437 → cp949 재디코딩한다.

출력 구조:
    d:/JolGSM_data_set/extracted/
        train/
            images/   ← [원천]bbox(통제환경).zip
            labels/   ← [라벨]bbox(통제환경).zip
        val/
            images/
            labels/
"""

from __future__ import annotations

import sys
import zipfile
from pathlib import Path

SRC_ROOT = Path("d:/JolGSM_data_set/졸음운전 예방을 위한 운전자 상태 정보 영상")
DST_ROOT = Path("d:/JolGSM_data_set/extracted")

JOBS = [
    # (split, kind, zip_path, out_dir)
    ("train", "images", SRC_ROOT / "Training"   / "[원천]bbox(통제환경).zip", DST_ROOT / "train" / "images"),
    ("train", "labels", SRC_ROOT / "Training"   / "[라벨]bbox(통제환경).zip", DST_ROOT / "train" / "labels"),
    ("val",   "images", SRC_ROOT / "Validation" / "[원천]bbox(통제환경).zip", DST_ROOT / "val"   / "images"),
    ("val",   "labels", SRC_ROOT / "Validation" / "[라벨]bbox(통제환경).zip", DST_ROOT / "val"   / "labels"),
]


def _fix_name(raw: str) -> str:
    """zipfile이 EBCDIC/CP437로 읽은 이름을 CP949로 재디코딩. 이미 UTF-8이면 그대로."""
    try:
        return raw.encode("cp437").decode("cp949")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return raw


def extract(zip_path: Path, out_dir: Path) -> int:
    if not zip_path.exists():
        print(f"[SKIP] 파일 없음: {zip_path}")
        return 0

    out_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    with zipfile.ZipFile(zip_path) as zf:
        infos = zf.infolist()
        for info in infos:
            fixed_name = _fix_name(info.filename)
            if info.is_dir() or fixed_name.endswith("/"):
                continue
            target = out_dir / fixed_name
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src, open(target, "wb") as dst:
                dst.write(src.read())
            count += 1
            if count % 1000 == 0:
                print(f"    ... {count}개 해제 완료")
    return count


def main() -> None:
    if not SRC_ROOT.exists():
        print(f"[ERROR] 원본 폴더 없음: {SRC_ROOT}", file=sys.stderr)
        sys.exit(1)

    total = 0
    for split, kind, zip_path, out_dir in JOBS:
        print(f"[{split}/{kind}] {zip_path.name} → {out_dir}")
        n = extract(zip_path, out_dir)
        print(f"    총 {n}개 파일 해제\n")
        total += n

    print(f"완료: {total}개 파일 해제")


if __name__ == "__main__":
    main()
