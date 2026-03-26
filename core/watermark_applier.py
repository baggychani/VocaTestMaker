# 📄 watermark.py - PDF 워터마크 삽입 함수 모듈
# 이 모듈은 ReportLab Canvas에 PNG 형식의 워터마크 이미지를 삽입하는 기능을 제공합니다.
# 이미지 투명도(opacity), 위치(position), 여백 설정(top_margin, bottom_margin)을 조절할 수 있으며,
# 실패 시 GUI 로그에 출력할 수 있는 메시지를 반환합니다.

from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from PIL import Image, ImageEnhance
from io import BytesIO
import os
from core.log_messages import LOG_WATERMARK_PATH_INVALID, LOG_WATERMARK_ERROR


def add_watermark(canvas: Canvas, config: dict):
    """
    ReportLab Canvas 객체에 워터마크 이미지를 삽입합니다.

    Parameters:
    - canvas (Canvas): PDF 페이지를 그리는 ReportLab 캔버스 객체
    - config (dict): 워터마크 설정 딕셔너리. 다음 키를 포함합니다:
        - image_path (str): 워터마크 이미지 경로 (PNG 형식 권장)
        - opacity (float): 워터마크 투명도 (0.05 ~ 0.25), 기본값 0.2
        - position (str): 삽입 위치 ("center" 또는 "top-left"), 기본값 "center"
        - top_margin (float): 상단 여백 (pt), 기본값 40
        - bottom_margin (float): 하단 여백 (pt), 기본값 40

    Returns:
    - str | None: 실패 시 오류 메시지 문자열을 반환하고, 성공 시 None을 반환합니다.
    """

    # 설정이 비어 있으면 아무 작업도 하지 않음
    if not config:
        return None

    # 설정값 가져오기
    image_path = config.get("image_path")
    opacity = config.get("opacity", 0.2)
    position = config.get("position", "center")
    top_margin = config.get("top_margin", 40)
    bottom_margin = config.get("bottom_margin", 40)

    # 이미지 경로 유효성 확인
    if not image_path or not os.path.exists(image_path):
        return LOG_WATERMARK_PATH_INVALID

    try:
        # ✅ 이미지 로드 및 알파 채널(RGBA)로 변환
        im = Image.open(image_path).convert("RGBA")

        # ✅ 기존 알파 채널에 투명도(opacity) 적용
        alpha = im.split()[3]  # 알파 채널만 분리
        alpha = ImageEnhance.Brightness(alpha).enhance(opacity)  # 투명도 조정
        im.putalpha(alpha)  # 원래 이미지에 다시 합침

        # ✅ 이미지 메모리 버퍼에 저장 (ReportLab 호환용)
        buffer = BytesIO()
        im.save(buffer, format="PNG")
        buffer.seek(0)
        img = ImageReader(buffer)

        # ✅ 이미지 크기 조정: 최대 너비/높이 120pt 제한
        orig_width, orig_height = im.size
        max_size = 120  # pt 기준
        scale = min(max_size / orig_width, max_size / orig_height, 1.0)  # 크기 축소 비율
        img_width = orig_width * scale
        img_height = orig_height * scale

        # ✅ PDF 페이지 크기 및 워터마크 위치 계산
        page_width, page_height = A4
        usable_height = page_height - top_margin - bottom_margin

        if position == "center":
            # 중앙 정렬: 여백 고려한 가운데 위치
            x = (page_width - img_width) / 2
            y = bottom_margin + (usable_height - img_height) / 2
        else:
            # 좌상단 기준 위치
            x = 40
            y = page_height - img_height - 40

        # ✅ 워터마크 이미지 삽입
        canvas.saveState()
        canvas.drawImage(
            img,
            x,
            y,
            width=img_width,
            height=img_height,
            mask='auto'  # 알파 채널 기반 투명 처리
        )
        canvas.restoreState()

        return None  # 성공적으로 삽입되면 메시지 없음

    except Exception as e:
        # 예외 발생 시 오류 메시지 반환
        return LOG_WATERMARK_ERROR.format(str(e))
