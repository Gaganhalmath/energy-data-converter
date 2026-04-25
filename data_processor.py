import streamlit as st
import pandas as pd
import numpy as np
import io
from datetime import timedelta

st.set_page_config(page_title=" Data Converter From monthly to Hourly", layout="wide")

st.title("⚡ Data Converter From monthly to Hourly")
st.info("Fixed version: Handles Year+Month separately, stream-safe reads, and cached download.")

uploaded_file = st.file_uploader("Upload Excel/CSV", type=["csv", "xlsx"])

if uploaded_file:
    file_bytes = uploaded_file.read()
    is_csv = uploaded_file.name.endswith('.csv')

    df_raw = (pd.read_csv(io.BytesIO(file_bytes), header=None)
              if is_csv
              else pd.read_excel(io.BytesIO(file_bytes), header=None))

    header_row_index = 0
    for i in range(min(10, len(df_raw))):
        row_text = ' '.join([str(val).lower() for val in df_raw.iloc[i].values])
        if 'generation' in row_text and 'export' in row_text:
            header_row_index = i
            break

    df = (pd.read_csv(io.BytesIO(file_bytes), header=header_row_index)
          if is_csv
          else pd.read_excel(io.BytesIO(file_bytes), header=header_row_index))

    df.columns = df.columns.astype(str).str.strip()

    try:
        col_month = [c for c in df.columns if 'month' in c.lower()][0]
        col_gen   = [c for c in df.columns if 'generation' in c.lower()][0]
        col_exp   = [c for c in df.columns if 'export' in c.lower()][0]
        col_imp   = [c for c in df.columns if 'import' in c.lower()][0]

        year_cols = [c for c in df.columns if 'year' in c.lower()]
        has_year_col = len(year_cols) > 0
        col_year = year_cols[0] if has_year_col else None

        detected = [col_month, col_gen, col_exp, col_imp]
        if col_year:
            detected.insert(0, col_year)
        st.write("✅ **Detected Columns:**", detected)
        st.dataframe(df.head(5))

        if cache_key not in st.session_state:
            solar_weights = [0, 0, 0, 0, 0, 0.01, 0.03, 0.08, 0.12, 0.15, 0.18,
                             0.15, 0.12, 0.08, 0.05, 0.02, 0.01, 0, 0, 0, 0, 0, 0, 0]
            hotel_weights_raw = [0.2,0.2,0.2,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1.0,
                                 1.0,0.9,0.9,0.8,0.9,1.0,1.0,1.0,0.8,0.6,0.4,0.3]
            hotel_total = sum(hotel_weights_raw)
            hotel_weights = [w / hotel_total for w in hotel_weights_raw]

            valid_mask = (
                df[col_month].notna() &
                ~df[col_month].astype(str).str.lower().str.contains('total|sum|average')
            )
            valid_df = df[valid_mask].copy()

            hourly_results = []
            errors = []
            progress = st.progress(0, text="Processing monthly rows…")
            total = len(valid_df)

            for idx, (_, row) in enumerate(valid_df.iterrows()):
                try:
                    month_str = str(row[col_month]).strip()

                    if col_year and not pd.isna(row[col_year]):
                        year_val = int(float(row[col_year]))
                        date_str = f"{month_str} {year_val}"
                    else:
                        date_str = month_str  

                    base_date = pd.to_datetime(date_str)
                    days_in_month = base_date.days_in_month

                    daily_gen    = float(row[col_gen]) / days_in_month
                    daily_export = float(row[col_exp]) / days_in_month
                    daily_import = float(row[col_imp]) / days_in_month
                    daily_load   = daily_gen + daily_import - daily_export

                    for day in range(days_in_month):
                        current_date = base_date + timedelta(days=day)
                        for hour in range(24):
                            hourly_results.append({
                                "Timestamp":          current_date + timedelta(hours=hour),
                                "College_Solar_kW":   round(daily_gen * solar_weights[hour], 3),
                                "Campus_Demand_kW":   round(daily_load / 24, 3),
                                "Neighbor_Hotel_kW":  round(100 * hotel_weights[hour], 3),
                            })

                except Exception as e:
                    errors.append(f"Row {idx}: {e}")

                progress.progress((idx + 1) / total,
                                  text=f"Processing row {idx+1}/{total}…")

            progress.empty()

            if errors:
                with st.expander(f"⚠️ {len(errors)} rows skipped"):
                    st.write("\n".join(errors))

            output_df = pd.DataFrame(hourly_results)
            st.session_state[cache_key] = output_df

        else:
            output_df = st.session_state[cache_key]
            st.info("Using cached conversion result.")

        st.success(f"🎉 Done! {len(output_df):,} hourly rows | "
                   f"{output_df['Timestamp'].dt.date.min()} → "
                   f"{output_df['Timestamp'].dt.date.max()}")

            
        col1, col2 = st.columns([1, 2])
        with col1:
            st.subheader("📋 24-Hour Preview")
            st.dataframe(output_df.head(24), height=420)

        with col2:
            st.subheader("📈 Daily Trend (sampled)")
            sampled = (output_df
                       .set_index('Timestamp')[['College_Solar_kW', 'Campus_Demand_kW']]
                       .iloc[::24])           # one data point per day
            st.line_chart(sampled)

        st.divider()
        csv_bytes = output_df.to_csv(index=False).encode('utf-8')

        st.download_button(
            label="🎯 DOWNLOAD FULL HOURLY DATASET (CSV)",
            data=csv_bytes,
            file_name="kls_vdit_hourly_market.csv",
            mime="text/csv",
            use_container_width=True,
        )

    except IndexError:
        st.error("❌ Could not find all required columns! "
                 "File must have columns containing: Month, Generation, Import, Export.")
    except Exception as e:
        st.error(f"❌ Error: {e}")
        st.exception(e)