import json
import os
import pickle
import traceback

import numpy as np
import pandas as pd
from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import LabelEncoder

from pages.helper import db_queries


def _get_db_row_count(submitted_by):
    try:
        return len(db_queries.get_training_data(submitted_by))
    except Exception:
        return -1


def get_train_data(submitted_by):
    """Load valid pending registered-case face meshes for the selected account."""
    rows = db_queries.get_training_data(submitted_by)
    labels, vectors = [], []
    for case_id, face_mesh in rows:
        try:
            values = json.loads(face_mesh) if isinstance(face_mesh, str) else face_mesh
            vector = np.asarray(values, dtype=np.float64).reshape(-1)
            if vector.size and np.all(np.isfinite(vector)):
                labels.append(str(case_id))
                vectors.append(vector)
        except (TypeError, ValueError, json.JSONDecodeError):
            continue

    if not vectors:
        return pd.Series(dtype=str), pd.DataFrame()

    dimensions = {len(v) for v in vectors}
    if len(dimensions) != 1:
        raise ValueError("Registered face meshes have different dimensions.")

    return pd.Series(labels), pd.DataFrame(np.vstack(vectors))


def train(submitted_by):
    """
    Train the legacy classifier and return a status dictionary.
    Face-to-face case matching is performed by match_algo.match(), not this classifier.
    """
    model_name = "classifier.pkl"
    cache_file = "classifier_cache.txt"
    current_count = _get_db_row_count(submitted_by)

    if current_count == 0:
        return {"status": False, "message": "No pending registered cases found for this account."}

    if os.path.isfile(model_name) and os.path.isfile(cache_file):
        try:
            cached = open(cache_file, "r", encoding="utf-8").read().strip().split(":", 1)
            if len(cached) == 2 and cached[0] == str(submitted_by) and int(cached[1]) == current_count:
                return {"status": True, "message": "Model up to date (cache hit)."}
        except (OSError, ValueError):
            pass

    try:
        labels, features = get_train_data(submitted_by)
        if len(labels) == 0:
            return {"status": False, "message": "No valid registered face meshes are available for training."}

        encoder = LabelEncoder()
        encoded = encoder.fit_transform(labels)
        neighbors = min(max(1, len(labels)), 5)
        classifier = KNeighborsClassifier(
            n_neighbors=neighbors,
            algorithm="brute",
            weights="distance",
        )
        classifier.fit(features, encoded)

        with open(model_name, "wb") as file:
            pickle.dump((encoder, classifier), file)
        with open(cache_file, "w", encoding="utf-8") as file:
            file.write(f"{submitted_by}:{current_count}")

        return {"status": True, "message": "Model refreshed."}
    except Exception as e:
        traceback.print_exc()
        return {"status": False, "message": str(e)}


if __name__ == "__main__":
    print(train("admin"))

