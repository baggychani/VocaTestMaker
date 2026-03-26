# 📄 uploader.py - 엑셀 파일 업로더 및 전처리 모듈

import pandas as pd
import os
from pathlib import Path
from core.log_messages import (
    LOG_INVALID_EXTENSION,
    LOG_FILE_EMPTY,
    LOG_TOO_FEW_COLUMNS,
    LOG_TOO_MANY_COLUMNS,
    LOG_LOAD_FAILED,
)

# 허용된 엑셀 파일 확장자 목록
VALID_EXTENSIONS = {".xlsx", ".xls"}


# ✅ 단일 엑셀 파일 로드 함수
def load_excel(file_path):
    """
    엑셀 파일을 불러오고 유효성을 검사한 후, DataFrame과 파일 이름(제목)을 반환합니다.
    """
    name = Path(file_path).stem
    ext = os.path.splitext(file_path)[1].lower()

    try:
        # 확장자 검사
        if ext not in VALID_EXTENSIONS:
            raise ValueError(LOG_INVALID_EXTENSION.format(name))

        # 엑셀 파일 읽기 (헤더 없음)
        df = pd.read_excel(file_path, header=None)

        # 내용 없음 검사
        if df.empty or df.dropna(how='all').empty:
            raise ValueError(LOG_FILE_EMPTY.format(name))

        # 열 개수 유효성 검사 (2~3열만 허용)
        if df.shape[1] < 2:
            raise ValueError(LOG_TOO_FEW_COLUMNS.format(name))
        if df.shape[1] > 3:
            raise ValueError(LOG_TOO_MANY_COLUMNS.format(name))

        # 열 이름 지정
        df.columns = ['단어', '뜻', '비고'][:df.shape[1]]
        return df, name

    except ValueError:
        raise
    except Exception as e:
        # 예외 메시지를 감싸서 전달
        raise RuntimeError(LOG_LOAD_FAILED.format(name)) from e


def parse_note_column(df):
    """
    '비고' 열을 기준으로 필수 단어, 제외 단어, 힌트 길이를 분석하여
    'is_required', 'is_excluded', 'hint_length' 열을 추가합니다.
    """
    if '비고' not in df.columns:
        df['비고'] = ''
    
    def count_exclamations(val):
        s = str(val)
        return s.count('!')

    df['is_required'] = df['비고'].astype(str).str.contains(r'\*')
    df['is_excluded'] = df['비고'].astype(str).str.contains(r'#')
    df['hint_length'] = df['비고'].apply(count_exclamations)
    return df


# ✅ 파일명에서 제목 추출
def extract_title_from_filename(file_path):
    """
    파일 경로에서 확장자를 제외한 제목 부분만 추출합니다.
    """
    return Path(file_path).stem


# ✅ 복수 엑셀 파일 일괄 처리
def load_multiple_excels(file_paths):
    """
    여러 개의 엑셀 파일을 로드하고 전처리합니다.
    각 파일에 대해 단어장용 전체 DataFrame, 시험지용 필수/일반 단어 리스트를 생성합니다.
    오류 발생 시 'error' 필드에 메시지를 포함합니다.
    """
    results = []

    for path in file_paths:
        try:
            # 엑셀 로드 및 비고 처리
            df, name = load_excel(path)
            df = parse_note_column(df)

            # 단어장 생성용 전체 단어 목록
            parsed_df = df.copy()

            # 시험지 생성용: #이 없는 단어만 사용
            test_df = df[~df['is_excluded']].copy()
            required_df = test_df[test_df['is_required']]
            available_df = test_df[~test_df['is_required']]

            results.append({
                "file_path": path,
                "file_name": name,
                "parsed_df": parsed_df,  # 단어장 생성 시 사용
                "required_words": required_df.to_dict("records"),  # 필수 단어
                "available_words": available_df.to_dict("records")  # 일반 단어
            })
        except Exception as e:
            # 파일별 오류는 개별 처리하여 결과에 포함
            results.append({
                "file_path": path,
                "file_name": Path(path).stem,
                "error": str(e)
            })

    return results
