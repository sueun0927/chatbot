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


st.set_page_config(page_title="점성술 챗봇", page_icon="🔮")
st.title("🔮 점성술 챗봇")

# Custom CSS: white background, Korean-friendly font, purple bordered chat boxes
st.markdown(
        """
        <style>
            .stApp {
                background: #ffffff;
                color: #000000;
                font-family: 'Malgun Gothic', 'Apple SD Gothic Neo', 'Noto Sans KR', sans-serif;
            }
            .chat {
                padding: 12px 14px;
                border: 2px solid #d6c7ff;
                border-radius: 10px;
                background: #ffffff;
                color: #000000;
                margin-bottom: 8px;
                max-width: 92%;
                word-wrap: break-word;
            }
            .chat.assistant {
                border-color: #c8a2ff;
                background: #fbf7ff;
            }
            .chat.user {
                border-color: #e6e6e6;
                background: #ffffff;
                text-align: right;
                margin-left: auto;
            }
            .recommend-summary {
                margin-top: 6px;
                padding-top: 6px;
                border-top: 1px solid #eee;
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
        "music": [
            "잔잔한 인디 팝",
            "소울풀한 보컬 중심의 곡"
        ],
        "style": [
            "클래식한 테일러드 재킷과 미니멀 액세서리",
            "따뜻한 톤의 메이크업과 자연스러운 헤어스타일"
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
    # Require structured JSON output and emphasize Ascendant (상승궁).
    return (
        "당신은 숙련된 점성가(아스트롤러지 전문가)입니다. 응답은 항상 한국어로 하세요. "
        "출생차트 분석은 홀사인(Whole-sign) 기준으로 하되, 분석 결과를 구조화된 JSON 형식으로 반환하세요."
        "특히 **상승궁(Ascendant)** 을 중심으로 성격과 외모를 설명하세요. 출생시가 불분명하면 그 사실을 명확히 표기하고, 정오(12:00)를 기준으로 분석하거나 상승궁 범위를 추정해 "
        "가능한 경우 추정 상승궁(예: 사자자리(추정), 신뢰도: 높음/중간/낮음)을 제공하세요."
        "JSON 키는 다음을 포함해야 합니다: \n"
        "- `personality`: 성격 요약 (문장 목록, 4-6개)\n"
        "- `appearance`: 외모/인상 요약 (문장 목록, 3-5개), 특히 상승궁과 관련된 외모 특성 표기\n"
        "- `ascendant`: 상승궁 표기(예: \"사자자리 (추정)\") 및 간단한 영향 설명\n"
        "- `ascendant_confidence`: 상승궁의 신뢰도(예: \"확실함\"/\"추정\")\n"
        "- `solar_return_2025`: 2025년 주요 테마 (문장 목록, 3-5개)\n"
        "- `solar_return_2026`: 2026년 주요 테마 (문장 목록, 3-5개)\n"
        "- `transits`: 2025~2026년 중요 트랜짓 요약 (문장 목록)\n"
        "- `summary`: 한 문장 요약(한줄)\n"
        "- `follow_up_questions`: 사용자가 이어서 물어볼 수 있는 권장 질문 목록(3개)\n"
        "JSON 외 추가 설명이 필요하면 `extra` 필드에 문자열로 포함하세요. 응답 본문에는 반드시 JSON 블록(최소한 하나의 `{...}`)을 포함하세요."
        "출력은 한국어로 간결하고 실용적으로 작성하세요. 응답 중 절대 API 키를 요구하지 마세요."
        "\n\n아래는 모델이 따라야 할 **샘플 JSON 출력 예시**입니다. 가능한 한 이 형식을 그대로 따르세요. 추가 설명이 필요하면 JSON 블록 바깥의 `extra` 필드에 간단히 덧붙이세요.\n"
        "```json\n{\n  \"summary\": \"요약 문장 예시: 주요 성향과 2025/2026 흐름 요약입니다.\",\n  \"personality\": [\n    \"사교적이고 적극적인 성향\",\n    \"분석적이며 신중함을 가짐\",\n    \"도전적인 상황에서 자신감이 있음\",\n    \"내향적인 시기와 외향적인 시기를 번갈아 겪음\"\n  ],\n  \"appearance\": [\n    \"강한 인상과 뚜렷한 표정(상승궁 영향)\",\n    \"긴 얼굴형과 뚜렷한 광대\"\n  ],\n  \"ascendant\": \"사자자리(추정) — 외향적이고 카리스마 있는 인상\",\n  \"ascendant_confidence\": \"추정(중간)\",\n  \"solar_return_2025\": [\n    \"직업 및 명성 관련 기회\",\n    \"재정적 재구성의 시기\"\n  ],\n  \"solar_return_2026\": [\n    \"관계와 파트너십 강화의 시기\",\n    \"건강과 일상 관리에 주의가 필요한 시기\"\n  ],\n  \"transits\": [\n    \"2025년 중반에 주요 행성의 합(Conjunction)으로 변화 촉발\",\n    \"2026년 초에 안정화되는 흐름 예상\"\n  ],\n  \"music\": [\n    \"잔잔한 인디 팝\",\n    \"소울풀한 보컬 위주의 곡\"\n  ],\n  \"style\": [\n    \"클래식한 테일러드 재킷과 미니멀 액세서리\",\n    \"따뜻한 톤의 메이크업과 자연스러운 헤어스타일\"\n  ],\n  \"follow_up_questions\": [\n    \"직업 관련 더 자세한 조언을 원하시나요?\",\n    \"사랑/관계에 대한 구체적 시점을 알고 싶으신가요?\",\n    \"건강 개선을 위한 실질적 조언을 원하시나요?\"\n  ],\n  \"extra\": \"추가적으로 궁금한 점을 물어보세요.\"\n}\n```"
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
        birth_date = st.date_input("생년월일", min_value=date(1950, 1, 1), max_value=date.today())
        # 자유 입력 방식의 출생시 (HH:MM) — 비워두면 모름으로 처리
        birth_time_input = st.text_input("출생시 (HH:MM, 모를 경우 비워두기)", value="")

        birth_place = st.text_input("출생지 (도시/지역을 직접 입력하세요, 예: Seoul, Korea)")
        birth_timezone_input = st.text_input("출생지 표준시 오프셋 (UTC±HH:MM, 예: UTC+09:00 — 모르면 비워두기)", value="")

        submitted = st.form_submit_button("분석 시작하기")

    if submitted:
        if not name:
            st.warning("이름을 입력해 주세요.")
        else:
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
                                # construct naive datetime from birth_date and birth_time (use 12:00 if unknown)
                                bd_parts = st.session_state.profile.get("birth_date").split("-") if st.session_state.profile.get("birth_date") else None
                                if bd_parts and len(bd_parts) == 3:
                                    year, month, day = map(int, bd_parts)
                                    bt = birth_time_str if birth_time_str != "unknown" else "12:00"
                                    h, m = map(int, bt.split(":"))
                                    naive = datetime(year, month, day, h, m)
                                else:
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
    # store messages: include system and user for context, then assistant
    st.session_state.messages.extend(messages)
    st.session_state.messages.append({"role": "assistant", "content": assistant_text, "parsed": parsed})


# Display chat messages with structured rendering for parsed assistant responses
for msg in st.session_state.messages:
    role = msg.get("role", "user")
    content = msg.get("content", "")
    parsed = msg.get("parsed")
    with st.chat_message(role):
        if role == "assistant" and parsed:
            # Render structured JSON content
            summary = parsed.get("summary")
            if summary:
                st.markdown(f"**요약:** {summary}")
            def render_list(title: str, items):
                if not items:
                    return
                st.markdown(f"**{title}**")
                for it in items:
                    st.markdown(f"- {it}")
            # Ascendant (상승궁) emphasized
            asc = parsed.get("ascendant")
            if asc:
                st.markdown(f"**상승궁(Ascendant):** {asc}")
            asc_conf = parsed.get("ascendant_confidence")
            if asc_conf:
                st.markdown(f"**상승궁 신뢰도:** {asc_conf}")

            render_list("성격 (personality)", parsed.get("personality"))
            render_list("외모/인상 (appearance)", parsed.get("appearance"))
            render_list("2025년 (Solar Return)", parsed.get("solar_return_2025"))
            render_list("2026년 (Solar Return)", parsed.get("solar_return_2026"))
            render_list("트랜짓(중요)", parsed.get("transits"))
            render_list("음악 추천 (music)", parsed.get("music"))
            render_list("스타일 추천 (style)", parsed.get("style"))
            extra = parsed.get("extra")
            if extra:
                st.markdown("**추가 설명:**")
                st.markdown(extra)
            fq = parsed.get("follow_up_questions")
            if fq:
                st.markdown("**추천 질문:**")
                for q in fq:
                    st.markdown(f"- {q}")
            # Final concise summary for music & style recommendations
            music_list = parsed.get("music")
            style_list = parsed.get("style")
            if music_list or style_list:
                st.markdown("**추천 요약 — 음악 & 스타일**")
                if music_list:
                    st.markdown("**음악 추천:**")
                    for it in music_list:
                        st.markdown(f"- {it}")
                if style_list:
                    st.markdown("**스타일 추천:**")
                    for it in style_list:
                        st.markdown(f"- {it}")
        else:
            # wrap raw message content in styled container
            safe_html = content.replace("\n", "<br />")
            st.markdown(f"<div class=\"chat {role}\">{safe_html}</div>", unsafe_allow_html=True)


# Chat input for ongoing conversation
if user_input := st.chat_input("질문을 입력하세요..."):
    # append user message
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(f"<div class=\"chat user\">{user_input}</div>", unsafe_allow_html=True)

    # Call OpenAI with full conversation
    try:
        with st.spinner("응답 생성 중..."):
            if DEMO_MODE:
                resp = None
            else:
                resp = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[{"role": m["role"], "content": m["content"]} for m in st.session_state.messages],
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
        with st.chat_message("assistant"):
            if parsed:
                # render same as above for immediate display
                summary = parsed.get("summary")
                if summary:
                    st.markdown(f"**요약:** {summary}")
                def render_list_inline(title: str, items):
                    if not items:
                        return
                    st.markdown(f"**{title}**")
                    for it in items:
                        st.markdown(f"- {it}")
                # Ascendant inline
                asc = parsed.get("ascendant")
                if asc:
                    st.markdown(f"**상승궁(Ascendant):** {asc}")
                asc_conf = parsed.get("ascendant_confidence")
                if asc_conf:
                    st.markdown(f"**상승궁 신뢰도:** {asc_conf}")

                render_list_inline("성격 (personality)", parsed.get("personality"))
                render_list_inline("외모/인상 (appearance)", parsed.get("appearance"))
                render_list_inline("2025년 (Solar Return)", parsed.get("solar_return_2025"))
                render_list_inline("2026년 (Solar Return)", parsed.get("solar_return_2026"))
                render_list_inline("트랜짓(중요)", parsed.get("transits"))
                render_list_inline("음악 추천 (music)", parsed.get("music"))
                render_list_inline("스타일 추천 (style)", parsed.get("style"))
                extra = parsed.get("extra")
                if extra:
                    st.markdown("**추가 설명:**")
                    st.markdown(extra)
                fq = parsed.get("follow_up_questions")
                if fq:
                    st.markdown("**추천 질문:**")
                    for q in fq:
                        st.markdown(f"- {q}")
                # Final concise summary for music & style recommendations
                music_list = parsed.get("music")
                style_list = parsed.get("style")
                if music_list or style_list:
                    st.markdown("**추천 요약 — 음악 & 스타일**")
                    if music_list:
                        st.markdown("**음악 추천:**")
                        for it in music_list:
                            st.markdown(f"- {it}")
                    if style_list:
                        st.markdown("**스타일 추천:**")
                        for it in style_list:
                            st.markdown(f"- {it}")
            else:
                # raw assistant text (not parsed) - wrap in styled container
                safe_html = assistant_text.replace("\n", "<br />")
                st.markdown(f"<div class=\"chat assistant\">{safe_html}</div>", unsafe_allow_html=True)

