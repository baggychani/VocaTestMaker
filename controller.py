# 📄 controller.py - UI 독립 비즈니스 컨트롤러
import os
import re
import shutil
import threading
from datetime import datetime
from typing import Callable, Dict, List, Optional

import pandas as pd
from kiwipiepy import Kiwi

from core.app_state import state as global_state
from core.excel_uploader import load_excel, load_multiple_excels, parse_note_column
from core.log_messages import (
    LOG_BACKUP_FAILED,
    LOG_BACKUP_SUCCESS,
    LOG_DELETE_FAILED,
    LOG_DELETE_SUCCESS,
    LOG_FILE_RESET,
    LOG_FILE_UPLOAD_SUCCESS,
    LOG_GENERATE_DONE,
    LOG_GENERATE_FAILED,
    LOG_GENERATE_START,
    LOG_MULTI_UPLOAD_SUCCESS,
    LOG_NO_PARSED_DF,
)
from core.meaning_parser import MeaningParser
from core.pdf_generator import generate_all_pdfs


def _log(callback: Optional[Callable], message: str, tag: str = "info"):
    if callback:
        callback(message, tag)


def set_font(font_name: str, custom_path: Optional[str] = None):
    global_state.font_name = font_name
    global_state.custom_font_path = custom_path


def init_kiwi_async(callbacks: Optional[Dict[str, Callable]] = None):
    """Kiwi 형태소 분석기를 백그라운드 스레드에서 초기화합니다."""
    cb = callbacks or {}
    on_log = cb.get("on_log")

    def _load():
        try:
            global_state.kiwi_loading = True
            # Kiwi 생성 (로딩에 시간이 걸릴 수 있음)
            kiwi = Kiwi()
            global_state.kiwi = kiwi
            _log(on_log, "[System] 뜻 자동 정제 기능(Kiwi)이 준비되었습니다.")
        except Exception as e:
            _log(on_log, f"[Error] Kiwi 로딩 실패: {e}", "error")
        finally:
            global_state.kiwi_loading = False

    thread = threading.Thread(target=_load, daemon=True)
    thread.start()


def set_watermark_config(config: Optional[dict]):
    global_state.watermark_config = config


def update_watermark_opacity(value: float):
    if global_state.watermark_config:
        global_state.watermark_config["opacity"] = value


def _calc_ranges(df: pd.DataFrame, note_flag: bool):
    test_df = df.copy() if not note_flag else df[~df["is_excluded"]].copy()
    required = test_df[test_df["is_required"]]
    available = test_df[~test_df["is_required"]]
    return test_df, required, available


def _apply_meaning_parsing(df: pd.DataFrame, on_log: Optional[Callable], source_label: str = "unknown") -> pd.DataFrame:
    """업로드 직후 뜻 정제를 수행하고 결과 DataFrame을 반환합니다."""
    if global_state.kiwi is None or df.empty:
        return df

    try:
        _log(on_log, "[System] 뜻 자동 정제 시작...")
        parser = MeaningParser(global_state.kiwi)
        parsed_df = df.copy()
        full_log_content = [
            f"실행 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"대상: {source_label}",
            "=" * 70,
            "",
        ]

        def parse_row(row):
            raw_meaning = str(row["뜻"])
            if not raw_meaning.strip():
                return raw_meaning
            parser.clear_logs()
            parsed_meaning = parser.parse_meaning(raw_meaning)
            full_log_content.append(f"단어: {row['단어']}")
            full_log_content.extend(parser.logic_logs)
            full_log_content.append("-" * 50)
            return parsed_meaning

        parsed_df["뜻"] = parsed_df.apply(parse_row, axis=1)

        os.makedirs("log", exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_source = os.path.basename(source_label).replace(" ", "_")
        log_path = os.path.join("log", f"{timestamp}_{safe_source}.txt")
        with open(log_path, "w", encoding="utf-8") as f:
            f.write("\n".join(full_log_content))

        _log(on_log, f"[System] 뜻 분석 로그 저장: {log_path}")
        _log(on_log, "[System] 뜻 자동 정제 완료.")
        return parsed_df
    except Exception as e:
        _log(on_log, f"[Error] 뜻 자동 정제 실패: {e}", "error")
        return df


def process_single_file(file_path: str, note_flag: bool = True, callbacks: Optional[Dict[str, Callable]] = None):
    cb = callbacks or {}
    on_log = cb.get("on_log")
    try:
        raw_df, name = load_excel(file_path)
        global_state.last_upload_dir = os.path.dirname(file_path)
        df = _apply_meaning_parsing(raw_df, on_log, name)
        if "on_example" in cb:
            num_rows = min(3, len(df))
            sample = df.head(num_rows).values.tolist()
            cb["on_example"]([row + [""] * (3 - len(row)) for row in sample])

        df = parse_note_column(df)
        _, required, available = _calc_ranges(df, note_flag)

        global_state.parsed_df = df.copy()
        global_state.required_words = required.to_dict("records")
        global_state.available_words = available.to_dict("records")
        global_state.multi_files = False
        global_state.file_data_list = [dict(
            parsed_df=df.copy(),
            required_words=required.to_dict("records"),
            available_words=available.to_dict("records"),
            file_name=name,
            file_path=file_path,
        )]

        if "on_title" in cb:
            cb["on_title"](name, False)
        if "on_range" in cb:
            cb["on_range"](len(required), len(required) + len(available))
        _log(on_log, LOG_FILE_UPLOAD_SUCCESS.format(name))
    except Exception as e:
        _log(on_log, str(e), "error")
    finally:
        if "on_validate" in cb:
            cb["on_validate"]()


def process_multiple_files(file_paths: List[str], note_flag: bool = True, callbacks: Optional[Dict[str, Callable]] = None):
    cb = callbacks or {}
    on_log = cb.get("on_log")
    results = load_multiple_excels(file_paths)
    file_data_list = []
    min_available = float("inf")
    max_required = 0
    example_updated = False

    for result in results:
        if "error" in result:
            _log(on_log, f"{result['file_name']}: {result['error']}", "error")
            continue
        parsed_df = _apply_meaning_parsing(result["parsed_df"].copy(), on_log, result["file_name"])
        if "on_example" in cb and not example_updated:
            num_rows = min(3, len(parsed_df))
            sample = parsed_df.head(num_rows).values.tolist()
            cb["on_example"]([row + [""] * (3 - len(row)) for row in sample])
            example_updated = True

        filtered_df, required_df, available_df = _calc_ranges(parsed_df, note_flag)
        result["parsed_df"] = parsed_df
        result["required_words"] = required_df.to_dict("records")
        result["available_words"] = available_df.to_dict("records")
        file_data_list.append(result)

        min_available = min(min_available, len(filtered_df))
        max_required = max(max_required, len(required_df))

    if not file_data_list:
        _log(on_log, LOG_NO_PARSED_DF, "error")
        return

    global_state.parsed_df = None
    global_state.required_words = []
    global_state.available_words = []
    global_state.multi_files = True
    global_state.file_data_list = file_data_list
    if file_paths:
        global_state.last_upload_dir = os.path.dirname(file_paths[0])

    if "on_title" in cb:
        cb["on_title"]("여러 파일이 업로드됨", True)
    if "on_range" in cb:
        cb["on_range"](max_required, min_available)
    _log(on_log, LOG_MULTI_UPLOAD_SUCCESS.format(len(file_data_list)))
    if "on_validate" in cb:
        cb["on_validate"]()


def on_files_selected(file_paths: List[str], note_flag: bool = True, callbacks: Optional[Dict[str, Callable]] = None):
    if not file_paths:
        return
    if len(file_paths) == 1:
        process_single_file(file_paths[0], note_flag, callbacks)
    else:
        process_multiple_files(list(file_paths), note_flag, callbacks)


def on_drop_files(event_data: str, note_flag: bool = True, callbacks: Optional[Dict[str, Callable]] = None):
    raw = event_data.strip()
    if "{" in raw and "}" in raw:
        file_paths = [p.strip() for p in re.findall(r"\{(.*?)\}", raw)]
    else:
        file_paths = [raw]
    on_files_selected(file_paths, note_flag, callbacks)


def on_reset_click(callbacks: Optional[Dict[str, Callable]] = None):
    cb = callbacks or {}
    global_state.reset()
    if "on_title" in cb:
        cb["on_title"]("", False)
    if "on_range" in cb:
        cb["on_range"](1, 999)
    if "on_example" in cb:
        cb["on_example"](None)
    _log(cb.get("on_log"), LOG_FILE_RESET)
    if "on_validate" in cb:
        cb["on_validate"]()


def on_generate_click(user_params: dict, save_dir: str, callbacks: Optional[Dict[str, Callable]] = None):
    cb = callbacks or {}
    on_log = cb.get("on_log")
    file_data_list = global_state.file_data_list
    if not file_data_list:
        _log(on_log, LOG_NO_PARSED_DF, "error")
        return

    _log(on_log, LOG_GENERATE_START)
    if "on_progress_init" in cb:
        cb["on_progress_init"](len(file_data_list))

    try:
        user_title = user_params.get("title", "").strip()
        for i, file_data in enumerate(file_data_list):
            title_to_use = user_title if not global_state.multi_files else file_data["file_name"]
            generate_all_pdfs(
                df=file_data["parsed_df"],
                title=title_to_use,
                question_count=user_params["question_count"],
                required_df=pd.DataFrame(file_data["required_words"]),
                available_df=pd.DataFrame(file_data["available_words"]),
                note_flag=user_params["note_flag"],
                font_name=global_state.font_name,
                custom_font_path=global_state.custom_font_path,
                set_count=user_params["set_count"],
                direction=user_params["direction"],
                merge=user_params["merge"],
                save_dir=save_dir,
                watermark_config=global_state.watermark_config,
                vocab_ignore_note=user_params["vocab_ignore_note"],
                vocab_sort=user_params["vocab_sort"],
                generate_test=user_params["generate_test"],
            )

            file_path = file_data.get("file_path")
            file_name = file_data.get("file_name")
            if file_path and os.path.exists(file_path):
                if user_params.get("delete_flag"):
                    try:
                        os.remove(file_path)
                        _log(on_log, LOG_DELETE_SUCCESS.format(file_name))
                    except Exception as e:
                        _log(on_log, LOG_DELETE_FAILED.format(str(e)), "error")
                elif user_params.get("backup_flag"):
                    try:
                        backup_path = user_params.get("backup_path", "")
                        os.makedirs(backup_path, exist_ok=True)
                        shutil.move(file_path, os.path.join(backup_path, os.path.basename(file_path)))
                        _log(on_log, LOG_BACKUP_SUCCESS.format(file_name))
                    except Exception as e:
                        _log(on_log, LOG_BACKUP_FAILED.format(str(e)), "error")
            if "on_progress" in cb:
                cb["on_progress"](i + 1)

        _log(on_log, LOG_GENERATE_DONE)
        on_reset_click(cb)
        if "on_done" in cb:
            cb["on_done"](save_dir)
    except Exception as e:
        _log(on_log, LOG_GENERATE_FAILED.format(str(e)), "error")
