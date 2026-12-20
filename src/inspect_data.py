from pathlib import Path
import pandas as pd

RAW_DIR=Path("data/raw")

def audit_csv_files(raw_dir:Path)->None:
    csv_files=sorted(raw_dir.glob("*.csv"))
    if not csv_files:
        print(f"No CSV files found in {raw_dir.resolve()}. Extract the kaggle zip there first.")
        return

    for file_path in csv_files:
        df=pd.read_csv(file_path)
        print("="*70)
        print(f"FILE: {file_path.name} | ROWS: {len(df):,} | COLS: {df.shape[1]}")
        print("-"*70)

        summary=pd.DataFrame({
            "dtype": df.dtypes.astype(str),
            "null_count": df.isnull().sum(),
            "null_pct": (df.isnull().mean() * 100).round(2),
            "n_unique": df.nunique(),
            "sample_val": df.bfill().iloc[0] if len(df) > 0 else None,
        })

        date_cols = [c for c in df.columns if "date" in c.lower() or "time" in c.lower()]
        for col in date_cols:
            parsed = pd.to_datetime(df[col], errors="coerce")
            print(f"  -> {col}: min={parsed.min()} | max={parsed.max()} | unparseable={parsed.isna().sum()}")
        print()


if __name__ == "__main__":
    audit_csv_files(RAW_DIR)