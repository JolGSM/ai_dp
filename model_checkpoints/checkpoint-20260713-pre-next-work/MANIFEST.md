# checkpoint-20260713-pre-next-work

Purpose: checkpoint before the next development step.

Code base before checkpoint:

- Previous HEAD: `76da33d`
- Pending code changes at checkpoint time:
  - `jolgsm-detector/pyproject.toml`
  - `jolgsm-detector/uv.lock`

Model weights copied from:

- `runs/detect/runs/distraction_rtdetr/weights/best.pt`
- `runs/detect/runs/distraction_rtdetr/weights/last.pt`

Model weights stored at:

- `model_checkpoints/checkpoint-20260713-pre-next-work/best.pt`
- `model_checkpoints/checkpoint-20260713-pre-next-work/last.pt`

Restore weights:

```powershell
Copy-Item -LiteralPath model_checkpoints\checkpoint-20260713-pre-next-work\best.pt -Destination runs\detect\runs\distraction_rtdetr\weights\best.pt -Force
Copy-Item -LiteralPath model_checkpoints\checkpoint-20260713-pre-next-work\last.pt -Destination runs\detect\runs\distraction_rtdetr\weights\last.pt -Force
```

Restore code after Git tag is created:

```powershell
git checkout checkpoint-20260713-pre-next-work
```
