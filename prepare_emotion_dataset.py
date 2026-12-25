
from datasets import load_dataset
import pandas as pd
import os

# Load IndoNLU EmoT
dataset = load_dataset(
    "indonlp/indonlu",
    "emot",
    trust_remote_code=True
)

os.makedirs("dataset", exist_ok=True)

# Label asli IndoNLU
label_mapping = {
    "sadness": "sedih",
    "anger": "marah",
    "love": "sayang",
    "fear": "cemas",
    "happy": "senang"
}

# Simpan setiap split secara terpisah
for split in ["train", "validation", "test"]:
    df = dataset[split].to_pandas()

    # Ambil nama label dari metadata dataset
    label_names = dataset[split].features["label"].names

    df["label"] = df["label"].apply(
        lambda x: label_mapping[label_names[x]]
    )

    df = df.rename(columns={"tweet": "teks"})
    df = df[["teks", "label"]]

    filename = {
        "train": "emotion_train.csv",
        "validation": "emotion_valid.csv",
        "test": "emotion_test.csv"
    }[split]

    df.to_csv(
        f"dataset/{filename}",
        index=False,
        encoding="utf-8"
    )

    print(f"{filename}: {len(df)} data")

print("\nDataset berhasil disiapkan!")
