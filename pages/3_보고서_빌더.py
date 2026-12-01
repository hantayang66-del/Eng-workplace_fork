from datetime import date
import streamlit as st
import streamlit.components.v1 as components
from utils.doc_utils import build_markdown_report, build_html_report

st.set_page_config(page_title="보고서 빌더", page_icon="🗂️", layout="wide")

st.title("🗂️ 실험 보고서 & 포트폴리오 빌더")
st.caption("워크스페이스 전체 모듈(그래프 피팅 · 공학 계산 · FFT · ODE 시뮬레이션) 결과를 자동 연동해 보고서를 생성합니다.")
st.divider()

saved_analysis = st.session_state.get("latest_analysis")
saved_stat = st.session_state.get("latest_stat")
saved_prop = st.session_state.get("latest_prop")
saved_fft = st.session_state.get("latest_fft")
saved_ode = st.session_state.get("latest_ode")

col1, col2 = st.columns([1, 1.2], gap="large")

with col1:
    st.subheader("1. 연동 데이터 선택 및 보고서 입력")

    any_linked = any([saved_analysis, saved_stat, saved_prop, saved_fft, saved_ode])
    if not any_linked:
        st.info("💡 다른 페이지(그래프 분석기, 공학 계산기, 신호 및 시뮬레이션)에서 분석을 실행하면 결과와 그래프가 자동으로 이곳에 연동됩니다.")

    use_linked = False
    include_raw_table = False
    if saved_analysis:
        st.success(f"✅ 그래프 분석기 연동됨: **{saved_analysis['title']}**")
        c_chk1, c_chk2 = st.columns(2)
        use_linked = c_chk1.checkbox("피팅 결과 및 그래프 포함", value=True)
        include_raw_table = c_chk2.checkbox("원본 측정 데이터 표 포함", value=True)

    use_stat = False
    if saved_stat:
        use_stat = st.checkbox(f"반복 측정 통계 포함 ({saved_stat['label']}: {saved_stat['summary']})", value=True)

    use_prop = False
    if saved_prop:
        use_prop = st.checkbox(f"오차 전파 결과 포함 ({saved_prop['expr']} = {saved_prop['summary']})", value=True)

    use_fft = False
    if saved_fft:
        use_fft = st.checkbox(f"FFT 스펙트럼 분석 포함 ({saved_fft['title']}, 지배 주파수 {saved_fft['top_freq']})", value=True)

    use_ode = False
    if saved_ode:
        use_ode = st.checkbox(f"ODE 시뮬레이션 포함 ({saved_ode['sys_name']}, ζ={saved_ode['zeta']})", value=True)

    st.divider()

    if saved_analysis and use_linked:
        default_title = saved_analysis["title"]
    elif saved_fft and use_fft:
        default_title = saved_fft["title"]
    elif saved_ode and use_ode:
        default_title = f"{saved_ode['sys_name']} 응답 해석 보고서"
    else:
        default_title = "공학 실험 및 시뮬레이션 결과 보고서"

    rep_title = st.text_input("보고서 제목", value=default_title)

    mc1, mc2, mc3 = st.columns(3)
    with mc1:
        course = st.text_input("과목 / 분반", value="일반물리학실험 I")
    with mc2:
        author = st.text_input("작성자 (학번/이름)", value="20260000 홍길동")
    with mc3:
        exp_date = st.date_input("실험 일자", value=date.today())

    objective = st.text_area(
        "1. 실험 목적",
        value="실험 및 수치 시뮬레이션을 통해 물리 시스템의 정적·동적 특성을 규명하고, 이론 모델과 비교하여 오차 원인을 분석한다.",
        height=85,
    )
    equipment = st.text_area(
        "2. 실험 장비 및 방법",
        value="측정 센서 및 데이터 수집 장치를 통해 시계열 데이터를 확보하고, 비선형 회귀 피팅, FFT 주파수 분석 및 수치 적분 시뮬레이션을 수행하였다.",
        height=85,
    )
    discussion = st.text_area(
        "4. 결과 분석 및 고찰 (오차 원인, 개선 방안 등)",
        placeholder="예: 감쇠비 ζ가 1보다 작아 부족감쇠 진동 거동을 보였으며, 샘플링 간격과 외부 마찰로 인해 이론 고유진동수 대비 소폭의 차이가 발생하였다...",
        height=140,
    )

with col2:
    st.subheader("2. 보고서 미리보기 및 내보내기")

    meta_info = {
        "title": rep_title,
        "course": course,
        "author": author,
        "exp_date": str(exp_date),
    }
    notes_info = {
        "objective": objective,
        "equipment": equipment,
        "discussion": discussion,
    }

    active_analysis = saved_analysis if (saved_analysis and use_linked) else None
    active_stat = saved_stat if (saved_stat and use_stat) else None
    active_prop = saved_prop if (saved_prop and use_prop) else None
    active_fft = saved_fft if (saved_fft and use_fft) else None
    active_ode = saved_ode if (saved_ode and use_ode) else None

    md_text = build_markdown_report(
        meta_info, active_analysis, notes_info, active_stat, active_prop, include_raw_table, active_fft, active_ode
    )
    html_text = build_html_report(
        meta_info, active_analysis, notes_info, active_stat, active_prop, include_raw_table, active_fft, active_ode
    )

    safe_filename = rep_title.strip().replace(" ", "_") or "experiment_report"

    dl1, dl2 = st.columns(2)
    with dl1:
        st.download_button(
            label="📄 HTML 보고서 다운로드 (전체 그래프·표 포함)",
            data=html_text.encode("utf-8"),
            file_name=f"{safe_filename}.html",
            mime="text/html",
            use_container_width=True,
        )
    with dl2:
        st.download_button(
            label="📝 Markdown 보고서 다운로드 (.md)",
            data=md_text.encode("utf-8"),
            file_name=f"{safe_filename}.md",
            mime="text/markdown",
            use_container_width=True,
        )

    tab_html, tab_md = st.tabs(["🌐 HTML 인쇄 미리보기", "📝 Markdown 원문 미리보기"])
    with tab_html:
        components.html(html_text, height=620, scrolling=True)
    with tab_md:
        st.code(md_text, language="markdown")