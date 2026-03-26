# 📄 gui.py - 기능 복구 통합 GUI
import os
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

import pandas as pd
from PIL import Image, ImageTk
from tkinterdnd2 import DND_FILES, TkinterDnD

from controller import (
    global_state,
    on_files_selected,
    on_drop_files,
    on_generate_click,
    on_reset_click,
    set_font,
    update_watermark_opacity,
    init_kiwi_async,
)
from core.config import COPYRIGHT_TEXT, WINDOW_TITLE
from core.font_manager import register_all_fonts
from core.log_messages import (
    LOG_BACKUP_NOTICE,
    LOG_BACKUP_OFF,
    LOG_DELETE_NOTICE,
    LOG_DELETE_OFF,
    LOG_FONT_CUSTOM_CANCELLED,
    LOG_FONT_SET_CUSTOM,
    LOG_FONT_SET_PRESET,
    LOG_MERGE_OPTION_OFF,
    LOG_MERGE_OPTION_ON,
    LOG_NOTE_OPTION_OFF,
    LOG_NOTE_OPTION_ON,
    LOG_VOCAB_IGNORE_NOTE_OFF,
    LOG_VOCAB_IGNORE_NOTE_ON,
    LOG_VOCAB_SORT_ALPHA,
    LOG_VOCAB_SORT_ORIGINAL,
    LOG_VOCAB_SORT_RANDOM,
    LOG_WATERMARK_CANCELLED,
    LOG_WATERMARK_INVALID_TYPE,
    LOG_WATERMARK_RESET,
    LOG_WATERMARK_SET_SUCCESS,
    LOG_WATERMARK_TOO_LARGE,
    LOG_WELCOME,
)


def resource_path(relative_path):
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.abspath(relative_path)


def get_default_backup_path():
    documents = Path.home() / "Documents"
    backup_dir = documents / "vocatestmaker_backup"
    backup_dir.mkdir(parents=True, exist_ok=True)
    return str(backup_dir)


def get_desktop_path():
    return str(Path.home() / "Desktop")


def run_gui():
    # 무거운 리소스는 앱 시작 시 선초기화
    register_all_fonts()

    root = TkinterDnD.Tk()
    root.title(f"{WINDOW_TITLE} 1.1 - 단어장 · 시험지 · 정답지 자동 생성기")
    root.geometry("760x700")
    root.resizable(True, True)
    root.minsize(700, 650)

    style = ttk.Style()
    style.configure("Bold.TLabel", font=("맑은 고딕", 9, "bold"))
    style.configure("TNotebook.Tab", padding=[10, 5], font=("맑은 고딕", 10, "bold"))
    style.configure("TEntry", font=("맑은 고딕", 11, "bold"))

    icon_path = resource_path(os.path.join("assets", "images", "vocatestmaker_logo.ico"))
    if os.path.exists(icon_path):
        root.iconbitmap(icon_path)

    backup_path_str = tk.StringVar(value=get_default_backup_path())
    custom_font_path = tk.StringVar(value="")
    watermark_path = tk.StringVar(value="1MB 이하의 PNG 파일만 지원됩니다.")
    min_required_label = tk.StringVar(value="(최소: -, 최대: -)")
    spin_var = tk.IntVar(value=1)
    set_count_var = tk.IntVar(value=1)
    note_var = tk.BooleanVar(value=True)
    merge_var = tk.BooleanVar(value=False)
    delete_var = tk.BooleanVar(value=False)
    backup_var = tk.BooleanVar(value=False)
    min_value = tk.IntVar(value=1)
    max_value = tk.IntVar(value=999)
    opacity_display_var = tk.StringVar(value="20%")
    generate_test_var = tk.BooleanVar(value=True)
    vocab_ignore_note_var = tk.BooleanVar(value=True)
    vocab_sort_alpha_var = tk.BooleanVar(value=False)
    vocab_sort_random_var = tk.BooleanVar(value=False)

    font_choice = {
        "Noto Sans": tk.BooleanVar(value=True),
        "Pretendard": tk.BooleanVar(value=False),
        "나눔바른고딕": tk.BooleanVar(value=False),
        "사용자 지정(ttf)": tk.BooleanVar(value=False),
    }
    direction_choice = {
        "뜻을 보고 단어 쓰기": tk.BooleanVar(value=True),
        "단어를 보고 뜻 쓰기": tk.BooleanVar(value=False),
    }

    main_frame = ttk.Frame(root)
    main_frame.pack(fill="both", expand=True)
    canvas = tk.Canvas(main_frame, highlightthickness=0)
    scrollbar = ttk.Scrollbar(main_frame, orient="vertical", command=canvas.yview)
    scrollable_frame = ttk.Frame(canvas)
    scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.pack(side="left", fill="both", expand=True, padx=5, pady=5)
    scrollbar.pack(side="right", fill="y")

    progress_bar = ttk.Progressbar(root, orient="horizontal", length=100, mode="determinate")
    generate_button = ttk.Button(root, text="PDF 생성 및 다운로드", style="Gen.TButton", state="disabled")
    log_widget = ScrolledText(root, height=8, state="disabled")
    def log_msg(message: str, tag: str = "info"):
        log_widget.configure(state="normal")
        log_widget.insert("end", f"{message}\n", tag)
        log_widget.see("end")
        log_widget.configure(state="disabled")

    def apply_title(title: str, disabled: bool):
        entry_title.config(state="normal")
        entry_title.delete(0, tk.END)
        if title:
            entry_title.insert(0, title)
        if disabled:
            entry_title.config(state="disabled")

    def apply_range(min_v: int, max_v: int):
        spin_var.set(min_v)
        min_value.set(min_v)
        max_value.set(max_v)
        min_required_label.set(f"(최소: {min_v}, 최대: {max_v})")

    def make_callbacks():
        return {
            "on_log": log_msg,
            "on_title": apply_title,
            "on_range": apply_range,
            "on_example": update_example_table,
            "on_validate": validate_all,
            "on_progress_init": lambda n: progress_bar.config(maximum=n, value=0),
            "on_progress": lambda i: [progress_bar.config(value=i), root.update_idletasks()],
            "on_done": lambda d: [messagebox.showinfo("완료", f"PDF 생성이 완료되었습니다!\n저장 위치: {d}"), os.startfile(d)],
        }

    def ask_excel_files():
        initial_dir = global_state.last_upload_dir or get_desktop_path()
        return filedialog.askopenfilenames(
            filetypes=[("Excel files", "*.xlsx *.xls")],
            title="엑셀 파일 선택",
            initialdir=initial_dir,
        )

    log_widget.tag_configure("error", foreground="red")
    copyright_label = ttk.Label(root, text=COPYRIGHT_TEXT, foreground="gray")

    def validate_all():
        try:
            q = int(spin_var.get())
            s = int(set_count_var.get())
            min_v = int(min_value.get())
            max_v = int(max_value.get())
            file_data_list = global_state.get("file_data_list")
            if not file_data_list:
                generate_button.config(state="disabled")
            elif generate_test_var.get() and (q < min_v or q > max_v or s > 5):
                generate_button.config(state="disabled")
            else:
                generate_button.config(state="normal")
        except Exception:
            generate_button.config(state="disabled")

    def toggle_font_checkbox(selected_key):
        for key, var in font_choice.items():
            var.set(key == selected_key)
        if selected_key == "사용자 지정(ttf)":
            path = filedialog.askopenfilename(filetypes=[("TTF 폰트 파일", "*.ttf")])
            if path:
                custom_font_path.set(path)
                set_font("사용자 지정", path)
                log_msg(LOG_FONT_SET_CUSTOM.format(os.path.basename(path)))
            else:
                font_choice["Noto Sans"].set(True)
                toggle_font_checkbox("Noto Sans")
                log_msg(LOG_FONT_CUSTOM_CANCELLED)
        else:
            custom_font_path.set("")
            set_font(selected_key)
            log_msg(LOG_FONT_SET_PRESET.format(selected_key))
        validate_all()

    def toggle_direction_checkbox(selected_key):
        for key, var in direction_choice.items():
            var.set(key == selected_key)

    def toggle_test_generation():
        is_test_mode = generate_test_var.get()
        state = "normal" if is_test_mode else "disabled"
        bold_font = ("맑은 고딕", 9, "bold")
        if is_test_mode:
            generate_test_check.config(text="시험지와 정답지를 모두 함께 생성합니다.", font=bold_font, fg="blue")
        else:
            generate_test_check.config(text="단어장만 생성합니다.", font=bold_font, fg="red")
        for widget in test_option_widgets:
            widget.config(state=state)
        validate_all()

    def toggle_sort_options(changed_var):
        if changed_var == "alpha" and vocab_sort_alpha_var.get():
            vocab_sort_random_var.set(False)
            log_msg(LOG_VOCAB_SORT_ALPHA)
        elif changed_var == "random" and vocab_sort_random_var.get():
            vocab_sort_alpha_var.set(False)
            log_msg(LOG_VOCAB_SORT_RANDOM)
        if not vocab_sort_alpha_var.get() and not vocab_sort_random_var.get():
            log_msg(LOG_VOCAB_SORT_ORIGINAL)

    def upload_watermark():
        file_path = filedialog.askopenfilename(filetypes=[("PNG 이미지", "*.png")])
        if not file_path:
            log_msg(LOG_WATERMARK_CANCELLED)
            return
        if not file_path.lower().endswith(".png"):
            log_msg(LOG_WATERMARK_INVALID_TYPE, tag="error")
            return
        if os.path.getsize(file_path) > 1024 * 1024:
            size_kb = round(os.path.getsize(file_path) / 1024)
            log_msg(LOG_WATERMARK_TOO_LARGE.format(size_kb), tag="error")
            reset_watermark_config()
            return
        global_state.watermark_config = {"image_path": file_path, "opacity": 0.20, "position": "center"}
        watermark_path.set(os.path.basename(file_path))
        opacity_scale.config(state="normal")
        opacity_scale.set(0.20)
        opacity_display_var.set("20%")
        log_msg(LOG_WATERMARK_SET_SUCCESS.format(os.path.basename(file_path)))
        try:
            load = Image.open(file_path)
            load.thumbnail((120, 120))
            render = ImageTk.PhotoImage(load)
            watermark_preview_label.config(image=render, text="")
            watermark_preview_label.image = render
        except Exception:
            watermark_preview_label.config(image="", text="미리보기 실패")

    def reset_watermark_config():
        global_state.watermark_config = None
        watermark_path.set("1MB 이하의 PNG 파일만 지원됩니다.")
        opacity_scale.config(state="normal")
        opacity_scale.set(0.20)
        opacity_scale.config(state="disabled")
        opacity_display_var.set("20%")
        log_msg(LOG_WATERMARK_RESET)
        watermark_preview_label.config(image="", text="워터마크 없음")
        watermark_preview_label.image = None

    def change_backup_path():
        path = filedialog.askdirectory(title="백업할 폴더를 선택하세요")
        if path:
            backup_path_str.set(path)

    def update_example_table(data_rows=None):
        default_data = [
            ["immaculate", "티 하나 없이 깔끔한; 오류가 전혀 없는", "*"],
            ["intrepid", "용감무쌍한, 두려움을 모르는", ""],
            ["introvert", "내성[내향]적인 사람", ""],
        ]
        display_data = data_rows if data_rows and len(data_rows) > 0 else default_data

        def note_to_text(note_value):
            note = str(note_value).strip()
            labels = []
            if "*" in note:
                labels.append("필수 출제")
            if "#" in note:
                labels.append("필수 배제")
            if "!" in note:
                labels.append("첫 글자 힌트")
            return ", ".join(labels)

        for i, row_data in enumerate(display_data):
            if i < len(example_cells):
                for j, cell_text in enumerate(row_data):
                    if j < len(example_cells[i]):
                        text_to_display = "" if pd.isna(cell_text) else str(cell_text)
                        if j == 2:
                            text_to_display = note_to_text(text_to_display)
                        example_cells[i][j].config(text=text_to_display)
        if data_rows is not None and len(data_rows) < len(example_cells):
            for i in range(len(data_rows), len(example_cells)):
                for j in range(len(example_cells[i])):
                    example_cells[i][j].config(text="")

    notebook = ttk.Notebook(scrollable_frame, style="TNotebook")
    notebook.pack(padx=10, pady=10, fill="x", expand=True)
    tab1, tab2, tab3 = ttk.Frame(notebook), ttk.Frame(notebook), ttk.Frame(notebook)
    notebook.add(tab1, text="기본 설정")
    notebook.add(tab2, text="상세 설정")
    notebook.add(tab3, text="출력 옵션")

    frame_excel = ttk.LabelFrame(tab1, text="엑셀 파일 업로드")
    frame_excel.pack(padx=10, pady=10, fill="x")
    drag_container = tk.Frame(frame_excel, bg="#f4f4f4", highlightbackground="#cccccc", highlightcolor="#cccccc", highlightthickness=1)
    drag_container.pack(padx=10, pady=(8, 0), fill="x")
    excel_button = tk.Button(drag_container, text="엑셀 파일 선택", bg="#f4f4f4", relief="flat", font=("맑은 고딕", 10, "bold"))
    excel_button.pack(side="left", padx=(10, 5), pady=12)
    reset_button = tk.Button(drag_container, text="파일 초기화", bg="#f4f4f4", relief="flat")
    reset_button.pack(side="right", padx=(5, 10), pady=12)
    drop_frame = tk.Label(drag_container, text="이곳에 엑셀 파일을 드래그하세요", bg="#f4f4f4", fg="#777777", anchor="w", height=3)
    drop_frame.pack(side="left", fill="x", expand=True, pady=12)
    drop_frame.drop_target_register(DND_FILES)

    desc_frame = ttk.Frame(frame_excel)
    desc_frame.pack(padx=10, pady=(6, 8), fill="x")
    tk.Label(desc_frame, text="헤더 없이 1행부터 내용을 써주세요     단어 | 뜻 | 비고 [ * : 필수 출제,  # : 필수 배제,  ! : 첫 글자 힌트]", font=("맑은 고딕", 8), anchor="w", justify="left", wraplength=760).pack(anchor="w")

    example_frame = ttk.Frame(frame_excel)
    example_frame.pack(padx=10, pady=(5, 10), fill="x")
    example_frame.columnconfigure(0, minsize=30)
    example_frame.columnconfigure(3, minsize=50)
    # 레이아웃 목표:
    # - B(뜻) 열을 충분히 넓게
    # - C(비고/라벨) 열은 짧게
    example_frame.columnconfigure(1, weight=1)
    example_frame.columnconfigure(2, weight=7)
    example_frame.columnconfigure(3, minsize=90, weight=1)
    header_font = ("맑은 고딕", 9, "bold")
    cell_font = ("맑은 고딕", 9)
    header_blank = tk.Label(example_frame, text="", background="#e6e6dd", relief="solid", borderwidth=1, font=header_font, fg="gray")
    header_a = tk.Label(example_frame, text="A", font=header_font, background="#e6e6dd", relief="solid", borderwidth=1, fg="gray")
    header_b = tk.Label(example_frame, text="B", font=header_font, background="#e6e6dd", relief="solid", borderwidth=1, fg="gray")
    header_c = tk.Label(example_frame, text="C", font=header_font, background="#e6e6dd", relief="solid", borderwidth=1, fg="gray")
    num_1 = tk.Label(example_frame, text="1", font=header_font, background="#e6e6dd", relief="solid", borderwidth=1, fg="gray")
    num_2 = tk.Label(example_frame, text="2", font=header_font, background="#e6e6dd", relief="solid", borderwidth=1, fg="gray")
    num_3 = tk.Label(example_frame, text="3", font=header_font, background="#e6e6dd", relief="solid", borderwidth=1, fg="gray")
    cell_1a = tk.Label(example_frame, text="immaculate", font=cell_font, anchor="w", padx=5, background="#ffffff", relief="solid", borderwidth=1)
    cell_1b = tk.Label(example_frame, text="티 하나 없이 깔끔한; 오류가 전혀 없는", font=cell_font, anchor="w", padx=5, background="#ffffff", relief="solid", borderwidth=1)
    cell_1c = tk.Label(example_frame, text="필수 출제", font=cell_font, anchor="w", padx=5, background="#ffffff", relief="solid", borderwidth=1)
    cell_2a = tk.Label(example_frame, text="intrepid", font=cell_font, anchor="w", padx=5, background="#ffffff", relief="solid", borderwidth=1)
    cell_2b = tk.Label(example_frame, text="용감무쌍한, 두려움을 모르는", font=cell_font, anchor="w", padx=5, background="#ffffff", relief="solid", borderwidth=1)
    cell_2c = tk.Label(example_frame, text="", font=cell_font, anchor="w", padx=5, background="#ffffff", relief="solid", borderwidth=1)
    cell_3a = tk.Label(example_frame, text="introvert", font=cell_font, anchor="w", padx=5, background="#ffffff", relief="solid", borderwidth=1)
    cell_3b = tk.Label(example_frame, text="내성[내향]적인 사람", font=cell_font, anchor="w", padx=5, background="#ffffff", relief="solid", borderwidth=1)
    cell_3c = tk.Label(example_frame, text="", font=cell_font, anchor="w", padx=5, background="#ffffff", relief="solid", borderwidth=1)
    example_cells = [[cell_1a, cell_1b, cell_1c], [cell_2a, cell_2b, cell_2c], [cell_3a, cell_3b, cell_3c]]
    header_blank.grid(row=0, column=0, sticky="nsew", ipady=3)
    header_a.grid(row=0, column=1, sticky="nsew", ipady=3)
    header_b.grid(row=0, column=2, sticky="nsew", ipady=3)
    header_c.grid(row=0, column=3, sticky="nsew", ipady=3)
    num_1.grid(row=1, column=0, sticky="nsew", ipady=3)
    cell_1a.grid(row=1, column=1, sticky="nsew", ipady=3)
    cell_1b.grid(row=1, column=2, sticky="nsew", ipady=3)
    cell_1c.grid(row=1, column=3, sticky="nsew", ipady=3)
    num_2.grid(row=2, column=0, sticky="nsew", ipady=3)
    cell_2a.grid(row=2, column=1, sticky="nsew", ipady=3)
    cell_2b.grid(row=2, column=2, sticky="nsew", ipady=3)
    cell_2c.grid(row=2, column=3, sticky="nsew", ipady=3)
    num_3.grid(row=3, column=0, sticky="nsew", ipady=3)
    cell_3a.grid(row=3, column=1, sticky="nsew", ipady=3)
    cell_3b.grid(row=3, column=2, sticky="nsew", ipady=3)
    cell_3c.grid(row=3, column=3, sticky="nsew", ipady=3)

    frame_title = ttk.LabelFrame(tab1, text="단어장 / 시험지 파일 제목")
    frame_title.pack(padx=10, pady=10, fill="x")
    entry_title = ttk.Entry(frame_title, font=("맑은 고딕", 11, "bold"))
    entry_title.pack(padx=10, pady=5, fill="x")

    frame_vocab = ttk.LabelFrame(tab2, text="단어장 설정")
    frame_vocab.pack(padx=10, pady=10, fill="x")
    tk.Checkbutton(frame_vocab, text="단어장은 엑셀 파일의 비고 옵션을 무시함 (# 필수 배제 표시한 단어도 포함)", variable=vocab_ignore_note_var, command=lambda: log_msg(LOG_VOCAB_IGNORE_NOTE_ON if vocab_ignore_note_var.get() else LOG_VOCAB_IGNORE_NOTE_OFF)).pack(anchor="w", padx=10, pady=5)
    sort_row = ttk.Frame(frame_vocab)
    sort_row.pack(anchor="w", padx=10, pady=5, fill="x")
    ttk.Label(sort_row, text="단어장 정렬 방식 (옵션):").pack(side="left", padx=(0, 15))
    tk.Checkbutton(sort_row, text="알파벳 순서", variable=vocab_sort_alpha_var, command=lambda: toggle_sort_options("alpha")).pack(side="left", padx=(0, 10))
    tk.Checkbutton(sort_row, text="무작위 순서", variable=vocab_sort_random_var, command=lambda: toggle_sort_options("random")).pack(side="left")

    frame_test = ttk.LabelFrame(tab2, text="시험지 설정")
    frame_test.pack(padx=10, pady=10, fill="x")
    generate_test_check = tk.Checkbutton(frame_test, variable=generate_test_var, command=toggle_test_generation, highlightthickness=0)
    generate_test_check.grid(row=0, column=0, columnspan=3, sticky="w", padx=5, pady=(5, 10))
    ttk.Label(frame_test, text="출제 문항 수:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
    spin_var_entry = ttk.Entry(frame_test, width=5, textvariable=spin_var)
    spin_var_entry.grid(row=1, column=1, padx=5, pady=5, sticky="w")
    min_required_widget = ttk.Label(frame_test, textvariable=min_required_label, foreground="red")
    min_required_widget.grid(row=1, column=2, padx=5, pady=5, sticky="w")
    ttk.Label(frame_test, text="시험지 세트 개수:").grid(row=2, column=0, padx=5, pady=5, sticky="w")
    set_count_spinbox = ttk.Spinbox(frame_test, from_=1, to=10, width=5, textvariable=set_count_var)
    set_count_spinbox.grid(row=2, column=1, padx=5, pady=5, sticky="w")
    ttk.Label(frame_test, text="비고 옵션:").grid(row=3, column=0, padx=5, pady=5, sticky="w")
    note_checkbox = tk.Checkbutton(frame_test, text="활성화 (필수 출제, 필수 배제, 힌트)", variable=note_var, command=lambda: log_msg(LOG_NOTE_OPTION_ON if note_var.get() else LOG_NOTE_OPTION_OFF))
    note_checkbox.grid(row=3, column=1, columnspan=2, sticky="w")
    ttk.Label(frame_test, text="출제 방향:").grid(row=4, column=0, padx=5, pady=5, sticky="w")
    direction_radios_frame = ttk.Frame(frame_test)
    direction_radios_frame.grid(row=4, column=1, columnspan=2, sticky="w")
    direction_radio_1 = tk.Checkbutton(direction_radios_frame, text="뜻을 보고 단어 쓰기", variable=direction_choice["뜻을 보고 단어 쓰기"], command=lambda: toggle_direction_checkbox("뜻을 보고 단어 쓰기"))
    direction_radio_1.pack(side="left")
    direction_radio_2 = tk.Checkbutton(direction_radios_frame, text="단어를 보고 뜻 쓰기", variable=direction_choice["단어를 보고 뜻 쓰기"], command=lambda: toggle_direction_checkbox("단어를 보고 뜻 쓰기"))
    direction_radio_2.pack(side="left")
    test_option_widgets = [spin_var_entry, set_count_spinbox, note_checkbox, direction_radio_1, direction_radio_2]

    frame_font = ttk.LabelFrame(tab3, text="폰트 설정")
    frame_font.pack(padx=10, pady=10, fill="x")
    font_frame = ttk.Frame(frame_font)
    font_frame.pack(anchor="w", padx=10, pady=5, fill="x")
    for key, var in font_choice.items():
        tk.Checkbutton(font_frame, text=key, variable=var, command=lambda k=key: toggle_font_checkbox(k)).pack(side="left", padx=5)
    ttk.Label(font_frame, textvariable=custom_font_path, foreground="red").pack(side="left", padx=10)

    frame_out = ttk.LabelFrame(tab3, text="워터마크 및 병합")
    frame_out.pack(padx=10, pady=10, fill="x")
    frame_watermark = ttk.Frame(frame_out)
    frame_watermark.pack(anchor="w", padx=10, pady=(6, 0), fill="x")
    tk.Button(frame_watermark, text="워터마크 이미지 업로드", command=upload_watermark, font=("맑은 고딕", 9, "bold")).pack(side="left")
    tk.Button(frame_watermark, text="초기화", command=reset_watermark_config).pack(side="left", padx=(10, 0))
    ttk.Label(frame_watermark, textvariable=watermark_path, foreground="red", font=("맑은 고딕", 8)).pack(side="left", padx=8)
    opacity_area = ttk.Frame(frame_watermark)
    opacity_area.pack(side="right")
    tk.Label(opacity_area, text="투명도:").pack(side="left", padx=(0, 4))
    opacity_scale = tk.Scale(opacity_area, from_=0.05, to=0.25, resolution=0.05, orient="horizontal", length=150, showvalue=0, state="disabled", sliderlength=15, command=lambda val: (opacity_display_var.set(f"{int(float(val) * 100)}%"), update_watermark_opacity(float(val))))
    opacity_scale.pack(side="left")
    tk.Label(opacity_area, textvariable=opacity_display_var, anchor="e", width=4).pack(side="left", padx=(6, 0))
    watermark_preview_frame = ttk.Frame(frame_out)
    watermark_preview_frame.pack(padx=10, pady=5, fill="x")
    watermark_preview_label = ttk.Label(watermark_preview_frame, text="워터마크 없음", anchor="center")
    watermark_preview_label.pack(pady=5)
    tk.Checkbutton(frame_out, text="단어장 + 시험지 + 정답지를 하나의 PDF로 병합합니다.", variable=merge_var, command=lambda: log_msg(LOG_MERGE_OPTION_ON if merge_var.get() else LOG_MERGE_OPTION_OFF)).pack(anchor="w", padx=10, pady=5)

    frame_file = ttk.LabelFrame(tab3, text="엑셀 파일 처리 옵션")
    frame_file.pack(padx=10, pady=10, fill="x")
    tk.Checkbutton(frame_file, text="PDF 생성 후 엑셀 파일 삭제", variable=delete_var, command=lambda: log_msg(LOG_DELETE_NOTICE if delete_var.get() else LOG_DELETE_OFF)).pack(anchor="w", padx=10, pady=(4, 2))
    tk.Checkbutton(frame_file, text="PDF 생성 후 엑셀 파일 이동(백업)", variable=backup_var, command=lambda: log_msg(LOG_BACKUP_NOTICE if backup_var.get() else LOG_BACKUP_OFF)).pack(anchor="w", padx=10, pady=(0, 2))
    frame_path = ttk.Frame(frame_file)
    frame_path.pack(padx=10, pady=(0, 4), fill="x")
    ttk.Label(frame_path, text="백업 경로:").pack(side="left")
    ttk.Label(frame_path, textvariable=backup_path_str, foreground="blue").pack(side="left", padx=5)
    ttk.Button(frame_path, text="변경", command=change_backup_path).pack(side="left", padx=5)

    style.configure("Gen.TButton", font=("맑은 고딕", 12, "bold"))
    progress_bar.pack(pady=(2, 0), padx=10, fill="x")
    def handle_generate():
        save_dir = filedialog.askdirectory(title="PDF 저장 폴더를 선택하세요")
        if not save_dir:
            return
        user_params = {
            "title": entry_title.get(),
            "question_count": int(spin_var.get()),
            "direction": "eng_to_kor" if direction_choice["단어를 보고 뜻 쓰기"].get() else "kor_to_eng",
            "note_flag": note_var.get(),
            "merge": merge_var.get(),
            "set_count": int(set_count_var.get()),
            "delete_flag": delete_var.get(),
            "backup_flag": backup_var.get(),
            "backup_path": backup_path_str.get(),
            "vocab_ignore_note": vocab_ignore_note_var.get(),
            "vocab_sort": "alphabet" if vocab_sort_alpha_var.get() else "random" if vocab_sort_random_var.get() else "original",
            "generate_test": generate_test_var.get(),
        }
        on_generate_click(user_params, save_dir, make_callbacks())

    generate_button.config(command=handle_generate)
    generate_button.pack(pady=8, ipadx=20, ipady=8)
    log_widget.pack(pady=(2, 5), padx=10, fill="x")
    copyright_label.pack(pady=(0, 10))

    excel_button.config(command=lambda: on_files_selected(ask_excel_files(), note_var.get(), make_callbacks()))
    reset_button.config(command=lambda: [on_reset_click(make_callbacks()), reset_watermark_config()])
    drop_frame.dnd_bind("<<Drop>>", lambda e: on_drop_files(e.data, note_var.get(), make_callbacks()))

    toggle_test_generation()
    reset_watermark_config()
    set_font("Noto Sans")
    log_msg(LOG_WELCOME)
    
    # Kiwi 형태소 분석기 백그라운드 초기화 시작
    init_kiwi_async(make_callbacks())
    
    root.mainloop()


if __name__ == "__main__":
    run_gui()
