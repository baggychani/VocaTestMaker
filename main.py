# 📄 main.py - vocatestmaker 실행 진입점
from core.app_state import state as global_state
from core.font_manager import register_all_fonts
from gui import run_gui


def preload_resources():
    """앱 시작 전 무거운 리소스를 선로딩합니다."""
    register_all_fonts()
    try:
        from kiwipiepy import Kiwi

        global_state.kiwi = Kiwi(num_workers=-1, model_type="cong")
    except Exception:
        # 형태소 분석 리소스는 선택적으로 선로딩
        global_state.kiwi = None


if __name__ == "__main__":
    preload_resources()
    run_gui()
