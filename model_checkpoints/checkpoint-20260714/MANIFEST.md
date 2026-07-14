# checkpoint-20260714

Purpose: checkpoint after study attitude fine-tuning and revert to stable baseline.

Code base before checkpoint:

- Previous HEAD: `6656981`
- Pending code changes at checkpoint time:
  - `jolgsm-detector/train.py` (load from existing best.pt instead of rtdetr-l.pt)
  - `jolgsm-detector/finetune_study.py` (untracked — study attitude fine-tune entrypoint)

Model weights copied from:

- `runs/detect/runs/distraction_rtdetr/weights/best.pt`
- `runs/detect/runs/distraction_rtdetr/weights/last.pt`

Model weights stored at:

- `model_checkpoints/checkpoint-20260714/best.pt`
- `model_checkpoints/checkpoint-20260714/last.pt`

Restore weights:

```powershell
Copy-Item -LiteralPath model_checkpoints\checkpoint-20260714\best.pt -Destination runs\detect\runs\distraction_rtdetr\weights\best.pt -Force
Copy-Item -LiteralPath model_checkpoints\checkpoint-20260714\last.pt -Destination runs\detect\runs\distraction_rtdetr\weights\last.pt -Force
```

Restore code after Git tag is created:

```powershell
git checkout checkpoint-20260714
```
