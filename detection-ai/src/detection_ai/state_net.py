"""눈 감김/입 벌림 분류 모델 (MobileNetV3-Small, 약 1.52M 파라미터)과 크롭 규칙."""

import cv2
import numpy as np
import torch
from torch import nn
from torchvision.models import MobileNet_V3_Small_Weights, mobilenet_v3_small

INPUT_SIZE = 96
CROP_SCALE = 1.6                # 눈/입 가로 길이 대비 크롭 한 변
TASKS = ("eye", "mouth")        # 모델 출력 순서: eye_closed, mouth_open


def square_crop(image: np.ndarray, cx: float, cy: float, side: float, size: int) -> np.ndarray:
    """(cx, cy) 중심 정사각형을 size x size로 자른다. 화면 밖은 가장자리 픽셀로 채운다."""
    half = side / 2
    x0, y0 = int(round(cx - half)), int(round(cy - half))
    x1, y1 = max(int(round(cx + half)), x0 + 1), max(int(round(cy + half)), y0 + 1)
    h, w = image.shape[:2]
    pad = max(0, -x0, -y0, x1 - w, y1 - h)
    if pad:
        image = cv2.copyMakeBorder(image, pad, pad, pad, pad, cv2.BORDER_REPLICATE)
    crop = image[y0 + pad:y1 + pad, x0 + pad:x1 + pad]
    return cv2.resize(crop, (size, size),
                      interpolation=cv2.INTER_AREA if side > size else cv2.INTER_LINEAR)


class StateNet(nn.Module):
    """입력 0~255 (N,3,96,96), 출력 로짓 (N,2) = [eye_closed, mouth_open].

    학습 데이터는 근적외선(흑백), 실사용은 컬러 웹캠이므로 모델 안에서 항상 흑백으로 바꾼다.
    """

    def __init__(self, pretrained: bool = False) -> None:
        super().__init__()
        weights = MobileNet_V3_Small_Weights.DEFAULT if pretrained else None
        self.net = mobilenet_v3_small(weights=weights)
        self.net.classifier[3] = nn.Linear(self.net.classifier[3].in_features, len(TASKS))
        self.register_buffer("mean", torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1))
        self.register_buffer("std", torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        gray = x.mean(1, keepdim=True) / 255
        return self.net((gray - self.mean) / self.std)
