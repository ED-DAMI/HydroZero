"""Baseline HOG/LBP avec un classifieur indépendant par case."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import joblib
import numpy as np
import pandas as pd
from skimage.feature import hog, local_binary_pattern
from sklearn.ensemble import RandomForestClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC

from src.models.base import BaseReader, Reading
from src.preprocessing.classical import segment_digits


class ClassicalReader(BaseReader):
    """Classifieurs SVM, RandomForest ou kNN sur descripteurs HOG et LBP."""

    def __init__(self, classifier: str = "svm", image_size: tuple[int, int] = (64, 224)) -> None:
        if classifier not in {"svm", "random_forest", "knn"}:
            raise ValueError(f"Classifieur non pris en charge : {classifier}")
        self.classifier = classifier
        self.image_size = image_size
        self.models: list[Any] | None = None

    @staticmethod
    def _features(image: np.ndarray) -> np.ndarray:
        """Calcule les descripteurs HOG et LBP d'une case."""
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY) if image.ndim == 3 else image
        gray = cv2.resize(gray, (32, 48))
        hog_features = hog(gray, orientations=8, pixels_per_cell=(8, 8), cells_per_block=(2, 2))
        lbp = local_binary_pattern(gray, 8, 1, method="uniform")
        histogram, _ = np.histogram(lbp, bins=np.arange(11), density=True)
        return np.concatenate((hog_features, histogram)).astype(np.float32)

    def fit(self, csv_path: str | Path) -> None:
        """Entraîne un classifieur par position à partir d'un split annoté."""
        frame = pd.read_csv(csv_path, dtype={"label": str}, keep_default_na=False)
        features: list[list[np.ndarray]] = [[] for _ in range(5)]
        targets: list[list[int]] = [[] for _ in range(5)]
        for row in frame.itertuples(index=False):
            image = cv2.imread(str(row.image_path), cv2.IMREAD_COLOR)
            if image is None:
                raise FileNotFoundError(f"Image illisible : {row.image_path}")
            cases = segment_digits(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
            for position, (case, digit) in enumerate(zip(cases, row.label, strict=True)):
                features[position].append(self._features(case))
                targets[position].append(int(digit))
        factory = {
            "svm": lambda: SVC(probability=True, random_state=42),
            "random_forest": lambda: RandomForestClassifier(n_estimators=100, random_state=42),
            "knn": lambda: KNeighborsClassifier(n_neighbors=3),
        }[self.classifier]
        self.models = []
        for index in range(5):
            model = factory()
            model.fit(features[index], targets[index])
            self.models.append(model)

    def predict(self, image: Any) -> Reading:
        """Prédit les cinq cases ; avant entraînement, retourne une lecture neutre à faible score."""
        if self.models is None:
            return Reading("00000", [0.0] * 5, 0.0)
        if isinstance(image, (str, Path)):
            loaded = cv2.imread(str(image), cv2.IMREAD_COLOR)
            if loaded is None:
                raise FileNotFoundError(f"Image illisible : {image}")
            image = cv2.cvtColor(loaded, cv2.COLOR_BGR2RGB)
        array = np.asarray(image)
        cases = segment_digits(cv2.resize(array, (self.image_size[1], self.image_size[0])))
        digits: list[str] = []
        confidences: list[float] = []
        for case, model in zip(cases, self.models, strict=True):
            probabilities = model.predict_proba([self._features(case)])[0]
            best_index = int(np.argmax(probabilities))
            digits.append(str(int(model.classes_[best_index])))
            confidences.append(float(probabilities[best_index]))
        return Reading("".join(digits), confidences, float(np.mean(confidences)))

    def load(self, path: str | Path) -> None:
        """Charge les cinq classifieurs sauvegardés avec joblib."""
        self.models = joblib.load(path)

    def save(self, path: str | Path) -> None:
        """Sauvegarde les classifieurs déjà entraînés."""
        if self.models is None:
            raise RuntimeError("Aucun classifieur entraîné à sauvegarder.")
        joblib.dump(self.models, path)
