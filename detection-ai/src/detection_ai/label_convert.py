"""AI Hub bbox 라벨 JSON -> YOLO 형식 변환 로직.

데이터 특성:
- 좌표/크기 값이 파일에 따라 str("235.46") 또는 int/float로 섞여 있음
- Leye/Reye는 Opened 여부에 따라 eye_open/eye_closed 클래스로 통합
- isVisible이 false인 객체는 라벨에서 제외
"""

CLASS_NAMES = ["face", "eye_open", "eye_closed", "mouth_open", "mouth_closed", "phone", "cigar"]

FACE = 0
EYE_OPEN = 1
EYE_CLOSED = 2
MOUTH_OPEN = 3
MOUTH_CLOSED = 4
PHONE = 5
CIGAR = 6


def _to_float(value) -> float:
    return float(value)


def _to_bool(value) -> bool:
    if isinstance(value, str):
        return value.strip().lower() in ("true", "1")
    return bool(value)


def _yolo_line(class_id: int, position, width: float, height: float) -> str | None:
    """[xtl, ytl, xbr, ybr] -> 'class cx cy w h' (정규화). 유효하지 않으면 None."""
    xtl, ytl, xbr, ybr = (_to_float(v) for v in position)
    if xbr <= xtl or ybr <= ytl:
        return None
    # 이미지 경계로 클리핑
    xtl, xbr = max(0.0, xtl), min(width, xbr)
    ytl, ybr = max(0.0, ytl), min(height, ybr)
    if xbr <= xtl or ybr <= ytl:
        return None
    cx = (xtl + xbr) / 2 / width
    cy = (ytl + ybr) / 2 / height
    w = (xbr - xtl) / width
    h = (ybr - ytl) / height
    return f"{class_id} {cx:.6f} {cy:.6f} {w:.6f} {h:.6f}"


def convert_annotation(annotation: dict) -> list[str]:
    """라벨 JSON dict -> YOLO 라벨 라인 목록."""
    file_info = annotation["FileInfo"]
    width = _to_float(file_info["Width"])
    height = _to_float(file_info["Height"])
    boxes = annotation["ObjectInfo"]["BoundingBox"]

    lines: list[str] = []

    def add(obj_name: str, class_id: int, opened_class_id: int | None = None) -> None:
        obj = boxes.get(obj_name)
        if not obj or not _to_bool(obj.get("isVisible", False)):
            return
        cid = class_id
        if opened_class_id is not None:
            cid = class_id if _to_bool(obj.get("Opened", False)) else opened_class_id
        line = _yolo_line(cid, obj["Position"], width, height)
        if line:
            lines.append(line)

    add("Face", FACE)
    add("Leye", EYE_OPEN, EYE_CLOSED)
    add("Reye", EYE_OPEN, EYE_CLOSED)
    add("Mouth", MOUTH_OPEN, MOUTH_CLOSED)
    add("Phone", PHONE)
    add("Cigar", CIGAR)
    return lines
