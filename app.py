import json
import os
import random
from PIL import Image
import streamlit as st

# 페이지 설정
st.set_page_config(
    page_title="고등 통합과학1 마스터 & 비밀 공간", page_icon="🔬", layout="wide"
)

# 2022 개정 오투 고등 통합과학1 공식 단원 체계
CURRICULUM_MAP = {
    "Ⅰ. 과학의 기초": [
        "Ⅰ. 과학의 기초 - 01 과학의 기본량",
        "Ⅰ. 과학의 기초 - 02 측정 표준과 정보",
    ],
    "Ⅱ. 물질과 규칙성": [
        "Ⅱ. 물질과 규칙성 - 1. 자연의 구성 원소 - 01 우주의 시작과 원소의 생성",
        (
            "Ⅱ. 물질과 규칙성 - 1. 자연의 구성 원소 - 02 지구와 생명체를 구성하는"
            " 원소의 생성"
        ),
        "Ⅱ. 물질과 규칙성 - 2. 물질의 규칙성과 성질 - 01 원소의 주기성",
        (
            "Ⅱ. 물질과 규칙성 - 2. 물질의 규칙성과 성질 - 02 화학 결합과 물질의"
            " 성질"
        ),
        (
            "Ⅱ. 물질과 규칙성 - 2. 물질의 규칙성과 성질 - 03 지각과 생명체 구성"
            " 물질의 규칙성"
        ),
        "Ⅱ. 물질과 규칙성 - 2. 물질의 규칙성과 성질 - 04 물질의 전기적 성질",
    ],
    "Ⅲ. 시스템과 상호작용": [
        (
            "Ⅲ. 시스템과 상호작용 - 1. 지구시스템 - 01 지구시스템의 구성과"
            " 상호작용"
        ),
        "Ⅲ. 시스템과 상호작용 - 1. 지구시스템 - 02 지권의 변화와 영향",
        "Ⅲ. 시스템과 상호작용 - 2. 역학 시스템 - 01 중력을 받는 물체의 운동",
        "Ⅲ. 시스템과 상호작용 - 2. 역학 시스템 - 02 운동과 충돌",
        "Ⅲ. 시스템과 상호작용 - 3. 생명 시스템 - 01 생명 시스템과 화학 반응",
        "Ⅲ. 시스템과 상호작용 - 3. 생명 시스템 - 02 생명 시스템에서 정보의 흐름",
    ],
}


# 데이터 로드 함수
@st.cache_data
def load_data():
  try:
    with open("science_data.json", "r", encoding="utf-8") as f:
      return json.load(f)
  except FileNotFoundError:
    return []


data = load_data()

# 세션 상태 초기화
if "current_page" not in st.session_state:
  st.session_state.current_page = "메인 홈"
if "is_authenticated" not in st.session_state:
  st.session_state.is_authenticated = False  # 비밀 공간 잠금 상태

# -------------------------------------------------------------
# 사이드바: 과목 및 대단원 · 소단원 필터
# -------------------------------------------------------------
st.sidebar.markdown("### 🎛️ 통합과학1 학습 설정")

if not data:
  grades = ["고1 통합과학1"]
else:
  grades = sorted(list(set(item["grade"] for item in data)))
selected_grade = st.sidebar.selectbox("📚 과목 선택", grades)

# 대단원 선택
major_units = ["전체 대단원 보기"] + list(CURRICULUM_MAP.keys())
selected_major = st.sidebar.selectbox("🗂️ 대단원 선택", major_units)

# 선택된 대단원에 맞춘 소단원 목록 생성 (JSON에 추가된 신규 소단원도 자동 포함)
json_units = sorted(
    list(
        set(item["unit"] for item in data if item["grade"] == selected_grade)
    )
)

if selected_major == "전체 대단원 보기":
  base_sub_units = [u for units in CURRICULUM_MAP.values() for u in units]
  extra_units = [u for u in json_units if u not in base_sub_units]
  sub_unit_list = base_sub_units + extra_units
else:
  base_sub_units = CURRICULUM_MAP[selected_major]
  extra_units = [
      u
      for u in json_units
      if u.startswith(selected_major) and u not in base_sub_units
  ]
  sub_unit_list = base_sub_units + extra_units

sub_unit_options = ["전체 소단원 보기"] + sub_unit_list
selected_unit = st.sidebar.selectbox("📖 소단원 선택", sub_unit_options)

# 데이터 필터링
if not data:
  filtered_data = []
else:
  grade_data = [item for item in data if item["grade"] == selected_grade]
  if selected_unit != "전체 소단원 보기":
    filtered_data = [
        item for item in grade_data if item["unit"] == selected_unit
    ]
  elif selected_major != "전체 대단원 보기":
    filtered_data = [
        item
        for item in grade_data
        if item["unit"].startswith(selected_major)
    ]
  else:
    filtered_data = grade_data

# 현재 표시용 단원 라벨
display_scope = (
    selected_unit
    if selected_unit != "전체 소단원 보기"
    else (
        f"{selected_major} (전체)"
        if selected_major != "전체 대단원 보기"
        else "통합과학1 전 범위"
    )
)

# -------------------------------------------------------------
# 메인 화면 홈 대시보드
# -------------------------------------------------------------
st.markdown("## 🔬 고등 통합과학1 복습 & 암기 마스터 플랫폼")
st.markdown(
    "2022 개정 교육과정 통합과학1(Ⅰ. 과학의 기초 · Ⅱ. 물질과 규칙성 · Ⅲ."
    " 시스템과 상호작용) 핵심 개념과 문제 풀이를 한 번에 정복하세요!"
)
st.divider()

# 메인 네비게이션 버튼 영역
col_m1, col_m2, col_m3, col_m4, col_m5, col_m6 = st.columns(6)

with col_m1:
  if st.button("📖 개념 학습", use_container_width=True):
    st.session_state.current_page = "개념 학습"
    st.rerun()
with col_m2:
  if st.button("🎴 암기 카드", use_container_width=True):
    st.session_state.current_page = "암기 파트"
    st.rerun()
with col_m3:
  if st.button("📝 객관식", use_container_width=True):
    st.session_state.current_page = "객관식 문제"
    mcqs = [item for item in filtered_data if item["type"] == "mcq"]
    if mcqs:
      st.session_state.current_mcq = random.choice(mcqs)
    else:
      st.session_state.current_mcq = None
    st.rerun()
with col_m4:
  if st.button("✍️ 서술형", use_container_width=True):
    st.session_state.current_page = "서술형 문제"
    shorts = [item for item in filtered_data if item["type"] == "short"]
    if shorts:
      st.session_state.current_short = random.choice(shorts)
    else:
      st.session_state.current_short = None
    st.rerun()
with col_m5:
  if st.button("🏆 실전 테스트", use_container_width=True):
    st.session_state.current_page = "실전 테스트"
    st.rerun()
with col_m6:
  if st.button("🔒 Magna", use_container_width=True):
    st.session_state.current_page = "Magna"
    st.rerun()

st.markdown("")

# 상세 페이지 내부의 '메인으로 돌아가기' 버튼
if st.session_state.current_page != "메인 홈":
  if st.button("🏠 메인 메뉴로 돌아가기"):
    st.session_state.current_page = "메인 홈"
    st.rerun()
  st.markdown("---")

# -------------------------------------------------------------
# 각 메뉴별 페이지 렌더링
# -------------------------------------------------------------

if st.session_state.current_page == "메인 홈":
  st.info(
      "👆 왼쪽 사이드바에서 대단원과 소단원을 선택한 뒤, 상단 메뉴 버튼을"
      " 클릭하여 학습을 시작하세요!"
  )

  card_cnt = sum(1 for item in filtered_data if item["type"] == "card")
  mcq_cnt = sum(1 for item in filtered_data if item["type"] == "mcq")
  short_cnt = sum(1 for item in filtered_data if item["type"] == "short")

  st.markdown("### 📊 현재 학습 범위 요약")
  st.markdown(f"- **선택 과목:** {selected_grade}")
  st.markdown(f"- **선택 대단원:** {selected_major}")
  st.markdown(f"- **선택 소단원:** {selected_unit}")
  st.markdown(
      f"- **등록된 학습 데이터:** 총 {len(filtered_data)}개 (핵심 개념"
      f" {card_cnt}개 · 객관식 {mcq_cnt}문제 · 서술형 {short_cnt}문제)"
  )

elif st.session_state.current_page == "개념 학습":
  st.markdown(f"## 📖 [{display_scope}] 꼼꼼 핵심 개념 & 암기 노트")
  st.divider()

  concepts = [item for item in filtered_data if item["type"] == "card"]
  if not concepts:
    st.warning("선택한 단원에 등록된 개념 데이터가 없습니다.")
  else:
    for idx, c in enumerate(concepts):
      with st.container():
        st.caption(f"📂 {c['unit']}")
        st.markdown(f"### 📌 핵심 개념 {idx + 1}: {c['term']}")
        st.success(f"**[개념 및 공식 정리]**\n\n{c['definition']}")
        if "image_description" in c and c["image_description"]:
          st.info(f"🖼️ **[시각 자료 및 상세 해설]**\n\n{c['image_description']}")
        if "image_url" in c and c["image_url"]:
          st.image(c["image_url"], caption=c["term"])
        st.markdown("---")

elif st.session_state.current_page == "암기 파트":
  st.markdown(f"## 🎴 [{display_scope}] 암기 플래시카드")
  st.divider()

  cards = [item for item in filtered_data if item["type"] == "card"]
  if not cards:
    st.warning("선택한 단원에 등록된 암기 카드가 없습니다.")
  else:
    if "card_idx" not in st.session_state:
      st.session_state.card_idx = 0
    if st.session_state.card_idx >= len(cards):
      st.session_state.card_idx = 0

    card = cards[st.session_state.card_idx]
    st.markdown(
        f"**카드 번호:** {st.session_state.card_idx + 1} / {len(cards)} ·"
        f" `{card['unit']}`"
    )

    with st.container():
      st.markdown(f"### 💡 키워드: {card['term']}")
      with st.expander("정답 / 핵심 내용 펼쳐보기", expanded=False):
        st.warning(f"**[핵심 내용]**\n\n{card['definition']}")
      if "image_description" in card and card["image_description"]:
        st.info(f"🖼️ **[그림 도식 설명]**\n\n{card['image_description']}")
      if "image_url" in card and card["image_url"]:
        st.image(card["image_url"], caption=card["term"])

    c1, c2 = st.columns(2)
    with c1:
      if st.button("⬅️ 이전 카드"):
        if st.session_state.card_idx > 0:
          st.session_state.card_idx -= 1
          st.rerun()
    with c2:
      if st.button("다음 카드 ➡️"):
        if st.session_state.card_idx < len(cards) - 1:
          st.session_state.card_idx += 1
          st.rerun()

elif st.session_state.current_page == "객관식 문제":
  st.markdown(f"## 📝 [{display_scope}] 랜덤 객관식 퀴즈")
  st.divider()

  mcqs = [item for item in filtered_data if item["type"] == "mcq"]
  if not mcqs:
    st.warning("선택한 단원에 등록된 객관식 문제가 없습니다.")
  else:
    if (
        "current_mcq" not in st.session_state
        or st.session_state.current_mcq is None
        or st.session_state.current_mcq not in mcqs
    ):
      st.session_state.current_mcq = random.choice(mcqs)

    q = st.session_state.current_mcq
    st.caption(f"📂 출제 단원: {q['unit']}")

    st.markdown(f"### ❓ **{q['question']}**")
    choice = st.radio(
        "정답을 선택하세요:",
        options=range(len(q["options"])),
        format_func=lambda x: q["options"][x],
        key="rand_mcq_radio",
    )

    col_btn1, col_btn2 = st.columns([1, 3])
    with col_btn1:
      if st.button("정답 확인하기"):
        if choice + 1 == q["answer"]:
          st.success(f"정답입니다! 🎉\n\n**해설:** {q['explanation']}")
        else:
          st.error(
              f"틀렸습니다. 정답은 {q['answer']}번 입니다.\n\n**해설:**"
              f" {q['explanation']}"
          )

    with col_btn2:
      if st.button("🔀 다른 무작위 문제 풀기"):
        st.session_state.current_mcq = random.choice(mcqs)
        st.rerun()

elif st.session_state.current_page == "서술형 문제":
  st.markdown(f"## ✍️ [{display_scope}] 랜덤 서술형 퀴즈")
  st.divider()

  shorts = [item for item in filtered_data if item["type"] == "short"]
  if not shorts:
    st.warning("선택한 단원에 등록된 서술형 문제가 없습니다.")
  else:
    if (
        "current_short" not in st.session_state
        or st.session_state.current_short is None
        or st.session_state.current_short not in shorts
    ):
      st.session_state.current_short = random.choice(shorts)

    s = st.session_state.current_short
    st.caption(f"📂 출제 단원: {s['unit']}")

    st.markdown(f"### ❓ **{s['question']}**")
    ans = st.text_area("답안을 작성해 보세요:", key="rand_short_textarea")

    col_s1, col_s2 = st.columns([1, 3])
    with col_s1:
      if st.button("모범 답안 확인하기"):
        if ans.strip():
          st.info(f"✨ **모범 답안:** {s['answer']}")
          st.markdown(f"💡 **채점 기준 및 해설:** {s['explanation']}")
        else:
          st.warning("답안을 먼저 입력해 주세요!")

    with col_s2:
      if st.button("🔀 다른 무작위 문제 풀기"):
        st.session_state.current_short = random.choice(shorts)
        st.rerun()

elif st.session_state.current_page == "실전 테스트":
  st.markdown(f"## 🏆 [{display_scope}] 실전 모의고사")
  st.divider()
  st.write("실전 테스트 모드입니다.")

# 🔒 비밀 개인 공간 페이지
elif st.session_state.current_page == "Magna":
  st.markdown("## 🔒 Area Magna")
  st.markdown(
      "이곳은 과학 내용과 상관없이 나 혼자만의 메모와 사진을 영구 보관하는"
      " 공간입니다."
  )
  st.divider()

  if not st.session_state.is_authenticated:
    st.warning("⚠️ 보호된 공간입니다. 6자리 비밀번호를 입력해 주세요.")
    input_pw = st.text_input(
        "6자리 비밀번호 입력", type="password", max_chars=6
    )

    if st.button("잠금 해제"):
      if input_pw == "634715":  # 원하는 6자리 비밀번호
        st.session_state.is_authenticated = True
        st.success("잠금이 해제되었습니다!")
        st.rerun()
      else:
        st.error("비밀번호 6자리가 틀렸습니다!")
  else:
    st.success("🔓 잠금이 해제되었습니다.")
    if st.button("🔒 다시 잠그기"):
      st.session_state.is_authenticated = False
      st.rerun()

    st.markdown("---")
    st.markdown("### 🖼️ 영구 보관 사진 갤러리")

    PHOTO_DIR = "secret_photos"
    os.makedirs(PHOTO_DIR, exist_ok=True)

    uploaded_files = st.file_uploader(
        "새로운 사진을 업로드하면 폴더에 영구 저장됩니다",
        type=["jpg", "png", "jpeg"],
        accept_multiple_files=True,
    )

    if uploaded_files:
      for file in uploaded_files:
        file_path = os.path.join(PHOTO_DIR, file.name)
        with open(file_path, "wb") as f:
          f.write(file.getbuffer())
      st.success("새로운 사진이 영구 보관함에 저장되었습니다! 🎉")

    saved_photos = sorted(os.listdir(PHOTO_DIR))
    saved_photos = [
        p for p in saved_photos if p.lower().endswith((".png", ".jpg", ".jpeg"))
    ]

    if saved_photos:
      selected_name = st.selectbox(
          "📁 보관된 사진 중 확인하고 싶은 사진을 선택하세요", saved_photos
      )
      file_path = os.path.join(PHOTO_DIR, selected_name)

      rot_key = f"rot_{selected_name}"
      if rot_key not in st.session_state:
        st.session_state[rot_key] = 0

      zoom_key = f"zoom_{selected_name}"
      if zoom_key not in st.session_state:
        st.session_state[zoom_key] = 100

      c_r1, c_r2, c_r3, c_r4 = st.columns([1, 1, 1, 2])
      with c_r1:
        if st.button("↺ 왼쪽 90도"):
          st.session_state[rot_key] = (st.session_state[rot_key] - 90) % 360
      with c_r2:
        if st.button("↻ 오른쪽 90도"):
          st.session_state[rot_key] = (st.session_state[rot_key] + 90) % 360
      with c_r3:
        if st.button("🗑️ 사진 삭제"):
          os.remove(file_path)
          st.success("사진이 삭제되었습니다.")
          st.rerun()

      zoom_percent = st.slider(
          "🔍 사진 확대 비율 조절 (%)",
          min_value=50,
          max_value=300,
          value=100,
          step=10,
          key=zoom_key,
      )

      image = Image.open(file_path)
      current_rotation = st.session_state[rot_key]
      if current_rotation != 0:
        image = image.rotate(current_rotation, expand=True)

      if zoom_percent != 100:
        w, h = image.size
        new_w = int(w * (zoom_percent / 100))
        new_h = int(h * (zoom_percent / 100))
        image = image.resize((new_w, new_h))

      st.image(
          image,
          caption=f"{selected_name} (회전: {current_rotation}°, 확대: {zoom_percent}%)",
          width=int(700 * (zoom_percent / 100)),
      )
    else:
      st.info("저장된 사진이 없습니다. 위에서 사진을 업로드해 보세요!")

    st.markdown("---")
    st.markdown("### 📝 비밀 메모장")
    st.text_area(
        "여기에 자유롭게 내용을 적어보세요.",
        height=200,
        placeholder="내용을 입력하세요...",
    )
    if st.button("임시 저장"):
      st.info("메모가 입력되었습니다.")
