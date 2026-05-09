import pandas as pd

df = pd.read_csv("../dataset/intent_dataset.csv")

print(df["intent"].value_counts())