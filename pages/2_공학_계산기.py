import streamlit as st
import pandas as pd
from utils.calc_utils import (
    UNIT_FACTORS,
    TEMPERATURE_UNITS,
    convert_unit,
    round_sig_figs,
    analyze_repeated_measurements,
    propagate_error,
)

st.set_page_config(page_title="공학 계산기", page_icon="🧮", layout="wide")

st.title("🧮 공학 계산기 & 실험 오차 분석")
st.caption("공학 단위 변환, 유효숫자 반올림, 반복 측정 통계, 간접 측정 오차 전파 계산")
st.divider()

tab1, tab2, tab3, tab4 = st.tabs([
    "🔄 공학 단위 변환기",
    "🔢 유효숫자 반올림",
    "📊 반복 측정 통계 계산기",
    "📐 오차 전파 계산기",
])

# ---------------------------------------------------------
# 탭 1: 공학 단위 변환기
# ---------------------------------------------------------
with tab1:
    st.subheader("공학 단위 변환")
    categories = ["온도 (Temperature)"] + list(UNIT_FACTORS.keys())
    selected_cat = st.selectbox("물리량 카테고리 선택", categories)

    unit_list = TEMPERATURE_UNITS if selected_cat == "온도 (Temperature)" else list(UNIT_FACTORS[selected_cat].keys())

    c1, c2, c3 = st.columns([1.2, 1, 1])
    with c1:
        input_val = st.number_input("변환할 값 입력", value=1.0, format="%.6f")
    with c2:
        from_unit = st.selectbox("현재 단위 (From)", unit_list, index=0)
    with c3:
        default_to_idx = 1 if len(unit_list) > 1 else 0
        to_unit = st.selectbox("목표 단위 (To)", unit_list, index=default_to_idx)

    try:
        converted = convert_unit(input_val, selected_cat, from_unit, to_unit)
        st.success(f"**변환 결과:** `{input_val:g} {from_unit}`  =  **`{converted:.6g} {to_unit}`**")
    except Exception as e:
        st.error(f"변환 중 오류가 발생했습니다: {e}")

# ---------------------------------------------------------
# 탭 2: 유효숫자 반올림
# ---------------------------------------------------------
with tab2:
    st.subheader("유효숫자 반올림 처리기")
    sc1, sc2 = st.columns(2)
    with sc1:
        raw_num = st.number_input("측정값 / 계산값 입력", value=0.0045678, format="%.8f")
    with sc2:
        sig_digits = st.slider("유효숫자 자릿수 선택", min_value=1, max_value=10, value=3)

    try:
        rounded_str = round_sig_figs(raw_num, sig_digits)
        st.info(f"**유효숫자 {sig_digits}자리 결과:** `{rounded_str}`")
    except Exception as e:
        st.error(f"오류: {e}")

# ---------------------------------------------------------
# 탭 3: 반복 측정 통계 계산기
# ---------------------------------------------------------
with tab3:
    st.subheader("반복 측정 데이터 평균 · 표준편차 · 표준오차")

    rc1, rc2 = st.columns([1, 1.3], gap="large")
    with rc1:
        stat_label = st.text_input("측정 항목 이름 (보고서 연동용)", value="중력가속도 측정 (m/s²)")
        theory_ref = st.number_input("이론값 (오차율 비교용, 미사용 시 0)", value=9.80, format="%.4f")
        sig_out = st.number_input("결과 표기 유효숫자 자릿수", min_value=1, max_value=10, value=4)

        default_trials = pd.DataFrame({"측정값": [9.78, 9.83, 9.75, 9.81, 9.84]})
        st.write("**반복 측정 데이터 입력 (`+` 버튼으로 행 추가)**")
        edited_trials = st.data_editor(default_trials, num_rows="dynamic", use_container_width=True)

    with rc2:
        valid_series = pd.to_numeric(edited_trials["측정값"], errors="coerce").dropna()
        if len(valid_series) == 0:
            st.warning("⚠️ 최소 1개 이상의 유효한 측정값을 입력해 주세요.")
        else:
            stats = analyze_repeated_measurements(
                valid_series.tolist(),
                theory_val=theory_ref if theory_ref != 0 else None,
            )

            m1, m2, m3 = st.columns(3)
            m1.metric("표본 평균 (Mean)", round_sig_figs(stats["mean"], sig_out))
            m2.metric("표본 표준편차 (s)", round_sig_figs(stats["std"], sig_out))
            m3.metric("표준오차 (SE)", round_sig_figs(stats["se"], sig_out))

            m4, m5, m6 = st.columns(3)
            m4.metric("측정 횟수 (N)", f"{stats['count']} 회")
            m5.metric("최솟값 ~ 최댓값", f"{stats['min']:.4g} ~ {stats['max']:.4g}")
            if stats["error_rate"] is not None:
                m6.metric("이론값 대비 오차율", f"{stats['error_rate']:.2f} %")
            else:
                m6.metric("이론값 대비 오차율", "미입력")

            summary_str = f"{round_sig_figs(stats['mean'], sig_out)} ± {round_sig_figs(stats['se'], sig_out)}"
            st.info(f"**보고서 표기 권장 형태 (평균 ± 표준오차):** `{summary_str}`")

            # 보고서 빌더 연동용 저장
            st.session_state["latest_stat"] = {
                "label": stat_label,
                "count": stats["count"],
                "mean": round_sig_figs(stats["mean"], sig_out),
                "std": round_sig_figs(stats["std"], sig_out),
                "se": round_sig_figs(stats["se"], sig_out),
                "summary": summary_str,
                "error_rate": stats["error_rate"],
            }

# ---------------------------------------------------------
# 탭 4: 오차 전파 계산기 (SymPy 편미분)
# ---------------------------------------------------------
with tab4:
    st.subheader("간접 측정 오차 전파 계산기 (편미분 불확도)")
    st.caption(r"수식 $f(x_1, x_2, \dots)$에 대해 $\Delta f = \sqrt{\sum (\frac{\partial f}{\partial x_i} \Delta x_i)^2}$ 를 자동 계산합니다.")

    ec1, ec2 = st.columns([1, 1.3], gap="large")
    with ec1:
        prop_expr = st.text_input(
            "간접 측정 수식 입력 (예: 단진자 중력가속도)",
            value="4 * pi^2 * L / T^2",
            help="사용 가능 기호: +, -, *, /, ^, sin, cos, tan, exp, log, sqrt, pi",
        )
        default_vars = pd.DataFrame({
            "변수명": ["L", "T"],
            "측정값": [1.000, 2.010],
            "불확도(±Δ)": [0.005, 0.020],
        })
        st.write("**변수별 측정값 및 불확도 입력**")
        edited_vars = st.data_editor(default_vars, num_rows="dynamic", use_container_width=True)

    with ec2:
        var_dict = {}
        for _, row in edited_vars.iterrows():
            v_name = str(row["변수명"]).strip()
            if v_name and v_name != "None" and pd.notna(row["측정값"]) and pd.notna(row["불확도(±Δ)"]):
                var_dict[v_name] = (float(row["측정값"]), float(row["불확도(±Δ)"]))

        if not var_dict:
            st.warning("⚠️ 변수명, 측정값, 불확도를 최소 1개 이상 입력해 주세요.")
        else:
            try:
                prop_res = propagate_error(prop_expr, var_dict)

                pm1, pm2, pm3 = st.columns(3)
                pm1.metric("계산 결과값 (f)", f"{prop_res['nominal']:.5g}")
                pm2.metric("전파 불확도 (±Δf)", f"± {prop_res['uncertainty']:.4g}")
                rel_txt = f"{prop_res['rel_error_percent']:.2f} %" if prop_res["rel_error_percent"] is not None else "-"
                pm3.metric("상대 불확도 (%)", rel_txt)

                prop_summary = f"{prop_res['nominal']:.5g} ± {prop_res['uncertainty']:.4g}"
                st.success(f"**최종 결과 표기:** `{prop_summary}`")

                st.write("**변수별 편미분 및 오차 기여도 분석**")
                contrib_df = pd.DataFrame(prop_res["contributions"])
                st.dataframe(contrib_df, use_container_width=True, hide_index=True)

                st.session_state["latest_prop"] = {
                    "expr": prop_expr.strip(),
                    "summary": prop_summary,
                    "rel_error": rel_txt,
                }
            except Exception as e:
                st.error(f"수식 또는 변수 처리 중 오류가 발생했습니다: {e}")