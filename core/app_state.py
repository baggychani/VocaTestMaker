"""
AppState: 앱 전체 상태를 관리하는 데이터 클래스
- 기존 global_state 딕셔너리를 타입 힌트가 있는 구조체로 대체
- 싱글톤 인스턴스(state)를 사용하여 기존 dict처럼 임포트 가능
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import pandas as pd


@dataclass
class AppState:
    """앱 전역 상태. 기존 global_state 딕셔너리를 대체합니다."""

    # 업로드된 전체 DataFrame
    parsed_df: Optional[pd.DataFrame] = None

    # 원본 전체 DataFrame (뜻 자동 분석 대상)
    raw_df: Optional[pd.DataFrame] = None

    # 필수 단어 목록 (is_required=True)
    required_words: List[Dict[str, Any]] = field(default_factory=list)

    # 선택 단어 목록 (is_required=False)
    available_words: List[Dict[str, Any]] = field(default_factory=list)

    # 현재 선택된 폰트 이름
    font_name: str = "Pretendard"

    # 사용자 지정 폰트 파일 경로 (없으면 None)
    custom_font_path: Optional[str] = None

    # 여러 파일 모드 여부
    multi_files: bool = False

    # 각 파일의 처리 결과 목록
    file_data_list: List[Dict[str, Any]] = field(default_factory=list)

    # 워터마크 설정 (없으면 None)
    # 구조: {"image_path": str, "opacity": float, "position": str}
    watermark_config: Optional[Dict[str, Any]] = None

    # Kiwi 형태소 분석기 상태
    kiwi: Optional[Any] = None
    kiwi_loading: bool = False

    # 업로드 파일 선택 시 마지막 폴더 경로
    last_upload_dir: Optional[str] = None

    def reset(self) -> None:
        """파일 리셋 시 호출. 파일·단어 관련 상태를 초기화합니다."""
        self.parsed_df = None
        self.raw_df = None
        self.required_words = []
        self.available_words = []
        self.multi_files = False
        self.file_data_list = []
        self.watermark_config = None


# 싱글톤 인스턴스 — controller.py, gui.py 등에서 임포트하여 사용
state = AppState()
