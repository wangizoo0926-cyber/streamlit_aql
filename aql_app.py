import streamlit as st
import pandas as pd

st.set_page_config(page_title="AQL抽樣系統", layout="wide")

st.title("📊 AQL抽樣計算系統")

# ===== 直接讀取本機Excel =====
file = "AQL試算表.xlsm"

material_df = pd.read_excel(file, sheet_name="物料種類表")
size_df = pd.read_excel(file, sheet_name="Sample size ode letter")
plan_df = pd.read_excel(file, sheet_name="Sampling plans for inspection")

# ===== 整理 =====
material_df["物料種類"] = material_df["物料種類"].astype(str).str.strip()

size_df.columns = ["Min", "Max", "Code"]
size_df["Min"] = pd.to_numeric(size_df["Min"], errors='coerce')
size_df["Max"] = pd.to_numeric(size_df["Max"], errors='coerce')

plan_df.columns = [
    "Code", "Level", "AQL",
    "Sample", "Ac", "Re",
    "Sample2", "Ac2", "Re2"
]

# ===== UI =====
col1, col2, col3 = st.columns(3)

with col1:
    material = st.selectbox("物料種類", sorted(material_df["物料種類"].dropna().unique()))

with col2:
    lot = st.number_input("Lot size", min_value=1, value=10)

with col3:
    level = st.selectbox("檢驗等級", ["Normal Inspection Level", "Reduce Inspection Level"])

# ===== 計算 =====
if st.button("🚀 計算"):

    material_info = material_df[
        material_df["物料種類"] == material
    ][["缺失程度", "缺失描述", "AQL"]].reset_index(drop=True)

    sample_match = size_df[
        (size_df["Min"] <= lot) &
        (size_df["Max"] >= lot)
    ]

    if sample_match.empty:
        st.error("找不到 Sample Code")
    else:
        sample_code = sample_match.iloc[0]["Code"]
        st.success(f"Sample Code: {sample_code}")

        material_info["AQL_clean"] = (
            material_info["AQL"]
            .astype(str)
            .str.replace("(", "")
            .str.replace(")", "")
            .astype(float)
        )

        result_list = []

        for _, row in material_info.iterrows():

            match = plan_df[
                (plan_df["Code"].astype(str).str.strip() == str(sample_code)) &
                (plan_df["Level"].astype(str).str.strip() == level) &
                (plan_df["AQL"] == row["AQL_clean"])
            ]

            if not match.empty:
                m = match.iloc[0]
                result_list.append([
                    m["Sample"], m["Ac"], m["Re"],
                    m["Sample2"], m["Ac2"], m["Re2"]
                ])
            else:
                result_list.append([None]*6)

        result_df = pd.DataFrame(result_list, columns=[
            "First Sample size", "Ac", "Re",
            "Second Sample size", "Ac2", "Re2"
        ])

        final = pd.concat([
            material_info[["缺失程度", "缺失描述", "AQL"]],
            result_df
        ], axis=1)

        st.dataframe(final, use_container_width=True)

        # ===== 下載（修正版本）=====
        import io
        output = io.BytesIO()
        final.to_excel(output, index=False)
        st.download_button(
            label="📥 下載Excel",
            data=output.getvalue(),
            file_name="AQL結果.xlsx"
        )