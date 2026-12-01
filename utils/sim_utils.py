import numpy as np
import matplotlib.pyplot as plt
from scipy.fft import rfft, rfftfreq
from scipy.integrate import solve_ivp
from scipy.signal import find_peaks
import platform

system_name = platform.system()
if system_name == "Windows":
    plt.rc("font", family="Malgun Gothic")
elif system_name == "Darwin":
    plt.rc("font", family="AppleGothic")
else:  # Linux (Streamlit Community Cloud 등)
    plt.rc("font", family="NanumGothic")
plt.rcParams["axes.unicode_minus"] = False


def analyze_fft_signal(time_arr, signal_arr, title="신호 파형 및 주파수 스펙트럼 (FFT)", top_k=3):
    """
    시간 영역 신호(time_arr, signal_arr)를 입력받아
    1) 시간 영역 파형 그래프
    2) 단측 진폭 스펙트럼(FFT) 그래프
    3) 상위 주요 주파수(피크) 목록
    을 반환합니다.
    """
    t = np.array(time_arr, dtype=float)
    y = np.array(signal_arr, dtype=float)

    if len(t) < 8:
        raise ValueError("FFT 분석을 위해서는 최소 8개 이상의 샘플 데이터가 필요합니다.")

    dt_arr = np.diff(t)
    dt = float(np.mean(dt_arr))
    if dt <= 0:
        raise ValueError("시간(t) 데이터는 오름차순으로 증가해야 합니다.")

    fs = 1.0 / dt  # 샘플링 주파수 (Hz)
    n = len(y)

    # DC 성분(평균값) 제거 후 단측 FFT 계산
    y_ac = y - np.mean(y)
    yf = rfft(y_ac)
    xf = rfftfreq(n, d=dt)
    amp = (2.0 / n) * np.abs(yf)

    # 주요 주파수 피크 검출
    peaks, _ = find_peaks(amp, height=np.max(amp) * 0.05 if np.max(amp) > 0 else 0)
    sorted_peaks = sorted(peaks, key=lambda idx: amp[idx], reverse=True)[:top_k]

    peak_list = [
        {
            "순위": rank + 1,
            "주파수 (Hz)": round(float(xf[p]), 3),
            "진폭 (Amplitude)": round(float(amp[p]), 4),
            "주기 (s)": round(1.0 / float(xf[p]), 5) if xf[p] > 0 else None,
        }
        for rank, p in enumerate(sorted_peaks)
    ]

    # 2단 서브플롯 시각화 (상단: 시간 파형, 하단: 주파수 스펙트럼)
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8.5, 6.2), dpi=120)
    plt.subplots_adjust(hspace=0.38)

    ax1.plot(t, y, color="#1f77b4", linewidth=1.3)
    ax1.set_title(f"{title} — 시간 영역 파형 (Time Domain)", fontsize=12, fontweight="bold")
    ax1.set_xlabel("시간 t (s)")
    ax1.set_ylabel("신호 진폭")
    ax1.grid(True, linestyle=":", alpha=0.7)

    ax2.plot(xf, amp, color="#d62728", linewidth=1.5)
    for p in sorted_peaks:
        ax2.scatter([xf[p]], [amp[p]], color="#111", zorder=5, s=35)
        ax2.annotate(
            f"{xf[p]:.1f} Hz",
            xy=(xf[p], amp[p]),
            xytext=(5, 5),
            textcoords="offset points",
            fontsize=9,
            fontweight="bold",
        )

    ax2.set_title("주파수 스펙트럼 (Single-Sided Amplitude Spectrum)", fontsize=12, fontweight="bold")
    ax2.set_xlabel("주파수 f (Hz)")
    ax2.set_ylabel("진폭 |Y(f)|")
    ax2.set_xlim(0, fs / 2.0)
    ax2.grid(True, linestyle=":", alpha=0.7)

    return {
        "fs": fs,
        "nyquist": fs / 2.0,
        "peaks": peak_list,
        "fig": fig,
    }


def simulate_second_order_system(
    m: float,
    c: float,
    k: float,
    x0: float,
    v0: float,
    f_ext: float,
    t_max: float,
    sys_type: str = "mech",
):
    """
    2차 선형 상미분방정식(ODE) 수치해석 시뮬레이터:
    - 기계 진동계: m*x'' + c*x' + k*x = F_ext
    - 직렬 RLC 회로: L*q'' + R*q' + (1/C)*q = V_ext (전류 i = q')
    """
    if m <= 0 or k <= 0:
        raise ValueError("질량/인덕턴스 및 강성/역용량은 0보다 커야 합니다.")

    wn = float(np.sqrt(k / m))              # 고유각진동수 (rad/s)
    fn = float(wn / (2.0 * np.pi))          # 고유진동수 (Hz)
    zeta = float(c / (2.0 * np.sqrt(m * k)))  # 감쇠비

    if zeta < 1.0 - 1e-6:
        damping_regime = "부족감쇠 (Underdamped, 진동 감쇠)"
    elif abs(zeta - 1.0) <= 1e-6:
        damping_regime = "임계감쇠 (Critically Damped)"
    else:
        damping_regime = "과감쇠 (Overdamped, 비진동 감쇠)"

    def ode_rhs(t, state):
        x, v = state
        dxdt = v
        dvdt = (f_ext - c * v - k * x) / m
        return [dxdt, dvdt]

    t_eval = np.linspace(0.0, t_max, 600)
    sol = solve_ivp(ode_rhs, (0.0, t_max), [x0, v0], t_eval=t_eval, method="RK45")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.2, 4.2), dpi=120)
    plt.subplots_adjust(wspace=0.28)

    y1_label = "변위 x(t) (m)" if sys_type == "mech" else "전하량 q(t) (C)"
    y2_label = "속도 v(t) (m/s)" if sys_type == "mech" else "전류 i(t) (A)"

    ax1.plot(sol.t, sol.y[0], color="#1f77b4", linewidth=2, label=y1_label)
    ax1.plot(sol.t, sol.y[1], color="#ff7f0e", linestyle="--", linewidth=1.6, label=y2_label)
    ax1.set_title("시간 응답 곡선 (Time Response)", fontsize=11.5, fontweight="bold")
    ax1.set_xlabel("시간 t (s)")
    ax1.grid(True, linestyle=":", alpha=0.7)
    ax1.legend()

    # 위상 평면 (Phase Portrait)
    ax2.plot(sol.y[0], sol.y[1], color="#2ca02c", linewidth=1.8)
    ax2.scatter([x0], [v0], color="#d62728", s=45, zorder=5, label="초기 상태 (t=0)")
    ax2.set_title("위상 평면 궤적 (Phase Portrait)", fontsize=11.5, fontweight="bold")
    ax2.set_xlabel(y1_label)
    ax2.set_ylabel(y2_label)
    ax2.grid(True, linestyle=":", alpha=0.7)
    ax2.legend()

    return {
        "wn": wn,
        "fn": fn,
        "zeta": zeta,
        "regime": damping_regime,
        "t": sol.t,
        "x": sol.y[0],
        "v": sol.y[1],
        "fig": fig,
    }