# 📄 messages.py - 로그 메시지 모음

# ─────────────────────────────
# ✅ 프로그램 시작 및 기본 안내
# ─────────────────────────────
LOG_WELCOME = "VocaTestMaker에 오신 것을 환영합니다. 간단한 설정만으로 단어장 + 시험지 + 정답지 PDF를 생성해보세요."

# ─────────────────────────────
# ✅ 폰트 설정 관련 메시지
# ─────────────────────────────
LOG_FONT_SET_CUSTOM             = "사용자 지정 폰트를 적용했습니다: {}"
LOG_FONT_SET_PRESET             = "기본 제공 폰트를 적용했습니다: {}"
LOG_FONT_CUSTOM_CANCELLED       = "사용자 지정 폰트 설정이 취소되었습니다."
LOG_FONT_CUSTOM_REGISTER_SUCCESS = "사용자 폰트 등록 성공: {}"
LOG_FONT_CUSTOM_REGISTER_FAILED  = "사용자 폰트 등록 실패: {}"
LOG_FONT_CUSTOM_PATH_MISSING     = "사용자 폰트 경로가 존재하지 않습니다."
LOG_FONT_REGISTER_DONE           = "등록된 폰트: {}"
LOG_MISSING_FONT_FILE            = "지정한 TTF 폰트를 찾을 수 없습니다: {}"
LOG_UNSUPPORTED_FONT_FAMILY      = "지원하지 않는 폰트입니다: {}"

# ─────────────────────────────
# ✅ 엑셀 업로드 및 전처리
# ─────────────────────────────
LOG_FILE_UPLOAD_SUCCESS    = "{} 파일을 업로드했습니다."
LOG_MULTI_UPLOAD_SUCCESS   = "{}개의 파일이 업로드되었습니다."
LOG_UPLOAD_SUCCESS_SINGLE  = "{} 파일을 업로드했습니다."
LOG_UPLOAD_SUCCESS_MULTI   = "{} 외 {}개의 파일을 업로드했습니다."
LOG_FILE_RESET             = "파일 업로드 상태가 초기화되었습니다."
LOG_INVALID_EXTENSION      = "지원하지 않는 확장자입니다: {}"
LOG_FILE_EMPTY             = "엑셀 파일이 비어 있습니다: {}"
LOG_TOO_FEW_COLUMNS        = "열이 부족하여 처리할 수 없습니다: {}"
LOG_TOO_MANY_COLUMNS       = "열이 너무 많아 처리할 수 없습니다: {}"
LOG_LOAD_FAILED            = "엑셀 파일을 여는 중 오류가 발생했습니다: {}"
LOG_NO_PARSED_DF           = "엑셀 데이터가 로드되지 않았습니다."

# ─────────────────────────────
# ✅ 옵션 토글 메시지 (비고, 병합, 삭제, 백업)
# ─────────────────────────────
LOG_NOTE_OPTION_ON         = "비고 옵션이 활성화되었습니다."
LOG_NOTE_OPTION_OFF        = "비고 옵션이 비활성화되었습니다. 엑셀 파일 내 비고 표시(*, #, !)가 반영되지 않습니다."
LOG_MERGE_OPTION_ON        = "병합 옵션이 활성화되었습니다."
LOG_MERGE_OPTION_OFF       = "병합 옵션이 비활성화되었습니다."
LOG_DELETE_NOTICE          = "PDF 생성 후 원본 엑셀 파일을 삭제합니다. (복구 불가)"
LOG_DELETE_OFF             = "엑셀 파일 삭제 옵션이 비활성화되었습니다."
LOG_BACKUP_NOTICE          = "PDF 생성 후 원본 엑셀 파일을 이동합니다. 백업 경로를 확인하시고 필요할 경우 재지정해주세요."
LOG_BACKUP_OFF             = "엑셀 파일 이동 옵션이 비활성화되었습니다."

# ─────────────────────────────
# ✅ 단어장 설정 옵션 메시지
# ─────────────────────────────
LOG_VOCAB_IGNORE_NOTE_ON   = "단어장에서 비고 옵션이 무시됩니다. # 표시 단어도 포함됩니다."
LOG_VOCAB_IGNORE_NOTE_OFF  = "단어장에서 비고 옵션이 반영됩니다. # 표시 단어는 제외됩니다."
LOG_VOCAB_SORT_ORIGINAL    = "단어장이 엑셀 순서대로 출력됩니다."
LOG_VOCAB_SORT_ALPHA       = "단어장이 알파벳 순서로 정렬됩니다."
LOG_VOCAB_SORT_RANDOM      = "단어장이 무작위로 정렬됩니다."

# ─────────────────────────────
# ✅ 워터마크 설정
# ─────────────────────────────
LOG_WATERMARK_SET_SUCCESS  = "워터마크 이미지가 업로드되었습니다: {}"
LOG_WATERMARK_INVALID_TYPE = "워터마크는 PNG 형식만 지원합니다."
LOG_WATERMARK_TOO_LARGE    = "워터마크 이미지 크기가 1MB를 초과합니다: {}KB"
LOG_WATERMARK_CANCELLED    = "워터마크 업로드가 취소되었습니다."
LOG_WATERMARK_RESET        = "워터마크 설정이 초기화되었습니다."
LOG_WATERMARK_PATH_INVALID = "워터마크 이미지 경로가 유효하지 않아 적용이 생략되었습니다."
LOG_WATERMARK_ERROR = "워터마크 적용 중 오류가 발생했습니다: {}"

# ─────────────────────────────
# ✅ PDF 생성 관련 메시지
# ─────────────────────────────
LOG_GENERATE_START              = "PDF 생성을 시작합니다..."
LOG_GENERATE_DONE               = "PDF 생성이 완료되었습니다."
LOG_GENERATE_FAILED             = "PDF 생성 중 오류가 발생했습니다: {}"
LOG_NO_SAVE_DIR                 = "PDF 저장 경로가 지정되지 않았습니다."
LOG_TOO_MANY_REQUIRED_WORDS     = "필수 포함 단어 수가 문항 수를 초과합니다: {}개"
LOG_NOT_ENOUGH_AVAILABLE_WORDS  = "사용 가능한 단어 수 부족: {}개"

# ─────────────────────────────
# ✅ PDF 병합 관련 메시지
# ─────────────────────────────
LOG_PDF_MERGED_SUCCESS = "모든 PDF가 하나로 병합되었습니다: {}"
LOG_PDF_MERGED_FAILED  = "PDF 병합 중 오류 발생: {}"

# ─────────────────────────────
# ✅ 파일 삭제 및 백업 결과
# ─────────────────────────────
LOG_DELETE_SUCCESS = "{} 파일을 삭제했습니다."
LOG_DELETE_FAILED  = "삭제 실패: {}"
LOG_BACKUP_SUCCESS = "{} 파일을 백업했습니다."
LOG_BACKUP_FAILED  = "백업 실패: {}"

# ─────────────────────────────
# ✅ 유효성 검사 및 오류
# ─────────────────────────────
LOG_EMPTY_TITLE             = "제목이 비어 있습니다."
LOG_INVALID_QUESTION_COUNT  = "출제 문항 수는 최소 {}개 이상, 최대 {}개 이하로 입력해야 합니다."
LOG_INVALID_SET_COUNT       = "시험지 세트 수는 1~5 범위로 설정해야 합니다."
LOG_INVALID_SPINBOX_INPUT   = "입력값이 숫자가 아닙니다: {}"
LOG_GENERIC_ERROR           = "예상치 못한 오류가 발생했습니다: {}"
