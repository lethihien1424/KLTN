"""Separate application liveness from DB readiness; never touch configured DB."""
import os
from pathlib import Path
import sys
import unittest
import json
import random
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.update(DATABASE_URL='sqlite:///:memory:', DB_PASSWORD='test', JWT_SECRET_KEY='test',
                  SMTP_HOST='', SMTP_USERNAME='', SMTP_PASSWORD='', SMTP_FROM_EMAIL='')

from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError
from src.core.database import get_db
from src.main import app
from src.services.note_presentation import project_json_body, project_payload


class LivenessTests(unittest.TestCase):
    def tearDown(self):
        app.dependency_overrides.pop(get_db, None)

    def test_liveness_does_not_checkout_database_and_is_not_json_buffered(self):
        def forbidden_db():
            raise AssertionError('Liveness must not depend on PostgreSQL')
        app.dependency_overrides[get_db] = forbidden_db
        # No context-manager startup: production Render uses APP_LIFESPAN=off.
        with_startup_disabled = TestClient(app)
        response = with_startup_disabled.get('/healthz')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.text, 'alive\n')
        self.assertTrue(response.headers['content-type'].startswith('text/plain'))
        self.assertEqual(response.headers['cache-control'], 'no-store')

    def test_existing_database_health_still_reports_failure(self):
        db = MagicMock()
        db.execute.side_effect = SQLAlchemyError('isolated failure')
        app.dependency_overrides[get_db] = lambda: db
        client = TestClient(app)
        for path in ['/api/v1/health', '/api/health']:
            self.assertEqual(client.get(path).status_code, 503)
        self.assertEqual(client.get('/healthz').status_code, 200)

    def test_existing_database_health_success_payload_is_preserved(self):
        db = MagicMock()
        app.dependency_overrides[get_db] = lambda: db
        self.assertEqual(TestClient(app).get('/api/v1/health').json(),
                         {'status': 'healthy', 'database': 'connected'})
        db.execute.assert_called_once()


class ResponseProjectionTests(unittest.TestCase):
    def test_projection_matches_full_parser_including_escaped_keys_and_unicode(self):
        rng = random.Random(42)
        keys = ['items', 'ghi_chu', 'id', 'internal_metadata', 'technical_metadata', 'bo_du_lieu',
                'sha256_nguon', 'mo_ta', 'du_lieu_mo_phong', 'tham_chieu_nguon', 'loc', 'input']
        leaves = [None, 0, 1.25, 'Cà phê bình thường', 'Note; TEST_ONLY', 'MO_PHONG',
                  'TEſT_ONLY', 'TEST_FİXTURE', 'MO_PHONG B2PN001', 'DATASET=DEMO',
                  '{"ghi_chu":"Note; TEST_ONLY"}']
        def make(depth):
            if depth == 0 or rng.random() < .5:
                return rng.choice(leaves)
            if rng.random() < .5:
                return [make(depth-1) for _ in range(rng.randrange(4))]
            # Special flags/references have defined types in real responses.
            return {key: (False if key == 'du_lieu_mo_phong' else
                          ['A', 'A'] if key == 'tham_chieu_nguon' else
                          ['body', 'ghi_chu'] if key == 'loc' else make(depth-1))
                    for key in rng.sample(keys, rng.randrange(5))}
        for index in range(1000):
            raw = json.dumps(make(3), ensure_ascii=bool(index % 2)).encode()
            original = json.loads(raw)
            projected = project_payload(original)
            expected = (json.dumps(projected, ensure_ascii=False, separators=(',', ':')).encode()
                        if projected is not original else raw)
            self.assertEqual(project_json_body(raw), expected)
        escaped = b'{"\\u0069nternal_metadata":"value","ghi_chu":"Note; TEST_ONLY"}'
        self.assertEqual(json.loads(project_json_body(escaped)), {'ghi_chu': 'Note'})

    def test_ordinary_forecast_bytes_and_invalid_json_are_preserved(self):
        raw = json.dumps({'ket_qua': [{'raw': 12.3, 'training': {'history': list(range(100))}}]}).encode()
        self.assertIs(project_json_body(raw), raw)
        self.assertEqual(project_json_body(b'{"ghi_chu":"MO_PHONG'), b'{"ghi_chu":"MO_PHONG')


if __name__ == '__main__':
    unittest.main()
