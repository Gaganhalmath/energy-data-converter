# ⚡ Monthly → Hourly Energy Data Converter

A Streamlit web app that converts **monthly solar energy billing data** (generation, import, export) into **hourly time-series datasets** ready for simulation, forecasting, or RL/MARL training environments.

Works with any monthly solar billing Excel/CSV that has `Month`, `Generation`, `Import`, and `Export` columns — whether it's a rooftop system, campus microgrid, or residential installation.

---

## What It Does

Most solar billing systems only record monthly totals. This tool disaggregates them into 8,760+ hourly rows using physics-based energy balancing and empirical intraday distribution curves, giving you a dataset you can directly plug into energy simulations or agent training loops.

```
Monthly Excel (84 rows)  →  Hourly CSV (61,000+ rows)
     March 2019                2019-03-01 00:00  ...
     32,882 kWh        →       2019-03-01 01:00  ...
     Import: 7,375              ...
     Export: 26,112             2019-03-31 23:00  ...
```

**Output columns per row:**

| Column | Description |
|---|---|
| `Timestamp` | Hourly datetime (YYYY-MM-DD HH:MM:SS) |
| `College_Solar_kW` | Solar generation at that hour (kW) |
| `Campus_Demand_kW` | Estimated site load at that hour (kW) |
| `Neighbor_Hotel_kW` | Simulated neighbouring consumer demand (kW) |

> Column names reflect the default output. You can rename them in the script to match your use case.

---

## How the Conversion Logic Works

### 1. Energy Balance (Physics-based)
The campus demand for each day is derived from the real power flow identity:

```
Daily Load = Daily Generation + Daily Import - Daily Export
```

This ensures the energy balance is physically correct — no energy is created or destroyed.

### 2. Solar Intraday Distribution
Monthly generation totals are spread across hours using a **bell-shaped solar irradiance profile** peaking between 10am–2pm, with zero output from 5pm to 5am:

```python
solar_weights = [0, 0, 0, 0, 0, 0.01, 0.03, 0.08, 0.12, 0.15, 0.18,
                 0.15, 0.12, 0.08, 0.05, 0.02, 0.01, 0, 0, 0, 0, 0, 0, 0]
```

### 3. Site Demand Distribution
Demand is distributed uniformly across 24 hours (`daily_load / 24`) as a baseline. This is a simplification — see Limitations below.

### 4. Neighbouring Consumer (Optional)
A simulated hotel/commercial neighbour load of 100 kW peak is added using a realistic occupancy curve (low at night, ramping through the day).

---

## Requirements

- Python 3.8+
- pip

Install all dependencies with:

```bash
pip install -r requirements.txt
```

**`requirements.txt`**
```
streamlit>=1.32.0
pandas>=2.0.0
numpy>=1.24.0
openpyxl>=3.1.0
```

> `openpyxl` is required for reading `.xlsx` files. Without it, Excel upload will silently fail.

---

## Installation & Running

```bash
# 1. Clone the repo
git clone https://github.com/your-username/energy-data-converter.git
cd energy-data-converter

# 2. (Recommended) Create a virtual environment
python -m venv venv
source venv/bin/activate        # macOS/Linux
venv\Scripts\activate           # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the app
streamlit run data_processor_fixed.py
```

The app will open at `http://localhost:8501` in your browser.

---

## Input File Format

Upload an **Excel (`.xlsx`) or CSV (`.csv`)** file. The app auto-detects headers, so extra title rows at the top of the sheet are handled automatically.

Your file **must** have columns containing these keywords (case-insensitive, extra text is fine):

| Required Keyword | Example Column Name |
|---|---|
| `month` | `Month`, `Month Name` |
| `year` | `Year` |
| `generation` | `Generation from Solar (Units) (a)` |
| `import` | `Import (Units) (b)` |
| `export` | `Export (Units) (c)` |

**Example structure:**

| SL. No. | Year | Month | Generation (Units) | Import (Units) | Export (Units) |
|---|---|---|---|---|---|
| 1 | 2019 | March | 32882 | 7375 | 26112.5 |
| 2 | 2019 | April | 35222 | 21500 | 9200 |

> Rows containing `Total`, `Sum`, or `Average` are automatically skipped. Blank rows are ignored.

---

## Customising for Your Site

Open `data_processor_fixed.py` and look for these two arrays to tune the model to your location/consumer profile:

### Solar Profile
```python
# Index 0–23 = Hours 00:00–23:00
# Values must sum to 1.0
solar_weights = [0, 0, 0, 0, 0, 0.01, 0.03, 0.08, 0.12, 0.15, 0.18,
                 0.15, 0.12, 0.08, 0.05, 0.02, 0.01, 0, 0, 0, 0, 0, 0, 0]
```
Adjust the peak hours and shape to match your location's sunrise/sunset times or actual inverter logs if you have them.

### Neighbour Load Profile
```python
# 100 kW peak × this weight at each hour
hotel_weights_raw = [0.2, 0.2, 0.2, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8,
                     0.9, 1.0, 1.0, 0.9, 0.9, 0.8, 0.9, 1.0, 1.0, 1.0,
                     0.8, 0.6, 0.4, 0.3]
```
Replace this with your actual neighbour's load profile, or remove it entirely if your use case is single-site.

---

## Limitations

Be aware of these approximations before using the output in research or production:

- **Every day in a month gets the same solar shape.** Day-to-day cloud variability is not modelled. For stochastic training, consider adding noise (e.g. multiply each day's output by a Beta-distributed random factor).
- **Site demand is flat 24/7.** Real loads have morning startup spikes, lunch dips, and zero load on holidays. If your application is sensitive to demand shape, replace the `1/24` uniform split with a measured or archetype load profile.
- **Monthly totals are exact.** The energy balance is preserved — this is not an approximation.
- Suitable for: RL/MARL environment training, feasibility studies, simulation baselines, and research datasets.
- Not suitable for: precise inverter sizing, grid interconnection studies, or regulatory submissions.

---

## For Better Accuracy

If you need more realistic hourly profiles:

1. **NASA POWER API** — Free hourly solar irradiance for any lat/lon globally. Use GHI to reshape your monthly generation totals.
2. **SOLARGIS** — Higher accuracy irradiance data, free tier available.
3. **Your inverter datalogger** — Most 100kW+ grid-tied systems (SMA, ABB, Delta) log at 5–15 min intervals. Ask your electrical department — the data often exists unused on a local server.

---

## Project Structure

```
energy-data-converter/
├── data_processor_fixed.py   # Main Streamlit app
├── requirements.txt          # Python dependencies
└── README.md                 # This file
```

## Licence

MIT — free to use, modify, and distribute with attribution.