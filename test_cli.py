import sys
import platform
import re
import os
import requests
from kiwipiepy import Kiwi

# ---------------------------------------------------------
# 운영체제 제한 안전장치
# ---------------------------------------------------------
if platform.system() != 'Windows':
    print("[Error] Windows 환경 전용 프로그램입니다. 실행을 중단합니다.")
    sys.exit(1)

# ---------------------------------------------------------
# 환경 변수 및 초기화
# ---------------------------------------------------------
API_KEY = os.getenv("STDICT_API_KEY", "").strip()

print("[System] Kiwi 형태소 분석기(CoNg 모델) 로딩 중...")
kiwi = Kiwi(num_workers=-1, model_type='cong')
print("[System] 로딩 완료.\n")
if not API_KEY:
    print("[System] STDICT_API_KEY가 없어 사전 API 조회는 건너뜁니다.")
print("=" * 70)
print("[단어장 뜻풀이 파서 - API 통합 버전 (Heuristic 제거)]")
print("종료: 내용 없이 [Enter] 입력 또는 [Ctrl+C]")
print("=" * 70)

TAG_EXPLANATION = {
    'NNG': '일반 명사', 'NNP': '고유 명사', 'NNB': '의존 명사', 'NR': '수사', 'NP': '대명사',
    'VV': '동사', 'VA': '형용사', 'VX': '보조 용언', 'VCP': '긍정 지정사', 'VCN': '부정 지정사',
    'MM': '관형사', 'MAG': '일반 부사', 'MAJ': '접속 부사', 'IC': '감탄사',
    'JKS': '주격 조사', 'JKC': '보격 조사', 'JKG': '관형격 조사', 'JKO': '목적격 조사', 'JKB': '부사격 조사',
    'JKV': '호격 조사', 'JKQ': '인용격 조사', 'JX': '보조사', 'JC': '접속 조사',
    'EP': '선어말 어미', 'EF': '종결 어미', 'EC': '연결 어미', 'ETN': '명사형 전성 어미', 'ETM': '관형형 전성 어미',
    'XPN': '체언 접두사', 'XSN': '명사 파생 접미사', 'XSV': '동사 파생 접미사', 'XSA': '형용사 파생 접미사',
    'XSM': '부사 파생 접미사', 'XR': '어근', 'SF': '종결 부호', 'SP': '구분 부호'
}

def query_dict_api(word):
    """표준국어대사전 API를 호출하여 단일 품사일 경우 반환합니다."""
    if not API_KEY:
        return None

    url = "https://stdict.korean.go.kr/api/search.do"
    params = {
        "key": API_KEY,
        "q": word,
        "req_type": "json",
        "method": "exact"
    }
    try:
        response = requests.get(url, params=params, timeout=3)
        if response.status_code == 200:
            data = response.json()
            if 'channel' in data and 'item' in data['channel']:
                simplified_pos = set()

                for item in data['channel']['item']:
                    pos_info = item.get('pos', '')
                    if not pos_info:
                        continue

                    if '명사' in pos_info or '수사' in pos_info or '대명사' in pos_info:
                        simplified_pos.add('명사')
                    elif '동사' in pos_info:
                        simplified_pos.add('동사')
                    elif '형용사' in pos_info:
                        simplified_pos.add('형용사')
                    elif '부사' in pos_info:
                        simplified_pos.add('부사')
                    elif '관형사' in pos_info:
                        simplified_pos.add('관형사')
                    elif '감탄사' in pos_info:
                        simplified_pos.add('감탄사')

                # 다중 품사(동음이의어 충돌 등)일 경우 API 판단 보류
                if len(simplified_pos) == 1:
                    return simplified_pos.pop()
    except Exception:
        pass
    return None

def guess_pos(text, step_log=""):
    """
    1. API 사전 검색 -> 2. Kiwi 분석 순서로 품사를 판별합니다.
    (위험한 끝말 휴리스틱 제거됨)
    """
    text = text.strip()
    clean_text = re.sub(r'[^\w\s]', '', text)
    if not clean_text:
        return "기타"

    # 1. 표준국어대사전 API 검증
    if len(clean_text.split()) <= 2:
        api_result = query_dict_api(clean_text)
        if api_result:
            if step_log:
                print(f"      [{step_log} 판별] '{clean_text}' -> 국립국어원 사전 매칭 -> {api_result}")
            return api_result

    # 2. Kiwi 형태소 분석 추론
    tokens = kiwi.tokenize(clean_text)
    if not tokens:
        return "기타"

    result = "기타"
    last_word = tokens[-1].form
    last_tag = tokens[-1].tag.split('-')[0]

    for token in reversed(tokens):
        base_tag = token.tag.split('-')[0]

        # 수식언 (관형사, 관형격 조사)
        if base_tag in ['MM', 'JKG']:
            result = "관형사"
            last_word, last_tag = token.form, base_tag
            break

        # 용언류 및 지정사
        elif base_tag in ['VV', 'VA', 'VX', 'XSV', 'XSA', 'VCP', 'VCN']:
            if base_tag in ['VV', 'XSV']:
                result = "동사"
            elif base_tag in ['VA', 'XSA', 'VCP', 'VCN']:
                result = "형용사"
            else:
                result = "보조 용언"
            last_word, last_tag = token.form, base_tag
            break

        # 체언류 (ETN 명사형 전성 어미 추가 -> 문자열 꼼수 대체)
        elif base_tag in ['NNG', 'NNP', 'NNB', 'NP', 'NR', 'ETN']:
            result = "명사"
            last_word, last_tag = token.form, base_tag
            break

        # 부사/감탄사 (XSM 부사 파생 접미사 포함)
        elif base_tag in ['MAG', 'MAJ', 'XSM']:
            result = "부사"
            last_word, last_tag = token.form, base_tag
            break
        elif base_tag == 'IC':
            result = "감탄사"
            last_word, last_tag = token.form, base_tag
            break

    # [실무 보정 1] 의존명사 결합 보조 용언 -> 동사 편입
    if result == "형용사":
        token_tags = [f"{t.form}/{t.tag.split('-')[0]}" for t in tokens]
        if any(aux in token_tags for aux in ["체/NNB", "척/NNB", "법/NNB", "듯/NNB", "만/NNB"]):
            result = "동사"
            if step_log:
                print("      [Logic: 실무 보정 1] 보조 용언(체/척/등) 구조 -> 동사 편입.")

    # [실무 보정 2] 관형사 -> 형용사 편입
    if result == "관형사":
        result = "형용사"
        if step_log:
            print(f"      [Logic: 실무 보정 2] 관형사 및 관형격 조사('{last_word}') -> 형용사 편입.")

    if result == "기타":
        result = f"기타({last_tag})"

    if step_log:
        token_log_list = [f"{t.form}/{t.tag.split('-')[0]}" for t in tokens]
        print(f"      [{step_log} 판별] '{clean_text}' -> Kiwi 분석: {token_log_list} -> 핵심 형태소 '{last_word}' 기준 -> {result}")

    return result

def format_style_a(final_results):
    if not final_results:
        return ""

    abbr = {"명사": "(명)", "동사": "(동)", "형용사": "(형)", "부사": "(부)", "감탄사": "(감)", "관형사": "(관)"}
    grouped = {}
    for res in final_results:
        grouped.setdefault(res['품사'], []).append(res['뜻'])

    formatted_lines = []
    for pos, meanings in grouped.items():
        pos_label = abbr.get(pos, f"({pos})")
        if len(meanings) == 1:
            formatted_lines.append(f"{pos_label} {meanings[0]}")
        else:
            meanings_str = " ".join([f"{i+1}. {m}" for i, m in enumerate(meanings)])
            formatted_lines.append(f"{pos_label} {meanings_str}")

    return "\n".join(formatted_lines)

def smart_split_meanings(raw_text):
    print(f"\n▶ [입력 데이터]: {raw_text}\n")

    strong_chunks = re.split(r'[;/]', raw_text)
    print(f"[Logic: 1단계] 강한 구분자(;/ ) 분리: {strong_chunks}")

    final_results = []

    for chunk_idx, chunk in enumerate(strong_chunks, 1):
        chunk = chunk.strip()
        if not chunk:
            continue
        print(f"\n  --- Chunk {chunk_idx} 처리 시작: '{chunk}' ---")

        def hide_comma(match): return match.group(0).replace(',', '<COMMA>')
        protected_chunk = re.sub(r'\([^)]*\)|\[[^\]]*\]', hide_comma, chunk)

        weak_chunks = [c.strip() for c in protected_chunk.split(',')]
        print(f"  [Logic: 3단계] 약한 구분자(,) 분리: {weak_chunks}")

        merged_chunks = []
        for w_idx, w_chunk in enumerate(weak_chunks):
            restored = w_chunk.replace('<COMMA>', ',')
            if not restored:
                continue

            if not merged_chunks:
                merged_chunks.append(restored)
                continue

            prev_chunk = merged_chunks[-1]
            curr_chunk = restored
            print(f"    -> [검증] 앞: '{prev_chunk}' / 뒤: '{curr_chunk}'")

            is_list_continuation = False

            # 병합 조건 검사
            if re.match(r'^(및|과|와|이나|나)(\s|$)', curr_chunk):
                is_list_continuation = True
                print("      [Logic: 병합] 조건 1 성립 (접속사 시작).")
            else:
                match_deung = re.match(r'^(.*?)\s*(\S+)\s+등(을|를|이|가|에|의|\s|$)', curr_chunk)
                if match_deung:
                    target_word = match_deung.group(2)
                    prev_pos = guess_pos(prev_chunk)
                    target_pos = guess_pos(target_word)
                    if prev_pos == target_pos or (prev_pos in ["동사", "형용사"] and target_pos in ["동사", "형용사"]):
                        is_list_continuation = True
                        print("      [Logic: 병합] 조건 2 성립 (품사 호환).")

            if not is_list_continuation and re.match(r'^\S+(을|를|이|가|와|과)(\s|$)', curr_chunk):
                if guess_pos(prev_chunk) == "명사":
                    is_list_continuation = True
                    print("      [Logic: 병합] 조건 3 성립 (명사 + 조사).")

            # 병합 실행 및 역방향 연쇄 병합
            if is_list_continuation:
                merged_chunks[-1] = f"{prev_chunk}, {curr_chunk}"
                while len(merged_chunks) >= 2:
                    target_chunk = merged_chunks[-1]
                    prior_chunk = merged_chunks[-2]
                    if guess_pos(prior_chunk) == "명사":
                        merged_chunks.pop()
                        merged_chunks.pop()
                        merged_chunks.append(f"{prior_chunk}, {target_chunk}")
                        print("      [Logic: 연쇄 병합] 이전 조각 명사 편입.")
                    else:
                        break
            else:
                merged_chunks.append(curr_chunk)
                print("      [Logic: 분리] 연결성 없음. 독립 문구로 처리.")

        # 4단계: 품사 최종 판별
        print("  [Logic: 4단계] 최종 품사 판별")
        for res in merged_chunks:
            final_pos = guess_pos(res, "최종")
            final_results.append({"뜻": res, "품사": final_pos})

    print("\n" + "=" * 50)
    print(" [출력 결과 (Style A)]")
    print(format_style_a(final_results))
    print("=" * 50 + "\n")

    return final_results

# ---------------------------------------------------------
# 실행 루프
# ---------------------------------------------------------
try:
    while True:
        user_input = input("입력: ")
        if not user_input.strip() or user_input.strip().lower() in ['q', 'quit', 'exit']:
            print("[System] 프로그램 종료.")
            break
        smart_split_meanings(user_input)
except KeyboardInterrupt:
    print("\n[System] 강제 종료.")
except EOFError:
    print("\n[System] 프로그램 종료.")
