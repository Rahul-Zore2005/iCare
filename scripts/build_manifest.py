import csv
import json
import re
import shutil
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List


FILENAME_RE = re.compile(
    r"^(?P<plate>\d+)_.*?type_(?P<type>\d)\.(?P<ext>png|jpg|jpeg|bmp|tif|tiff|webp)$",
    re.IGNORECASE,
)


@dataclass
class Record:
    rel_path: str
    filename: str
    plate_id: int
    type_idx: int
    theme: str


def parse_record(base: Path, file: Path) -> Record | None:
    name = file.name
    m = FILENAME_RE.match(name)
    if not m:
        return None
    plate_id = int(m.group("plate"))
    type_idx = int(m.group("type"))
    theme = name.split("_")[1] if "_" in name else ""
    rel_path = str(file.relative_to(base).as_posix())
    return Record(rel_path=rel_path, filename=name, plate_id=plate_id, type_idx=type_idx, theme=theme)


def build_manifest(src_dir: Path, out_dir: Path) -> List[Record]:
    records: List[Record] = []
    for p in src_dir.rglob("*"):
        if p.is_file():
            rec = parse_record(src_dir, p)
            if rec:
                records.append(rec)
    records.sort(key=lambda r: (r.plate_id, r.type_idx, r.filename))

    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "manifest.csv"
    json_path = out_dir / "manifest.json"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(asdict(records[0]).keys()) if records else [
            "rel_path","filename","plate_id","type_idx","theme"
        ])
        w.writeheader()
        for r in records:
            w.writerow(asdict(r))
    with json_path.open("w", encoding="utf-8") as f:
        json.dump([asdict(r) for r in records], f, ensure_ascii=False, indent=2)
    return records


def copy_subset_for_web(records: List[Record], src_dir: Path, web_dir: Path, per_type: int = 12) -> None:
    # Copy a manageable subset into web assets for easy loading without server
    web_img_dir = web_dir / "plates"
    web_img_dir.mkdir(parents=True, exist_ok=True)

    picked: List[Record] = []
    counts: dict[tuple[int, int], int] = {}
    for r in records:
        key = (r.plate_id, r.type_idx)
        c = counts.get(key, 0)
        if c < per_type:
            counts[key] = c + 1
            picked.append(r)
            # copy
            src = src_dir / r.rel_path
            dst = web_img_dir / r.filename
            if not dst.exists():
                shutil.copy2(src, dst)

    # Write web manifest with relative paths rooted at web/plates
    web_manifest = [
        {
            "path": f"plates/{r.filename}",
            "plate_id": r.plate_id,
            "type_idx": r.type_idx,
            "theme": r.theme,
        }
        for r in picked
    ]
    with (web_dir / "plates_manifest.json").open("w", encoding="utf-8") as f:
        json.dump(web_manifest, f, ensure_ascii=False, indent=2)


def main() -> None:
    if len(sys.argv) < 3:
        print("Usage: python scripts/build_manifest.py <SRC_DIR> <OUT_DIR> [--copy-web web_dir] [--per-type N]")
        sys.exit(1)
    src_dir = Path(sys.argv[1]).expanduser()
    out_dir = Path(sys.argv[2]).expanduser()
    records = build_manifest(src_dir, out_dir)
    print(f"Found {len(records)} images. Wrote manifest to {out_dir}.")

    if "--copy-web" in sys.argv:
        idx = sys.argv.index("--copy-web")
        web_dir = Path(sys.argv[idx + 1])
        per_type = 12
        if "--per-type" in sys.argv:
            pidx = sys.argv.index("--per-type")
            per_type = int(sys.argv[pidx + 1])
        copy_subset_for_web(records, src_dir, web_dir, per_type=per_type)
        print(f"Copied subset to {web_dir/ 'plates'} and wrote plates_manifest.json")


if __name__ == "__main__":
    main()


