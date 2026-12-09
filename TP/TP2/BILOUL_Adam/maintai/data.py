import pandas as pd
from sklearn.model_selection import train_test_split

from maintai.config import DATA, FEATURES, TARGET


def load_split(path=DATA):
    frame = pd.read_csv(path)
    return train_test_split(
        frame[list(FEATURES)], frame[TARGET],
        test_size=0.2, random_state=42, stratify=frame[TARGET],
    )
