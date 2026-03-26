# 📄 fonts.py - PDF용 폰트 등록 및 경로 반환 모듈

import os
import sys

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from core.log_messages import (
    LOG_FONT_CUSTOM_REGISTER_SUCCESS,
    LOG_FONT_CUSTOM_REGISTER_FAILED,
    LOG_FONT_CUSTOM_PATH_MISSING
)


def resource_path(relative_path):
    """
    PyInstaller 실행 환경 지원을 위한 리소스 경로 처리 함수
    """
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.abspath(relative_path)


# ✅ 기본 제공 폰트 파일 경로 (굵기 구분)
FONT_FILES = {
    "Noto Sans": {
        "bold": resource_path("assets/fonts/NotoSansKR-Bold.ttf"),
        "light": resource_path("assets/fonts/NotoSansKR-Light.ttf")
    },
    "Pretendard": {
        "bold": resource_path("assets/fonts/Pretendard-Bold.ttf"),
        "light": resource_path("assets/fonts/Pretendard-Light.ttf")
    },
    "나눔바른고딕": {
        "bold": resource_path("assets/fonts/NanumBarunGothicBold.ttf"),
        "light": resource_path("assets/fonts/NanumBarunGothicLight.ttf")
    }
}

# ✅ ReportLab 등록용 폰트 이름 매핑
FONT_NAMES = {
    "Noto Sans": {
        "bold": "NotoSansKR-Bold",
        "light": "NotoSansKR-Light"
    },
    "Pretendard": {
        "bold": "Pretendard-Bold",
        "light": "Pretendard-Light"
    },
    "나눔바른고딕": {
        "bold": "NanumBarunGothic-Bold",
        "light": "NanumBarunGothic-Light"
    }
}


def register_all_fonts():
    """
    기본 제공 폰트 전체를 ReportLab에 등록합니다.
    GUI 초기화 시 자동 호출되며, 별도 출력 없이 등록만 수행합니다.
    """
    for family, files in FONT_FILES.items():
        bold_path = files.get("bold")
        light_path = files.get("light")
        bold_name = FONT_NAMES[family]["bold"]
        light_name = FONT_NAMES[family]["light"]

        if bold_path and os.path.exists(bold_path):
            pdfmetrics.registerFont(TTFont(bold_name, bold_path))
        if light_path and os.path.exists(light_path):
            pdfmetrics.registerFont(TTFont(light_name, light_path))


def get_font_paths(font_name: str, custom_font_path: str = None):
    """
    선택된 폰트 이름에 따라 ReportLab용 등록 이름을 반환합니다.
    - 사용자 지정 폰트의 경우 경로 존재 여부 확인 후 등록 수행
    - 기본 폰트는 이미 등록된 FONT_NAMES에서 이름 반환
    - 실패 시 기본값 'Helvetica'를 반환
    """
    if font_name == "사용자 지정" and custom_font_path:
        if os.path.exists(custom_font_path):
            try:
                custom_name = "CustomFont"
                pdfmetrics.registerFont(TTFont(custom_name, custom_font_path))
                return {"bold": custom_name, "light": custom_name}, LOG_FONT_CUSTOM_REGISTER_SUCCESS.format(
                    custom_font_path)
            except Exception as e:
                return {"bold": "Helvetica", "light": "Helvetica"}, LOG_FONT_CUSTOM_REGISTER_FAILED.format(str(e))
        else:
            return {"bold": "Helvetica", "light": "Helvetica"}, LOG_FONT_CUSTOM_PATH_MISSING

    # 기본 제공 폰트 반환 (존재하지 않을 경우 Helvetica fallback)
    return FONT_NAMES.get(font_name, {"bold": "Helvetica", "light": "Helvetica"}), None
