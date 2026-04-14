import requests
import pandas as pd
import time

# ---------- CONFIG ----------
input_file = "LogFtInput.ods"
output_file = "output.xlsx"
url = "https://www.nndc.bnl.gov/logft/LogFTDataServlet"

SLEEP_TIME = 0.5
MAX_RETRIES = 3


def clean_str(x):
    if pd.isna(x):
        return ""

    s = str(x).strip()

    # remove bad symbols only
    s = s.replace("±", "").replace("~", "")

    # reject ENSDF format
    if "(" in s or ")" in s:
        return ""

    return s
# ---------- LOAD DATA ----------
df = pd.read_excel(input_file, engine="odf",dtype=str)

results = []
results_unc = []


# ---------- HELPER ----------
def clean(x):
    """Convert NaN or invalid values to empty string"""
    if pd.isna(x):
        return ""
    return str(x)


# ---------- MAIN LOOP ----------
with requests.Session() as s:
    for i, row in df.iterrows():

        payload = {
            "nuclide": "161Eu",
            "decay_mode": "B-",
            "parent_energy_value": "0",
            "parent_energy_error": None,
            "parent_half_life_value": "28.4",
            "parent_half_life_unit": "s",
            "parent_half_life_error": "4",
            "parent_q_value": "3705",
            "parent_q_error": "60",
            "daughter_energy_value": clean_str(row.get("energy")),
            "daughter_energy_error": str(int(float(clean(row.get("energy_unc"))))),
            "transition_intensity_value": clean_str(row.get("intensity")),
            "transition_intensity_error": str(int(float(clean(row.get("int_unc"))))),
            "uniqueness": None
        }
        print(clean_str(row.get("intensity")))

        logft = None
        logft_unc = None

        # ----- RETRY LOOP -----
        for attempt in range(MAX_RETRIES):
            try:
                r = s.post(url, json=payload, timeout=10)

                if r.status_code != 200:
                    raise Exception(f"HTTP {r.status_code}")

                data = r.json()

                # Extract safely
                values = data.get("values", {})
                logft = values.get("logft_value", None)
                logft_unc = values.get("logft_error", None)

                break  # success → exit retry loop

            except Exception as e:
                if attempt == MAX_RETRIES - 1:
                    print(f"[Row {i}] Failed after retries: {e}")
                else:
                    time.sleep(1)  # wait before retry

        results.append(logft)
        results_unc.append(logft_unc)

        print(f"Row {i}: logft={logft} unc = {logft_unc}")

        # Be nice to NNDC server
        time.sleep(SLEEP_TIME)


# ---------- SAVE ----------
df["logft"] = results
df["logft_unc"] = results_unc

df.to_excel(output_file, index=False)

print("✅ Done! Saved to:", output_file)
