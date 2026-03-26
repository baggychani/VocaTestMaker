import re
import requests
from typing import List, Dict, Optional, Any
from core.config import STDICT_API_KEY

class MeaningParser:
    """
    엑셀의 '뜻' 열에 입력된 텍스트를 분석하여 품사별로 구조화합니다.
    표준국어대사전 API와 Kiwi 형태소 분석기를 함께 사용합니다.
    """

    DICT_URL = "https://stdict.korean.go.kr/api/search.do"

    # 품사 약어 매핑
    POS_ABBR = {
        "명사": "(명)",
        "동사": "(동)",
        "형용사": "(형)",
        "부사": "(부)",
        "감탄사": "(감)",
        "관형사": "(관)"
    }

    def __init__(self, kiwi_instance: Optional[Any] = None):
        """
        kiwi_instance: 이미 로딩된 Kiwi 인스턴스. 없으면 형태소 분석 기반 추론이 제한됩니다.
        """
        self.kiwi = kiwi_instance
        self.logic_logs: List[str] = []

    def _add_log(self, msg: str):
        """사고 과정을 로그에 기록합니다."""
        self.logic_logs.append(msg)

    def clear_logs(self):
        """로그를 초기화합니다."""
        self.logic_logs = []

    def query_dict_api(self, word: str) -> Optional[str]:
        """표준국어대사전 API를 호출하여 단일 품사일 경우 반환합니다."""
        if not STDICT_API_KEY:
            return None

        params = {
            "key": STDICT_API_KEY,
            "q": word,
            "req_type": "json",
            "method": "exact"
        }
        try:
            response = requests.get(self.DICT_URL, params=params, timeout=3)
            if response.status_code == 200:
                data = response.json()
                if 'channel' in data and 'item' in data['channel']:
                    simplified_pos = set()
                    for item in data['channel']['item']:
                        pos_info = item.get('pos', '')
                        if not pos_info:
                            continue

                        if any(p in pos_info for p in ['명사', '수사', '대명사']):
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

                    if len(simplified_pos) == 1:
                        return simplified_pos.pop()
        except Exception:
            pass
        return None

    def guess_pos(self, text: str, step_log: str = "") -> str:
        """API 및 형태소 분석을 통해 품사를 추론합니다."""
        text = text.strip()
        clean_text = re.sub(r'[^\w\s]', '', text)
        if not clean_text:
            return "기타"

        # 1. 사전 API 검증 (단어가 짧을 때만)
        if len(clean_text.split()) <= 2:
            api_result = self.query_dict_api(clean_text)
            if api_result:
                if step_log:
                    self._add_log(f"      [{step_log} 판별] '{clean_text}' -> 국립국어원 사전 매칭 -> {api_result}")
                return api_result

        # 2. Kiwi 형태소 분석 추론
        if not self.kiwi:
            return "기타"

        tokens = self.kiwi.tokenize(clean_text)
        if not tokens:
            return "기타"

        result = "기타"
        last_tag = tokens[-1].tag.split('-')[0]
        last_word = tokens[-1].form

        for token in reversed(tokens):
            base_tag = token.tag.split('-')[0]

            if base_tag in ['MM', 'JKG']:
                result = "관형사"
                last_word = token.form
                break
            elif base_tag in ['VV', 'VA', 'VX', 'XSV', 'XSA', 'VCP', 'VCN']:
                if base_tag in ['VV', 'XSV']:
                    result = "동사"
                else:
                    result = "형용사"
                last_word = token.form
                break
            elif base_tag in ['NNG', 'NNP', 'NNB', 'NP', 'NR', 'ETN']:
                result = "명사"
                last_word = token.form
                break
            elif base_tag in ['MAG', 'MAJ', 'XSM']:
                result = "부사"
                last_word = token.form
                break
            elif base_tag == 'IC':
                result = "감탄사"
                last_word = token.form
                break

        # 실무 보정 1: 의존명사 결합 보조 용언 -> 동사
        if result == "형용사":
            token_tags = [f"{t.form}/{t.tag.split('-')[0]}" for t in tokens]
            if any(aux in token_tags for aux in ["체/NNB", "척/NNB", "법/NNB", "듯/NNB", "만/NNB"]):
                result = "동사"
                if step_log:
                    self._add_log("      [Logic: 실무 보정 1] 보조 용언(체/척/등) 구조 -> 동사 편입.")

        # 실무 보정 2: 관형사 -> 형용사
        if result == "관형사":
            result = "형용사"
            if step_log:
                self._add_log(f"      [Logic: 실무 보정 2] 관형사 및 관형격 조사('{last_word}') -> 형용사 편입.")

        if step_log:
            token_log_list = [f"{t.form}/{t.tag.split('-')[0]}" for t in tokens]
            self._add_log(f"      [{step_log} 판별] '{clean_text}' -> Kiwi 분석: {token_log_list} -> 핵심 형태소 '{last_word}' 기준 -> {result}")

        return result if result != "기타" else f"기타({last_tag})"

    def parse_meaning(self, raw_text: str) -> str:
        """
        입력된 원시 텍스트를 분석하여 구조화된 문자열로 반환합니다.
        예: '사람, 먹다; 친구' -> '(명) 1. 사람 2. 친구 (동) 먹다'
        """
        if not raw_text or not str(raw_text).strip():
            return ""

        self._add_log(f"\n▶ [입력 데이터]: {raw_text}")

        # 1단계: 강한 구분자(;, /) 분리
        strong_chunks = [c.strip() for c in re.split(r'[;/]', str(raw_text)) if c.strip()]
        self._add_log(f"  [Logic: 1단계] 강한 구분자(;/ ) 분리: {strong_chunks}")

        final_results = []

        for idx, chunk in enumerate(strong_chunks, 1):
            self._add_log(f"\n  --- Chunk {idx} 처리 시작: '{chunk}' ---")

            # 2단계: 괄호 안의 쉼표 보호 처리
            def hide_comma(match): return match.group(0).replace(',', '<COMMA>')
            protected = re.sub(r'\([^)]*\)|\[[^\]]*\]', hide_comma, chunk)

            # 3단계: 약한 구분자(,) 분리 및 병합 검색
            weak_chunks = [c.strip() for c in protected.split(',') if c.strip()]
            self._add_log(f"  [Logic: 3단계] 약한 구분자(,) 분리: {weak_chunks}")

            merged = []
            for w_chunk in weak_chunks:
                restored = w_chunk.replace('<COMMA>', ',')
                if not merged:
                    merged.append(restored)
                    continue

                prev = merged[-1]
                curr = restored
                self._add_log(f"    -> [검증] 앞: '{prev}' / 뒤: '{curr}'")
                is_merge = False

                # 병합 조건
                if re.match(r'^(및|과|와|이나|나)(\s|$)', curr):
                    is_merge = True
                    self._add_log("      [Logic: 병합] 조건 1 성립 (접속사 시작).")
                else:
                    # 등(조사) 처리 및 품사 호환성 확인
                    match_deung = re.match(r'^(.*?)\s*(\S+)\s+등(을|를|이|가|에|의|\s|$)', curr)
                    if match_deung:
                        target_word = match_deung.group(2)
                        p_pos = self.guess_pos(prev)
                        t_pos = self.guess_pos(target_word)
                        if p_pos == t_pos or (p_pos in ["동사", "형용사"] and t_pos in ["동사", "형용사"]):
                            is_merge = True
                            self._add_log("      [Logic: 병합] 조건 2 성립 (품사 호환).")

                if not is_merge and re.match(r'^\S+(을|를|이|가|와|과)(\s|$)', curr):
                    if self.guess_pos(prev) == "명사":
                        is_merge = True
                        self._add_log("      [Logic: 병합] 조건 3 성립 (명사 + 조사).")

                if is_merge:
                    merged[-1] = f"{prev}, {curr}"
                    # 역방향 연쇄 병합 (명사 위주)
                    while len(merged) >= 2:
                        t_chunk = merged[-1]
                        p_chunk = merged[-2]
                        if self.guess_pos(p_chunk) == "명사":
                            merged.pop()
                            merged.pop()
                            merged.append(f"{p_chunk}, {t_chunk}")
                            self._add_log("      [Logic: 연쇄 병합] 이전 조각 명사 편입.")
                        else:
                            break
                else:
                    merged.append(curr)
                    self._add_log("      [Logic: 분리] 연결성 없음. 독립 문구로 처리.")

            # 4단계: 품사 판별 및 결과 수집
            for m_chunk in merged:
                pos = self.guess_pos(m_chunk, "최종")
                final_results.append({"뜻": m_chunk, "품사": pos})

        self._add_log("\n" + "=" * 50)
        formatted = self._format_style_a(final_results)
        self._add_log(f" [출력 결과 (Style A)]\n{formatted}")
        self._add_log("=" * 50 + "\n")

        return formatted

    def _format_style_a(self, results: List[Dict]) -> str:
        """결과 리스트를 최종 문자열로 포맷팅합니다."""
        if not results:
            return ""

        grouped = {}
        for res in results:
            grouped.setdefault(res['품사'], []).append(res['뜻'])

        lines = []
        for pos, meanings in grouped.items():
            label = self.POS_ABBR.get(pos, f"({pos})")
            if len(meanings) == 1:
                lines.append(f"{label} {meanings[0]}")
            else:
                m_str = " ".join([f"{i+1}. {m}" for i, m in enumerate(meanings)])
                lines.append(f"{label} {m_str}")

        return "\n".join(lines)
