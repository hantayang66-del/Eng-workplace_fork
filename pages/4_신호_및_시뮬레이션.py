import numpy as np
import pandas as pd
import streamlit as st
from utils.sim_utils import analyze_fft_signal, simulate_second_order_system
from utils.doc_utils import fig_to_base64

st.set_page_config(page_title="신호 처리 및 ODE 시뮬레이션", page_icon="🌊", layout="wide")

st.title("🌊 신호 처리 (FFT) & 2차 시스템 시뮬레이터")
st.caption("진동·회로 신호의 주파수 스펙트럼(FFT) 추출 및 상미분방정식(ODE) 동적 응답 시뮬레이션")
st.divider()


def load_uploaded_table(uploaded_file, transpose: bool = False) -> pd.DataFrame:
    """
    업로드된 CSV 또는 Excel 파일을 읽고, 필요 시 행/열 전치(Transpose)를 수행합니다.
    """
    is_csv = uploaded_file.name.lower().endswith(".csv")
    if not transpose:
        return pd.read_csv(uploaded_file) if is_csv else pd.read_excel(uploaded_file)

    df_t = (
        pd.read_csv(uploaded_file, index_col=0).T
        if is_csv
        else pd.read_excel(uploaded_file, index_col=0).T
    )
    try:
        pd.to_numeric(df_t.columns)
        uploaded_file.seek(0)
        df_t = (
            pd.read_csv(uploaded_file, header=None).T
            if is_csv
            else pd.read_excel(uploaded_file, header=None).T
        )
        df_t.columns = [f"행_{i + 1}" for i in range(len(df_t.columns))]
    except (ValueError, TypeError):
        df_t.columns = [str(c) for c in df_t.columns]

    return df_t.reset_index(drop=True)


tab_fft, tab_ode = st.tabs(["📡 FFT 주파수 스펙트럼 분석기", "⚙️ 2차 시스템(진동계 · RLC) ODE 시뮬레이터"])

# =========================================================
# 탭 1: FFT 주파수 스펙트럼 분석기
# =========================================================
with tab_fft:
    f_col1, f_col2 = st.columns([1, 1.35], gap="large")

    with f_col1:
        st.subheader("1. 신호 데이터 소스 설정")
        fft_mode = st.radio(
            "신호 입력 방식",
            ["합성 테스트 신호 생성", "CSV / Excel 측정 파일 업로드"],
            horizontal=True,
        )

        t_arr, y_arr = None, None
        fft_title = "신호 파형 및 주파수 스펙트럼"

        if fft_mode == "합성 테스트 신호 생성":
            fft_title = st.text_input("분석 제목", value="복합 진동 신호 주파수 분석")
            fs_gen = st.number_input("샘플링 주파수 Fs (Hz)", min_value=50.0, max_value=10000.0, value=500.0, step=50.0)
            dur = st.slider("측정 시간 (초)", min_value=0.5, max_value=5.0, value=2.0, step=0.5)

            sc1, sc2 = st.columns(2)
            f1 = sc1.number_input("성분 1 주파수 (Hz)", min_value=1.0, max_value=200.0, value=15.0)
            a1 = sc2.number_input("성분 1 진폭", min_value=0.1, max_value=50.0, value=3.0)

            sc3, sc4 = st.columns(2)
            f2 = sc3.number_input("성분 2 주파수 (Hz)", min_value=0.0, max_value=200.0, value=60.0)
            a2 = sc4.number_input("성분 2 진폭", min_value=0.0, max_value=50.0, value=1.2)

            noise_lvl = st.slider("백색 잡음(Noise) 세기", min_value=0.0, max_value=2.0, value=0.3, step=0.1)

            rng = np.random.default_rng(42)
            t_arr = np.arange(0, dur, 1.0 / fs_gen)
            y_arr = (
                a1 * np.sin(2 * np.pi * f1 * t_arr)
                + a2 * np.sin(2 * np.pi * f2 * t_arr)
                + noise_lvl * rng.standard_normal(len(t_arr))
            )
        else:
            up_fft = st.file_uploader("시계열 신호 파일 (.csv, .xlsx)", type=["csv", "xlsx", "xls"])
            fft_transpose = st.checkbox("행/열 뒤집기 (가로형 오실로스코프 데이터 전치)", value=False, key="fft_transpose")
            if up_fft is not None:
                try:
                    rdf = load_uploaded_table(up_fft, transpose=fft_transpose)
                    if len(rdf.columns) < 2:
                        st.error("⚠️ 시간(t) 열과 신호(y) 열이 모두 포함되어야 합니다.")
                    else:
                        cx, cy = st.columns(2)
                        t_col = cx.selectbox("시간(t) 열 선택", rdf.columns, index=0)
                        y_col = cy.selectbox("신호(y) 열 선택", rdf.columns, index=1)
                        clean = pd.DataFrame({
                            "t": pd.to_numeric(rdf[t_col], errors="coerce"),
                            "y": pd.to_numeric(rdf[y_col], errors="coerce"),
                        }).dropna()
                        t_arr = clean["t"].values
                        y_arr = clean["y"].values
                        fft_title = f"{up_fft.name} 스펙트럼 분석"
                except Exception as e:
                    st.error(f"파일을 읽는 중 오류가 발생했습니다: {e}")

    with f_col2:
        st.subheader("2. 시간 파형 & FFT 스펙트럼 결과")
        if t_arr is None or len(t_arr) < 8:
            st.info("👈 왼쪽에서 테스트 신호를 설정하거나 시간-신호 CSV/Excel 파일을 업로드하세요.")
        else:
            try:
                fft_res = analyze_fft_signal(t_arr, y_arr, title=fft_title)

                m1, m2, m3 = st.columns(3)
                m1.metric("샘플링 주파수 (Fs)", f"{fft_res['fs']:.1f} Hz")
                m2.metric("나이퀴스트 한계", f"{fft_res['nyquist']:.1f} Hz")
                top_freq = f"{fft_res['peaks'][0]['주파수 (Hz)']} Hz" if fft_res["peaks"] else "-"
                m3.metric("제1 지배 주파수", top_freq)

                st.pyplot(fft_res["fig"])

                if fft_res["peaks"]:
                    st.write("**검출된 주요 주파수 성분 (상위 피크)**")
                    st.dataframe(pd.DataFrame(fft_res["peaks"]), use_container_width=True, hide_index=True)

                st.session_state["latest_fft"] = {
                    "title": fft_title,
                    "fs": round(fft_res["fs"], 2),
                    "nyquist": round(fft_res["nyquist"], 2),
                    "top_freq": top_freq,
                    "peaks": fft_res["peaks"],
                    "fig_b64": fig_to_base64(fft_res["fig"]),
                }
            except Exception as e:
                st.error(f"FFT 분석 중 오류가 발생했습니다: {e}")

# =========================================================
# 탭 2: 2차 시스템 (진동계 / 직렬 RLC) ODE 시뮬레이터
# =========================================================
with tab_ode:
    o_col1, o_col2 = st.columns([1, 1.35], gap="large")

    with o_col1:
        st.subheader("1. 시스템 모델 및 물리 파라미터")
        sys_choice = st.radio(
            "해석 대상 시스템 선택",
            ["기계 진동계 (Mass-Spring-Damper)", "전기 회로 (직렬 RLC 회로)"],
            horizontal=True,
        )

        if sys_choice.startswith("기계"):
            st.latex(r"m\ddot{x} + c\dot{x} + kx = F_{\text{ext}}")
            p1 = st.number_input("질량 m (kg)", min_value=0.01, value=1.0, step=0.1)
            p2 = st.number_input("감쇠 계수 c (N·s/m)", min_value=0.0, value=0.8, step=0.1)
            p3 = st.number_input("스프링 상수 k (N/m)", min_value=0.1, value=16.0, step=1.0)
            f_in = st.number_input("외력 F_ext (N, 스텝 입력)", value=0.0, step=1.0)
            init_x = st.number_input("초기 변위 x(0) (m)", value=1.0, step=0.1)
            init_v = st.number_input("초기 속도 v(0) (m/s)", value=0.0, step=0.1)
            m_val, c_val, k_val, f_val, s_code = p1, p2, p3, f_in, "mech"
            param_summary = f"m={p1} kg, c={p2} N·s/m, k={p3} N/m, F_ext={f_in} N"
        else:
            st.latex(r"L\ddot{q} + R\dot{q} + \frac{1}{C}q = V_{\text{in}}")
            ind_l = st.number_input("인덕턴스 L (H)", min_value=0.001, value=0.5, step=0.1)
            res_r = st.number_input("저항 R (Ω)", min_value=0.0, value=2.0, step=0.5)
            cap_c = st.number_input("커패시턴스 C (F)", min_value=0.0001, value=0.05, format="%.4f")
            v_in = st.number_input("인가 전압 V_in (V)", value=5.0, step=1.0)
            init_q = st.number_input("초기 전하량 q(0) (C)", value=0.0, step=0.01)
            init_i = st.number_input("초기 전류 i(0) (A)", value=0.0, step=0.1)
            m_val, c_val, k_val, f_val, init_x, init_v, s_code = ind_l, res_r, 1.0 / cap_c, v_in, init_q, init_i, "elec"
            param_summary = f"L={ind_l} H, R={res_r} Ω, C={cap_c} F, V_in={v_in} V"

        t_sim = st.slider("시뮬레이션 시간 (초)", min_value=1.0, max_value=20.0, value=6.0, step=0.5)

    with o_col2:
        st.subheader("2. 고유 특성 및 동적 응답 결과")
        try:
            ode_res = simulate_second_order_system(
                m=m_val,
                c=c_val,
                k=k_val,
                x0=init_x,
                v0=init_v,
                f_ext=f_val,
                t_max=t_sim,
                sys_type=s_code,
            )

            om1, om2, om3 = st.columns(3)
            om1.metric("고유각진동수 (ω_n)", f"{ode_res['wn']:.3f} rad/s")
            om2.metric("고유진동수 (f_n)", f"{ode_res['fn']:.3f} Hz")
            om3.metric("감쇠비 (ζ)", f"{ode_res['zeta']:.4f}")

            st.info(f"**시스템 감쇠 상태 판정:** `{ode_res['regime']}`")
            st.pyplot(ode_res["fig"])

            st.session_state["latest_ode"] = {
                "sys_name": sys_choice,
                "params": param_summary,
                "wn": round(ode_res["wn"], 4),
                "fn": round(ode_res["fn"], 4),
                "zeta": round(ode_res["zeta"], 4),
                "regime": ode_res["regime"],
                "fig_b64": fig_to_base64(ode_res["fig"]),
            }

            sim_df = pd.DataFrame({
                "시간_t": ode_res["t"],
                "상태1_변위_또는_전하": ode_res["x"],
                "상태2_속도_또는_전류": ode_res["v"],
            })
            st.download_button(
                label="📥 시뮬레이션 결과 데이터 CSV 다운로드",
                data=sim_df.to_csv(index=False).encode("utf-8-sig"),
                file_name="ode_simulation_result.csv",
                mime="text/csv",
            )
        except Exception as e:
            st.error(f"시뮬레이션 계산 중 오류가 발생했습니다: {e}")