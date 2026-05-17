# OGIS₁₂₀ Calculator

2時間OGTTからインスリン感受性指標 OGIS₁₂₀ を算出する Streamlit アプリです。

## 概要

**OGIS（Oral Glucose Insulin Sensitivity）** は、OGTTの血糖・インスリン値から高インスリン正常血糖クランプのグルコースクリアランスを予測するモデルベースの指標です。

> Mari A, Pacini G, Murphy E, Ludvik B, Nolan JJ.  
> A model-based method for assessing insulin sensitivity from the oral glucose tolerance test.  
> *Diabetes Care* 2001; **24**: 539–548.

本アプリは **2時間法（OGIS₁₂₀）** を実装しています。必要な測定値は以下の6点のみです：

| 時点 | 血糖 | IRI |
|------|------|-----|
| 0 min | G(0) | I(0) |
| 90 min | G(90) | I(90) |
| 120 min | G(120) | — |

## インストール・起動方法

```bash
git clone https://github.com/<your-username>/ogis120-calculator.git
cd ogis120-calculator
pip install -r requirements.txt
streamlit run app.py
```

ブラウザで `http://localhost:8501` が自動的に開きます。

## 計算式（Eq. 8, 2-h OGTT版）

パラメータ（common units: mg/dl, μU/ml, g/m²）

| p1 | p2 | p3 | p4 | p5 | p6 | V | G_CLAMP |
|----|----|----|----|----|----|----|---------|
| 650 | 325 | 81,300 | 132 | 6.52×10⁻⁴ | 173 | 10,000 ml/m² | 90 mg/dl |

```
BSA     = 0.02350 × height^0.42246 × weight^0.51456   (Gehan & George 1970)
DO      = dose_g / BSA

ΔI      = I(90) − I(0) + p2
num     = p1·DO − V·[G(120)−G(90)] / 30
ClOGTT  = p4 · (num / G(90) + p3 / G(0)) / ΔI

B       = [p5·(G(90) − 90) + 1] · ClOGTT
D       = B² + 4·p5·p6·(G(90) − 90)·ClOGTT
OGIS₁₂₀ = (B + √D) / 2
```

## 参考値（Mari et al. 2001, Table 3）

| 群 | OGIS mean ± SEM (ml·min⁻¹·m⁻²) |
|----|----------------------------------|
| Lean（正常・痩せ型） | 440 ± 16 |
| Obese（肥満・正常耐糖能） | 362 ± 11 |
| IGT（耐糖能異常） | 302 ± 17 |
| T2DM（2型糖尿病） | 239 ± 7 |

※ 参考値はOGIS₁₈₀由来。OGIS₁₂₀はわずかに相関が低い (R=0.73 vs 0.77)。

## ファイル構成

```
ogis120-calculator/
├── app.py            # Streamlit アプリ本体
├── requirements.txt  # 依存ライブラリ
└── README.md         # 本ファイル
```

## ライセンス

MIT License
