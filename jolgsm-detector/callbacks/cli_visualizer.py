"""
ultralytics 콜백 기반 CLI 학습 시각화.

표시 내용:
  - 에포크 / 배치 프로그레스 바 + ETA
  - 에포크별 loss · mAP 지표 테이블 (최근 12행)
  - 학습 종료 후 총 소요 시간 요약
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from rich import box
from rich.console import Console, Group
from rich.live import Live
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    TextColumn,
    TimeElapsedColumn,
    TimeRemainingColumn,
)
from rich.table import Table

_TABLE_MAX_ROWS = 12


@dataclass
class _EpochRow:
    epoch: int
    box_loss: float = 0.0
    cls_loss: float = 0.0
    dfl_loss: float = 0.0
    map50: float = 0.0
    map50_95: float = 0.0
    duration: float = 0.0


class CLIVisualizer:
    def __init__(self) -> None:
        self._console = Console()
        self._train_start: float = 0.0
        self._epoch_start: float = 0.0
        self._pending_losses: list[float] = []
        self._history: list[_EpochRow] = []
        self._live: Live | None = None

        self._progress = Progress(
            TextColumn("[bold cyan]{task.description:<8}"),
            BarColumn(bar_width=42),
            MofNCompleteColumn(),
            TextColumn("[green]{task.percentage:>5.1f}%"),
            TimeElapsedColumn(),
            TextColumn("[yellow]ETA"),
            TimeRemainingColumn(),
            console=self._console,
        )
        self._epoch_task = self._progress.add_task("Epoch", total=1)
        self._batch_task = self._progress.add_task("Batch", total=1)

    # ── 렌더링 ────────────────────────────────────────────────

    def _make_table(self) -> Table:
        t = Table(
            box=box.SIMPLE_HEAVY,
            show_header=True,
            header_style="bold magenta",
        )
        t.add_column("Epoch",     justify="right", width=7)
        t.add_column("box_loss",  justify="right", width=9)
        t.add_column("cls_loss",  justify="right", width=9)
        t.add_column("dfl_loss",  justify="right", width=9)
        t.add_column("mAP50",     justify="right", width=7)
        t.add_column("mAP50-95",  justify="right", width=10)
        t.add_column("time",      justify="right", width=7)

        for row in self._history[-_TABLE_MAX_ROWS:]:
            t.add_row(
                str(row.epoch),
                f"{row.box_loss:.4f}",
                f"{row.cls_loss:.4f}",
                f"{row.dfl_loss:.4f}",
                f"{row.map50:.4f}",
                f"{row.map50_95:.4f}",
                f"{row.duration:.0f}s",
            )
        return t

    def _render(self) -> Panel:
        return Panel(
            Group(self._progress, self._make_table()),
            title="[bold blue]JolGSM Detector — RT-DETR Training",
            border_style="blue",
        )

    # ── ultralytics 콜백 ──────────────────────────────────────

    def on_train_start(self, trainer) -> None:
        self._train_start = time.time()
        self._progress.reset(self._epoch_task, total=trainer.epochs, completed=0)
        self._live = Live(
            self._render(),
            console=self._console,
            refresh_per_second=4,
        )
        self._live.start()

    def on_train_epoch_start(self, trainer) -> None:
        self._epoch_start = time.time()
        nb = getattr(trainer, "nb", 100)
        self._progress.reset(self._batch_task, total=nb, completed=0, description="Batch")

    def on_train_batch_end(self, trainer) -> None:
        self._progress.advance(self._batch_task)
        if self._live:
            self._live.update(self._render())

    def on_train_epoch_end(self, trainer) -> None:
        tloss = getattr(trainer, "tloss", None)
        if tloss is not None:
            try:
                self._pending_losses = tloss.cpu().tolist()
                if not isinstance(self._pending_losses, list):
                    self._pending_losses = [float(self._pending_losses)]
            except Exception:
                self._pending_losses = []

    def on_fit_epoch_end(self, trainer) -> None:
        duration = time.time() - self._epoch_start
        m: dict = trainer.metrics or {}
        losses = self._pending_losses

        self._history.append(_EpochRow(
            epoch=trainer.epoch + 1,
            box_loss=losses[0] if len(losses) > 0 else 0.0,
            cls_loss=losses[1] if len(losses) > 1 else 0.0,
            dfl_loss=losses[2] if len(losses) > 2 else 0.0,
            map50=m.get("metrics/mAP50(B)", 0.0),
            map50_95=m.get("metrics/mAP50-95(B)", 0.0),
            duration=duration,
        ))
        self._pending_losses = []
        self._progress.advance(self._epoch_task)
        if self._live:
            self._live.update(self._render())

    def on_train_end(self, trainer) -> None:
        if self._live:
            self._live.stop()
        elapsed = time.time() - self._train_start
        h, m = divmod(int(elapsed), 3600)
        m, s = divmod(m, 60)
        self._console.print(
            f"\n[bold green]학습 완료! "
            f"총 소요 시간: {h:02d}:{m:02d}:{s:02d} "
            f"| 총 {len(self._history)} 에포크"
        )


def register(model) -> None:
    viz = CLIVisualizer()
    model.add_callback("on_train_start",       viz.on_train_start)
    model.add_callback("on_train_epoch_start", viz.on_train_epoch_start)
    model.add_callback("on_train_batch_end",   viz.on_train_batch_end)
    model.add_callback("on_train_epoch_end",   viz.on_train_epoch_end)
    model.add_callback("on_fit_epoch_end",     viz.on_fit_epoch_end)
    model.add_callback("on_train_end",         viz.on_train_end)
