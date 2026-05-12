from __future__ import annotations

from pathlib import Path

import pandas as pd


APP_DIR = Path(__file__).parent
SOURCE = APP_DIR / "data" / "refined_healing_spots.csv"
OUTPUT = APP_DIR / "data" / "matched_healing_spots.csv"


def normalize_refined_healing_spots(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    df.columns = [str(col).strip() for col in df.columns]

    df["lat"] = pd.to_numeric(df["lat"], errors="coerce").astype(float)
    df["lon"] = pd.to_numeric(df["lon"], errors="coerce").astype(float)
    if "대표자치구" not in df.columns:
        df["대표자치구"] = df["힐링스팟자치구"]
    df["힐링스팟자치구"] = df["힐링스팟자치구"].fillna(df["대표자치구"]).astype(str)
    df["대표자치구"] = df["대표자치구"].fillna(df["힐링스팟자치구"]).astype(str)
    df["장소_스트레스분류"] = df["장소_스트레스분류"].fillna("").astype(str)
    df["장소_해결태그"] = df["장소_해결태그"].fillna("").astype(str)

    for col in [
        "매칭가능_기본태그",
        "매칭가능_스트레스분류",
        "매칭가능_cluster_label_alt",
        "추천_크롤링태그",
    ]:
        if col not in df.columns:
            df[col] = ""
        df[col] = df[col].fillna("").astype(str)

    if "매칭가능여부" not in df.columns:
        df["매칭가능여부"] = True
    if "매칭키워드수" not in df.columns:
        df["매칭키워드수"] = 0
    df["매칭키워드수"] = pd.to_numeric(df["매칭키워드수"], errors="coerce").fillna(0).astype(int)

    return df.dropna(subset=["lat", "lon"]).drop_duplicates(
        subset=["장소명", "lat", "lon"]
    ).reset_index(drop=True)


if __name__ == "__main__":
    result = normalize_refined_healing_spots(pd.read_csv(SOURCE, encoding="utf-8-sig"))
    result.to_csv(OUTPUT, index=False, encoding="utf-8-sig")
    print(f"wrote {OUTPUT} rows={len(result):,}")
