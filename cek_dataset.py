import pandas as pd

df = pd.read_csv("dataset/emotion_train.csv")

print(df.head())

print("\nJumlah data:", len(df))

print("\nDistribusi label:")
print(df["label"].value_counts())

print("\nMissing value:")
print(df.isnull().sum())