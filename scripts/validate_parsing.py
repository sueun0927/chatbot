import re
import json

# Copy of parsing helpers used by the app (so this script can run standalone)

def _extract_json_block(text: str):
    m = re.search(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", text, re.IGNORECASE)
    if m:
        return m.group(1)
    m = re.search(r"(\{[\s\S]*\})", text)
    if m:
        return m.group(1)
    return None


def _parse_json_from_text(text: str):
    block = _extract_json_block(text)
    if not block:
        return None
    try:
        return json.loads(block)
    except Exception:
        cleaned = re.sub(r",\s*,", ",", block)
        cleaned = re.sub(r",\s*}\s*", "}", cleaned)
        try:
            return json.loads(cleaned)
        except Exception:
            return None


if __name__ == '__main__':
    # Sample assistant output that includes a JSON block and extra commentary
    assistant_output = '''아래는 분석 결과입니다.\n```json
{
  "summary": "요약 문장 예시: 주요 성향과 2025/2026 흐름 요약입니다.",
  "personality": [
    "사교적이고 적극적인 성향",
    "분석적이며 신중함을 가짐",
    "도전적인 상황에서 자신감이 있음",
    "내향적인 시기와 외향적인 시기를 번갈아 겪음"
  ],
  "appearance": [
    "강한 인상과 뚜렷한 표정",
    "긴 얼굴형과 뚜렷한 광대"
  ],
  "solar_return_2025": [
    "직업 및 명성 관련 기회",
    "재정적 재구성의 시기"
  ],
  "solar_return_2026": [
    "관계와 파트너십 강화의 시기",
    "건강과 일상 관리에 주의가 필요한 시기"
  ],
  "transits": [
    "2025년 중반에 주요 행성의 합(Conjunction)으로 변화 촉발",
    "2026년 초에 안정화되는 흐름 예상"
  ],
  "follow_up_questions": [
    "직업 관련 더 자세한 조언을 원하시나요?",
    "사랑/관계에 대한 구체적 시점을 알고 싶으신가요?",
    "건강 개선을 위한 실질적 조언을 원하시나요?"
  ],
  "extra": "추가적으로 궁금한 점을 물어보세요."
}
```\n추가 설명: 이 분석은 예시입니다.'''

    parsed = _parse_json_from_text(assistant_output)
    if parsed is None:
        print("파싱 실패: JSON 블록을 찾지 못했습니다 또는 파싱에 실패했습니다.")
    else:
        print("파싱 성공: 결과 요약 ->", parsed.get('summary'))
        print("성격 항목 수:", len(parsed.get('personality', [])))
        print("외모 항목 수:", len(parsed.get('appearance', [])))
        print("2025 항목:", parsed.get('solar_return_2025'))
        print("추천 질문:", parsed.get('follow_up_questions'))
