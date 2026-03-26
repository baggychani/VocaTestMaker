import os
import random
from math import ceil

import pandas as pd
from PyPDF2 import PdfMerger
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph

from core.font_manager import get_font_paths, register_all_fonts
from core.log_messages import (
    LOG_PDF_MERGED_SUCCESS,
    LOG_PDF_MERGED_FAILED,
    LOG_NOT_ENOUGH_AVAILABLE_WORDS,
    LOG_NO_SAVE_DIR,
    LOG_TOO_MANY_REQUIRED_WORDS,
)
from core.watermark_applier import add_watermark

register_all_fonts()


class Config:
    PAGE_SIZE = A4
    TOP_MARGIN = 40
    BOTTOM_MARGIN = 40
    FONT_SIZE = 12
    ROW_HEIGHT = 20


def avoid_overwrite(path):
    base, ext = os.path.splitext(path)
    counter = 1
    while os.path.exists(path):
        path = f"{base} ({counter}){ext}"
        counter += 1
    return path


def add_page_number(canvas: Canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 9)
    page_num = canvas.getPageNumber()
    canvas.drawCentredString(Config.PAGE_SIZE[0] / 2.0, 15, str(page_num))
    canvas.restoreState()


def get_watermark_wrapper(watermark_config):
    def wrapper(canvas, doc):
        add_page_number(canvas, doc)
        if watermark_config:
            msg = add_watermark(canvas, watermark_config)
            if msg:
                print(msg)

    return wrapper


def create_vocabulary_pdf(df, output_filename, title, font_paths, watermark_config=None, log_widget=None):
    bold_font = font_paths["bold"]
    light_font = font_paths["light"]
    pdf = SimpleDocTemplate(output_filename, pagesize=Config.PAGE_SIZE,
                            topMargin=Config.TOP_MARGIN, bottomMargin=Config.BOTTOM_MARGIN)

    title_style = ParagraphStyle(name="Title", fontName=bold_font,
                                 fontSize=Config.FONT_SIZE + 6,
                                 alignment=1, spaceAfter=24)

    cell_style = ParagraphStyle(name="CellStyle", fontName=light_font, fontSize=Config.FONT_SIZE, leading=16)
    header_style = ParagraphStyle(name="HeaderStyle", fontName=bold_font, fontSize=Config.FONT_SIZE, alignment=1)

    elements = [Paragraph(title, title_style)]

    data = [[Paragraph("번호", header_style), Paragraph("단어", header_style), Paragraph("뜻", header_style)]]
    for i, (_, row) in enumerate(df.iterrows(), 1):
        word_p = Paragraph(str(row['단어']), cell_style)
        meaning_p = Paragraph(str(row['뜻']), cell_style)
        data.append([str(i), word_p, meaning_p])

    table = Table(data, colWidths=[40, 170, 280])
    table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('ALIGN', (0, 1), (0, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('FONTNAME', (0, 1), (0, -1), bold_font),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('BACKGROUND', (0, 0), (-1, 0), colors.whitesmoke),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    elements.append(table)
    pdf.build(elements,
              onFirstPage=get_watermark_wrapper(watermark_config),
              onLaterPages=get_watermark_wrapper(watermark_config))


def create_test_pdf(df, output_filename, title, direction, question_count, note_flag, font_paths,
                    watermark_config=None):
    bold_font = font_paths["bold"]
    light_font = font_paths["light"]
    pdf = SimpleDocTemplate(output_filename, pagesize=Config.PAGE_SIZE,
                            topMargin=Config.TOP_MARGIN, bottomMargin=Config.BOTTOM_MARGIN)

    title_style = ParagraphStyle(name="Title", fontName=bold_font, fontSize=Config.FONT_SIZE + 6, alignment=1,
                                 spaceAfter=24)

    cell_style = ParagraphStyle(name="CellStyle", fontName=light_font, fontSize=Config.FONT_SIZE, leading=16)
    header_style = ParagraphStyle(name="HeaderStyle", fontName=bold_font, fontSize=Config.FONT_SIZE, alignment=1)

    elements = [Paragraph(title, title_style)]
    data = [["점수", f"/ {question_count}", ""]]

    if direction == "eng_to_kor":
        data.append([Paragraph("번호", header_style), Paragraph("단어", header_style), Paragraph("뜻", header_style)])
        for idx, row in df.iterrows():
            word_p = Paragraph(str(row['단어']), cell_style)
            data.append([str(idx + 1), word_p, ""])
        col_widths = [40, 170, 280]
    else:
        data.append([Paragraph("번호", header_style), Paragraph("뜻", header_style), Paragraph("단어", header_style)])
        for idx, row in df.iterrows():
            hint = ""
            hint_len = row.get("hint_length", 0)
            if note_flag and hint_len > 0:
                word = str(row['단어'])
                hint = word[:hint_len]
            meaning_p = Paragraph(str(row['뜻']), cell_style)
            data.append([str(idx + 1), meaning_p, hint])
        col_widths = [40, 280, 170]

    table = Table(data, colWidths=col_widths)
    table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('FONTNAME', (0, 0), (-1, 1), bold_font),
        ('FONTNAME', (0, 2), (0, -1), bold_font),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('BACKGROUND', (0, 1), (-1, 1), colors.whitesmoke),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    elements.append(table)
    pdf.build(elements,
              onFirstPage=get_watermark_wrapper(watermark_config),
              onLaterPages=get_watermark_wrapper(watermark_config))


def create_answer_sheet_pdf(df, output_filename, title, font_paths):
    bold_font = font_paths["bold"]
    light_font = font_paths["light"]
    pdf = SimpleDocTemplate(output_filename, pagesize=Config.PAGE_SIZE,
                            topMargin=Config.TOP_MARGIN, bottomMargin=Config.BOTTOM_MARGIN)

    title_style = ParagraphStyle(name="Title", fontName=bold_font,
                                 fontSize=Config.FONT_SIZE + 6,
                                 alignment=1, spaceAfter=24)

    cell_style = ParagraphStyle(name='AnswerStyle', fontName=light_font, fontSize=Config.FONT_SIZE - 1)

    elements = [Paragraph(title, title_style)]

    data = []
    num_items = len(df)
    num_rows = ceil(num_items / 2)
    col_widths = [40, 205, 40, 205]

    for i in range(num_rows):
        row = []
        for j in [i, i + num_rows]:
            if j < num_items:
                word = df.iloc[j]['단어']
                word_para = Paragraph(str(word), cell_style)
                row += [str(j + 1), word_para]
            else:
                row += ["", ""]
        data.append(row)

    table = Table(data, colWidths=col_widths)
    table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('FONTNAME', (0, 0), (0, -1), bold_font),
        ('FONTNAME', (2, 0), (2, -1), bold_font),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ]))
    elements.append(table)
    pdf.build(elements, onFirstPage=add_page_number, onLaterPages=add_page_number)


def generate_all_pdfs(
        df=None, title=None, question_count=None, required_df=None, available_df=None,
        note_flag=False, font_name="Noto Sans", custom_font_path=None,
        set_count=1, direction="eng_to_kor", merge=False, save_dir=None,
        batch_inputs=None, watermark_config=None,
        vocab_ignore_note=False, vocab_sort="original",
        generate_test=True
):
    font_paths, _ = get_font_paths(font_name, custom_font_path)
    generated_files = []

    if not save_dir:
        raise Exception(LOG_NO_SAVE_DIR)

    if batch_inputs:
        pass
    else:
        required_df = required_df if required_df is not None else pd.DataFrame()
        available_df = available_df if available_df is not None else pd.DataFrame()
        df = df if df is not None else pd.DataFrame()

        loop_count = set_count if generate_test else 1

        for i in range(loop_count):
            if i == 0:
                vocab_title = f"{title} - 단어장"
                vocab_filename = avoid_overwrite(os.path.join(save_dir, f"{vocab_title}.pdf"))
                vocab_df = df.copy()

                if not vocab_ignore_note:
                    vocab_df = vocab_df[~vocab_df["is_excluded"]].copy()
                if vocab_sort == "alphabet":
                    vocab_df = vocab_df.sort_values(by="단어")
                elif vocab_sort == "random":
                    vocab_df = vocab_df.sample(frac=1).reset_index(drop=True)

                create_vocabulary_pdf(vocab_df, vocab_filename, vocab_title, font_paths, watermark_config)
                generated_files.append(vocab_filename)

            if generate_test:
                test_title = f"{title} - TEST" if set_count == 1 else f"{title} - TEST {i + 1}"
                answer_title = f"{title} - 정답지" if set_count == 1 else f"{title} - 정답지 {i + 1}"

                test_filename = avoid_overwrite(os.path.join(save_dir, f"{test_title}.pdf"))
                answer_filename = avoid_overwrite(os.path.join(save_dir, f"{answer_title}.pdf"))

                if len(required_df) > question_count:
                    raise ValueError(LOG_TOO_MANY_REQUIRED_WORDS.format(len(required_df)))
                if len(available_df) < question_count - len(required_df):
                    raise ValueError(LOG_NOT_ENOUGH_AVAILABLE_WORDS.format(len(available_df)))

                selected_df = pd.concat([
                    required_df,
                    available_df.sample(n=question_count - len(required_df), random_state=random.randint(0, 9999))
                ]).sample(frac=1).reset_index(drop=True)

                create_test_pdf(selected_df, test_filename, test_title, direction, question_count, note_flag,
                                font_paths, watermark_config)
                create_answer_sheet_pdf(selected_df, answer_filename, answer_title, font_paths)
                generated_files.extend([test_filename, answer_filename])

    if merge:
        merged_filename = avoid_overwrite(os.path.join(save_dir, f"{title} - 통합본.pdf"))
        try:
            merger = PdfMerger()
            for file in generated_files:
                merger.append(file)
            merger.write(merged_filename)
            merger.close()

            for file in generated_files:
                try:
                    os.remove(file)
                except Exception:
                    pass
            print(LOG_PDF_MERGED_SUCCESS.format(merged_filename))
        except Exception as e:
            print(LOG_PDF_MERGED_FAILED.format(str(e)))
