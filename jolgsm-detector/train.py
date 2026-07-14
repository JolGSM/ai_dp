"""
RT-DETR-L 파인튜닝 학습 스크립트

실행:
  uv run python train.py           # 전체 학습 (25 epochs, batch=8)
  uv run python train.py --demo    # 데모 (5 epochs, batch=4)

CLI 실시간 출력:
  - ultralytics 기본 배치 진행 바 (배치별 속도·ETA)
  - 에포크 완료마다 Rich 종합 현황판 (전체 진행율·남은 시간·loss 추이)
"""

import argparse
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

from rich.columns import Columns
from rich.console import Console, Group
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    TaskProgressColumn,
    TextColumn,
    TimeElapsedColumn,
    TimeRemainingColumn,
)
from rich.rule import Rule
from rich.table import Table
from ultralytics import RTDETR

ROOT = Path(__file__).parent
YAML = ROOT / "data" / "dataset.yaml"
DEFAULT_WEIGHTS = ROOT / ".." / "runs" / "detect" / "runs" / "distraction_rtdetr" / "weights" / "best.pt"

console = Console()

# ── 학습 상태 ─────────────────────────────────────────────────────────
_total_epochs = 0
_train_start = 0.0
_epoch_start = 0.0
_epoch_times: list[float] = []
_history: list[dict] = []


# ── 표시 컴포넌트 ──────────────────────────────────────────────────────
def _epoch_bar(epoch: int, total: int) -> Progress:
    """전체 에포크 진행 바 (스냅샷 출력용)"""
    p = Progress(
        TextColumn("[bold blue]전체 진행"),
        BarColumn(bar_width=45),
        MofNCompleteColumn(),
        TaskProgressColumn(),
        TextColumn("  경과"),
        TimeElapsedColumn(),
        TextColumn("  남은"),
        TimeRemainingColumn(),
        console=console,
        expand=False,
    )
    task = p.add_task("", total=total, completed=epoch)
    # elapsed/remaining 계산을 위해 시작 시각 주입
    p._tasks[task].start_time = _train_start
    return p


def _make_history_table() -> Table:
    """에포크별 결과 추이 테이블"""
    t = Table(
        title="에포크별 학습 결과",
        border_style="blue",
        show_lines=True,
        header_style="bold cyan",
        expand=False,
    )
    t.add_column("Epoch", justify="center", width=7)
    t.add_column("giou↓", justify="right", width=8)
    t.add_column("cls↓", justify="right", width=8)
    t.add_column("Prec", justify="right", width=7, style="green")
    t.add_column("Recall", justify="right", width=7, style="green")
    t.add_column("mAP50", justify="right", width=8, style="bold yellow")
    t.add_column("mAP50-95", justify="right", width=9, style="yellow")
    t.add_column("소요", justify="right", width=6, style="dim")

    for m in _history:
        # loss 추이 화살표
        if len(_history) > 1 and m == _history[-1]:
            prev = _history[-2]
            arrow = "↓" if m["giou"] < prev["giou"] else "↑"
            giou_str = f"[green]{m['giou']:.4f}{arrow}[/]" if arrow == "↓" else f"[red]{m['giou']:.4f}{arrow}[/]"
        else:
            giou_str = f"{m['giou']:.4f}"

        t.add_row(
            f"{m['epoch']}/{_total_epochs}",
            giou_str,
            f"{m['cls']:.4f}",
            f"{m['P']:.4f}",
            f"{m['R']:.4f}",
            f"[bold]{m['mAP50']:.4f}[/]",
            f"{m['mAP50_95']:.4f}",
            f"{m['epoch_min']:.1f}m",
        )
    return t


def _make_eta_panel() -> Panel:
    """남은 학습 시간 예측 패널"""
    elapsed = time.time() - _train_start
    completed = len(_history)

    if _epoch_times:
        avg_sec = sum(_epoch_times) / len(_epoch_times)
        remaining = (_total_epochs - completed) * avg_sec
        eta_str = f"{remaining / 3600:.1f}시간" if remaining > 3600 else f"{remaining / 60:.0f}분"
        avg_str = f"{avg_sec / 60:.1f}분/에포크"
        total_est = (_total_epochs * avg_sec)
        total_str = f"{total_est / 3600:.1f}시간" if total_est > 3600 else f"{total_est / 60:.0f}분"
    else:
        eta_str = avg_str = total_str = "계산 중..."

    elapsed_str = f"{elapsed / 3600:.1f}시간" if elapsed > 3600 else f"{elapsed / 60:.0f}분"

    lines = [
        f"[cyan]경과[/]      {elapsed_str}",
        f"[cyan]에포크 평균[/] {avg_str}",
        f"[cyan]남은 예상[/]  [bold]{eta_str}[/]",
        f"[cyan]총 예상[/]   {total_str}",
    ]
    return Panel("\n".join(lines), title="[bold]시간 예측", border_style="green", padding=(0, 1))


def _make_loss_panel(metrics: dict) -> Panel:
    """최근 에포크 loss 패널"""
    if not _history:
        return Panel("[dim]없음[/]", title="Loss", border_style="dim")
    m = _history[-1]
    lines = [
        f"[cyan]giou_loss[/]  [bold white]{m['giou']:.4f}[/]",
        f"[cyan]cls_loss[/]   [bold white]{m['cls']:.4f}[/]",
        f"[cyan]mAP50[/]      [bold yellow]{m['mAP50']:.4f}[/]",
        f"[cyan]mAP50-95[/]   [bold yellow]{m['mAP50_95']:.4f}[/]",
    ]
    return Panel("\n".join(lines), title=f"[bold]Epoch {m['epoch']} 결과", border_style="magenta", padding=(0, 1))


def _print_epoch_dashboard(epoch: int, metrics: dict):
    """에포크 완료 후 종합 현황판 출력"""
    console.print()
    console.print(Rule(f"[bold cyan]Epoch {epoch}/{_total_epochs} 완료", style="cyan"))
    console.print(_epoch_bar(epoch, _total_epochs))
    console.print(Columns([_make_loss_panel(metrics), _make_eta_panel()], equal=True, expand=False))
    console.print(_make_history_table())
    console.print()


# ── Callbacks ─────────────────────────────────────────────────────────
def on_train_start(trainer):
    global _total_epochs, _train_start
    _total_epochs = trainer.epochs
    _train_start = time.time()

    info = Table.grid(padding=(0, 2))
    info.add_row("[cyan]모델[/]", "RT-DETR-L")
    info.add_row("[cyan]Epochs[/]", str(_total_epochs))
    info.add_row("[cyan]Batch[/]", str(trainer.args.batch))
    info.add_row("[cyan]imgsz[/]", str(trainer.args.imgsz))
    info.add_row("[cyan]Device[/]", "GPU 0")
    info.add_row("[cyan]데이터[/]", str(trainer.args.data))
    console.print(Panel(info, title="[bold]JolGSM RT-DETR-L 학습 시작", border_style="bold green"))
    console.print()


def on_train_epoch_start(trainer):
    global _epoch_start
    _epoch_start = time.time()


def on_fit_epoch_end(trainer):
    epoch_sec = time.time() - _epoch_start
    _epoch_times.append(epoch_sec)

    epoch = trainer.epoch + 1
    m = trainer.metrics or {}

    _history.append({
        "epoch": epoch,
        "giou": float(trainer.loss_items[0]) if trainer.loss_items is not None else 0.0,
        "cls": float(trainer.loss_items[1]) if trainer.loss_items is not None and len(trainer.loss_items) > 1 else 0.0,
        "P": float(m.get("metrics/precision(B)", 0)),
        "R": float(m.get("metrics/recall(B)", 0)),
        "mAP50": float(m.get("metrics/mAP50(B)", 0)),
        "mAP50_95": float(m.get("metrics/mAP50-95(B)", 0)),
        "epoch_min": epoch_sec / 60,
    })

    _print_epoch_dashboard(epoch, m)


def on_train_end(trainer):
    total_sec = time.time() - _train_start
    save_dir = getattr(trainer, "save_dir", "runs/")

    console.print(Rule("[bold green]학습 완료", style="green"))

    if _history:
        best = max(_history, key=lambda x: x["mAP50"])
        summary = Table(title="최종 요약", border_style="green", header_style="bold")
        summary.add_column("항목", style="cyan")
        summary.add_column("값", style="bold white")
        summary.add_row("Best mAP50", f"[bold yellow]{best['mAP50']:.4f}[/] (Epoch {best['epoch']})")
        summary.add_row("Best mAP50-95", f"{best['mAP50_95']:.4f}")
        summary.add_row("Best Precision", f"{best['P']:.4f}")
        summary.add_row("Best Recall", f"{best['R']:.4f}")
        summary.add_row("총 소요 시간", f"{total_sec / 3600:.2f}시간")
        summary.add_row("가중치 위치", str(save_dir) + "/weights/best.pt")
        console.print(summary)


# ── 메인 ──────────────────────────────────────────────────────────────
LAST_PT = ROOT / ".." / "runs" / "detect" / "runs" / "distraction_rtdetr" / "weights" / "last.pt"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="데모 모드 (5 epochs, batch=4)")
    parser.add_argument("--resume", action="store_true", help="중단된 전체 학습 이어받기 (last.pt 기준)")
    args = parser.parse_args()

    if args.resume:
        last_pt = LAST_PT.resolve()
        if not last_pt.exists():
            console.print(f"[red]오류: last.pt 없음 → {last_pt}[/]")
            return
        console.print(Panel(f"[cyan]체크포인트[/] {last_pt}", title="[bold]학습 재개", border_style="yellow"))
        model = RTDETR(str(last_pt))
        model.add_callback("on_train_start", on_train_start)
        model.add_callback("on_train_epoch_start", on_train_epoch_start)
        model.add_callback("on_fit_epoch_end", on_fit_epoch_end)
        model.add_callback("on_train_end", on_train_end)
        model.train(resume=True)
        return

    if not DEFAULT_WEIGHTS.exists():
        raise RuntimeError(f"Base checkpoint not found: {DEFAULT_WEIGHTS.resolve()}")

    model = RTDETR(str(DEFAULT_WEIGHTS))
    model.add_callback("on_train_start", on_train_start)
    model.add_callback("on_train_epoch_start", on_train_epoch_start)
    model.add_callback("on_fit_epoch_end", on_fit_epoch_end)
    model.add_callback("on_train_end", on_train_end)

    common = dict(
        data=str(YAML),
        imgsz=640,
        device=0,
        hsv_h=0.02,
        hsv_s=0.7,
        hsv_v=0.5,
        fliplr=0.5,
        degrees=10.0,
    )

    if args.demo:
        model.train(
            **common,
            epochs=5,
            batch=4,
            project="runs",
            name="demo",
            exist_ok=True,
            patience=0,
        )
    else:
        model.train(
            **common,
            epochs=25,
            batch=8,
            project="runs",
            name="distraction_rtdetr",
            exist_ok=False,
            patience=5,
        )


if __name__ == "__main__":
    main()
