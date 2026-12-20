from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

SplitStatus = Literal["prohibit", "caution", "scored", "unscored", "na"]
CrushStatus = Literal[
    "prohibit", "caution", "already_powder_liquid", "none_flagged", "na"
]


class DrugDispenseSignal(BaseModel):
    is_oral_solid: bool = Field(
        False, description="경구 고형제(정제·캡슐 등 분할·분쇄 검토 대상) 여부"
    )
    has_score_line: bool = Field(False, description="낱알 물리적 분할선 유무")
    score_line_label: str | None = Field(
        None, description="분할선 요약 (예: '분할선 (-)', '분할선 (+)', '분할선 없음')"
    )
    split_status: SplitStatus = Field(
        "na",
        description=(
            "반알 분할 판정: prohibit=분할불가, caution=반알만 가능/주의, "
            "scored=분할선 있음, unscored=분할선 없음, na=비대상 제형"
        ),
    )
    split_label: str = Field(..., description="반알 분할 표시 라벨")
    crush_status: CrushStatus = Field(
        "na",
        description=(
            "산제(가루약 분쇄) 판정: prohibit=분쇄불가, caution=분쇄·개봉주의, "
            "already_powder_liquid=원제형 산제·액제, none_flagged=분쇄금기 신호 없음, na=비경구"
        ),
    )
    crush_label: str = Field(..., description="산제(분쇄) 표시 라벨")
    reasons: list[str] = Field(..., description="임상 판정 근거 요약")
