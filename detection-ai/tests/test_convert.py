from detection_ai.label_convert import (
    CIGAR,
    EYE_CLOSED,
    EYE_OPEN,
    FACE,
    MOUTH_OPEN,
    PHONE,
    convert_annotation,
)


def make_annotation(boxes: dict) -> dict:
    defaults = {
        "Face": {"isVisible": False, "Position": [0, 0, 0, 0]},
        "Leye": {"isVisible": False, "Opened": False, "Position": [0, 0, 0, 0]},
        "Reye": {"isVisible": False, "Opened": False, "Position": [0, 0, 0, 0]},
        "Mouth": {"isVisible": False, "Opened": False, "Position": [0, 0, 0, 0]},
        "Cigar": {"isVisible": False, "Position": [0, 0, 0, 0]},
        "Phone": {"isVisible": False, "Position": [0, 0, 0, 0]},
    }
    defaults.update(boxes)
    return {
        "FileInfo": {"FileName": "t.jpg", "Width": 800, "Height": 1280, "Channel": 1},
        "ObjectInfo": {"KeyPoints": {"Count": 0, "Points": []}, "BoundingBox": defaults},
    }


def test_convert_visible_parts_success():
    annotation = make_annotation({
        "Face": {"isVisible": True, "Position": [275, 620, 556, 924]},
        "Leye": {"isVisible": True, "Opened": True, "Position": [317, 653, 388, 690]},
        "Reye": {"isVisible": True, "Opened": False, "Position": [438, 651, 519, 692]},
        "Mouth": {"isVisible": True, "Opened": True, "Position": [356, 791, 471, 836]},
    })
    lines = convert_annotation(annotation)
    class_ids = sorted(int(line.split()[0]) for line in lines)
    assert class_ids == [FACE, EYE_OPEN, EYE_CLOSED, MOUTH_OPEN]
    # face 좌표 검증: cx = (275+556)/2/800
    face_line = next(l for l in lines if l.startswith(f"{FACE} "))
    cx = float(face_line.split()[1])
    assert abs(cx - (275 + 556) / 2 / 800) < 1e-4


def test_convert_string_coordinates_success():
    """실제도로환경 라벨처럼 좌표/크기가 문자열이어도 변환된다."""
    annotation = make_annotation({
        "Face": {"isVisible": True, "Position": ["235.46", "771.40", "507.13", "1079.17"]},
    })
    annotation["FileInfo"]["Width"] = "720"
    annotation["FileInfo"]["Height"] = "1280"
    lines = convert_annotation(annotation)
    assert len(lines) == 1
    parts = lines[0].split()
    assert int(parts[0]) == FACE
    assert all(0.0 < float(v) <= 1.0 for v in parts[1:])


def test_convert_invisible_and_degenerate_boxes_excluded():
    """isVisible false 객체와 넓이 0 박스는 제외된다."""
    annotation = make_annotation({
        "Phone": {"isVisible": False, "Position": [10, 10, 100, 100]},
        "Cigar": {"isVisible": True, "Position": [50, 50, 50, 50]},  # 넓이 0
    })
    lines = convert_annotation(annotation)
    class_ids = [int(line.split()[0]) for line in lines]
    assert PHONE not in class_ids
    assert CIGAR not in class_ids
