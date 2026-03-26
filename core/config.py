# 📄 core/config.py - 시스템 전역 설정 및 상수 관리
import os

# 표준국어대사전 API 키 (.env/시스템 환경변수 권장)
STDICT_API_KEY = os.getenv("STDICT_API_KEY", "").strip()

# 기본 경로 설정
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_DIR = os.path.join(BASE_DIR, "log")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
FONTS_DIR = os.path.join(ASSETS_DIR, "fonts")
IMAGES_DIR = os.path.join(ASSETS_DIR, "images")

# 폰트 설정
DEFAULT_FONT_NAME = "Pretendard"
DEFAULT_FONT_SIZE = 10

# 워터마크 설정
MAX_WATERMARK_SIZE_MB = 1.0
DEFAULT_OPACITY = 0.15

# UI 관련
WINDOW_TITLE = "VocaTestMaker"
COPYRIGHT_TEXT = "Copyright 2024. Gichan. All rights reserved."

# 파일 다이얼로그 관련
FILE_TYPE_EXCEL_NAME = "Excel files"
FILE_TYPE_EXCEL_EXT = "*.xlsx *.xls"
FILE_DIALOG_TITLE_EXCEL = "엑셀 파일 선택"
