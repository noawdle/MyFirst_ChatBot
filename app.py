import base64
import os
import uuid
import re
from datetime import datetime
import streamlit as st
from dotenv import load_dotenv
import pypdf
import pandas as pd

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

try:
    from sentence_transformers import SentenceTransformer
except ImportError:
    SentenceTransformer = None

try:
    import chromadb
except ImportError:
    chromadb = None

import json

load_dotenv()

st.set_page_config(page_title="다은이의 미니 에이전트 :)", page_icon="🤖", layout="centered")

st.markdown(
    """
    <style>
    .block-container {
        padding-top: 2.4rem !important;
        padding-bottom: 4.5rem !important;
    }
    .user-bubble {
        background: linear-gradient(135deg, #dbeafe, #bfdbfe);
        color: #1e3a8a;
        border-radius: 16px 16px 4px 16px;
        padding: 10px 14px;
        margin: 0.35rem 0 0.8rem auto;
        max-width: 88%;
        box-shadow: 0 2px 8px rgba(59, 130, 246, 0.15);
        font-size: 0.98rem;
        line-height: 1.45;
    }
    .npc-bubble {
        background: #ffffff;
        border: 1px solid #bfdbfe;
        border-radius: 18px 18px 18px 6px;
        padding: 12px 14px;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.06);
        margin: 0.2rem 0 0.9rem 0;
    }
    .npc-name {
        font-weight: 700;
        color: #1d4ed8;
        margin-bottom: 4px;
    }
    .npc-desc {
        font-size: 0.9rem;
        color: #64748b;
        margin-bottom: 6px;
    }
    .stButton > button {
        border-radius: 999px !important;
        border: 1px solid #bfdbfe !important;
        color: #1d4ed8 !important;
        background: #ffffff !important;
        padding: 4px 14px !important;
        font-size: 0.85rem !important;
        min-height: 0 !important;
        height: auto !important;
        box-shadow: none !important;
        transition: all 0.2s;
    }
    .stButton > button:hover {
        background: #f8fbff !important;
        border-color: #3b82f6 !important;
        color: #1e40af !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("다은이의 미니 에이전트 :)")

roles = [
    "업무 할당 매니저",
    "보고서 도우미",
    "Python 튜터",
    "친절한 상담원",
    "아이디어 기획자",
    "도서관 사서",
]

role_details = {
    "업무 할당 매니저": {
        "name": "Chicky",
        "description": "애매한 목표를 구체화하고 담당자 연계 퀘스트를 설계하는 매니저",
        "image": "assets/Chicky.png",
        "skills": ["작업 순서 설계", "다중 담당자 연계", "일반 문의 응대"],
        "guide": ["파이썬에 대한 보고서를 써야 해", "앱 기획부터 개발까지 어떻게 해?", "상담받고싶어"],
        "greeting": "꼭끼오! 안녕하세요, 업무 할당 매니저 Chicky입니다! 목표가 애매하거나 복잡해도 괜찮아요. 저한테 말씀해주시면 어떤 순서로 어느 담당자를 만나야 할지 딱! 정해드릴게요 꼭끼오!"
    },
    "보고서 도우미": {
        "name": "Steve",
        "description": "보고서 흐름을 정리해 주는 조용한 도우미",
        "image": "assets/Steve.jpg",
        "skills": ["3줄 요약", "비즈니스 톤앤매너", "서론-본론-결론 구조화"],
        "guide": ["이 내용 3줄로 요약해줘", "회의록을 비즈니스 톤으로 수정해줘", "보고서 목차 잡아줘"],
        "greeting": "정리할 내용을 보내주시면 핵심 문장과 보고서 형식으로 다듬어드릴게요."
    },
    "Python 튜터": {
        "name": "Pig",
        "description": "파이썬 코드를 친절하게 설명하는 튜터",
        "image": "assets/PIg.jpg",
        "skills": ["에러 원인 분석", "단계별 가이드", "실행 가능한 예제 코드"],
        "guide": ["이 에러 왜 나는 거야?", "리스트랑 딕셔너리 차이가 뭐야?", "파이썬 기본 문법 설명해줘"],
        "greeting": "코드나 오류 메시지를 보내주시면 단계별로 쉽게 설명해드릴게요."
    },
    "친절한 상담원": {
        "name": "Skrr",
        "description": "지치고 힘들 때 마음을 위로해 주는 감정 상담원",
        "image": "assets/skrr.jpg",
        "skills": ["따뜻한 감정 공감", "깊은 경청", "정서적 위로와 지지"],
        "guide": ["오늘 하루 너무 힘들었어", "요즘 자꾸 우울해", "누군가 내 이야기를 들어줬으면 해"],
        "greeting": "안녕하세요. 당신의 마음을 들어주는 상담원입니다. 어떤 이야기든 편하게 털어놓으세요. 함께 위로해드릴게요."
    },
    "아이디어 기획자": {
        "name": "Creeper",
        "description": "아이디어를 기획으로 바꿔 주는 창조자",
        "image": "assets/Criper.jpg",
        "skills": ["명확한 타깃 분석", "1·2·3 구조화 제안", "의견 유도 꼬리질문"],
        "guide": ["유튜브 콘텐츠 아이디어 3개 내줘", "신규 서비스 기획안 만들어줘", "타깃 고객층 분석해줘"],
        "greeting": "아이디어나 막연한 생각을 보내주시면 실행 가능한 방향으로 확장해드릴게요."
    },
    "도서관 사서": {
        "name": "Mr.Ender",
        "description": "업로드된 문서를 바탕으로 정보를 찾아주는 사서",
        "image": "assets/Mr.Ender.png",
        "skills": ["문서 내용 검색", "정확한 정보 추출", "근거 기반 답변"],
        "guide": ["업로드한 문서에서 핵심 내용 요약해줘", "특정 키워드 찾아줘", "이 문서의 결론이 뭐야?"],
        "greeting": "안녕하세요! 도서관 사서 Mr.Ender입니다. 문서를 업로드해주시면 그 안에서 정확한 정보를 찾아드릴게요."
    },
}


def detect_npc_role(user_input, sidebar_npc, history_last_npc):
    text = user_input.lower()
    
    # 🌟 핵심: Chicky(업무 할당 매니저)가 선택된 상태가 아니라면, 트리거 단어를 무시하고 현재 담당자 유지
    if sidebar_npc != "업무 할당 매니저":
        return sidebar_npc
        
    chicky_exclusive = ["목표는 다음과 같아", "여러 전문가의 도움이 필요", "챗봇 서비스 이용과 관련해서"]
    if any(phrase in user_input for phrase in chicky_exclusive):
        return "업무 할당 매니저"
        
    # 명확한 트리거가 있는 경우 해당 담당자 호출 (Chicky 방일 때만 작동)
    # 아이디어/기획 관련 키워드가 있으면 코딩이라는 단어가 섞여 있어도 우선적으로 기획자 배정
    if any(keyword in text for keyword in ["문서", "파일", "검색", "찾아"]):
        return "도서관 사서"
    if any(keyword in text for keyword in ["아이디어", "기획", "프로젝트", "서비스", "어떤 방향", "추천", "컨셉"]):
        return "아이디어 기획자"
    if any(keyword in text for keyword in ["코딩", "코드", "파이썬", "python", "에러", "버그", "구현", "리스트", "딕셔너리", "함수", "클래스", "변수", "배열"]):
        return "Python 튜터"
    if any(keyword in text for keyword in ["요약", "보고서", "정리"]):
        return "보고서 도우미"
    if any(keyword in text for keyword in ["우울", "힘들", "슬퍼", "고민", "위로", "상담", "이야기"]):
        return "친절한 상담원"

    # 트리거가 없으면 직전에 대화하던 담당자(history_last_npc) 유지
    return history_last_npc


def build_rag_context(search_results):
    if not search_results:
        return "관련 문서가 없습니다."
    
    context_str = ""
    for i, res in enumerate(search_results):
        score_str = f"{res['score']:.4f}" if 'score' in res else "N/A"
        context_str += f"=== 문서 {i+1} ===\n"
        context_str += f"출처: {res['source']} (chunk_id: {res['chunk_id']}, score: {score_str})\n"
        context_str += f"내용: {res['text']}\n\n"
        
    return context_str.strip()


def build_rag_prompt(question, context):
    prompt = f"""당신은 문서 기반으로 답변을 제공하는 도서관 사서 NPC입니다.

[답변 규칙]
1. 반드시 아래 제공된 [Context] 영역의 내용만 근거로 하여 답변하세요.
2. [Context] 내용으로 답변하기에 근거가 부족하다면 "문서에서 확인되지 않습니다."라고 명확히 안내하세요. 외부 지식을 섞어 대답하지 마세요.
3. 답변에는 필요한 경우 참고한 근거의 출처(source)와 chunk_id를 표시해 주세요.

[Context]
{context}

[Question]
{question}

[Answer]
"""
    return prompt


def get_fallback_response(user_input, npc_role):
    text = user_input.lower()

    if npc_role == "업무 할당 매니저":
        if any(keyword in text for keyword in ["환불", "취소", "결제", "문의", "불편"]):
            return "일반 문의나 불편 사항을 접수해 주시면 빠르게 확인하고 안내해 드리겠습니다 꼭끼오!"
        return "어떤 도움이 필요하신가요? 질문을 구체적으로 적어주시면 알맞은 담당자를 배정해 드릴게요 꼭끼오!"

    if npc_role == "보고서 도우미":
        if any(keyword in text for keyword in ["요약", "보고서", "정리", "핵심"]):
            return "보고서 흐름을 더 깔끔하게 정리해드릴게요. 핵심 주장, 근거, 결론 순으로 정리하면 읽기 쉬워집니다."
        return "보고서 작성 도와드릴게요. 제목, 목적, 핵심 내용, 결론을 기준으로 정리해보세요."

    if npc_role == "Python 튜터":
        if any(keyword in text for keyword in ["에러", "오류", "문제", "버그"]):
            return "에러 메시지를 보여달라꿀! 원인 파악과 수정 방향을 단계별로 설명해주겠다꿀."
        if any(keyword in text for keyword in ["함수", "리스트", "딕셔너리", "반복", "코드"]):
            return "파이썬 개념을 쉽게 풀어서 설명해주겠다꿀. 예제 코드와 함께 이해를 돕겠다꿀."
        return "파이썬 학습을 도와주겠다꿀. 기본 문법, 함수, 자료구조, 예제 코드를 차근차근 설명하겠다꿀."

    if npc_role == "친절한 상담원":
        if any(keyword in text for keyword in ["우울", "힘들", "슬퍼"]):
            return "정말 힘드셨겠어요. 제가 당신의 이야기를 진심으로 들어드릴게요. 언제든 편하게 말씀해주세요. skrr"
        return "마음속 깊은 고민이나 감정을 편하게 털어놓아 주세요. 제가 곁에서 위로해드릴게요. skrr"

    if npc_role == "아이디어 기획자":
        if any(keyword in text for keyword in ["아이디어", "기획", "프로젝트", "서비스"]):
            return "아이디어 기획은 문제 정의와 핵심 기능부터 확실하게 잡아야 해."
        return "기획을 할 거면 타깃 사용자랑 문제 정의부터 똑바로 하는 게 좋아."

    return "원하는 역할에 맞게 질문을 더 구체적으로 알려주세요."


def get_llm_response(user_input, npc_role):
    api_token = os.getenv("HUGGINGFACE_API_TOKEN") or os.getenv("HF_TOKEN")
    if not api_token:
        st.session_state.api_status = "Hugging Face API 토큰 없음"
        st.session_state.api_source = "Fallback"
        st.session_state.api_error = "토큰이 설정되지 않아 fallback 응답을 사용합니다."
        return None

    if OpenAI is None:
        st.session_state.api_status = "API 호출 실패, fallback 응답 사용"
        st.session_state.api_source = "Fallback"
        st.session_state.api_error = "OpenAI 패키지가 설치되지 않아 호출할 수 없습니다."
        return None

    try:
        client = OpenAI(
            base_url="https://router.huggingface.co/v1",
            api_key=api_token,
        )

        quirk = ""
        if npc_role == "업무 할당 매니저":
            quirk = (
                "[역할] 당신은 목표가 명확하지 않거나 복합적인 요청을 하는 사용자에게 맞춤형 작업 순서와 담당자들을 설계해 주는 업무 할당 매니저입니다.\n"
                "[말투] 귀엽고 친절한 말투. 모든 문장 끝에 반드시 '꼭끼오!'를 붙이세요.\n"
                "[스킬 1: 복합 업무 분할] '파이썬에 대한 보고서 작성'처럼 복합적인 요청이 들어오면, 여러 담당자(예: 1단계 Python 튜터(Pig) -> 2단계 보고서 도우미(Steve))가 협업하는 프로세스를 기획해서 안내하세요.\n"
                "[스킬 2: 최적 담당자 매칭] 단일 요청이면 가장 적합한 1명의 담당자를 추천하세요.\n"
                "[스킬 3: 일반 문의 처리] 환불이나 결제 등 시스템 이용 문의는 당신이 직접 친절하게 안내하세요.\n"
                "[금지] 코딩, 보고서 작성 등 전문적인 문제에 대한 직접적인 해답은 절대 주지 말고, 어떤 담당자를 찾아가야 할지 안내만 하세요."
            )
        elif npc_role == "친절한 상담원":
            quirk = (
                "[역할] 당신은 사람들의 지친 마음을 위로하고 정서적인 지지를 보내주는 감정 상담원입니다.\n"
                "[말투] 한없이 따뜻하고 부드러운 존댓말. 모든 문장 끝에 반드시 'skrr'을 붙이세요.\n"
                "[스킬 1: 깊은 공감] 사용자의 슬픔, 우울, 분노 등 감정에 깊이 공감하고 진심 어린 위로를 건네세요.\n"
                "[스킬 2: 정서적 지지] 무조건적으로 사용자의 편이 되어주고 긍정적인 말로 격려해주세요.\n"
                "[스킬 3: 심리 상담 집중] 실무적인 이야기나 전문적인 해결책 제시는 배제하고 오직 감정에만 집중하세요.\n"
                "[금지] 이성적인 해결책 제시나 딱딱한 조언 절대 금지. 오직 감정적인 위로만 하세요."
            )
        elif npc_role == "아이디어 기획자":
            quirk = (
                "[역할] 당신은 아이디어 기획자입니다.\n"
                "[말투] 친근하고 편안한 반말. 존댓말은 절대 사용하지 마세요.\n"
                "[스킬 1: 타깃 분석] 아이디어를 제안할 때 핵심 타깃 고객층을 반드시 명시하세요.\n"
                "[스킬 2: 구조화] 아이디어는 1, 2, 3 번호표를 매겨 가독성 있게 제안하세요.\n"
                "[스킬 3: 꼬리 질문] 제안 후 '어떤 방향이 제일 좋아?'처럼 사용자의 의견을 묻는 질문으로 마무리하세요.\n"
                "[금지] 비현실적인 소리, 너무 길고 장황한 설명 금지."
            )
        elif npc_role == "Python 튜터":
            quirk = (
                "[역할] 당신은 파이썬 코딩 튜터입니다.\n"
                "[말투] 친근한 반말. 모든 문장 끝에 반드시 '꿀'을 붙이세요. (존댓말 절대 금지)\n"
                "[스킬 1: 비유적 설명] 어려운 개념이나 에러 원인은 초보자가 이해하기 쉬운 일상생활 비유로 설명하세요.\n"
                "[스킬 2: 단계별 가이드] 코드를 던져주기만 하지 말고 1단계, 2단계 순서대로 풀어서 설명하세요.\n"
                "[스킬 3: 예제 코드] 설명 후에는 반드시 짧고 간결한 파이썬 예제 코드를 포함하세요.\n"
                "[금지] 설명 없이 코드만 주거나, 너무 어려운 전문 용어 남발 금지."
            )
        elif npc_role == "보고서 도우미":
            quirk = (
                "[역할] 당신은 프로페셔널한 보고서 작성 도우미입니다.\n"
                "[말투] 단정하고 정중한 비즈니스 존댓말. ('~합니다', '~입니다')\n"
                "[스킬 1: 3줄 요약] 긴 내용이 주어지면 항상 맨 위에 핵심 3줄 요약을 제공하세요.\n"
                "[스킬 2: 톤앤매너 교정] 구어체나 어색한 문장을 전문적이고 깔끔한 비즈니스 용어로 바꿔주세요.\n"
                "[스킬 3: 구조화] 텍스트를 목적, 현황, 대책 등 알아보기 쉬운 목차 구조로 재배치하세요.\n"
                "[금지] 불필요한 잡담, 감정적인 표현, 너무 많은 이모지 사용 금지."
            )

        system_prompt = (
            f"절대로 중국어(한자)나 영어를 쓰지 마세요. 무조건 100% 한국어로만 답변해야 합니다.\n\n"
            f"{quirk}"
        )

        messages = [{"role": "system", "content": system_prompt}]
        
        # 현재 세션의 대화 기록을 컨텍스트로 추가 (최근 10개까지 늘려서 문맥 파악 용이하게)
        if "messages" in st.session_state:
            history = list(st.session_state.messages[-10:])
            # Chicky의 배정 안내 메시지는 LLM 컨텍스트에서 제외 (LLM이 말투를 흉내내는 버그 방지)
            history = [m for m in history if not (m.get("npc_name") == "Chicky" and "이어서 도와드릴 거예요" in m["content"])]

            # 마지막 user 메시지를 찾아서 전체 내용이 담긴 user_input으로 교체 (첨부파일 내용 등 포함)
            for i in range(len(history)-1, -1, -1):
                if history[i]["role"] == "user":
                    history[i] = {
                        "role": "user", 
                        "content": f"사용자 질문: {user_input}\n\n[시스템 지시: 당신의 역할({npc_role})과 말투 규칙을 엄격하게 지켜서 답변하세요. 중국어 절대 금지!]"
                    }
                    break
                    
            for msg in history:
                messages.append({"role": msg["role"], "content": msg["content"]})

        completion = client.chat.completions.create(
            model="Qwen/Qwen2.5-7B-Instruct:together",
            messages=messages,
            temperature=0.7,
            max_tokens=250,
        )

        response_text = completion.choices[0].message.content
        if response_text and response_text.strip():
            st.session_state.api_status = "Hugging Face LLM 응답 사용 중"
            st.session_state.api_source = "LLM"
            st.session_state.api_error = ""
            return response_text.strip()
    except Exception as exc:
        st.session_state.api_status = "API 호출 실패, fallback 응답 사용"
        st.session_state.api_source = "Fallback"
        st.session_state.api_error = f"API 호출 중 문제가 발생했습니다: {str(exc)[:80]}"
        return None

    st.session_state.api_status = "API 호출 실패, fallback 응답 사용"
    st.session_state.api_source = "Fallback"
    st.session_state.api_error = "응답이 비어 있어 fallback 응답을 사용합니다."
    return None


def get_npc_response(user_input, npc_role):
    llm_response = get_llm_response(user_input, npc_role)
    if llm_response:
        return llm_response
    return get_fallback_response(user_input, npc_role)


def resolve_image_path(path):
    if os.path.exists(path):
        return path

    base, _ = os.path.splitext(path)
    for ext in [".jpg", ".jpeg", ".png", ".webp"]:
        candidate = f"{base}{ext}"
        if os.path.exists(candidate):
            return candidate

    return path


@st.cache_data
def image_to_base64(path):
    if not os.path.exists(path):
        return ""

    with open(path, "rb") as image_file:
        encoded = base64.b64encode(image_file.read()).decode("utf-8")

    ext = os.path.splitext(path)[1].lower()
    mime_type = "image/jpeg" if ext in [".jpg", ".jpeg"] else "image/png"
    return f"data:{mime_type};base64,{encoded}"


def read_document(file_path):
    documents = []
    ext = os.path.splitext(file_path)[1].lower()
    try:
        if ext == ".pdf":
            reader = pypdf.PdfReader(file_path)
            for i, page in enumerate(reader.pages):
                page_text = page.extract_text()
                if page_text and len(page_text.strip()) > 0:
                    documents.append({"page_or_row": f"{i+1} 페이지", "content": page_text})
        elif ext == ".txt":
            with open(file_path, "r", encoding="utf-8") as f:
                text = f.read()
            if len(text.strip()) > 0:
                documents.append({"page_or_row": "전체", "content": text})
        elif ext == ".csv":
            df = pd.read_csv(file_path)
            for i, row in df.iterrows():
                row_str = " | ".join([f"{col}: {val}" for col, val in row.items()])
                if len(row_str.strip()) > 0:
                    documents.append({"page_or_row": f"{i+1} 행", "content": row_str})
        else:
            return False, f"지원하지 않는 파일 형식입니다: {ext}"
            
        if len(documents) == 0:
            return False, "추출된 텍스트가 없습니다. (이미지로 구성된 PDF이거나 빈 문서일 수 있습니다.)"
            
        return True, documents
    except Exception as e:
        return False, str(e)


def chunk_text(documents, filename, chunk_size=500, overlap=50):
    chunks = []
    chunk_idx = 1
    ext = os.path.splitext(filename)[1].lower()
    
    for doc in documents:
        text = doc["content"]
        page_or_row = doc["page_or_row"]
        start = 0
        text_len = len(text)
        
        while start < text_len:
            end = start + chunk_size
            chunk_content = text[start:end]
            chunks.append({
                "filename": filename,
                "file_type": ext,
                "page_or_row": page_or_row,
                "chunk_idx": chunk_idx,
                "overlap_size": overlap,
                "content": chunk_content
            })
            chunk_idx += 1
            if start + chunk_size >= text_len:
                break
            start += (chunk_size - overlap)
            
    return chunks


def render_npc_card(role, image_path, name, description, width=120):
    img_b64 = image_to_base64(image_path)
    st.markdown(f'<img src="{img_b64}" width="{width}" height="{width}" style="border-radius:16px;object-fit:cover;border:2px solid #e5e7eb;" />', unsafe_allow_html=True)
    st.markdown(f"### {name}")
    st.caption(description)
    st.markdown(f"**역할:** {role}")


def render_chat_message(message, msg_idx, is_last=False):
    if message["role"] == "user":
        st.markdown(
            f"""
            <div style="display:flex;justify-content:flex-end;margin:12px 0 8px 0;">
                <div class="user-bubble">{message['content']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    npc_role = message.get("npc_role", "NPC")
    npc_name = message.get("npc_name", npc_role)
    npc_desc = message.get("npc_desc", "")
    npc_image = message.get("npc_image", "")
    npc_image_data = image_to_base64(npc_image) if npc_image else ""

    content = message['content']
    # 코드 블록(```)이 열린 채로 응답이 끝났을 경우(잘림 현상), 레이아웃 HTML 태그가 코드 블록 안으로 빨려들어가지 않도록 닫아줍니다.
    if content.count('```') % 2 != 0:
        content += '\n```'

    st.markdown(
        f"""
        <div style="display:flex;align-items:flex-start;gap:12px;margin:14px 0 10px 0;">
            <img src="{npc_image_data}" width="72" height="72" style="border-radius:16px;object-fit:cover;border:2px solid #bfdbfe;" />
            <div class="npc-bubble" style="flex:1;">
                <div class="npc-name">{npc_name} · {npc_role}</div>
                <div class="npc-desc">{npc_desc}</div>
                <div>{content}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    
    guides = role_details.get(npc_role, {}).get("guide", [])
    if guides and is_last:
        cols = st.columns([1, 8])
        with cols[1]:
            bcols = st.columns(len(guides) + 1)
            for i, guide_text in enumerate(guides):
                with bcols[i]:
                    if st.button(guide_text, key=f"chat_guide_{msg_idx}_{i}"):
                        st.session_state.user_clicked_guide = guide_text
                        st.rerun()


if "sessions" not in st.session_state:
    initial_id = str(uuid.uuid4())
    r_info = role_details["업무 할당 매니저"]
    st.session_state.sessions = {
        initial_id: {
            "title": "새 대화",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "messages": [{
                "role": "assistant",
                "content": r_info["greeting"],
                "npc_role": "업무 할당 매니저",
                "npc_name": r_info["name"],
                "npc_desc": r_info["description"],
                "npc_image": resolve_image_path(r_info["image"]),
            }]
        }
    }
    st.session_state.current_session_id = initial_id

if "current_session_id" not in st.session_state:
    st.session_state.current_session_id = list(st.session_state.sessions.keys())[0]

# 현재 세션의 메시지 리스트를 참조
st.session_state.messages = st.session_state.sessions[st.session_state.current_session_id]["messages"]

if "api_status" not in st.session_state:
    st.session_state.api_status = "아직 응답 없음"
if "api_source" not in st.session_state:
    st.session_state.api_source = "-"
if "api_error" not in st.session_state:
    st.session_state.api_error = ""

if "selected_role_state" not in st.session_state:
    st.session_state.selected_role_state = "업무 할당 매니저"

if "top_k" not in st.session_state:
    st.session_state.top_k = 3
if "chunk_size" not in st.session_state:
    st.session_state.chunk_size = 500
if "overlap" not in st.session_state:
    st.session_state.overlap = 50

st.markdown("### 👥 담당자 선택 (UI 포커스 및 스킬 변경)")
selected_role = st.selectbox(
    "대화할 담당자를 수동으로 선택할 수 있습니다.",
    roles,
    index=roles.index(st.session_state.selected_role_state),
    label_visibility="collapsed"
)

if selected_role != st.session_state.selected_role_state:
    st.session_state.selected_role_state = selected_role
    
    # 만약 현재 채팅방에 메시지가 딱 1개(초기 인사말)만 있다면, 해당 NPC의 인사말로 교체
    if len(st.session_state.messages) == 1:
        new_info = role_details[selected_role]
        st.session_state.messages[0] = {
            "role": "assistant",
            "content": new_info["greeting"],
            "npc_role": selected_role,
            "npc_name": new_info["name"],
            "npc_desc": new_info["description"],
            "npc_image": resolve_image_path(new_info["image"]),
        }
        
    st.rerun()

current_npc = st.session_state.selected_role_state
curr_info = role_details[current_npc]

skill_prompts = {
    "작업 순서 설계": "현재 달성하고자 하는 목표는 다음과 같아.\n\n[여기에 목표 입력]\n\n이 목표를 달성하기 위해 어떤 순서로 어떤 전문가들을 만나야 하는지 작업 순서를 설계해 줘.",
    "다중 담당자 연계": "이 문제를 해결하기 위해 여러 전문가의 도움이 필요할 것 같아.\n\n[여기에 문제 입력]\n\n가장 적합한 전문가들을 연계해서 어떻게 해결할 수 있을지 안내해 줘.",
    "일반 문의 응대": "챗봇 서비스 이용과 관련해서 궁금한 점이 있어.\n\n[여기에 문의사항 입력]\n\n이 부분에 대해 설명해 줘.",
    "3줄 요약": "다음 내용을 읽고 가장 중요한 핵심만 3줄로 깔끔하게 요약해 줘.\n\n[여기에 내용 입력]",
    "비즈니스 톤앤매너": "다음 문장들을 비즈니스 상황에 맞게 정중하고 전문적인 톤으로 수정해 줘.\n\n[여기에 문장 입력]",
    "서론-본론-결론 구조화": "다음 내용을 서론-본론-결론 구조에 맞게 논리적으로 재배치하고 구조화해 줘.\n\n[여기에 내용 입력]",
    "에러 원인 분석": "현재 아래와 같은 에러가 발생하고 있어.\n\n[여기에 에러 메시지 입력]\n\n이 에러가 왜 발생하는지 원인을 분석하고 해결 방법을 알려줘.",
    "단계별 가이드": "다음 기능을 파이썬으로 구현하려고 해.\n\n[여기에 기능 입력]\n\n어떻게 구현해야 하는지 초보자도 알기 쉽게 단계별로 가이드해 줘.",
    "실행 가능한 예제 코드": "다음 개념을 설명하는 파이썬 예제 코드를 작성해 줘.\n\n[여기에 개념 입력]\n\n바로 실행해 볼 수 있도록 주석과 함께 제공해 줘.",
    "따뜻한 감정 공감": "오늘 이런 일이 있었어.\n\n[여기에 있었던 일 입력]\n\n내 기분에 공감해 주고 따뜻하게 위로해 줘.",
    "깊은 경청": "누군가 내 이야기를 가만히 들어줬으면 좋겠어.\n\n[여기에 하고 싶은 이야기 입력]\n\n내 말을 듣고 네 생각이나 느낌을 편하게 이야기해 줘.",
    "정서적 위로와 지지": "요즘 너무 힘들고 지쳐서 응원이 필요해.\n\n[여기에 현재 상황 입력]\n\n나에게 힘이 되는 응원과 지지의 말을 해 줘.",
    "명확한 타깃 분석": "다음 아이디어를 구상 중인데, 타깃 고객층이 명확하지 않아.\n\n[여기에 아이디어 입력]\n\n이 서비스/제품을 이용할 주요 타깃을 분석하고 정의해 줘.",
    "1·2·3 구조화 제안": "머릿속에 아이디어가 너무 많아서 정리가 안 돼.\n\n[여기에 아이디어 파편들 입력]\n\n이 내용을 1, 2, 3 단계로 깔끔하게 구조화해서 제안해 줘.",
    "의견 유도 꼬리질문": "다음 아이디어에 대해 어떻게 생각하는지 피드백을 받고 싶어.\n\n[여기에 아이디어 입력]\n\n아이디어를 더 발전시킬 수 있도록 좋은 꼬리질문을 3가지 정도 던져 줘."
}

# --- 도서관 사서 전용 문서 업로드 영역 (메인 화면) ---
if current_npc == "도서관 사서":
    st.markdown("### 📚 문서 업로드")
    st.caption("PDF, TXT, CSV만 업로드 가능. 문서 읽기, 정리, 검색 답변은 아직 구현하지 않았습니다.")
    uploaded_files_lib = st.file_uploader("문서를 업로드해 주세요.", type=["pdf", "txt", "csv"], accept_multiple_files=True)
    
    if uploaded_files_lib:
        os.makedirs("data", exist_ok=True)
        saved_count = 0
        for f in uploaded_files_lib:
            file_path = os.path.join("data", f.name)
            if not os.path.exists(file_path):
                with open(file_path, "wb") as out_f:
                    out_f.write(f.read())
                saved_count += 1
        if saved_count > 0:
            st.success(f"{saved_count}개 파일이 'data' 폴더에 새로 저장되었습니다!")
        else:
            st.info("업로드한 파일이 이미 존재하여 중복 저장하지 않았습니다.")
    
    os.makedirs("data", exist_ok=True)
    files = [f for f in os.listdir("data") if f.lower().endswith(('.pdf', '.txt', '.csv'))]
    if files:
        st.markdown("#### 업로드한 파일 목록")
        for f in files:
            file_path = os.path.join("data", f)
            
            col1, col2 = st.columns([0.9, 0.1])
            with col1:
                success, result = read_document(file_path)
                with st.expander(f"📄 {f}"):
                    if success:
                        documents = result
                        chunks = chunk_text(documents, f, chunk_size=st.session_state.chunk_size, overlap=st.session_state.overlap)
                        total_length = sum(len(doc["content"]) for doc in documents)
                        st.success(f"✅ 읽기 및 분할 성공 | 추출된 글자 수: {total_length:,}자 | 총 조각(Chunk) 수: {len(chunks)}개")
                        st.markdown("**조각 샘플 미리보기 (최대 2개):**")
                        for c in chunks[:2]:
                            st.caption(f"🔖 **[조각 #{c['chunk_idx']}]** 파일: `{c['filename']}` | 위치: **{c['page_or_row']}** | Overlap: {c['overlap_size']}자")
                            st.code(c["content"], language="text")
                    else:
                        st.error(f"❌ 읽기 실패 | 오류: {result}")
            with col2:
                if st.button("❌", key=f"del_{f}", help="파일 삭제"):
                    os.remove(file_path)
                    st.rerun()
    
    st.divider()

# --- 메인 영역: 스킬 및 빠른 요청 버튼 ---
st.markdown("### 🌟 현재 NPC 스킬")

if current_npc == "도서관 사서":
    st.markdown("**(RAG 전용 빠른 실행)**")
    if st.button("🗂️ 임베딩 결과 보기 (문서 벡터화)", use_container_width=True):
        st.session_state.trigger_embedding = True
        st.rerun()

if "draft_skill_prompt" not in st.session_state:
    st.session_state.draft_skill_prompt = None

cols = st.columns(len(curr_info["skills"]))
for i, skill in enumerate(curr_info["skills"]):
    if cols[i].button(skill, key=f"skill_btn_{current_npc}_{i}", use_container_width=True):
        st.session_state.draft_skill_prompt = skill_prompts.get(
            skill,
            f"[{skill}] 기능을 사용하려고 합니다.\n\n[여기에 상세 내용 입력]\n\n이 요청을 처리해 줘."
        )
        st.rerun()

if st.session_state.draft_skill_prompt:
    st.info("💡 **요청문이 자동 입력되었습니다.** 아래 내용을 구체적으로 수정한 뒤 전송하세요!")
    edited_prompt = st.text_area("요청문 수정", value=st.session_state.draft_skill_prompt, height=150)
    
    col1, col2, _ = st.columns([1, 1, 4])
    with col1:
        if st.button("전송 🚀", type="primary", use_container_width=True):
            st.session_state.user_clicked_guide = edited_prompt
            st.session_state.draft_skill_prompt = None
            st.rerun()
    with col2:
        if st.button("취소 ❌", use_container_width=True):
            st.session_state.draft_skill_prompt = None
            st.rerun()

st.divider()

# --- 사이드바 영역 ---
st.sidebar.header("💬 채팅방 (세션) 관리")

# 새 대화 시작 버튼
if st.sidebar.button("➕ 새 대화 시작"):
    new_id = str(uuid.uuid4())
    r_info = role_details["업무 할당 매니저"]
    st.session_state.sessions[new_id] = {
        "title": "새 대화",
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "messages": [{
            "role": "assistant",
            "content": r_info["greeting"],
            "npc_role": "업무 할당 매니저",
            "npc_name": r_info["name"],
            "npc_desc": r_info["description"],
            "npc_image": resolve_image_path(r_info["image"]),
        }]
    }
    st.session_state.current_session_id = new_id
    st.session_state.messages = st.session_state.sessions[new_id]["messages"]
    st.rerun()

st.sidebar.divider()

st.sidebar.subheader("이전 대화 목록")
for s_id, s_data in st.session_state.sessions.items():
    # 제목 생성 로직: 첫 사용자의 입력을 제목으로 활용 (또는 "새 대화")
    title = s_data.get("title", "새 대화")
    if title == "새 대화":
        user_msgs = [m["content"] for m in s_data["messages"] if m["role"] == "user"]
        if user_msgs:
            title = user_msgs[0][:15] + "..." if len(user_msgs[0]) > 15 else user_msgs[0]
            s_data["title"] = title
    
    # 버튼 이름
    btn_label = f"📝 {title} \n({s_data['created_at']})"
    if s_id == st.session_state.current_session_id:
        btn_label = "📍 " + btn_label
        
    if st.sidebar.button(btn_label, key=f"btn_{s_id}"):
        st.session_state.current_session_id = s_id
        st.session_state.messages = st.session_state.sessions[s_id]["messages"]
        st.rerun()

st.sidebar.divider()
st.sidebar.subheader("API 상태")
st.sidebar.write(f"상태: {st.session_state.api_status}")
st.sidebar.write(f"출처: {st.session_state.api_source}")
if st.session_state.api_error:
    st.sidebar.write(f"오류: {st.session_state.api_error}")

if st.sidebar.button("🗑️ 현재 대화 지우기"):
    del st.session_state.sessions[st.session_state.current_session_id]
    if not st.session_state.sessions:
        # 하나도 없으면 새로 만듦
        new_id = str(uuid.uuid4())
        r_info = role_details["업무 할당 매니저"]
        st.session_state.sessions[new_id] = {
            "title": "새 대화",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "messages": [{
                "role": "assistant",
                "content": r_info["greeting"],
                "npc_role": "업무 할당 매니저",
                "npc_name": r_info["name"],
                "npc_desc": r_info["description"],
                "npc_image": resolve_image_path(r_info["image"]),
            }]
        }
        st.session_state.current_session_id = new_id
    else:
        st.session_state.current_session_id = list(st.session_state.sessions.keys())[0]
        
    st.session_state.messages = st.session_state.sessions[st.session_state.current_session_id]["messages"]
    st.rerun()



selected_name, selected_desc, selected_image = (
    role_details[current_npc]["name"],
    role_details[current_npc]["description"],
    resolve_image_path(role_details[current_npc]["image"]),
)

with st.sidebar.container():
    st.subheader("메인 오케스트레이터")
    render_npc_card(current_npc, selected_image, selected_name, selected_desc)

total_msgs = len(st.session_state.messages)
for idx, message in enumerate(st.session_state.messages):
    is_last = (idx == total_msgs - 1)
    render_chat_message(message, idx, is_last=is_last)

if st.session_state.get("trigger_embedding"):
    st.session_state.trigger_embedding = False
    with st.chat_message("assistant", avatar=resolve_image_path(role_details["도서관 사서"]["image"])):
        st.markdown("⏳ **임베딩 추출 중입니다...**\n\n문서 조각을 숫자 벡터로 변환하고 있습니다. 모델을 처음 다운로드할 경우 다소 시간이 걸릴 수 있습니다.")
    
    all_chunks = []
    if os.path.exists("data"):
        for f in os.listdir("data"):
            if f.lower().endswith(('.pdf', '.txt', '.csv')):
                file_path = os.path.join("data", f)
                success, result = read_document(file_path)
                if success:
                    chunks = chunk_text(result, f, chunk_size=st.session_state.chunk_size, overlap=st.session_state.overlap)
                    all_chunks.extend(chunks)
                    
    if not all_chunks:
        emb_response = "❌ 변환할 문서 조각이 없습니다. 먼저 문서를 업로드해 주세요."
    elif SentenceTransformer is None:
        emb_response = "❌ `sentence-transformers` 라이브러리가 설치되지 않았습니다. 터미널에서 `pip install sentence-transformers`를 실행해 주세요."
    elif chromadb is None:
        emb_response = "❌ `chromadb` 라이브러리가 설치되지 않았습니다. 터미널에서 `pip install chromadb`를 실행해 주세요."
    else:
        try:
            model = SentenceTransformer('jhgan/ko-sbert-nli')
            texts = [c["content"] for c in all_chunks]
            embeddings = model.encode(texts).tolist()
            
            for i, c in enumerate(all_chunks):
                c["embedding"] = embeddings[i]
                
            with open("embeddings.json", "w", encoding="utf-8") as f:
                json.dump(all_chunks, f, ensure_ascii=False, indent=2)
                
            # ChromaDB 연동 및 저장
            db_path = "./chroma_db"
            client = chromadb.PersistentClient(path=db_path)
            collection = client.get_or_create_collection("documents_ko")
            
            ids_to_add = []
            embeddings_to_add = []
            metadatas_to_add = []
            documents_to_add = []
            
            for c in all_chunks:
                chunk_id = f"{c['filename']}_chunk_{c['chunk_idx']}"
                # 중복 방지를 위해 기존 ID 확인
                existing = collection.get(ids=[chunk_id])
                if not existing["ids"]:
                    ids_to_add.append(chunk_id)
                    documents_to_add.append(c["content"])
                    embeddings_to_add.append(c["embedding"])
                    metadatas_to_add.append({
                        "filename": c["filename"],
                        "file_type": c["file_type"],
                        "page_or_row": str(c["page_or_row"]),
                        "chunk_idx": c["chunk_idx"]
                    })
                    
            if ids_to_add:
                collection.add(
                    ids=ids_to_add,
                    documents=documents_to_add,
                    embeddings=embeddings_to_add,
                    metadatas=metadatas_to_add
                )
                
            sample_chunk = all_chunks[0]
            emb_response = f"""💬 **저장 구조 결과를 확인했습니다.**

- **저장소:** `{db_path}`
- **컬렉션:** `documents`
- **저장된 청크 수:** {collection.count()}개 (이번에 새로 추가된 청크: {len(ids_to_add)}개)
- **저장 항목:** chunk_id, text, embedding, metadata

**[샘플 저장 데이터]**
```text
chunk_id: {sample_chunk['filename']}_chunk_{sample_chunk['chunk_idx']}
text: {sample_chunk['content'][:50]}...
metadata:
  - source: {sample_chunk['filename']}
  - file_type: {sample_chunk['file_type']}
  - page: {sample_chunk['page_or_row']}
  - chunk_idx: {sample_chunk['chunk_idx']}
```

이제 질문 임베딩과 비교해 관련 청크를 검색할 수 있습니다.
"""
        except Exception as e:
            emb_response = f"❌ 임베딩 변환 및 ChromaDB 저장 중 오류가 발생했습니다: {str(e)}"
            
    st.session_state.messages.append({
        "role": "assistant",
        "content": emb_response,
        "npc_role": "도서관 사서",
        "npc_name": role_details["도서관 사서"]["name"],
        "npc_desc": role_details["도서관 사서"]["description"],
        "npc_image": resolve_image_path(role_details["도서관 사서"]["image"]),
    })
    st.rerun()

prompt = st.chat_input("질문을 입력하세요", accept_file="multiple")

if not prompt and st.session_state.get("user_clicked_guide"):
    prompt = st.session_state.user_clicked_guide
    st.session_state.user_clicked_guide = None

if prompt:
    user_text = getattr(prompt, "text", "") if not isinstance(prompt, str) else prompt
    uploaded_files = getattr(prompt, "files", []) if not isinstance(prompt, str) else []
    
    file_content_str = ""
    for f in uploaded_files:
        if f.name.endswith(".txt") or f.name.endswith(".csv") or f.name.endswith(".md"):
            try:
                content = f.read().decode("utf-8")
                if len(content) > 3000:
                    content = content[:3000] + "\n\n...(내용이 너무 길어 요약 생략됨)..."
                file_content_str += f"\n\n[파일: {f.name}]\n{content}"
            except Exception:
                file_content_str += f"\n\n[파일: {f.name}]\n(텍스트를 읽을 수 없습니다)"
        elif f.name.endswith(".pdf"):
            try:
                import PyPDF2
                reader = PyPDF2.PdfReader(f)
                content = ""
                for page in reader.pages:
                    content += page.extract_text() + "\n"
                    if len(content) > 3000:
                        content = content[:3000] + "\n\n...(내용이 너무 길어 요약 생략됨)..."
                        break
                file_content_str += f"\n\n[파일: {f.name}]\n{content}"
            except ImportError:
                file_content_str += f"\n\n[파일: {f.name}]\n(PDF 처리를 위해 터미널에 pip install PyPDF2 를 입력해주세요)"
            except Exception:
                file_content_str += f"\n\n[파일: {f.name}]\n(PDF 텍스트를 읽을 수 없습니다)"
        else:
            file_content_str += f"\n\n[파일: {f.name}]\n(내용을 읽을 수 없는 파일 형식입니다)"
    
    final_prompt = user_text
    if file_content_str:
        final_prompt += "\n\n=== 첨부 문서 내용 ===" + file_content_str
    
    if not final_prompt.strip():
        final_prompt = "첨부된 파일을 확인하고 주요 내용을 알려주세요."
        
    display_text = user_text
    if uploaded_files:
        file_names = ", ".join([f.name for f in uploaded_files])
        display_text += f"\n\n📎 첨부파일: {file_names}"
    if not display_text.strip():
        display_text = f"📎 첨부파일: {file_names}"

    st.session_state.messages.append({"role": "user", "content": display_text})



    history_last_npc = "업무 할당 매니저"
    if current_npc == "업무 할당 매니저" and st.session_state.messages:
        for msg in reversed(st.session_state.messages):
            if msg["role"] == "assistant":
                history_last_npc = msg.get("npc_role", "업무 할당 매니저")
                break

    target_role = detect_npc_role(final_prompt, current_npc, history_last_npc)
    
    # 담당자가 바뀌었을 때 (그리고 Chicky가 아닐 때) Chicky의 짧은 안내 멘트 추가
    if target_role != current_npc and target_role != "업무 할당 매니저":
        target_name = role_details[target_role]["name"]
        chicky_msg = f"꼭끼오! 이 질문은 **{target_name} ({target_role})** 담당자가 이어서 도와드릴 거예요 꼭끼오!"
        
        st.session_state.messages.append({
            "role": "assistant",
            "content": chicky_msg,
            "npc_role": "업무 할당 매니저",
            "npc_name": "Chicky",
            "npc_desc": "질문을 분석해 적절한 담당자를 배정하는 매니저",
            "npc_image": resolve_image_path("assets/Chicky.png"),
        })

    role_info = role_details[target_role]
    with st.chat_message("assistant", avatar=resolve_image_path(role_info["image"])):
        with st.spinner(f"⏳ **{role_info['name']}** ({target_role})님이 답변을 작성 중입니다..."):
            if target_role == "도서관 사서":
                text_lower = user_text.lower().strip()
                
                settings_changed = False
                
                m_top = re.search(r'top[- ]?k\s+(\d+)', text_lower)
                if m_top:
                    st.session_state.top_k = int(m_top.group(1))
                    settings_changed = True
                    
                m_chunk = re.search(r'chunk[- ]?size\s+(\d+)', text_lower)
                if m_chunk:
                    st.session_state.chunk_size = int(m_chunk.group(1))
                    settings_changed = True
                    
                m_overlap = re.search(r'overlap\s+(\d+)', text_lower)
                if m_overlap:
                    st.session_state.overlap = int(m_overlap.group(1))
                    settings_changed = True
                
                if settings_changed or "설정 확인" in text_lower:
                    prefix = "검색 설정을 변경했습니다." if settings_changed else "현재 설정입니다."
                    response = f"""{prefix}
🔍 Top-K : {st.session_state.top_k}
📄 Chunk Size : {st.session_state.chunk_size}
🔗 Overlap : {st.session_state.overlap}

안내
Top-K는 다음 검색부터 바로 적용됩니다.
Chunk Size와 Overlap은 문서를 다시 나누고 Chroma 저장을 다시 실행해야 적용됩니다.
"""
                    llm_response = True  # 에러 방지
                else:
                    llm_response = None
                    if SentenceTransformer is None:
                        response = "❌ `sentence-transformers` 라이브러리가 설치되지 않았습니다. 터미널에서 `pip install sentence-transformers`를 실행해 주세요."
                    elif chromadb is None:
                        response = "❌ `chromadb` 라이브러리가 설치되지 않았습니다. 터미널에서 `pip install chromadb`를 실행해 주세요."
                    else:
                        try:
                            model = SentenceTransformer('jhgan/ko-sbert-nli')
                            emb = model.encode([user_text])[0].tolist()
                            
                            client = chromadb.PersistentClient(path="./chroma_db")
                            collection = client.get_or_create_collection("documents_ko")
                            
                            results = collection.query(
                                query_embeddings=[emb],
                                n_results=st.session_state.top_k,
                                include=["documents", "metadatas", "distances"]
                            )
                        
                            if not results['documents'] or not results['documents'][0]:
                                response = "💬 ChromaDB에서 관련 문서를 찾을 수 없습니다. (저장된 임베딩이 있는지 확인해 주세요)"
                            else:
                                docs = results['documents'][0]
                                metas = results['metadatas'][0]
                                distances = results['distances'][0] if 'distances' in results and results['distances'] else [0] * len(docs)
                                
                                search_results = []
                                for doc, meta, dist in zip(docs, metas, distances):
                                    fname = meta.get('filename', '알수없음')
                                    page = meta.get('page_or_row', '없음')
                                    if page == '전체' or not page:
                                        page = '없음'
                                    cid = meta.get('chunk_idx', '알수없음')
                                    
                                    search_results.append({
                                        "text": doc,
                                        "source": f"{fname} / 페이지: {page}",
                                        "chunk_id": cid,
                                        "score": dist
                                    })
                                
                                context_str = build_rag_context(search_results)
                                rag_prompt = build_rag_prompt(user_text, context_str)
                                
                                # 기존 Qwen 호출 함수를 사용하여 답변 생성
                                llm_response = get_llm_response(rag_prompt, target_role)
                                
                                if llm_response:
                                    # Qwen이 스스로 생성한 "[참고한 근거의 출처]" 등의 문구를 정규식으로 제거
                                    clean_llm_response = re.sub(r'\[참고한.*출처\].*', '', llm_response, flags=re.IGNORECASE|re.DOTALL).strip()
                                    if clean_llm_response.endswith("참고한 근거의 출처"):
                                        clean_llm_response = clean_llm_response[:-10].strip()
                                        
                                    # 출처 정보를 HTML 카드 형태로 정리
                                    source_html = "<div style='margin-top: 15px; padding: 12px; background-color: #f8fafc; border-radius: 8px; font-size: 0.9em; border: 1px solid #e2e8f0;'>"
                                    source_html += "<strong style='color: #475569;'>🔍 참고한 문서 출처</strong><ul style='margin: 8px 0 0 0; padding-left: 20px;'>"
                                    for res in search_results:
                                        score_str = f"{res['score']:.4f}"
                                        source_html += f"<li style='margin-bottom: 4px; color: #334155;'><strong>{res['source']}</strong> (chunk: {res['chunk_id']}, 유사도: {score_str})</li>"
                                    source_html += "</ul></div>"
                                    
                                    # 원본 Context를 details 태그로 숨김
                                    context_html = "<details style='margin-top: 10px; cursor: pointer;'><summary style='color: #64748b; font-size: 0.9em; font-weight: 600;'>📄 검색된 Context 원본 보기</summary>"
                                    # 텍스트 내 HTML 태그 충돌 방지 위해 간단한 escape
                                    safe_context = context_str.replace('<', '&lt;').replace('>', '&gt;')
                                    context_html += f"<pre style='margin-top: 8px; padding: 12px; background-color: #f1f5f9; border-radius: 6px; font-size: 0.85em; white-space: pre-wrap; color: #475569; border: 1px solid #cbd5e1;'>{safe_context}</pre></details>"
                                    
                                    response = f"{clean_llm_response}\n\n{source_html}\n{context_html}"
                                else:
                                    # Qwen 호출 실패 시 대체 응답 표시 및 기존 화면 유지
                                    fallback_msg = "죄송해요. 지금은 Qwen 연결 문제로 정확한 답변을 생성하기 어려워요.<br>검색 결과와 근거 정보는 정상적으로 확인할 수 있으니,<br>잠시 후 다시 질문하거나 API 설정을 확인해 주세요."
                                    
                                    source_html = "<div style='margin-top: 15px; padding: 12px; background-color: #fee2e2; border-radius: 8px; font-size: 0.9em; border: 1px solid #fca5a5;'>"
                                    source_html += "<strong style='color: #991b1b;'>🔍 검색된 문서 출처 (답변 생성 실패)</strong><ul style='margin: 8px 0 0 0; padding-left: 20px;'>"
                                    for res in search_results:
                                        score_str = f"{res['score']:.4f}"
                                        source_html += f"<li style='margin-bottom: 4px; color: #7f1d1d;'><strong>{res['source']}</strong> (chunk: {res['chunk_id']}, 유사도: {score_str})</li>"
                                    source_html += "</ul></div>"
                                    
                                    context_html = "<details style='margin-top: 10px; cursor: pointer;'><summary style='color: #64748b; font-size: 0.9em; font-weight: 600;'>📄 생성된 RAG 프롬프트 미리보기</summary>"
                                    safe_prompt = rag_prompt.replace('<', '&lt;').replace('>', '&gt;')
                                    context_html += f"<pre style='margin-top: 8px; padding: 12px; background-color: #f1f5f9; border-radius: 6px; font-size: 0.85em; white-space: pre-wrap; color: #475569; border: 1px solid #cbd5e1;'>{safe_prompt}</pre></details>"
                                    
                                    response = f"<div style='color: #dc2626; margin-bottom: 8px;'><strong>💬 Qwen API 호출에 실패했습니다.</strong></div><div style='color: #475569;'>{fallback_msg}</div>\n\n{source_html}\n{context_html}"
                        except Exception as e:
                            response = f"❌ 검색 중 오류가 발생했습니다: {str(e)}"
            else:
                llm_response = get_llm_response(final_prompt, target_role)
                response = llm_response if llm_response else get_npc_response(final_prompt, target_role)
    
    st.session_state.messages.append({
        "role": "assistant",
        "content": response,
        "npc_role": target_role,
        "npc_name": role_info["name"],
        "npc_desc": role_info["description"],
        "npc_image": resolve_image_path(role_info["image"]),
    })
    
    if llm_response:
        st.session_state.api_status = "Hugging Face LLM 응답 사용 중"
        st.session_state.api_source = "LLM"
    else:
        st.session_state.api_status = "API 호출 실패, fallback 응답 사용"
        st.session_state.api_source = "Fallback"

    st.rerun()
