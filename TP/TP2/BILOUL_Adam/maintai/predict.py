import joblib
import pandas as pd

from maintai.config import MODELS


class Predictor:
    def __init__(self, artifact):
        self.artifact = artifact

    @classmethod
    def load(cls):
        return cls(joblib.load(MODELS / "model.joblib"))

    def predict(self, reading):
        artifact = self.artifact
        frame = pd.DataFrame([reading], columns=artifact["features"])
        probability = float(artifact["model"].predict_proba(frame)[0, 1])
        threshold = artifact["threshold"]
        return {
            "failure_probability": probability,
            "alert": probability >= threshold,
            "threshold": threshold,
            "model_version": artifact["model_version"],
        }
