import sys
import os
import pandas as pd

# 프로젝트 루트를 임포트 경로에 추가 (tests 폴더 내부에서 실행 시 필요)
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.excel_uploader import parse_note_column

def test_hint_counting():
    """비고란의 '!' 개수를 정확히 세어 hint_length를 계산하는지 테스트합니다."""
    data = {
        '단어': ['apple', 'banana', 'cherry', 'date'],
        '뜻': ['사과', '바나나', '체리', '대추'],
        '비고': ['*', '!!', '!!!#', '']
    }
    df = pd.DataFrame(data)
    df = parse_note_column(df)
    
    print("\n[Test] '!' 개수 카운팅 검증:")
    for i, row in df.iterrows():
        print(f"  - 단어: {row['단어']}, 비고: {row['비고']}, 힌트 길이: {row['hint_length']}")
        
    assert df.loc[0, 'hint_length'] == 0
    assert df.loc[1, 'hint_length'] == 2
    assert df.loc[2, 'hint_length'] == 3
    assert df.loc[3, 'hint_length'] == 0
    print(">>> '!' 카운팅 테스트 통과!")

def test_note_parsing():
    """필수(*) 및 제외(#) 표시를 정확히 파싱하는지 테스트합니다."""
    data = {
        '비고': ['*', '#', '*#', '']
    }
    df = pd.DataFrame(data)
    df = parse_note_column(df)
    
    assert df.loc[0, 'is_required'] == True
    assert df.loc[1, 'is_excluded'] == True
    assert df.loc[2, 'is_required'] == True
    assert df.loc[2, 'is_excluded'] == True
    print(">>> 비고 옵션(*, #) 테스트 통과!")

if __name__ == "__main__":
    try:
        test_hint_counting()
        test_note_parsing()
        print("\n모든 단위 테스트 성공!")
    except Exception as e:
        print(f"\n[Error] 테스트 중 오류 발생: {e}")
        sys.exit(1)
