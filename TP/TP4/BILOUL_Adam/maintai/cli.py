import argparse
import json

from maintai.config import FEATURES, get_settings
from maintai.predict import Predictor


def main():
    parser = argparse.ArgumentParser(description="Estimer le risque de panne")
    for feature in FEATURES:
        parser.add_argument("--" + feature.replace("_", "-"), type=float, required=True)
    reading = vars(parser.parse_args())
    predictor = Predictor.load(get_settings())
    print(json.dumps(predictor.predict(reading), indent=2))
