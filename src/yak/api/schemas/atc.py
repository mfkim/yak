from __future__ import annotations

from pydantic import BaseModel, Field


class AtcLevelNode(BaseModel):
    level: int = Field(..., ge=1, le=5, description="ATC 계층 단계 (1~5)")
    level_label: str = Field(..., description="단계 국문 설명")
    atc_code: str = Field(..., description="ATC 코드")
    parent_code: str | None = Field(None, description="직계 상위 ATC 코드")
    atc_name_en: str | None = Field(None, description="WHO/HIRA 영문 분류명")
    atc_name_ko: str | None = Field(None, description="국문 분류명")
    source_system: str = Field(..., description="데이터 출처 (NLM_RXCLASS | HIRA_ATC | WIKIDATA)")
    is_current: bool = Field(..., description="요청한 ATC 코드와 일치 여부")


class AtcHierarchyResponse(BaseModel):
    atc_code: str = Field(..., description="정규화된 요청 ATC 코드")
    atc_name_en: str | None = Field(None, description="요청 코드의 영문 분류명")
    atc_lvl4: str | None = Field(
        None, description="동일 화학적 소군(Level 4, 5자리) 검색용 코드"
    )
    exact_match: bool = Field(
        ..., description="요청 코드 자체가 사전에 존재하는지 여부"
    )
    levels: list[AtcLevelNode] = Field(
        default_factory=list, description="Level 1부터 순차 정렬된 계층 목록"
    )
