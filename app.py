import hashlib
import json
import os
import random
import re
import time
from PIL import Image
import streamlit as st

# 페이지 설정
st.set_page_config(
    page_title="고등 통합과학1 마스터 & 비밀 공간", page_icon="🔬", layout="wide"
)

# 테마(색·폰트)는 .streamlit/config.toml, 여기서는 배치만 다듬는다
st.html("""
<style>
.stMainBlockContainer { max-width: 60rem; padding-top: 3.5rem; }
.stMainBlockContainer h2 { padding-bottom: 0; }

/* 흰색 카드 */
[class*="st-key-panel"] {
  background: #fff;
  box-shadow: 0 1px 3px rgba(23, 38, 60, .06);
}
[class*="st-key-panel"] h3, [class*="st-key-panel"] h4 { line-height: 1.5; }

/* 흰 카드 위에서도 정복률 막대와 선택 동그라미가 보이게 한다 */
[data-testid="stProgressBarTrack"] { background-color: #DCE3E8; }
[data-testid="stRadio"] label:not(:has(input:checked)) > div > div:first-child {
  border-color: #8A98A8;
}

/* 태블릿·작은 창: 메뉴 글자가 잘리지 않게 두 줄로 놓는다 */
@media (max-width: 1240px) {
  .st-key-grid_nav [data-testid="stHorizontalBlock"] {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: .5rem;
  }
  .st-key-grid_nav [data-testid="stColumn"] { width: auto; min-width: 0; }
}

/* 휴대폰: 버튼과 숫자가 한 줄에 하나씩 쌓이지 않게 한다 */
@media (max-width: 640px) {
  .stMainBlockContainer { padding-left: 1rem; padding-right: 1rem; }
  [class*="st-key-grid"] [data-testid="stHorizontalBlock"] {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: .5rem;
  }
  [class*="st-key-grid2"] [data-testid="stHorizontalBlock"] {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  [class*="st-key-grid"] [data-testid="stColumn"] { width: auto; min-width: 0; }
  [class*="st-key-grid"] button { padding-left: .25rem; padding-right: .25rem; }
}
</style>
""")


def page_header(title, scope=None):
  st.markdown(f"## {title}")
  if scope:
    st.caption(scope)


def panel(key):
  """흰색 카드 모양의 상자."""
  return st.container(border=True, key=f"panel_{key}")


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

# -------------------------------------------------------------
# 학습 기록(✅ 앎 / 🤔 헷갈림 / ❌ 모름) 저장 · 불러오기
# -------------------------------------------------------------
PROGRESS_FILE = "progress.json"
STATUS_LABELS = {"know": "✅ 앎", "unsure": "🤔 헷갈림", "dont": "❌ 모름"}


def item_id(item):
  """문항마다 고유 ID를 만든다 (문제 문장/키워드가 바뀌지 않는 한 유지됨)."""
  text = item["type"] + "|" + (item.get("question") or item.get("term", ""))
  return hashlib.md5(text.encode("utf-8")).hexdigest()[:12]


def load_progress():
  try:
    with open(PROGRESS_FILE, "r", encoding="utf-8") as f:
      return json.load(f)
  except (FileNotFoundError, json.JSONDecodeError):
    return {}


def save_progress():
  with open(PROGRESS_FILE, "w", encoding="utf-8") as f:
    json.dump(st.session_state.progress, f, ensure_ascii=False, indent=2)


def get_status(item):
  return st.session_state.progress.get(item_id(item), {}).get("status")


def set_status(item, status):
  rec = st.session_state.progress.setdefault(item_id(item), {})
  rec["status"] = status
  rec["count"] = rec.get("count", 0) + 1
  if status != "know":
    rec["miss"] = rec.get("miss", 0) + 1
  save_progress()


def status_buttons(item, key_prefix):
  """풀고 난 뒤 스스로 상태를 기록하는 버튼 3개."""
  current = get_status(item)
  st.markdown(
      "**이 문항, 솔직히 어땠어?**"
      + (f"  (현재 기록: {STATUS_LABELS[current]})" if current else "")
  )
  cols = st.container(key=f"grid_{key_prefix}").columns(3)
  for col, (status, label) in zip(cols, STATUS_LABELS.items()):
    with col:
      if st.button(
          label,
          key=f"{key_prefix}_{status}",
          use_container_width=True,
          type="primary" if current == status else "secondary",
      ):
        set_status(item, status)
        st.rerun()


def pick_new(pool, current=None):
  """방금 푼 문제는 피해서 무작위로 하나 고른다."""
  if not pool:
    return None
  candidates = [x for x in pool if x != current] or pool
  return random.choice(candidates)


def strip_number(option):
  """'3. 전류' → '전류' (보기를 섞기 위해 원래 번호를 떼어낸다)."""
  return re.sub(r"^\s*\d+\s*[.)]\s*", "", option)


def show_question(prefix, question):
  """첫 줄은 제목으로, ㄱ·ㄴ·ㄷ 보기가 있으면 그 아래에 한 줄씩 보여준다."""
  title, _, statements = question.partition("\n")
  st.markdown(f"{prefix} **{title}**")
  if statements:
    st.markdown(statements.replace("\n", "  \n"))


# 세션 상태 초기화
if "current_page" not in st.session_state:
  st.session_state.current_page = "메인 홈"
if "is_authenticated" not in st.session_state:
  st.session_state.is_authenticated = False  # 비밀 공간 잠금 상태
if "progress" not in st.session_state:
  st.session_state.progress = load_progress()

# -------------------------------------------------------------
# 사이드바: 과목 및 대단원 · 소단원 필터
# -------------------------------------------------------------
st.sidebar.markdown("### 학습 설정")

if not data:
  grades = ["고1 통합과학1"]
else:
  grades = sorted(list(set(item["grade"] for item in data)))
selected_grade = st.sidebar.selectbox("과목", grades)

# 대단원 선택
major_units = ["전체 대단원 보기"] + list(CURRICULUM_MAP.keys())
selected_major = st.sidebar.selectbox("대단원", major_units)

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
selected_unit = st.sidebar.selectbox("소단원", sub_unit_options)

# 학습 모드: 전체 / 복습(헷갈림·모름) / 안 푼 것
STUDY_MODES = ["전체 문항", "복습 (🤔 헷갈림 + ❌ 모름)", "아직 안 푼 문항"]
study_mode = st.sidebar.radio("출제 범위", STUDY_MODES)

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

# 출제 범위 필터 (개념 학습 페이지는 항상 전체를 보여줌)
if study_mode == STUDY_MODES[1]:
  study_data = [x for x in filtered_data if get_status(x) in ("unsure", "dont")]
elif study_mode == STUDY_MODES[2]:
  study_data = [x for x in filtered_data if get_status(x) is None]
else:
  study_data = filtered_data

# 사이드바: 학습 기록 백업 / 복원
st.sidebar.divider()
st.sidebar.markdown("### 학습 기록")
st.sidebar.caption(
    "Streamlit Cloud는 서버가 재시작되면 기록 파일이 지워질 수 있어요. 가끔"
    " 다운로드해 두고, 지워지면 다시 올려 주세요."
)
st.sidebar.download_button(
    "기록 다운로드",
    data=json.dumps(st.session_state.progress, ensure_ascii=False, indent=2),
    file_name="progress.json",
    mime="application/json",
    use_container_width=True,
)
restore_file = st.sidebar.file_uploader("기록 복원", type=["json"])
if restore_file is not None and st.sidebar.button(
    "이 파일로 복원하기", use_container_width=True
):
  try:
    st.session_state.progress = json.load(restore_file)
    save_progress()
    st.sidebar.success("복원 완료!")
  except json.JSONDecodeError:
    st.sidebar.error("올바른 progress.json 파일이 아니에요.")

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


def empty_message(kind):
  if study_mode == STUDY_MODES[1]:
    return f"복습할 {kind}가 없어요. 🤔/❌로 기록한 문항이 여기 모입니다. 🎉"
  if study_mode == STUDY_MODES[2]:
    return f"이 범위의 {kind}는 모두 한 번 이상 풀었어요. 👍"
  return f"선택한 단원에 등록된 {kind}가 없습니다."


# -------------------------------------------------------------
# 메인 화면 홈 대시보드
# -------------------------------------------------------------
if st.session_state.current_page == "메인 홈":
  st.markdown("# 고등 통합과학1")
  st.caption("2022 개정 교육과정 핵심 개념 복습과 문제 풀이")


def reset_mcq(item):
  st.session_state.current_mcq = item
  st.session_state.mcq_checked = False
  st.session_state.pop("mcq_order", None)
  st.session_state.pop("mcq_order_for", None)


def reset_short(item):
  st.session_state.current_short = item
  st.session_state.short_revealed = False


def start_exam(items, scope):
  """문제와 보기 순서를 한 번만 섞어 새 시험을 시작한다."""
  items = random.sample(items, len(items))
  st.session_state.exam_no = st.session_state.get("exam_no", 0) + 1
  st.session_state.exam = {
      "items": items,
      "orders": [
          random.sample(range(len(q["options"])), len(q["options"]))
          for q in items
      ],
      "answers": [None] * len(items),
      "scope": scope,
      "started": time.time(),
      "elapsed": None,
      "confirm": False,
  }


def submit_exam(exam):
  """시험을 끝내고, 틀렸거나 안 푼 문항을 ❌로 기록한다."""
  exam["elapsed"] = int(time.time() - exam["started"])
  for i, q in enumerate(exam["items"]):
    if not exam_correct(exam, i):
      set_status(q, "dont")


def exam_correct(exam, i):
  return exam["answers"][i] == exam["orders"][i].index(
      exam["items"][i]["answer"] - 1
  )


# 메인 네비게이션 버튼 영역
def nav_button(label, icon, page):
  """현재 보고 있는 메뉴는 색을 채워 표시한다."""
  return st.button(
      label,
      icon=f":material/{icon}:",
      key=f"nav_{icon}",
      type="primary" if st.session_state.current_page == page else "secondary",
      use_container_width=True,
  )


col_m1, col_m2, col_m3, col_m4, col_m5, col_m6 = st.container(
    key="grid_nav"
).columns(6)

with col_m1:
  if nav_button("개념 학습", "menu_book", "개념 학습"):
    st.session_state.current_page = "개념 학습"
    st.rerun()
with col_m2:
  if nav_button("암기 카드", "style", "암기 파트"):
    st.session_state.current_page = "암기 파트"
    st.session_state.card_idx = 0
    st.rerun()
with col_m3:
  if nav_button("객관식", "checklist", "객관식 문제"):
    st.session_state.current_page = "객관식 문제"
    reset_mcq(pick_new([x for x in study_data if x["type"] == "mcq"]))
    st.rerun()
with col_m4:
  if nav_button("서술형", "edit_note", "서술형 문제"):
    st.session_state.current_page = "서술형 문제"
    reset_short(pick_new([x for x in study_data if x["type"] == "short"]))
    st.rerun()
with col_m5:
  if nav_button("실전 테스트", "timer", "실전 테스트"):
    st.session_state.current_page = "실전 테스트"
    st.rerun()
with col_m6:
  if nav_button("Magna", "lock", "Magna"):
    st.session_state.current_page = "Magna"
    st.rerun()


# 상세 페이지 내부의 '메인으로 돌아가기' 버튼
if st.session_state.current_page != "메인 홈":
  if st.button("홈으로", icon=":material/arrow_back:", type="tertiary"):
    st.session_state.current_page = "메인 홈"
    st.rerun()

# -------------------------------------------------------------
# 각 메뉴별 페이지 렌더링
# -------------------------------------------------------------

if st.session_state.current_page == "메인 홈":
  card_cnt = sum(1 for item in filtered_data if item["type"] == "card")
  mcq_cnt = sum(1 for item in filtered_data if item["type"] == "mcq")
  short_cnt = sum(1 for item in filtered_data if item["type"] == "short")

  with panel("scope"):
    st.caption("지금 고른 학습 범위")
    st.markdown(f"### {display_scope}")
    st.markdown(
        f"총 **{len(filtered_data)}개** · 핵심 개념 {card_cnt} · 객관식"
        f" {mcq_cnt} · 서술형 {short_cnt}"
    )
    st.caption("단원은 왼쪽 사이드바에서 바꿀 수 있어요. (휴대폰은 왼쪽 위 » 버튼)")

  # 학습 진행 현황
  counts = {"know": 0, "unsure": 0, "dont": 0, None: 0}
  for item in filtered_data:
    counts[get_status(item)] += 1
  total = len(filtered_data) or 1
  with panel("progress"):
    st.markdown("### 학습 진행 현황")
    p1, p2, p3, p4 = st.container(key="grid2_progress").columns(4)
    p1.metric("✅ 앎", counts["know"])
    p2.metric("🤔 헷갈림", counts["unsure"])
    p3.metric("❌ 모름", counts["dont"])
    p4.metric("안 푼 문항", counts[None])
    st.progress(counts["know"] / total, text=f"정복률 {counts['know'] * 100 // total}%")
    if counts["unsure"] + counts["dont"]:
      st.caption("💡 사이드바 '출제 범위'에서 복습을 고르면 헷갈림·모름 문항만 다시 나와요.")

elif st.session_state.current_page == "개념 학습":
  page_header("핵심 개념", display_scope)

  concepts = [item for item in filtered_data if item["type"] == "card"]
  if not concepts:
    st.warning("선택한 단원에 등록된 개념 데이터가 없습니다.")
  else:
    for idx, c in enumerate(concepts):
      with panel(f"concept_{idx}"):
        st.caption(c["unit"])
        badge = f"  ·  {STATUS_LABELS[get_status(c)]}" if get_status(c) else ""
        st.markdown(f"### {idx + 1}. {c['term']}{badge}")
        st.markdown(c["definition"])
        if "image_description" in c and c["image_description"]:
          st.caption(f"**그림으로 보면** · {c['image_description']}")
        if "image_url" in c and c["image_url"]:
          st.image(c["image_url"], caption=c["term"])

elif st.session_state.current_page == "암기 파트":
  page_header("암기 카드", display_scope)

  cards = [item for item in study_data if item["type"] == "card"]
  if not cards:
    st.warning(empty_message("암기 카드"))
  else:
    if "card_idx" not in st.session_state:
      st.session_state.card_idx = 0
    if st.session_state.card_idx >= len(cards):
      st.session_state.card_idx = 0

    card = cards[st.session_state.card_idx]
    st.markdown(
        f"**카드 번호:** {st.session_state.card_idx + 1} / {len(cards)}"
    )

    with panel("card"):
      st.caption(card["unit"])
      st.markdown(f"### {card['term']}")
      st.caption("먼저 소리 내서(또는 머릿속으로) 설명해 본 다음에 펼쳐 보세요.")
      # 그림 설명도 정답 힌트가 되므로 펼치기 안으로 이동
      with st.expander("정답 / 핵심 내용 펼쳐보기", expanded=False):
        st.markdown(card["definition"])
        if "image_description" in card and card["image_description"]:
          st.caption(f"**그림으로 보면** · {card['image_description']}")
        if "image_url" in card and card["image_url"]:
          st.image(card["image_url"], caption=card["term"])
        status_buttons(card, f"card_{item_id(card)}")

    c1, c2 = st.container(key="grid2_card_nav").columns(2)
    with c1:
      if st.button("이전 카드", icon=":material/chevron_left:", use_container_width=True):
        if st.session_state.card_idx > 0:
          st.session_state.card_idx -= 1
          st.rerun()
    with c2:
      if st.button("다음 카드", icon=":material/chevron_right:", use_container_width=True):
        if st.session_state.card_idx < len(cards) - 1:
          st.session_state.card_idx += 1
          st.rerun()

elif st.session_state.current_page == "객관식 문제":
  page_header("객관식 퀴즈", display_scope)

  all_mcqs = [item for item in filtered_data if item["type"] == "mcq"]
  mcqs = [item for item in study_data if item["type"] == "mcq"]
  q = st.session_state.get("current_mcq")
  # 방금 상태를 바꿔서 복습 목록에서 빠진 문제라도, 해설은 계속 보이도록 all_mcqs 기준으로 확인
  if q is None or q not in all_mcqs:
    reset_mcq(pick_new(mcqs))
    q = st.session_state.current_mcq

  if q is None:
    st.warning(empty_message("객관식 문제"))
  else:
    # 보기 순서 섞기 (문제마다 한 번만 섞고 유지)
    if st.session_state.get("mcq_order_for") != item_id(q):
      order = list(range(len(q["options"])))
      random.shuffle(order)
      st.session_state.mcq_order = order
      st.session_state.mcq_order_for = item_id(q)
      st.session_state.mcq_checked = False
    order = st.session_state.mcq_order
    correct_pos = order.index(q["answer"] - 1)

    status = get_status(q)
    with panel("mcq"):
      st.caption(
          f"{q['unit']}"
          + (f"  ·  지난 기록: {STATUS_LABELS[status]}" if status else "")
      )
      show_question("###", q["question"])
      choice = st.radio(
          "정답을 선택하세요:",
          options=range(len(order)),
          format_func=lambda i: f"{i + 1}. {strip_number(q['options'][order[i]])}",
          key=f"mcq_radio_{item_id(q)}",
          disabled=st.session_state.get("mcq_checked", False),
      )

      col_btn1, col_btn2 = st.columns([1, 1])
      with col_btn1:
        if st.button(
            "정답 확인하기",
            type="primary",
            disabled=st.session_state.get("mcq_checked", False),
            use_container_width=True,
        ):
          st.session_state.mcq_checked = True
          st.session_state.mcq_correct = choice == correct_pos
          if not st.session_state.mcq_correct:
            set_status(q, "dont")  # 틀리면 자동으로 ❌ 기록
          st.rerun()
      with col_btn2:
        if st.button("다음 문제", use_container_width=True):
          reset_mcq(pick_new(mcqs, q))
          st.rerun()

      if st.session_state.get("mcq_checked"):
        if st.session_state.mcq_correct:
          st.success(f"정답입니다!\n\n**해설:** {q['explanation']}")
          st.caption("확실히 알고 맞혔으면 ✅, 찍었거나 애매했으면 🤔를 눌러 주세요.")
        else:
          st.error(
              f"틀렸습니다. 정답은 {correct_pos + 1}번입니다.\n\n**해설:**"
              f" {q['explanation']}"
          )
          st.caption("❌로 자동 기록했어요. 복습 모드에서 다시 나옵니다.")
        status_buttons(q, f"mcq_{item_id(q)}")

elif st.session_state.current_page == "서술형 문제":
  page_header("서술형 퀴즈", display_scope)

  all_shorts = [item for item in filtered_data if item["type"] == "short"]
  shorts = [item for item in study_data if item["type"] == "short"]
  s = st.session_state.get("current_short")
  if s is None or s not in all_shorts:
    reset_short(pick_new(shorts))
    s = st.session_state.current_short

  if s is None:
    st.warning(empty_message("서술형 문제"))
  else:
    status = get_status(s)
    with panel("short"):
      st.caption(
          f"{s['unit']}"
          + (f"  ·  지난 기록: {STATUS_LABELS[status]}" if status else "")
      )
      st.markdown(f"### **{s['question']}**")
      ans = st.text_area("답안을 작성해 보세요:", key=f"short_text_{item_id(s)}")

      col_s1, col_s2 = st.columns([1, 1])
      with col_s1:
        if st.button("모범 답안 확인하기", type="primary", use_container_width=True):
          if ans.strip():
            st.session_state.short_revealed = True
            st.rerun()
          else:
            st.warning("답안을 먼저 입력해 주세요!")
      with col_s2:
        if st.button("다음 문제", use_container_width=True):
          reset_short(pick_new(shorts, s))
          st.rerun()

      if st.session_state.get("short_revealed"):
        st.info(f"**모범 답안:** {s['answer']}")
        st.markdown(f"**채점 기준 및 해설:** {s['explanation']}")

        keywords = s.get("keywords", [])
        if keywords:
          st.markdown("#### 셀프 채점: 내 답안에 이 내용이 들어갔나?")
          st.caption("단어가 똑같지 않아도 뜻이 같으면 체크하세요. 시험에선 핵심어가 빠지면 감점이에요.")
          hit = 0
          for i, kw in enumerate(keywords):
            if st.checkbox(kw, key=f"kw_{item_id(s)}_{i}"):
              hit += 1
          st.markdown(f"**{hit} / {len(keywords)}** 포함")
          if hit == len(keywords):
            st.success("핵심 내용을 모두 썼어요! ✅를 눌러 기록하세요.")
          elif hit == 0:
            st.error("핵심 내용이 빠졌어요. ❌로 기록하고 모범 답안을 한 번 따라 써 보세요.")
          else:
            st.warning("일부 빠졌어요. 🤔로 기록해 두면 복습 때 다시 나와요.")
        status_buttons(s, f"short_{item_id(s)}")

elif st.session_state.current_page == "실전 테스트":
  exam = st.session_state.get("exam")
  page_header("실전 모의고사", exam["scope"] if exam else display_scope)

  if exam is None:
    # 1) 시험 설정
    pool = [item for item in study_data if item["type"] == "mcq"]
    if not pool:
      st.warning(empty_message("객관식 문제"))
    else:
      with panel("exam_setup"):
        st.write(
            "사이드바에서 고른 범위의 객관식 문제를 한꺼번에 풀고, 제출하면"
            " 점수와 해설을 보여줘요."
        )
        counts = [n for n in (5, 10, 20, 30) if n < len(pool)] + [len(pool)]
        n_questions = st.radio(
            "문항 수를 선택하세요:",
            counts,
            format_func=lambda n: (
                f"전체 ({n}문항)" if n == len(pool) else f"{n}문항"
            ),
            horizontal=True,
        )
        if st.button("시험 시작", type="primary"):
          start_exam(random.sample(pool, n_questions), display_scope)
          st.rerun()

  elif exam["elapsed"] is None:
    # 2) 시험 풀기
    total = len(exam["items"])
    for i, q in enumerate(exam["items"]):
      order = exam["orders"][i]
      with panel(f"exam_q{i}"):
        show_question(f"#### {i + 1}.", q["question"])
        # 다른 메뉴에 다녀와도 고른 답이 남도록 exam에 따로 보관한다
        radio_key = f"exam_{st.session_state.exam_no}_{i}"
        if radio_key not in st.session_state:
          st.session_state[radio_key] = exam["answers"][i]
        exam["answers"][i] = st.radio(
            f"{i + 1}번 답",
            options=range(len(order)),
            format_func=lambda j, q=q, order=order: (
                f"{j + 1}. {strip_number(q['options'][order[j]])}"
            ),
            key=radio_key,
            label_visibility="collapsed",
        )

    blank = [str(i + 1) for i, a in enumerate(exam["answers"]) if a is None]
    st.progress(
        (total - len(blank)) / total,
        text=f"{total}문항 중 {total - len(blank)}문항 풀었어요",
    )
    col_e1, col_e2 = st.columns([1, 1])
    with col_e1:
      if st.button("제출하기", type="primary", use_container_width=True):
        if blank:
          exam["confirm"] = True
        else:
          submit_exam(exam)
          st.rerun()
    with col_e2:
      if st.button("시험 그만두기", use_container_width=True):
        st.session_state.exam = None
        st.rerun()
    if exam["confirm"] and blank:
      st.warning(
          f"아직 안 푼 문항이 있어요: {', '.join(blank)}번. 그대로 제출하면"
          " 틀린 것으로 채점돼요."
      )
      if st.button("그래도 제출하기"):
        submit_exam(exam)
        st.rerun()

  else:
    # 3) 결과
    total = len(exam["items"])
    results = [exam_correct(exam, i) for i in range(total)]
    correct = sum(results)
    with panel("exam_result"):
      r1, r2, r3 = st.container(key="grid_result").columns(3)
      r1.metric("점수", f"{round(correct * 100 / total)}점")
      r2.metric("맞힌 문항", f"{correct} / {total}")
      r3.metric("걸린 시간", f"{exam['elapsed'] // 60}분 {exam['elapsed'] % 60}초")
      if correct == total:
        st.success("만점이에요! 🎉")
      else:
        st.caption("틀린 문항은 ❌로 자동 기록했어요. 복습 모드에서 다시 나옵니다.")

    col_r1, col_r2 = st.columns([1, 1])
    with col_r1:
      if st.button("새 시험 보기", type="primary", use_container_width=True):
        st.session_state.exam = None
        st.rerun()
    with col_r2:
      wrong_items = [q for q, ok in zip(exam["items"], results) if not ok]
      if wrong_items and st.button(
          "틀린 문제만 다시 풀기", use_container_width=True
      ):
        start_exam(wrong_items, exam["scope"])
        st.rerun()

    st.markdown("### 단원별 결과")
    by_unit = {}
    for q, ok in zip(exam["items"], results):
      unit_result = by_unit.setdefault(q["unit"], [0, 0])
      unit_result[0] += ok
      unit_result[1] += 1
    for unit, (unit_ok, unit_total) in sorted(by_unit.items()):
      st.markdown(f"- {unit}: **{unit_ok} / {unit_total}**")

    st.markdown("### 문항별 해설")
    for i, q in enumerate(exam["items"]):
      order = exam["orders"][i]
      answer = exam["answers"][i]
      mark = "⭕" if results[i] else "❌"
      title, _, statements = q["question"].partition("\n")
      with st.expander(f"{mark} {i + 1}. {title}", expanded=not results[i]):
        st.caption(q["unit"])
        if statements:
          st.markdown(statements.replace("\n", "  \n"))
        if not results[i]:
          mine = (
              "안 풂"
              if answer is None
              else strip_number(q["options"][order[answer]])
          )
          st.markdown(f"**내 답:** {mine}")
        st.markdown(f"**정답:** {strip_number(q['options'][q['answer'] - 1])}")
        st.markdown(f"**해설:** {q['explanation']}")
        status_buttons(q, f"exam_{item_id(q)}")

# 🔒 비밀 개인 공간 페이지
elif st.session_state.current_page == "Magna":
  page_header("Area Magna")
  st.markdown(
      "이곳은 과학 내용과 상관없이 나 혼자만의 메모와 사진을 영구 보관하는"
      " 공간입니다."
  )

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
    st.success("잠금이 해제되었습니다.")
    if st.button("다시 잠그기"):
      st.session_state.is_authenticated = False
      st.rerun()

    st.markdown("---")
    st.markdown("### 영구 보관 사진 갤러리")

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
          "보관된 사진 중 확인하고 싶은 사진을 선택하세요", saved_photos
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
        if st.button("사진 삭제"):
          os.remove(file_path)
          st.success("사진이 삭제되었습니다.")
          st.rerun()

      zoom_percent = st.slider(
          "사진 확대 비율 조절 (%)",
          min_value=50,
          max_value=300,
          value=100,
          step=10,
          key=zoom_key,
      )

      image = Image.open(file_path)
      current_rotation = st.session_state[rot_key]
      if current_rotation != 0:
        # PIL은 양수 각도를 반시계 방향으로 돌리므로 부호를 뒤집는다
        image = image.rotate(-current_rotation, expand=True)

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
    st.markdown("### 비밀 메모장")
    MEMO_FILE = "secret_memo.txt"
    if "secret_memo" not in st.session_state:
      try:
        with open(MEMO_FILE, "r", encoding="utf-8") as f:
          st.session_state.secret_memo = f.read()
      except FileNotFoundError:
        st.session_state.secret_memo = ""

    memo = st.text_area(
        "여기에 자유롭게 내용을 적어보세요.",
        key="secret_memo",
        height=200,
        placeholder="내용을 입력하세요...",
    )
    if st.button("메모 저장"):
      with open(MEMO_FILE, "w", encoding="utf-8") as f:
        f.write(memo)
      st.success("메모가 저장되었습니다!")