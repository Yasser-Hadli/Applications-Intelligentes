import json

import joblib
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from maintai import __version__
from maintai.config import FEATURES, MODELS, THRESHOLD
from maintai.data import load_split


def train():
    x_train, x_test, y_train, y_test = load_split()
    model = make_pipeline(StandardScaler(), LogisticRegression())
    model.fit(x_train, y_train)
    probabilities = model.predict_proba(x_test)[:, 1]
    labels = probabilities >= THRESHOLD
    metrics = {
        "accuracy": accuracy_score(y_test, labels),
        "f1": f1_score(y_test, labels),
        "roc_auc": roc_auc_score(y_test, probabilities),
        "test_samples": len(y_test),
    }
    info = {"model_version": __version__, "threshold": THRESHOLD, "features": FEATURES}
    MODELS.mkdir(exist_ok=True)
    joblib.dump({"model": model, **info}, MODELS / "model.joblib")
    (MODELS / "model_info.json").write_text(json.dumps(info, indent=2))
    (MODELS / "metrics.json").write_text(json.dumps(metrics, indent=2))
    return metrics


if __name__ == "__main__":
    print(json.dumps(train(), indent=2))
