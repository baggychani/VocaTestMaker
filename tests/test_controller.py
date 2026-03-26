import sys
import os

# 프로젝트 루트를 임포트 경로에 추가
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from controller import global_state

def test_state_initialization():
    """앱 시작 시 global_state가 정상적으로 초기화되었는지 테스트합니다."""
    assert global_state.kiwi is None
    assert global_state.kiwi_loading is False
    print(">>> 초기 상태 값 검증 성공!")

if __name__ == "__main__":
    test_state_initialization()
    print("\n컨트롤러 테스트 기초 검증 완료!")
