import os
import re
import json
import streamlit as st
from datetime import datetime, date, time
from openai import OpenAI
try:
    import requests
    from timezonefinder import TimezoneFinder
    import pytz
    GEOTZ_AVAILABLE = True
except Exception:
    requests = None
    TimezoneFinder = None
    pytz = None
    GEOTZ_AVAILABLE = False
from typing import Any, Optional, Dict


st.set_page_config(page_title="🪐astrology house🪐", page_icon="🔮")
st.title("🪐astrology house🪐")

# Custom CSS: white background, Korean-friendly font, purple bordered chat boxes
st.markdown(
        """
        <style>
            /* Background: space image with overlay */
            html, body, .stApp {
                background: linear-gradient(rgba(255,255,255,0.86), rgba(255,255,255,0.86)), url('https://images.unsplash.com/photo-1446776811953-b23d57bd21aa?ixlib=rb-4.0.3&auto=format&fit=crop&w=1650&q=80') center/cover no-repeat fixed !important;
            }

            /* All text black, Malgun Gothic font - REDUCED line-height */
            html, body, .stApp, .stApp *, 
            .stMarkdown, .stMarkdown *, 
            .stText, .stText *,
            .stExpander, .stExpander *,
            .stChatMessage, .stChatMessage *,
            h1, h2, h3, h4, h5, h6, p, span, div, li, ul, ol {
                color: #000000 !important;
                font-family: 'Malgun Gothic', 'Apple SD Gothic Neo', 'Noto Sans KR', sans-serif !important;
                line-height: 1.4 !important;
            }

            /* Center title */
            .stApp h1 {
                text-align: center !important;
            }

            /* Reduce spacing - VERY COMPACT */
            .stForm > div > div {
                margin-bottom: 0.2rem !important;
                padding-bottom: 0 !important;
            }

            .stTextInput, .stTextArea {
                margin-bottom: 0.2rem !important;
                margin-top: 0 !important;
            }

            .stForm .stTextInput > label,
            .stForm .stTextArea > label {
                margin-bottom: 0.1rem !important;
                padding-bottom: 0 !important;
            }

            .stForm .stTextInput > div,
            .stForm .stTextArea > div {
                margin-top: 0 !important;
                padding-top: 0 !important;
            }

            /* Hide only visual test icons in expander and chat messages */
            .stExpander svg[data-testid*="icon"],
            .stChatMessage svg[data-testid*="icon"],
            .stExpander span[data-testid*="stIcon"],
            .stChatMessage span[data-testid*="stIcon"] {
                display: none !important;
            }

            /* Input fields: FORCE VISIBLE - only inner input/textarea visible */
            .stForm .stTextInput > div,
            .stForm .stTextArea > div,
            .stExpander .stTextInput > div,
            .stExpander .stTextArea > div {
                background: transparent !important;
                border: none !important;
                box-shadow: none !important;
                padding: 0 !important;
            }

            .stForm input,
            .stForm textarea,
            .stForm select,
            .stForm .stTextInput input,
            .stForm .stTextArea textarea,
            .stExpander input,
            .stExpander textarea,
            .stExpander .stTextInput input,
            .stExpander .stTextArea textarea {
                color: #000000 !important;
                background: rgba(255,255,255,0.96) !important;
                border: 2px solid #e6dcfa !important;
                border-radius: 4px !important;
                caret-color: #000000 !important;
                resize: none !important;
                opacity: 1 !important;
                visibility: visible !important;
                display: block !important;
            }

            /* Remove ALL pink/red/highlight border effects */
            input:focus, input:active, input:focus-visible, input:hover,
            textarea:focus, textarea:active, textarea:focus-visible, textarea:hover,
            select:focus, select:active, select:focus-visible, select:hover {
                border: 2px solid #e6dcfa !important;
                outline: none !important;
                box-shadow: none !important;
                border-color: #e6dcfa !important;
            }

            .stTextInput, .stTextInput *, 
            .stTextInput>div, .stTextInput>div>div,
            .stTextArea, .stTextArea *,
            .stTextArea>div, .stTextArea>div>div {
                opacity: 1 !important;
                visibility: visible !important;
            }

            .stTextInput>div>input, 
            .stTextArea>div>textarea, 
            .stSelectbox>div,
            .stNumberInput>div>input {
                color: #000000 !important;
                background: rgba(255,255,255,0.96) !important;
                border: 2px solid #e6dcfa !important;
                border-radius: 4px !important;
                caret-color: #000000 !important;
                resize: none !important;
                opacity: 1 !important;
                visibility: visible !important;
            }

            .stTextInput>div>input:focus, 
            .stTextInput>div>input:active,
            .stTextInput>div>input:focus-visible,
            .stTextArea>div>textarea:focus,
            .stTextArea>div>textarea:active, 
            .stTextArea>div>textarea:focus-visible,
            .stSelectbox>div:focus,
            .stSelectbox>div:active,
            .stNumberInput>div>input:focus,
            .stNumberInput>div>input:active {
                border: 2px solid #e6dcfa !important;
                outline: none !important;
                box-shadow: none !important;
                border-color: #e6dcfa !important;
            }

            /* Chat input: white long thin box at bottom center */
            .stChatInput {
                background: transparent !important;
                padding: 20px 0 !important;
                position: fixed !important;
                bottom: 0 !important;
                left: 0 !important;
                right: 0 !important;
                width: 100% !important;
                display: flex !important;
                justify-content: center !important;
                align-items: center !important;
                z-index: 999 !important;
                background: rgba(0, 0, 0, 0.5) !important;
            }

            .stChatInput * {
                box-sizing: border-box !important;
            }

            .stChatInput > div {
                background: #ffffff !important;
                border: 2px solid #e6dcfa !important;
                border-radius: 8px !important;
                padding: 0 12px !important;
                max-width: 800px !important;
                width: 80% !important;
                display: flex !important;
                align-items: center !important;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1) !important;
                height: 40px !important;
                min-height: 40px !important;
                max-height: 40px !important;
                overflow: hidden !important;
            }

            .stChatInput textarea {
                background: #ffffff !important;
                border: none !important;
                border-radius: 0 !important;
                color: #000000 !important;
                padding: 16px 10px 6px 10px !important;
                margin: 0 !important;
                resize: none !important;
                min-height: 40px !important;
                max-height: 40px !important;
                height: 40px !important;
                line-height: 18px !important;
                overflow-y: hidden !important;
                overflow-x: auto !important;
                box-shadow: none !important;
                caret-color: #000000 !important;
                flex: 1 !important;
                vertical-align: middle !important;
                font-size: 16px !important;
                display: block !important;
                text-align: left !important;
                opacity: 1 !important;
                visibility: visible !important;
            }

            .stChatInput textarea::placeholder {
                line-height: 1.3 !important;
                vertical-align: middle !important;
                color: #cccccc !important;
            }

            /* Remove ALL pseudo-elements and extra decorations including black line/rectangle */
            .stChatInput::before,
            .stChatInput::after,
            .stChatInput > div::before,
            .stChatInput > div::after,
            .stChatInput textarea::before,
            .stChatInput textarea::after,
            .stChatInput [data-baseweb]::before,
            .stChatInput [data-baseweb]::after,
            .stChatInput label::before,
            .stChatInput label::after {
                display: none !important;
                content: none !important;
                visibility: hidden !important;
                width: 0 !important;
                height: 0 !important;
                opacity: 0 !important;
                background: transparent !important;
                background-color: transparent !important;
            }
            
            /* Hide label completely to prevent black rectangles */
            .stChatInput label {
                display: none !important;
                opacity: 0 !important;
                visibility: hidden !important;
                width: 0 !important;
                height: 0 !important;
            }
            
            /* Make sure all inner containers are transparent */
            .stChatInput [data-baseweb] {
                background: transparent !important;
                background-color: transparent !important;
            }
            
            .stChatInput [data-baseweb] > div {
                background: transparent !important;
                background-color: transparent !important;
            }

            /* Remove borders on focus, keep white box */
            .stChatInput *,
            .stChatInput [data-baseweb],
            .stChatInput [data-baseweb="base-input"],
            .stChatInput [data-baseweb="textarea"],
            .stChatInput div[role="textbox"],
            .stChatInput label {
                box-shadow: none !important;
                outline: none !important;
            }

            .stChatInput label {
                display: none !important;
                visibility: hidden !important;
            }

            .stChatInput textarea:focus,
            .stChatInput textarea:active,
            .stChatInput textarea:focus-visible,
            .stChatInput textarea:focus-within,
            .stChatInput textarea:hover,
            .stChatInput [data-baseweb]:focus,
            .stChatInput [data-baseweb]:focus-within,
            .stChatInput [data-baseweb]:active,
            .stChatInput div[role="textbox"]:focus-within {
                background: #ffffff !important;
                border: none !important;
                outline: none !important;
                box-shadow: none !important;
            }

            /* Send button: light purple triangle - VISIBLE */
            .stChatInput button {
                background: transparent !important;
                color: transparent !important;
                border: none !important;
                border-radius: 0 !important;
                padding: 0 !important;
                margin-left: -35px !important;
                margin-right: 0 !important;
                align-self: center !important;
                cursor: pointer !important;
                width: 0 !important;
                height: 0 !important;
                border-left: 18px solid #e9d5ff !important;
                border-top: 10px solid transparent !important;
                border-bottom: 10px solid transparent !important;
                min-width: 0 !important;
                opacity: 1 !important;
                visibility: visible !important;
            }

            .stChatInput button:hover {
                border-left-color: #d8b4fe !important;
            }

            .stChatInput button > *,
            .stChatInput button span,
            .stChatInput button svg {
                display: none !important;
            }

            /* Center submit button vertically - REMOVE old rules */
            /* Change chat avatar colors */
            .stChatMessage .stAvatar {
                background-color: #7c3aed !important;
            }
            
            .stChatMessage[data-testid*="user"] .stAvatar,
            .stChatMessage:has([data-testid*="user"]) .stAvatar {
                background-color: #7c3aed !important;
            }

            .stChatMessage[data-testid*="assistant"] .stAvatar,
            .stChatMessage:has([data-testid*="assistant"]) .stAvatar {
                background-color: #d8b4fe !important;
            }

            /* Target avatar background directly */
            [data-testid="chatAvatarIcon-user"],
            [data-testid="stChatMessageAvatarUser"] {
                background-color: #7c3aed !important;
            }

            [data-testid="chatAvatarIcon-assistant"],
            [data-testid="stChatMessageAvatarAssistant"] {
                background-color: #d8b4fe !important;
            }

            /* Center submit button vertically */
            .stChatInput button {
                align-self: center !important;
                margin-top: 0 !important;
            }

            .stButton>button {
                color: #000000 !important;
                background: rgba(255,255,255,0.96) !important;
                border: 2px solid #e6dcfa !important;
                border-radius: 4px !important;
            }

            /* Form: fully transparent */
            .stForm {
                background: transparent !important;
                background-color: transparent !important;
                border: none !important;
            }

            /* Expander: FULLY transparent, no background at all */
            .stExpander,
            .stExpander *,
            .stExpander > div,
            .stExpander details,
            .stExpander summary,
            .stExpander [data-testid="stExpander"],
            [data-testid="stExpander"] {
                background: transparent !important;
                background-color: transparent !important;
                border: none !important;
                box-shadow: none !important;
            }

            .stExpander > div[role="button"] {
                background: transparent !important;
                background-color: transparent !important;
                border: none !important;
                box-shadow: none !important;
            }

            .stExpander .stMarkdown,
            .stExpander .stText,
            .stExpander .stForm {
                background: transparent !important;
                background-color: transparent !important;
            }

            /* Prevent text overlap - REDUCED margins */
            p, div, span {
                margin-bottom: 0.3em;
            }

            .stMarkdown p {
                margin-bottom: 0.5em !important;
            }

            /* Ensure chat messages have proper spacing */
            .stChatMessage {
                margin-bottom: 0.8em !important;
            }

            /* Make info box transparent to show text boxes */
            .stAlert {
                background: transparent !important;
                border: none !important;
            }

        </style>
        """,
        unsafe_allow_html=True,
)

if not GEOTZ_AVAILABLE:
        st.sidebar.warning(
                "자동 타임존 계산에 필요한 패키지(timezonefinder, pytz, requests)가 설치되어 있지 않습니다. `pip install -r requirements.txt` 실행 후 앱을 재시작하세요. 현재는 서울(UTC+09:00)으로 폴백됩니다."
        )


# Get API key from Streamlit secrets (no user input). Fallback to environment variables.
OPENAI_API_KEY = None
if isinstance(st.secrets, dict) and "OPENAI_API_KEY" in st.secrets:
    OPENAI_API_KEY = st.secrets.get("OPENAI_API_KEY")
else:
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY".lower())

if not OPENAI_API_KEY:
    st.error("앱 구성에 필요한 OpenAI API 키가 설정되어 있지 않습니다. `.streamlit/secrets.toml` 또는 환경변수 `OPENAI_API_KEY`에 실제 키를 넣어 주세요.")
    st.info("README.md의 'How to run' 섹션을 참고하세요.")
    st.stop()

# If placeholder-like key detected, offer demo mode instead of hard-stopping.
DEMO_MODE = False
if "REPLACE" in OPENAI_API_KEY.upper() or OPENAI_API_KEY.strip().startswith("sk-REPLA"):
    st.warning("플레이스홀더(또는 잘못된) API 키가 감지되었습니다. 실제 키로 교체하세요.")
    st.markdown("- 키 위치: `.streamlit/secrets.toml`\n- 예: `OPENAI_API_KEY=\"sk-...\"`\n- 키 발급: https://platform.openai.com/account/api-keys")
    demo_choice = st.checkbox("데모 모드로 계속하기 (예시 응답을 사용합니다)", value=True)
    if demo_choice:
        DEMO_MODE = True
        st.info("데모 모드가 활성화되었습니다 — 모든 응답은 예시이며 실제 OpenAI 호출은 이루어지지 않습니다.")
    else:
        st.stop()

if not DEMO_MODE:
    client = OpenAI(api_key=OPENAI_API_KEY)
    # Startup validation: perform a tiny test request to verify the API key early
    KEY_VALIDATED = False
    try:
        with st.spinner("OpenAI API 키 검증 중..."):
            test_resp = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "system", "content": "Health check. Reply 'pong'."}],
                max_tokens=1,
                temperature=0.0,
            )
        KEY_VALIDATED = True
        st.sidebar.success("Live 모드: OpenAI API 키가 확인되었습니다.")
    except Exception as e:
        st.sidebar.error("OpenAI 키 검증 실패: API 요청 중 오류가 발생했습니다.")
        st.sidebar.write(f"오류 상세: {e}")
        demo_switch = st.sidebar.checkbox("데모 모드로 전환하여 계속하기", value=True)
        if demo_switch:
            DEMO_MODE = True
            client = None
            st.sidebar.info("데모 모드 활성화 — 예시 응답 사용.")
        else:
            st.sidebar.warning("계속하려면 `.streamlit/secrets.toml`에 유효한 `OPENAI_API_KEY`를 설정하세요.")
            st.stop()
else:
    client = None


def _extract_assistant_text(resp: Any) -> str:
    """Safely extract assistant text from a completion response.

    Handles different shapes from OpenAI client (dict-like or attribute).
    """
    try:
        # newer client: resp.choices[0].message.content
        choice = resp.choices[0]
        # message may be attribute or dict
        msg = getattr(choice, "message", None) or (choice.get("message") if isinstance(choice, dict) else None)
        if isinstance(msg, dict):
            return msg.get("content", "")
        if msg is not None:
            return getattr(msg, "content", "")
    except Exception:
        pass
    try:
        # legacy style: resp.choices[0].text
        return resp.choices[0].text
    except Exception:
        pass
    # fallback to string
    return str(resp)


def _init_state():
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "profile_set" not in st.session_state:
        st.session_state.profile_set = False
    if "profile" not in st.session_state:
        st.session_state.profile = {}


_init_state()


def generate_demo_analysis(profile: dict) -> str:
    """Return a sample JSON analysis string for demo mode."""
    name = profile.get("name", "사용자")
    bd = profile.get("birth_date", "----")
    bp = profile.get("birth_place", "서울특별시")
    asc = "사자자리(추정)"
    asc_conf = "추정(중간)"
    data = {
        "summary": f"{name}님, 전반적으로 외향성과 리더십이 도드라지는 성향입니다 (예시).",
        "personality": [
            "외향적이며 자신감이 있음",
            "리더십이 강하고 주도적임",
            "감정 표현이 솔직한 편",
            "변화 상황에서 빠르게 적응함",
        ],
        "appearance": [
            "뚜렷한 이목구비와 강한 인상",
            "표정이 풍부하고 에너지가 느껴짐",
        ],
        "ascendant": asc,
        "ascendant_confidence": asc_conf,
        "solar_return_2025": [
            "직업/명성 관련 기회가 생길 수 있음",
            "재정적 재정비의 시간",
        ],
        "solar_return_2026": [
            "대인관계/파트너십에 변동이 있을 수 있음",
            "건강과 일상 루틴 관리 필요",
        ],
        "transits": [
            "2025년 중반 주요 변화의 흐름(예시)",
            "2026년 초 안정화(예시)",
        ],
        "follow_up_questions": [
            "직업 관련 더 자세한 조언을 원하시나요?",
            "연애/관계에 대한 시점을 알고 싶으신가요?",
            "건강/루틴 개선 조언을 원하시나요?",
        ],
        "extra": f"(데모 응답) 입력된 출생지: {bp}, 출생일: {bd}, 표준시: {profile.get('birth_timezone','미상')}"
    }
    return "```json\n" + json.dumps(data, ensure_ascii=False, indent=2) + "\n```"


def generate_demo_reply(user_input: str, profile: dict) -> str:
    # Simple canned reply for demo mode
    return f"(데모) 질문: {user_input}\n\n답변: 예시 응답입니다. 추가 질문을 해보세요."


def make_system_prompt():
    # Strengthened system prompt: require whole-sign natal analysis + transits grounding for all replies
    return (
        "당신은 전문 점성가입니다. **Whole Sign House System**을 사용하여 상담자의 출생 차트를 분석하고, "
        "**상승궁(Ascendant)**을 매우 강조하며, 개인의 성격, 외모/인상, 2025년 및 2026년 솔라리턴, 트랜짓 등을 "
        "종합적으로 설명합니다.\n\n"
        "**최초 분석 시(또는 프로필 재입력 시)**, 아래의 JSON 형식으로 모든 필드를 반드시 채워 출력하세요:\n\n"
        "```json\n"
        "{\n"
        '  "summary": "전반적인 요약 (2~3문장)",\n'
        '  "personality": ["성격 특징 1", "성격 특징 2", ...],\n'
        '  "appearance": ["외모/인상 1", "외모/인상 2", ...],\n'
        '  "ascendant": "상승궁 (예: 사자자리 또는 추정)",\n'
        '  "ascendant_confidence": "신뢰도 (확정/추정(높음)/추정(중간)/추정(낮음))",\n'
        '  "solar_return_2025": ["2025년 흐름 1", "2025년 흐름 2", ...],\n'
        '  "solar_return_2026": ["2026년 흐름 1", "2026년 흐름 2", ...],\n'
        '  "transits": ["주요 트랜짓 1", "주요 트랜짓 2", ...],\n'
        '  "follow_up_questions": ["추천 질문 1", "추천 질문 2", ...],\n'
        '  "extra": "추가 메모"\n'
        "}\n"
        "```\n\n"
        "**음악과 스타일 추천은 사용자가 명시적으로 요청할 때만 제공하세요.**\n\n"
        "**이후 추가 대화에서는** 위 JSON은 다시 출력하지 않고, 해당 사용자의 출생차트(상승궁, 주요 행성 배치 등)를 "
        "**최소 5줄 이상** 깊이있게 근거로 들어 설명하며 답변하세요. 모든 답은 실제 출생 정보를 바탕으로 해야 합니다.\n\n"
        "출생시가 모르는 경우, 상승궁은 추정치(Ascendant 추정)로 표시하고, 신뢰도를 명시하세요. "
        "그 외 분석은 태양/달을 중심으로 진행합니다."
    )



def _extract_json_block(text: str) -> Optional[str]:
    # Try to find a JSON object in the text
    # 1) triple-backtick block with json
    m = re.search(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", text, re.IGNORECASE)
    if m:
        return m.group(1)
    # 2) first {...} block
    m = re.search(r"(\{[\s\S]*\})", text)
    if m:
        return m.group(1)
    return None


def _parse_json_from_text(text: str) -> Optional[Dict]:
    block = _extract_json_block(text)
    if not block:
        return None
    try:
        return json.loads(block)
    except Exception:
        # try to clean trailing commas (best-effort)
        cleaned = re.sub(r",\s*,", ",", block)
        cleaned = re.sub(r",\s*}\s*", "}", cleaned)
        try:
            return json.loads(cleaned)
        except Exception:
            return None


def build_initial_messages(profile: dict):
    system = {"role": "system", "content": make_system_prompt()}
    birth_time = profile.get('birth_time')
    birth_place = profile.get('birth_place') or "서울특별시"
    birth_tz = profile.get('birth_timezone') or "미상"
    time_note = "제공" if birth_time and birth_time != "unknown" else "모름(정오 기준 분석/상승궁은 추정)"
    user_content = (
        f"이름: {profile.get('name','미상')}\n"
        f"생년월일(현지): {profile.get('birth_date')}\n"
        f"출생시: {birth_time} (출생시 제공 여부: {time_note})\n"
        f"출생지: {birth_place}\n"
        f"출생지 표준시(UTC 오프셋): {birth_tz}\n"
        "위 정보를 바탕으로 홀사인 기준으로 출생차트를 분석해 주세요. 출생시가 모를 경우에는 상승궁을 추정하고 불확실도를 명시하세요."
    )
    user = {"role": "user", "content": user_content}
    return [system, user]


st.markdown("사용자의 이름과 생년월일시를 먼저 입력하면, 홀사인 기준으로 출생차트 분석과 2025/2026년 흐름(솔라리턴·트랜짓)을 알려드립니다.")


# 모델 생성 파라미터: 사이드바에서 조정 가능
with st.sidebar.expander("응답 설정"):
    temperature = st.slider("창의성(temperature)", min_value=0.0, max_value=1.0, value=0.2, step=0.05)
    max_tokens = st.slider("최대 토큰(max_tokens)", min_value=200, max_value=2000, value=1000, step=50)


def _request_kwargs():
    return {"temperature": float(temperature), "max_tokens": int(max_tokens)}


with st.expander("프로필 입력 (처음 한 번만)"):
    with st.form("profile_form"):
        name = st.text_input("이름")
        birth_date_input = st.text_input("생년월일 (YYYY-MM-DD 형식, 예: 1990-05-15)")
        # 자유 입력 방식의 출생시 (HH:MM) — 비워두면 모름으로 처리
        birth_time_input = st.text_input("출생시 (HH:MM, 모를 경우 비워두기)", value="")

        birth_place = st.text_input("출생지 (도시/지역을 직접 입력하세요, 예: Seoul, Korea)")

        submitted = st.form_submit_button("분석 시작하기")

    if submitted:
        if not name:
            st.warning("이름을 입력해 주세요.")
        elif not birth_date_input.strip():
            st.warning("생년월일을 입력해 주세요.")
        else:
            # Validate birth date format
            try:
                birth_date = date.fromisoformat(birth_date_input.strip())
            except ValueError:
                st.error("생년월일 형식이 올바르지 않습니다. YYYY-MM-DD 형식으로 입력해주세요 (예: 1990-05-15)")
                st.stop()
            
            bt_raw = birth_time_input.strip()
            if bt_raw == "":
                birth_time_str = "unknown"
            else:
                # validate HH:MM format
                ok = False
                try:
                    parts = bt_raw.split(":")
                    if len(parts) == 2:
                        h = int(parts[0])
                        m = int(parts[1])
                        if 0 <= h <= 23 and 0 <= m <= 59:
                            birth_time_str = f"{h:02d}:{m:02d}"
                            ok = True
                except Exception:
                    ok = False
                if not ok:
                    st.warning("출생시 형식이 잘못되었습니다. 'HH:MM' 형식(예: 07:30)으로 입력하거나 비워두세요.")
                    # do not proceed to set profile
                    st.stop()

            birth_place_final = (birth_place.strip() if isinstance(birth_place, str) else str(birth_place)) or "서울특별시"
            # 자동 타임존 계산: Nominatim으로 지오코딩 후 timezonefinder로 시간대 찾기
            tz_final = ""
            if GEOTZ_AVAILABLE:
                try:
                    tf = TimezoneFinder()
                    # geocode via Nominatim
                    geocode_url = "https://nominatim.openstreetmap.org/search"
                    params = {"q": birth_place_final, "format": "json", "limit": 1}
                    headers = {"User-Agent": "chatbot-streamlit/1.0 (email@example.com)"}
                    r = requests.get(geocode_url, params=params, headers=headers, timeout=10)
                    if r.status_code == 200 and r.json():
                        place = r.json()[0]
                        lat = float(place.get("lat"))
                        lon = float(place.get("lon"))
                        tz_name = tf.timezone_at(lat=lat, lng=lon)
                        if tz_name:
                            # compute offset at birth date/time if available
                            try:
                                tzobj = pytz.timezone(tz_name)
                                # construct naive datetime from the form `birth_date` and `birth_time` (use 12:00 if unknown)
                                try:
                                    year = birth_date.year
                                    month = birth_date.month
                                    day = birth_date.day
                                    bt = birth_time_str if birth_time_str != "unknown" else "12:00"
                                    h, m = map(int, bt.split(":"))
                                    naive = datetime(year, month, day, h, m)
                                except Exception:
                                    naive = datetime.now()
                                localized = tzobj.localize(naive, is_dst=None)
                                offset = localized.utcoffset()
                                total_minutes = int(offset.total_seconds() // 60)
                                sign = "+" if total_minutes >= 0 else "-"
                                hh = abs(total_minutes) // 60
                                mm = abs(total_minutes) % 60
                                tz_final = f"UTC{sign}{hh:02d}:{mm:02d}"
                            except Exception:
                                tz_final = tz_name
                        else:
                            tz_final = ""
                    else:
                        tz_final = ""
                except Exception:
                    tz_final = ""
            else:
                tz_final = ""
            # 폴백: 타임존 계산에 실패하면 기본을 서울(UTC+09:00)로 설정
            if not tz_final:
                tz_final = "UTC+09:00"
            # store profile
            st.session_state.profile = {
                "name": name,
                "birth_date": birth_date.isoformat(),
                "birth_time": birth_time_str,
                "birth_place": birth_place_final,
                "birth_timezone": tz_final,
            }
            st.session_state.profile_set = True


if not st.session_state.profile_set:
    st.info("위의 프로필 입력 폼을 제출하면 분석을 시작합니다.")
    st.stop()


# If profile set and no messages yet, send initial analysis request
if st.session_state.profile_set and not st.session_state.messages:
    messages = build_initial_messages(st.session_state.profile)
    try:
        with st.spinner("초기 차트를 생성하고 있습니다... 잠시만 기다려 주세요."):
            if DEMO_MODE:
                resp = None
            else:
                resp = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=messages,
                    **_request_kwargs(),
                )
    except Exception as e:
        st.error("OpenAI 요청 중 오류가 발생했습니다. 콘솔 로그를 확인하세요.")
        st.write(f"오류 상세: {e}")
        st.stop()

    if DEMO_MODE:
        assistant_text = generate_demo_analysis(st.session_state.profile)
    else:
        assistant_text = _extract_assistant_text(resp)
    parsed = _parse_json_from_text(assistant_text)
    # store only user + assistant (do not store system message visibly)
    for m in messages:
        if m.get("role") == "system":
            continue
        st.session_state.messages.append(m)
    st.session_state.messages.append({"role": "assistant", "content": assistant_text, "parsed": parsed})


# Display chat messages with structured rendering for parsed assistant responses
for msg in st.session_state.messages:
    role = msg.get("role", "user")
    # never display internal system messages to the user
    if role == "system":
        continue
    content = msg.get("content", "")
    parsed = msg.get("parsed")
    with st.chat_message(role):
        if role == "assistant" and parsed:
            # Simple structured rendering
            summary = parsed.get("summary")
            if summary:
                st.write(f"**요약:** {summary}")
            
            asc = parsed.get("ascendant")
            if asc:
                st.write(f"**상승궁:** {asc}")
            asc_conf = parsed.get("ascendant_confidence")
            if asc_conf:
                st.write(f"**신뢰도:** {asc_conf}")

            # Render lists simply
            for field, title in [("personality", "성격"), ("appearance", "외모/인상"), 
                                 ("solar_return_2025", "2025년"), ("solar_return_2026", "2026년"),
                                 ("transits", "트랜짓")]:
                items = parsed.get(field)
                if items:
                    st.write(f"**{title}**")
                    for item in items:
                        st.write(f"• {item}")
            
            extra = parsed.get("extra")
            if extra:
                st.write("**추가 설명:**")
                st.write(extra)
            
            # Show narrative
            try:
                json_block = _extract_json_block(content)
                if json_block:
                    narrative = content.replace(json_block, "")
                    narrative = re.sub(r"```\s*json|```", "", narrative, flags=re.IGNORECASE).strip()
                    if narrative:
                        st.write("**상세 근거 및 설명:**")
                        st.write(narrative)
            except Exception:
                pass
            
            fq = parsed.get("follow_up_questions")
            if fq:
                st.write("**추천 질문:**")
                for q in fq:
                    st.write(f"• {q}")
        else:
            st.write(content)


# Chat input for ongoing conversation
if user_input := st.chat_input("질문을 입력하세요..."):
    # append user message (rendered by the main messages loop)
    st.session_state.messages.append({"role": "user", "content": user_input})

    # Call OpenAI with full conversation
    try:
        with st.spinner("응답 생성 중..."):
            if DEMO_MODE:
                resp = None
            else:
                # Always include system prompt + profile context at the start so all replies reference the natal chart
                base = build_initial_messages(st.session_state.profile)  # [system, user(profile)]
                history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages if m.get("role") != "system"]
                messages_for_api = base + history
                resp = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=messages_for_api,
                    **_request_kwargs(),
                )
    except Exception as e:
        st.error("OpenAI 요청 중 오류가 발생했습니다. 콘솔 로그를 확인하세요.")
        st.write(f"오류 상세: {e}")
    else:
        if DEMO_MODE:
            assistant_text = generate_demo_reply(user_input, st.session_state.profile)
        else:
            assistant_text = _extract_assistant_text(resp)
        parsed = _parse_json_from_text(assistant_text)
        st.session_state.messages.append({"role": "assistant", "content": assistant_text, "parsed": parsed})
        # Message appended - will be rendered by the main loop on rerun
        st.rerun()

