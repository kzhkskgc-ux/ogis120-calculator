"""
OGIS₁₂₀ Calculator
Oral Glucose Insulin Sensitivity index (2-h OGTT version)

Based on: Mari A et al. Diabetes Care 24:539-548, 2001
Formula: Eq. 8 (2-h OGTT), Table 2 (common units)

Parameters (common units: mg/dl glucose, μU/ml insulin, g/m² oral dose):
  p1=650, p2=325, p3=81300, p4=132, p5=652e-6, p6=173
  V=10000 ml/m², G_CLAMP=90 mg/dl
"""

import streamlit as st
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator
import pandas as pd

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="OGIS₁₂₀ Calculator",
    page_icon="🧮",
    layout="centered",
)

# ── Constants (Table 2, 2-h OGTT, common units) ───────────────────────────────
P1      = 650
P2      = 325
P3      = 81_300
P4      = 132
P5      = 652e-6
P6      = 173
V       = 10_000   # ml/m²
G_CLAMP = 90.0     # mg/dl

# Reference values: Mari et al. 2001, Table 3 (OGIS₁₈₀)
REFS = {
    "Lean（正常・痩せ型）":      {"mean": 440, "sem": 16, "color": "#2e7d32", "n": 15},
    "Obese（肥満・正常耐糖能）": {"mean": 362, "sem": 11, "color": "#1565c0", "n": 38},
    "IGT（耐糖能異常）":         {"mean": 302, "sem": 17, "color": "#e65100", "n": 13},
    "T2DM（2型糖尿病）":         {"mean": 239, "sem": 7,  "color": "#b71c1c", "n": 38},
}

# Input templates (representative OGTT profiles for each group)
TEMPLATES = {
    "― テンプレートを選択 ―": None,
    "Lean（正常・痩せ型）":      {"height": 170.0, "weight": 62.0, "dose": 75.0,
                                   "G0": 88.0,  "G90": 128.0, "G120": 105.0,
                                   "I0": 5.0,  "I90": 55.0,  "I120": 42.0},
    "Obese（肥満・正常耐糖能）": {"height": 168.0, "weight": 92.0, "dose": 75.0,
                                   "G0": 97.0,  "G90": 155.0, "G120": 130.0,
                                   "I0": 15.0, "I90": 95.0,  "I120": 80.0},
    "IGT（耐糖能異常）":         {"height": 165.0, "weight": 85.0, "dose": 75.0,
                                   "G0": 100.0, "G90": 178.0, "G120": 165.0,
                                   "I0": 18.0, "I90": 85.0,  "I120": 78.0},
    "T2DM（2型糖尿病）":         {"height": 163.0, "weight": 78.0, "dose": 75.0,
                                   "G0": 190.0, "G90": 290.0, "G120": 280.0,
                                   "I0": 20.0, "I90": 65.0,  "I120": 70.0},
}


# ── Helper functions ──────────────────────────────────────────────────────────
def calc_bsa(height_cm: float, weight_kg: float) -> float:
    """Gehan & George (1970) formula."""
    return 0.02350 * (height_cm ** 0.42246) * (weight_kg ** 0.51456)


def calc_ogis120(
    G0: float, G90: float, G120: float,
    I0: float, I90: float,
    dose_g: float, bsa: float,
) -> tuple[float, float, float]:
    """
    Returns (ClOGTT, OGIS120=ClEU, DO).

    Eq. 8, 2-h OGTT version (Mari et al. 2001):
      G(180)→G(120), G(120)→G(90), I(120)→I(90)
      dG/dt time interval: 30 min (not 60 min)
    """
    DO        = dose_g / bsa
    dG_dt     = (G120 - G90) / 30.0
    delta_I   = I90 - I0 + P2
    numerator = P1 * DO - V * dG_dt
    ClOGTT    = P4 * (numerator / G90 + P3 / G0) / delta_I

    B    = (P5 * (G90 - G_CLAMP) + 1.0) * ClOGTT
    disc = B**2 + 4.0 * P5 * P6 * (G90 - G_CLAMP) * ClOGTT
    ClEU = (B + np.sqrt(max(disc, 0.0))) / 2.0

    return ClOGTT, ClEU, DO


def interpret(ogis: float) -> tuple[str, str, str]:
    """Return (label, color, description)."""
    if ogis >= 400:
        return ("正常域（Lean群相当）", "#2e7d32",
                "インスリン感受性は良好です（Lean群平均 440 ± 16 ml·min⁻¹·m⁻²）。")
    elif ogis >= 330:
        return ("肥満正常群相当（Obese）", "#1565c0",
                "耐糖能は正常でもインスリン感受性の軽度低下が示唆されます（Obese群平均 362 ± 11）。")
    elif ogis >= 270:
        return ("IGT群相当", "#e65100",
                "インスリン抵抗性の進行が示唆されます（IGT群平均 302 ± 17）。精査・生活習慣介入の検討を推奨します。")
    else:
        return ("2型糖尿病群相当", "#b71c1c",
                "著明なインスリン抵抗性が示唆されます（T2DM群平均 239 ± 7）。")


def plot_reference(ogis_val: float | None = None) -> plt.Figure:
    """Horizontal bar chart of reference OGIS values with ±SEM×2 whiskers."""
    fig, ax = plt.subplots(figsize=(7, 2.8))
    fig.patch.set_facecolor("none")
    ax.set_facecolor("#f8f8f5")

    groups = list(REFS.keys())
    means  = [REFS[g]["mean"] for g in groups]
    sems   = [REFS[g]["sem"]  for g in groups]
    colors = [REFS[g]["color"] for g in groups]

    for i, (m, s, c) in enumerate(zip(means, sems, colors)):
        ax.barh(i, m, color=c, alpha=0.18, height=0.55)
        ax.barh(i, m, color=c, alpha=0.0, height=0.55,
                xerr=s * 2, error_kw=dict(ecolor=c, capsize=5, elinewidth=1.5, capthick=1.5))
        ax.text(m + s * 2 + 6, i, f"{m} ±{s}", va="center",
                fontsize=8.5, color=c, fontweight="bold")

    if ogis_val is not None:
        ax.axvline(ogis_val, color="#c62828", lw=2, ls="--", zorder=5,
                   label=f"今回の値: {ogis_val:.1f}")
        ax.legend(fontsize=8.5, framealpha=0.9, loc="lower right")

    ax.set_yticks(range(len(groups)))
    ax.set_yticklabels(groups, fontsize=9)
    ax.set_xlabel("OGIS  (ml·min⁻¹·m⁻²)", fontsize=9)
    ax.set_xlim(0, 560)
    ax.xaxis.set_minor_locator(MultipleLocator(50))
    ax.grid(axis="x", which="major", color="#ddd", lw=0.8)
    ax.grid(axis="x", which="minor", color="#eee", lw=0.4)
    ax.spines[["top", "right"]].set_visible(False)
    ax.invert_yaxis()
    fig.tight_layout(pad=0.8)
    return fig


# ── Session state initialisation ──────────────────────────────────────────────
defaults = {"height": 165.0, "weight": 65.0, "dose": 75.0,
            "G0": 95.0, "G90": 160.0, "G120": 140.0,
            "I0": 8.0, "I90": 60.0, "I120": 50.0}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


# ── Header ────────────────────────────────────────────────────────────────────
st.markdown(
    """
    <div style="background:#1a3a6a; padding:18px 24px 14px; border-radius:10px; margin-bottom:6px">
      <div style="color:#90b4e8; font-size:0.78rem; font-weight:600;
                  letter-spacing:.08em; margin-bottom:4px">
        神戸大学臨床糖尿病グループ
      </div>
      <div style="color:#ffffff; font-size:1.55rem; font-weight:700;
                  letter-spacing:-0.01em; line-height:1.2">
        OGIS₁₂₀ Calculator
      </div>
      <div style="color:#a8c4e8; font-size:0.82rem; margin-top:5px">
        Oral Glucose Insulin Sensitivity index — 2-h OGTT version
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)
st.caption(
    "Mari A et al. *Diabetes Care* 2001; **24**: 539–548.  "
    "Eq. 8（2-h OGTT版）、パラメータは Table 2（common units）を使用。"
)

st.markdown("---")

# ── Reference table (always visible) ─────────────────────────────────────────
st.markdown("### 参考値：インスリン感受性の目安")

ref_df = pd.DataFrame([
    {"群": g,
     "OGIS₁₈₀ mean": v["mean"],
     "± SEM": v["sem"],
     "n": v["n"],
     "単位": "ml·min⁻¹·m⁻²"}
    for g, v in REFS.items()
])
st.dataframe(ref_df, use_container_width=True, hide_index=True)

st.caption(
    "**出典：** Mari A, Pacini G, Murphy E, Ludvik B, Nolan JJ. "
    "A model-based method for assessing insulin sensitivity from the oral glucose tolerance test. "
    "*Diabetes Care* 2001; **24**: 539–548. Table 3.  \n"
    "※ 参考値は OGIS₁₈₀（3時間法）由来。OGIS₁₂₀ と OGIS₁₈₀ の相関は R=0.92 (P<0.0001)。"
)

st.markdown(
    """
    <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px;
                margin-top:10px; margin-bottom:4px">
      <div style="background:#e8f5e9; border-left:4px solid #2e7d32;
                  padding:8px 12px; border-radius:4px">
        <b style="color:#2e7d32">≥ 400</b>
        <span style="color:#2e7d32; font-size:0.88rem"> — 正常域（Lean群相当）</span>
      </div>
      <div style="background:#e3f0fb; border-left:4px solid #1565c0;
                  padding:8px 12px; border-radius:4px">
        <b style="color:#1565c0">330–399</b>
        <span style="color:#1565c0; font-size:0.88rem"> — 肥満正常群相当（Obese）</span>
      </div>
      <div style="background:#fff3e0; border-left:4px solid #e65100;
                  padding:8px 12px; border-radius:4px">
        <b style="color:#e65100">270–329</b>
        <span style="color:#e65100; font-size:0.88rem"> — IGT群相当</span>
      </div>
      <div style="background:#fce8e8; border-left:4px solid #b71c1c;
                  padding:8px 12px; border-radius:4px">
        <b style="color:#b71c1c">＜ 270</b>
        <span style="color:#b71c1c; font-size:0.88rem"> — 2型糖尿病群相当</span>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown("---")

# ── Template selector ─────────────────────────────────────────────────────────
st.markdown("### 入力")

template_key = st.selectbox(
    "サンプルデータを読み込む（テンプレート）",
    options=list(TEMPLATES.keys()),
    index=0,
)
if TEMPLATES[template_key] is not None:
    for k, v in TEMPLATES[template_key].items():
        st.session_state[k] = v
    st.info(f"「{template_key}」の代表的な OGTT データを読み込みました。値は自由に編集できます。")

# ── Physical info ─────────────────────────────────────────────────────────────
with st.expander("▶ 身体情報", expanded=True):
    c1, c2, c3 = st.columns(3)
    height = c1.number_input("身長 (cm)", min_value=100.0, max_value=220.0,
                              step=0.1, key="height")
    weight = c2.number_input("体重 (kg)", min_value=20.0, max_value=200.0,
                              step=0.1, key="weight")
    dose   = c3.number_input("OGTT 負荷量 (g)", min_value=50.0, max_value=100.0,
                              step=1.0, key="dose")
    bsa = calc_bsa(height, weight)
    bmi = weight / (height / 100) ** 2
    m1, m2 = st.columns(2)
    m1.metric("体表面積 BSA (m²)", f"{bsa:.3f}", help="Gehan & George 1970")
    m2.metric("BMI (kg/m²)", f"{bmi:.1f}")

# ── OGTT values ───────────────────────────────────────────────────────────────
st.markdown("**OGTT 測定値**")

_, th0, th90, th120 = st.columns([2, 1, 1, 1])
th0.markdown("<div style='text-align:center;font-size:0.85rem;font-weight:600;color:#555'>0 min</div>",   unsafe_allow_html=True)
th90.markdown("<div style='text-align:center;font-size:0.85rem;font-weight:600;color:#555'>90 min</div>",  unsafe_allow_html=True)
th120.markdown("<div style='text-align:center;font-size:0.85rem;font-weight:600;color:#555'>120 min</div>", unsafe_allow_html=True)

gl, g0c, g90c, g120c = st.columns([2, 1, 1, 1])
gl.markdown("<div style='padding-top:8px;font-size:0.9rem;color:#444'>🩸 血糖 (mg/dl)</div>",   unsafe_allow_html=True)
G0   = g0c.number_input("G0",   label_visibility="collapsed", min_value=50.0, max_value=500.0, step=0.1, key="G0")
G90  = g90c.number_input("G90",  label_visibility="collapsed", min_value=50.0, max_value=600.0, step=0.1, key="G90")
G120 = g120c.number_input("G120", label_visibility="collapsed", min_value=50.0, max_value=600.0, step=0.1, key="G120")

il, i0c, i90c, i120c = st.columns([2, 1, 1, 1])
il.markdown("<div style='padding-top:8px;font-size:0.9rem;color:#444'>💉 IRI (μU/ml)</div>", unsafe_allow_html=True)
I0   = i0c.number_input("I0",         label_visibility="collapsed", min_value=0.0, max_value=300.0, step=0.1, key="I0")
I90  = i90c.number_input("I90",        label_visibility="collapsed", min_value=0.0, max_value=600.0, step=0.1, key="I90")
I120 = i120c.number_input("I120 (参考)", label_visibility="collapsed", min_value=0.0, max_value=600.0, step=0.1, key="I120")

st.caption("計算にはG(0), G(90), G(120), I(0), I(90)を使用します。I(120)は参考入力欄です。")

# ── Calculate ─────────────────────────────────────────────────────────────────
if st.button("OGIS₁₂₀ を計算する", type="primary", use_container_width=True):

    if I90 - I0 + P2 <= 0:
        st.error("ΔI（I(90) − I(0) + p2）が非正になります。入力値を確認してください。")
    else:
        ClOGTT, ClEU, DO = calc_ogis120(G0, G90, G120, I0, I90, dose, bsa)
        label, color, desc = interpret(ClEU)

        st.markdown("---")
        st.markdown("### 結果")

        r1, r2, r3 = st.columns(3)
        r1.metric("ClOGTT（補正前）", f"{ClOGTT:.1f}",
                  help="血糖補正前のOGTT由来グルコースクリアランス (ml·min⁻¹·m⁻²)")
        r2.metric("OGIS₁₂₀",         f"{ClEU:.1f}",
                  help="ml·min⁻¹·m⁻²")
        r3.metric("DO (g/m²)",        f"{DO:.1f}",
                  help="OGTT負荷量 ÷ BSA")

        st.markdown(
            f"<div style='background:{color}18; border-left:4px solid {color}; "
            f"padding:12px 16px; border-radius:6px; font-size:1rem; "
            f"color:{color}; font-weight:600; margin-top:8px'>"
            f"判定：{label}<br>"
            f"<span style='font-size:0.85rem; font-weight:400'>{desc}</span>"
            f"</div>",
            unsafe_allow_html=True,
        )

        st.markdown("---")
        st.markdown("### 参考値との比較")
        st.caption("バー = mean、ひげ = ±SEM×2。破線（赤）= 今回の値。")
        fig = plot_reference(ClEU)
        st.pyplot(fig, use_container_width=True)

# ── Formula details ───────────────────────────────────────────────────────────
st.markdown("---")
with st.expander("計算式の詳細（Eq. 8, 2-h OGTT版）", expanded=False):
    st.markdown("""
**パラメータ（common units: mg/dl, μU/ml, g/m²）**

| 記号 | 値 | 記号 | 値 |
|------|----|------|----|
| p1   | 650 | p4   | 132 |
| p2   | 325 | p5   | 6.52 × 10⁻⁴ |
| p3   | 81,300 | p6 | 173 |
| V    | 10,000 ml/m² | G_CLAMP | 90 mg/dl |

**計算手順**

```
BSA      = 0.02350 × height^0.42246 × weight^0.51456   (Gehan & George 1970)
DO       = dose_g / BSA                                  (g/m²)

ΔI       = I(90) − I(0) + p2
num      = p1·DO − V·[G(120) − G(90)] / 30
ClOGTT   = p4 · (num / G(90)  +  p3 / G(0)) / ΔI

B        = [p5·(G(90) − 90) + 1] · ClOGTT
D        = B² + 4·p5·p6·(G(90) − 90)·ClOGTT
OGIS₁₂₀  = ClEU = (B + √D) / 2
```

> **3時間法（OGIS₁₈₀）との違い：** G(180)→G(120)、G(120)→G(90)、I(120)→I(90)、
> dG/dt の時間間隔 60→30 min、パラメータも別セット（p1=289, p2=270 など）を使用。
""")

st.markdown("---")
st.caption(
    "神戸大学臨床糖尿病グループ  |  "
    "Mari A, Pacini G, Murphy E, Ludvik B, Nolan JJ. "
    "A model-based method for assessing insulin sensitivity from the oral glucose tolerance test. "
    "*Diabetes Care* 2001; **24**: 539–548."
)
