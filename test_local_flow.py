import unittest
from unittest.mock import patch
from pathlib import Path
import sqlite3
import uuid
from app import app


class LocalFlow(unittest.TestCase):
    def test_prediction(self):
        target = Path(f"test-{uuid.uuid4()}.db")
        self.addCleanup(target.unlink, missing_ok=True)
        source = sqlite3.connect("file:database/admissions.db?mode=ro", uri=True)
        dest = sqlite3.connect(target)
        source.backup(dest)
        source.close()
        dest.close()
        with patch("app.DB_PATH", str(target)):
            client = app.test_client()
            row = {"cgpa": 8.5}
            self.assertEqual(client.get("/api/colleges").status_code, 200)
            self.assertEqual(client.post("/api/compare", json=[{"cgpa": 11}]).status_code, 400)
            prediction = client.post("/api/predict", json=row)
            self.assertEqual(prediction.status_code, 200, prediction.json)
            comparison = client.post("/api/compare", json=[row])
            self.assertAlmostEqual(prediction.json["admission_chance"], comparison.json[0]["admission_chance"])
            self.assertIsNone(client.get("/api/stats").json["model_accuracy_r2"])
