import json
import traceback
import warnings

import numpy as np
from sklearn.neighbors import NearestNeighbors

from pages.helper import db_queries

warnings.filterwarnings("ignore")

DISTANCE_THRESHOLD = 3.0


def parse_face_mesh(face_mesh):
    """Convert a JSON/list face mesh to a finite one-dimensional float array."""
    try:
        if face_mesh is None:
            return None
        if isinstance(face_mesh, (bytes, bytearray)):
            face_mesh = face_mesh.decode("utf-8")
        if isinstance(face_mesh, str):
            face_mesh = json.loads(face_mesh)

        features = np.asarray(face_mesh, dtype=np.float64).reshape(-1)
        if features.size == 0 or not np.all(np.isfinite(features)):
            return None
        return features
    except (TypeError, ValueError, json.JSONDecodeError, UnicodeDecodeError):
        return None


def _prepare_cases(rows):
    cases = []
    invalid_count = 0

    for row in rows or []:
        try:
            case_id, face_mesh = row[0], row[1]
        except (TypeError, IndexError):
            invalid_count += 1
            continue

        features = parse_face_mesh(face_mesh)
        if features is None:
            invalid_count += 1
            continue

        cases.append({"id": str(case_id), "features": features})

    return cases, invalid_count


def get_public_cases_data(status="NF"):
    """Return valid public face meshes for compatibility with existing callers."""
    try:
        rows = db_queries.get_matchable_public_cases(status=status)
        return _prepare_cases(rows)[0]
    except Exception:
        traceback.print_exc()
        return None


def get_registered_cases_data(status="NF"):
    """Return valid registered face meshes for compatibility with existing callers."""
    try:
        rows = db_queries.get_matchable_registered_cases(status=status)
        return _prepare_cases(rows)[0]
    except Exception:
        traceback.print_exc()
        return None


def match(distance_threshold=DISTANCE_THRESHOLD, status="NF"):
    """Compare pending public sightings against pending registered cases."""
    try:
        public_rows = db_queries.get_matchable_public_cases(status=status)
        registered_rows = db_queries.get_matchable_registered_cases(status=status)

        public_cases, invalid_public = _prepare_cases(public_rows)
        registered_cases, invalid_registered = _prepare_cases(registered_rows)

        if not registered_rows:
            return {
                "status": True,
                "message": "No registered missing-person cases with pending status were found.",
                "result": {},
            }

        if not public_rows:
            return {
                "status": True,
                "message": "No public sightings with pending status were found.",
                "result": {},
            }

        if not registered_cases:
            return {
                "status": False,
                "message": (
                    f"Registered cases exist ({len(registered_rows)}), but their face meshes "
                    f"are empty or invalid ({invalid_registered}). Check face-mesh extraction "
                    "and storage."
                ),
                "result": {},
            }

        if not public_cases:
            return {
                "status": False,
                "message": (
                    f"Public submissions exist ({len(public_rows)}), but their face meshes "
                    f"are empty or invalid ({invalid_public}). Check face-mesh extraction "
                    "and storage."
                ),
                "result": {},
            }

        registered_dimensions = {len(case["features"]) for case in registered_cases}
        public_dimensions = {len(case["features"]) for case in public_cases}
        common_dimensions = registered_dimensions.intersection(public_dimensions)

        if not common_dimensions:
            return {
                "status": False,
                "message": (
                    "Face-mesh dimensions do not match. Registered dimensions: "
                    f"{sorted(registered_dimensions)}; public dimensions: "
                    f"{sorted(public_dimensions)}. Ensure both workflows use the same "
                    "face-mesh extraction function and landmark format."
                ),
                "result": {},
            }

        # Compare only vectors with the same dimension.
        feature_dimension = max(common_dimensions)
        valid_registered = [
            c for c in registered_cases if len(c["features"]) == feature_dimension
        ]
        valid_public = [
            c for c in public_cases if len(c["features"]) == feature_dimension
        ]

        registered_features = np.vstack([c["features"] for c in valid_registered])
        public_features = np.vstack([c["features"] for c in valid_public])
        registered_ids = [c["id"] for c in valid_registered]
        public_ids = [c["id"] for c in valid_public]

        nearest = NearestNeighbors(
            n_neighbors=1, algorithm="brute", metric="euclidean"
        )
        nearest.fit(registered_features)
        distances, indices = nearest.kneighbors(public_features)

        results = {}
        for index, public_id in enumerate(public_ids):
            distance = float(distances[index][0])
            if distance <= float(distance_threshold):
                registered_id = registered_ids[int(indices[index][0])]
                results.setdefault(registered_id, []).append((public_id, distance))

        count = sum(len(matches) for matches in results.values())
        message = (
            f"Matching completed. {count} potential match(es) found."
            if count
            else (
                "No matches were within the configured distance threshold. "
                "Calibrate the threshold using verified matching/non-matching examples."
            )
        )

        return {"status": True, "message": message, "result": results}

    except Exception as error:
        traceback.print_exc()
        return {"status": False, "message": f"Matching failed: {error}", "result": {}}


if __name__ == "__main__":
    result = match()
    print("MATCHING STATUS:", result["status"])
    print("MESSAGE:", result["message"])
    print("MATCHING RESULTS:", result["result"])
