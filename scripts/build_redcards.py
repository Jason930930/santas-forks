"""Build data/redcards.csv from the "Many Analysts, One Data Set" data (CC0, https://osf.io/gvm2z/).

Each row is one player and one referee, as in the study. We keep only the pairs whose player has a skin tone rating,
average the two ratings, and group positions. Names, birthdays, clubs, photos and all IDs are left out."""
import hashlib
import io
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

URL = "https://osf.io/download/fv8c3/"
SHA256 = "2277de70583e7a5259758c255b6019b4e78065f532f757d868f9372161e1156f"
OUT = Path(__file__).parent.parent / "data" / "redcards.csv"
GROUPS = {"Goalkeeper": "goalkeeper", "Center Back": "defender", "Left Fullback": "defender", "Right Fullback": "defender",
          "Defensive Midfielder": "midfielder", "Attacking Midfielder": "midfielder", "Center Midfielder": "midfielder",
          "Left Midfielder": "midfielder", "Right Midfielder": "midfielder",
          "Center Forward": "forward", "Left Winger": "forward", "Right Winger": "forward"}

raw = urllib.request.urlopen(URL, timeout=120).read()
assert hashlib.sha256(raw).hexdigest() == SHA256, "the file on OSF has changed"
df = pd.read_csv(io.BytesIO(zipfile.ZipFile(io.BytesIO(raw)).read("CrowdstormingDataJuly1st.csv")))
df = df.dropna(subset=["rater1", "rater2"])
out = pd.DataFrame({
    "skin_tone": (df.rater1 + df.rater2) / 2,  # 0 = very light, 1 = very dark
    "red_cards": df.redCards,
    "games": df.games,
    "league": df.leagueCountry,
    "position": df.position.map(GROUPS),
    "goals": df.goals,
    "height_cm": df.height.astype("Int64"),
    "weight_kg": df.weight.astype("Int64"),
}).sample(frac=1, random_state=0)  # the source is sorted by referee
out.to_csv(OUT, index=False, lineterminator="\n")
print(len(out), "player and referee pairs;", OUT.stat().st_size, "bytes")
