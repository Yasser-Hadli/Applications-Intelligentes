import numpy as np
import pandas as pd

from maintai.config import DATA, FEATURES, TARGET


def generate(size=3000, seed=42):
    rng = np.random.default_rng(seed)
    temperature = rng.uniform(25, 115, size)
    vibration = rng.uniform(0, 20, size)
    load = rng.uniform(15, 100, size)
    runtime = rng.uniform(0, 40_000, size)
    logit = (
        (temperature - 75) / 13
        + (vibration - 10) / 4
        + (load - 70) / 23
        + (runtime - 20_000) / 10_000
    )
    probability = 1 / (1 + np.exp(-logit))
    frame = pd.DataFrame(dict(zip(FEATURES, (temperature, vibration, load, runtime))))
    frame[TARGET] = rng.binomial(1, probability)
    return frame


if __name__ == "__main__":
    DATA.parent.mkdir(parents=True, exist_ok=True)
    generate().to_csv(DATA, index=False)
    print(DATA)
