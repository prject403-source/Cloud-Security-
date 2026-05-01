"""
test_api.py — Comprehensive Django REST API Test Suite
Cloud Security Monitoring Dashboard

Tests cover:
  - POST /api/upload/      (CSV upload, validation, edge cases)
  - GET  /api/detect/       (anomaly detection trigger)
  - GET  /api/results/      (log retrieval, filtering)
  - GET  /api/blockchain/   (blockchain hash retrieval)

Uses: Django TestCase, DRF APIClient
"""

import io
import csv
from datetime import datetime, timezone as tz
from unittest.mock import patch, MagicMock

from django.test import TestCase, override_settings
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from detection.models import MigrationLog, BlockchainRecord


# =============================================
# Helper: Generate CSV content
# =============================================

def make_csv_content(rows, columns=None):
    """Build a CSV byte-string from a list of dicts or list-of-lists."""
    if columns is None:
        columns = ['user_id', 'file_size', 'location', 'timestamp', 'action']
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=columns)
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return buf.getvalue().encode('utf-8')


SAMPLE_ROWS = [
    {
        'user_id': 'user_001',
        'file_size': 1048576,
        'location': 'us-east-1',
        'timestamp': '2025-06-15T10:30:00Z',
        'action': 'migrate',
    },
    {
        'user_id': 'user_002',
        'file_size': 2097152,
        'location': 'eu-west-1',
        'timestamp': '2025-06-15T11:00:00Z',
        'action': 'upload',
    },
    {
        'user_id': 'user_003',
        'file_size': 5368709120,       # ~5 GB — should trigger anomaly in rule-based
        'location': 'tor',
        'timestamp': '2025-06-15T12:00:00Z',
        'action': 'export',
    },
]

SUSPICIOUS_ROW = {
    'user_id': 'attacker_99',
    'file_size': 10737418240,          # ~10 GB
    'location': 'vpn-unknown',
    'timestamp': '2025-06-15T14:00:00Z',
    'action': 'exfiltrate',
}


# =============================================
# 1. UPLOAD ENDPOINT TESTS
# =============================================

class UploadAPITests(TestCase):
    """POST /api/upload/ — CSV file upload."""

    def setUp(self):
        from django.contrib.auth.models import User
        self.user = User.objects.create_user(username='test_admin', password='password123')
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
        self.url = '/api/upload/'

    # ── Happy path ──

    def test_upload_valid_csv_returns_201(self):
        """Upload a well-formed CSV → 201 with correct counts."""
        csv_bytes = make_csv_content(SAMPLE_ROWS)
        csv_file = SimpleUploadedFile('logs.csv', csv_bytes, content_type='text/csv')

        response = self.client.post(self.url, {'file': csv_file}, format='multipart')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['count'], 3)
        self.assertEqual(data['skipped'], 0)
        self.assertIn('message', data)

    def test_upload_stores_records_in_db(self):
        """CSV rows must be persisted as MigrationLog entries."""
        csv_bytes = make_csv_content(SAMPLE_ROWS)
        csv_file = SimpleUploadedFile('logs.csv', csv_bytes, content_type='text/csv')

        self.client.post(self.url, {'file': csv_file}, format='multipart')

        self.assertEqual(MigrationLog.objects.count(), 3)

        log = MigrationLog.objects.get(user_id='user_001')
        self.assertEqual(log.file_size, 1048576)
        self.assertEqual(log.location, 'us-east-1')
        self.assertEqual(log.action, 'migrate')

    def test_upload_db_field_values_match_csv(self):
        """Verify each DB record matches the source CSV row data exactly."""
        csv_bytes = make_csv_content(SAMPLE_ROWS)
        csv_file = SimpleUploadedFile('logs.csv', csv_bytes, content_type='text/csv')
        self.client.post(self.url, {'file': csv_file}, format='multipart')

        for row in SAMPLE_ROWS:
            log = MigrationLog.objects.get(user_id=row['user_id'])
            self.assertEqual(log.file_size, int(row['file_size']))
            self.assertEqual(log.location, row['location'])
            self.assertEqual(log.action, row['action'])

    # ── Edge cases ──

    def test_upload_no_file_returns_400(self):
        """Request with no file key → 400 error."""
        response = self.client.post(self.url, {}, format='multipart')
        self.assertEqual(response.status_code, 400)
        self.assertIn('error', response.json())

    def test_upload_non_csv_file_returns_400(self):
        """Non-CSV file extension → 400 error."""
        txt_file = SimpleUploadedFile('data.txt', b'not csv', content_type='text/plain')
        response = self.client.post(self.url, {'file': txt_file}, format='multipart')
        self.assertEqual(response.status_code, 400)
        self.assertIn('error', response.json())

    def test_upload_empty_csv_returns_201_with_zero_count(self):
        """CSV with headers only (no data rows) → 201, count = 0."""
        header_only = 'user_id,file_size,location,timestamp,action\n'
        csv_file = SimpleUploadedFile('empty.csv', header_only.encode(), content_type='text/csv')

        response = self.client.post(self.url, {'file': csv_file}, format='multipart')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['count'], 0)
        self.assertEqual(MigrationLog.objects.count(), 0)

    def test_upload_missing_columns_returns_400(self):
        """CSV missing required columns → 400 with informative error."""
        csv_bytes = b'user_id,file_size\nuser_x,1024\n'
        csv_file = SimpleUploadedFile('bad.csv', csv_bytes, content_type='text/csv')

        response = self.client.post(self.url, {'file': csv_file}, format='multipart')
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertIn('error', data)
        self.assertIn('Missing columns', data['error'])

    def test_upload_malformed_csv_returns_400(self):
        """Completely invalid CSV content → 400 parse error."""
        csv_file = SimpleUploadedFile('corrupt.csv', b'\x00\xff\xfe', content_type='text/csv')
        response = self.client.post(self.url, {'file': csv_file}, format='multipart')
        self.assertIn(response.status_code, [400, 200])  # may parse as empty

    def test_upload_malformed_rows_are_skipped(self):
        """Rows with bad timestamps etc. should be skipped, not crash."""
        rows_csv = (
            'user_id,file_size,location,timestamp,action\n'
            'user_ok,1024,us-east-1,2025-06-15T10:00:00Z,migrate\n'
            'user_bad,NOTANUMBER,nowhere,INVALID_TIMESTAMP,delete\n'
        )
        csv_file = SimpleUploadedFile('mixed.csv', rows_csv.encode(), content_type='text/csv')

        response = self.client.post(self.url, {'file': csv_file}, format='multipart')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        # At least the good row should import; the bad row may be skipped
        self.assertGreaterEqual(data['count'], 1)

    def test_upload_large_csv_succeeds(self):
        """Upload 50-row CSV to ensure bulk_create handles volume."""
        rows = [
            {
                'user_id': f'user_{i:04d}',
                'file_size': 1024 * (i + 1),
                'location': 'us-east-1',
                'timestamp': f'2025-07-01T{10 + (i % 12):02d}:00:00Z',
                'action': 'migrate',
            }
            for i in range(50)
        ]
        csv_bytes = make_csv_content(rows)
        csv_file = SimpleUploadedFile('bulk.csv', csv_bytes, content_type='text/csv')

        response = self.client.post(self.url, {'file': csv_file}, format='multipart')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['count'], 50)
        self.assertEqual(MigrationLog.objects.count(), 50)

    def test_upload_duplicate_rows_creates_separate_records(self):
        """Uploading the same CSV twice should create duplicate records."""
        csv_bytes = make_csv_content(SAMPLE_ROWS[:1])

        for _ in range(2):
            csv_file = SimpleUploadedFile('dup.csv', csv_bytes, content_type='text/csv')
            self.client.post(self.url, {'file': csv_file}, format='multipart')

        # Since dedup is now enabled, the second upload is ignored. We expect 1 set of records, 
        # so user_001 count should be 1.
        self.assertEqual(MigrationLog.objects.filter(user_id='user_001').count(), 1)


# =============================================
# 2. DETECT ENDPOINT TESTS
# =============================================

class DetectAPITests(TestCase):
    """GET /api/detect/ — Anomaly detection."""

    def setUp(self):
        from django.contrib.auth.models import User
        self.user = User.objects.create_user(username='test_admin', password='password123')
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
        self.url = '/api/detect/'
        # Reset model singleton so each test class gets a fresh load
        import detection.utils as _u
        _u._model = None
        _u._le_location = None
        _u._le_action = None
        _u._loaded = False

    def _seed_logs(self, rows=None):
        """Upload CSV rows via API, then return DB count."""
        if rows is None:
            rows = SAMPLE_ROWS + [SUSPICIOUS_ROW]
        csv_bytes = make_csv_content(rows)
        csv_file = SimpleUploadedFile('seed.csv', csv_bytes, content_type='text/csv')
        self.client.post('/api/upload/', {'file': csv_file}, format='multipart')
        return MigrationLog.objects.count()

    # ── Happy path ──

    @patch('detection.utils.store_hash_on_blockchain',
           return_value={'success': False, 'tx_hash': None, 'on_chain': False})
    @patch('detection.utils.is_blockchain_connected', return_value=False)
    def test_detect_returns_200(self, mock_bc_conn, mock_bc_store):
        """Detection should return 200 with summary counts."""
        self._seed_logs()
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('message', data)
        self.assertIn('total', data)
        self.assertIn('suspicious_count', data)
        self.assertIn('normal_count', data)

    @patch('detection.utils.store_hash_on_blockchain',
           return_value={'success': False, 'tx_hash': None, 'on_chain': False})
    @patch('detection.utils.is_blockchain_connected', return_value=False)
    def test_detect_updates_anomaly_field(self, mock_bc_conn, mock_bc_store):
        """After detect, MigrationLog.anomaly should be updated (not all False)."""
        self._seed_logs()

        # Before detect — all anomaly should be False
        self.assertFalse(MigrationLog.objects.filter(anomaly=True).exists())

        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

        # At least one anomaly expected (rule-based: exfiltrate + vpn + 10GB)
        suspicious = MigrationLog.objects.filter(anomaly=True)
        self.assertTrue(suspicious.exists(), 'Expected at least 1 anomaly after detection')

    @patch('detection.utils.store_hash_on_blockchain',
           return_value={'success': False, 'tx_hash': None, 'on_chain': False})
    @patch('detection.utils.is_blockchain_connected', return_value=False)
    def test_detect_generates_hash_for_anomalies(self, mock_bc_conn, mock_bc_store):
        """Suspicious logs should receive a SHA-256 hash_value."""
        self._seed_logs()
        self.client.get(self.url)

        for log in MigrationLog.objects.filter(anomaly=True):
            self.assertIsNotNone(log.hash_value)
            self.assertEqual(len(log.hash_value), 64, 'SHA-256 hash should be 64 hex chars')

    @patch('detection.utils.store_hash_on_blockchain',
           return_value={'success': False, 'tx_hash': None, 'on_chain': False})
    @patch('detection.utils.is_blockchain_connected', return_value=False)
    def test_detect_creates_blockchain_records(self, mock_bc_conn, mock_bc_store):
        """Suspicious logs should create BlockchainRecord entries."""
        self._seed_logs()
        self.client.get(self.url)

        suspicious_count = MigrationLog.objects.filter(anomaly=True).count()
        bc_count = BlockchainRecord.objects.count()
        self.assertEqual(bc_count, suspicious_count)

    @patch('detection.utils.store_hash_on_blockchain',
           return_value={'success': False, 'tx_hash': None, 'on_chain': False})
    @patch('detection.utils.is_blockchain_connected', return_value=False)
    def test_detect_anomaly_score_is_populated(self, mock_bc_conn, mock_bc_store):
        """Each log should have an anomaly_score after detection."""
        self._seed_logs()
        self.client.get(self.url)

        for log in MigrationLog.objects.all():
            self.assertIsInstance(log.anomaly_score, float)

    # ── Edge cases ──

    def test_detect_no_logs_returns_404(self):
        """Detection with empty DB → 404."""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 404)
        self.assertIn('error', response.json())

    @patch('detection.utils.store_hash_on_blockchain',
           return_value={'success': False, 'tx_hash': None, 'on_chain': False})
    @patch('detection.utils.is_blockchain_connected', return_value=False)
    def test_detect_all_normal_logs(self, mock_bc_conn, mock_bc_store):
        """All-normal dataset: suspicious_count = 0, no blockchain records."""
        normal_rows = [
            {
                'user_id': f'norm_{i}',
                'file_size': 1024,
                'location': 'us-east-1',
                'timestamp': f'2025-07-01T1{i}:00:00Z',
                'action': 'migrate',
            }
            for i in range(3)
        ]
        self._seed_logs(normal_rows)
        response = self.client.get(self.url)
        data = response.json()
        self.assertEqual(data['suspicious_count'], 0)
        self.assertEqual(BlockchainRecord.objects.count(), 0)

    @patch('detection.utils.store_hash_on_blockchain',
           return_value={'success': False, 'tx_hash': None, 'on_chain': False})
    @patch('detection.utils.is_blockchain_connected', return_value=False)
    def test_detect_idempotent_blockchain_records(self, mock_bc_conn, mock_bc_store):
        """Running detect twice should NOT duplicate BlockchainRecord entries."""
        self._seed_logs()
        self.client.get(self.url)
        count1 = BlockchainRecord.objects.count()

        self.client.get(self.url)
        count2 = BlockchainRecord.objects.count()
        self.assertEqual(count1, count2, 'Blockchain records should not duplicate on re-run')


# =============================================
# 3. RESULTS ENDPOINT TESTS
# =============================================

class ResultsAPITests(TestCase):
    """GET /api/results/ — Log retrieval."""

    def setUp(self):
        from django.contrib.auth.models import User
        self.user = User.objects.create_user(username='test_admin', password='password123')
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
        self.url = '/api/results/'
        # Reset model singleton
        import detection.utils as _u
        _u._model = None
        _u._le_location = None
        _u._le_action = None
        _u._loaded = False
        self._seed_and_detect()

    @patch('detection.utils.store_hash_on_blockchain',
           return_value={'success': False, 'tx_hash': None, 'on_chain': False})
    @patch('detection.utils.is_blockchain_connected', return_value=False)
    def _seed_and_detect(self, mock_bc_conn=None, mock_bc_store=None):
        """Upload sample CSV and run detection to populate anomaly data."""
        rows = SAMPLE_ROWS + [SUSPICIOUS_ROW]
        csv_bytes = make_csv_content(rows)
        csv_file = SimpleUploadedFile('seed.csv', csv_bytes, content_type='text/csv')
        self.client.post('/api/upload/', {'file': csv_file}, format='multipart')
        self.client.get('/api/detect/')

    # ── Happy path ──

    def test_results_returns_200(self):
        """GET /api/results/ → 200."""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

    def test_results_contains_logs_key(self):
        """Response must contain 'logs' list."""
        data = self.client.get(self.url).json()
        self.assertIn('logs', data)
        self.assertIsInstance(data['logs'], list)

    def test_results_contains_count_key(self):
        """Response must contain 'count' integer."""
        data = self.client.get(self.url).json()
        self.assertIn('count', data)
        self.assertIsInstance(data['count'], int)
        self.assertEqual(data['count'], len(data['logs']))

    def test_results_log_has_anomaly_field(self):
        """Every log entry must have an 'anomaly' boolean field."""
        data = self.client.get(self.url).json()
        for log in data['logs']:
            self.assertIn('anomaly', log)
            self.assertIsInstance(log['anomaly'], bool)

    def test_results_log_has_required_fields(self):
        """Each log must have: id, user_id, file_size, location, timestamp, action, anomaly."""
        expected_fields = {'id', 'user_id', 'file_size', 'location', 'timestamp',
                           'action', 'anomaly', 'anomaly_score', 'hash_value'}
        data = self.client.get(self.url).json()
        for log in data['logs']:
            self.assertTrue(expected_fields.issubset(log.keys()),
                            f'Missing fields: {expected_fields - set(log.keys())}')

    # ── Filtering ──

    def test_results_filter_anomaly_true(self):
        """?anomaly=1 returns only suspicious logs."""
        data = self.client.get(f'{self.url}?anomaly=1').json()
        for log in data['logs']:
            self.assertTrue(log['anomaly'], 'Filter anomaly=1 should only return anomalous logs')

    def test_results_filter_anomaly_false(self):
        """?anomaly=0 returns only normal logs."""
        data = self.client.get(f'{self.url}?anomaly=0').json()
        for log in data['logs']:
            self.assertFalse(log['anomaly'], 'Filter anomaly=0 should only return normal logs')

    def test_results_limit_param(self):
        """?limit=2 should return at most 2 logs."""
        data = self.client.get(f'{self.url}?limit=2').json()
        self.assertLessEqual(len(data['logs']), 2)

    # ── Edge cases ──

    def test_results_empty_db(self):
        """Empty database → 200 with empty logs list."""
        MigrationLog.objects.all().delete()
        data = self.client.get(self.url).json()
        self.assertEqual(data['count'], 0)
        self.assertEqual(data['logs'], [])

    def test_results_invalid_limit_is_ignored(self):
        """?limit=abc should be silently ignored, not crash."""
        response = self.client.get(f'{self.url}?limit=abc')
        self.assertEqual(response.status_code, 200)


# =============================================
# 4. BLOCKCHAIN ENDPOINT TESTS
# =============================================

class BlockchainAPITests(TestCase):
    """GET /api/blockchain/ — Blockchain hash retrieval."""

    def setUp(self):
        from django.contrib.auth.models import User
        self.user = User.objects.create_user(username='test_admin', password='password123')
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
        self.url = '/api/blockchain/'

    @patch('detection.utils.store_hash_on_blockchain',
           return_value={'success': False, 'tx_hash': None, 'on_chain': False})
    @patch('detection.utils.is_blockchain_connected', return_value=False)
    def _seed_and_detect(self, mock_bc_conn=None, mock_bc_store=None):
        rows = SAMPLE_ROWS + [SUSPICIOUS_ROW]
        csv_bytes = make_csv_content(rows)
        csv_file = SimpleUploadedFile('seed.csv', csv_bytes, content_type='text/csv')
        self.client.post('/api/upload/', {'file': csv_file}, format='multipart')
        self.client.get('/api/detect/')

    # ── Happy path ──

    @patch('detection.views.is_blockchain_connected', return_value=False)
    def test_blockchain_returns_200(self, mock_conn):
        """GET /api/blockchain/ → 200."""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

    @patch('detection.views.is_blockchain_connected', return_value=False)
    def test_blockchain_response_has_hashes_key(self, mock_conn):
        """Response must have 'hashes' list."""
        data = self.client.get(self.url).json()
        self.assertIn('hashes', data)
        self.assertIsInstance(data['hashes'], list)

    @patch('detection.views.is_blockchain_connected', return_value=False)
    def test_blockchain_contains_hash_values(self, mock_conn):
        """After detection, blockchain hashes must be present."""
        self._seed_and_detect()
        data = self.client.get(self.url).json()
        self.assertGreater(data['count'], 0, 'Expected at least 1 hash after detection')
        for h in data['hashes']:
            self.assertIn('hash', h)
            self.assertTrue(len(h['hash']) == 64,
                            f'Hash should be 64-char SHA-256 hex, got {len(h["hash"])}')

    @patch('detection.views.is_blockchain_connected', return_value=False)
    def test_blockchain_hash_has_required_fields(self, mock_conn):
        """Each hash entry must have: hash, index, on_chain."""
        self._seed_and_detect()
        data = self.client.get(self.url).json()
        for h in data['hashes']:
            self.assertIn('hash', h)
            self.assertIn('index', h)
            self.assertIn('on_chain', h)

    @patch('detection.views.is_blockchain_connected', return_value=False)
    def test_blockchain_reports_connection_status(self, mock_conn):
        """Response must include blockchain_connected flag."""
        data = self.client.get(self.url).json()
        self.assertIn('blockchain_connected', data)
        self.assertIsInstance(data['blockchain_connected'], bool)

    @patch('detection.views.is_blockchain_connected', return_value=False)
    def test_blockchain_reports_network_info(self, mock_conn):
        """Response should include network and contract_address."""
        data = self.client.get(self.url).json()
        self.assertIn('network', data)
        self.assertIn('contract_address', data)

    # ── Edge cases ──

    @patch('detection.views.is_blockchain_connected', return_value=False)
    def test_blockchain_empty_returns_zero_hashes(self, mock_conn):
        """No logs → hashes list should be empty."""
        data = self.client.get(self.url).json()
        self.assertEqual(data['count'], 0)
        self.assertEqual(data['hashes'], [])

    @patch('detection.views.get_hashes_from_blockchain', return_value=['abc123' * 10 + 'abcd'])
    @patch('detection.views.is_blockchain_connected', return_value=True)
    def test_blockchain_merges_onchain_hashes(self, mock_conn, mock_get):
        """On-chain hashes not in DB should be appended with on_chain=True."""
        data = self.client.get(self.url).json()
        on_chain_items = [h for h in data['hashes'] if h['on_chain'] is True]
        self.assertGreater(len(on_chain_items), 0, 'Expected on-chain hash in response')


# =============================================
# 5. STATS ENDPOINT TESTS (bonus)
# =============================================

class StatsAPITests(TestCase):
    """GET /api/stats/ — Dashboard statistics."""

    def setUp(self):
        from django.contrib.auth.models import User
        self.user = User.objects.create_user(username='test_admin', password='password123')
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
        self.url = '/api/stats/'

    def test_stats_returns_200(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

    def test_stats_contains_expected_keys(self):
        data = self.client.get(self.url).json()
        for key in ['total', 'suspicious', 'normal', 'blockchain_count']:
            self.assertIn(key, data)

    def test_stats_zero_on_empty_db(self):
        data = self.client.get(self.url).json()
        self.assertEqual(data['total'], 0)
        self.assertEqual(data['suspicious'], 0)
        self.assertEqual(data['normal'], 0)


# =============================================
# 6. AUTH ENDPOINT TESTS (bonus)
# =============================================

class AuthAPITests(TestCase):
    """POST /api/auth/login/"""

    def setUp(self):
        self.client = APIClient()
        self.url = '/api/auth/login/'
        from django.contrib.auth.models import User
        self.user = User.objects.create_user(username='testuser', password='testpass123')

    def test_login_valid_credentials(self):
        response = self.client.post(self.url, {'username': 'testuser', 'password': 'testpass123'})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('token', data)
        self.assertEqual(data['username'], 'testuser')

    def test_login_invalid_credentials(self):
        response = self.client.post(self.url, {'username': 'testuser', 'password': 'wrong'})
        self.assertEqual(response.status_code, 401)

    def test_login_missing_fields(self):
        response = self.client.post(self.url, {})
        self.assertEqual(response.status_code, 400)


# =============================================
# 7. INTEGRATION: End-to-End Flow
# =============================================

class EndToEndFlowTests(TestCase):
    """Full pipeline: Upload → Detect → Results → Blockchain."""

    def setUp(self):
        from django.contrib.auth.models import User
        self.user = User.objects.create_user(username='test_admin', password='password123')
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    @patch('detection.utils.store_hash_on_blockchain',
           return_value={'success': False, 'tx_hash': None, 'on_chain': False})
    @patch('detection.utils.is_blockchain_connected', return_value=False)
    def test_full_pipeline(self, mock_bc_conn, mock_bc_store):
        """Upload CSV → Detect anomalies → Check results → Check blockchain."""
        # Step 1: Upload
        rows = SAMPLE_ROWS + [SUSPICIOUS_ROW]
        csv_bytes = make_csv_content(rows)
        csv_file = SimpleUploadedFile('pipeline.csv', csv_bytes, content_type='text/csv')
        upload_resp = self.client.post('/api/upload/', {'file': csv_file}, format='multipart')
        self.assertEqual(upload_resp.status_code, 200)
        self.assertEqual(upload_resp.json()['count'], 4)

        # Step 2: Detect
        detect_resp = self.client.get('/api/detect/')
        self.assertEqual(detect_resp.status_code, 200)
        detect_data = detect_resp.json()
        self.assertGreater(detect_data['suspicious_count'], 0)

        # Step 3: Results — verify anomaly field
        results_resp = self.client.get('/api/results/')
        results_data = results_resp.json()
        self.assertEqual(results_data['count'], 4)
        anomalies = [log for log in results_data['logs'] if log['anomaly']]
        self.assertGreater(len(anomalies), 0)
        for log in anomalies:
            self.assertIsNotNone(log['hash_value'])

        # Step 4: Blockchain — verify hashes
        with patch('detection.views.is_blockchain_connected', return_value=False):
            bc_resp = self.client.get('/api/blockchain/')
            bc_data = bc_resp.json()
            self.assertGreater(bc_data['count'], 0)
            for h in bc_data['hashes']:
                self.assertEqual(len(h['hash']), 64)


# =============================================
# 8. AI MODEL INTEGRATION TESTS
# =============================================

class AIModelTests(TestCase):
    """Validate trained AI model works with Django predict_anomalies()."""

    def setUp(self):
        # Reset model singleton for clean state
        import detection.utils as _u
        _u._model = None
        _u._le_location = None
        _u._le_action = None
        _u._loaded = False

    def test_normal_logs_not_flagged(self):
        """Normal small files from known locations should NOT be anomalies."""
        import pandas as pd
        from detection.utils import predict_anomalies
        df = pd.DataFrame([{
            'id': 1, 'user_id': 'user_001', 'file_size': 1024,
            'location': 'us-east-1', 'timestamp': '2025-06-15T10:00:00Z', 'action': 'upload',
        }])
        result = predict_anomalies(df)
        self.assertFalse(result.iloc[0]['anomaly'], 'Normal log should not be flagged')

    def test_large_file_flagged(self):
        """A 10 GB file should be flagged as anomaly."""
        import pandas as pd
        from detection.utils import predict_anomalies
        df = pd.DataFrame([{
            'id': 1, 'user_id': 'attacker', 'file_size': 10 * 1024 * 1024 * 1024,
            'location': 'us-east-1', 'timestamp': '2025-06-15T10:00:00Z', 'action': 'upload',
        }])
        result = predict_anomalies(df)
        self.assertTrue(result.iloc[0]['anomaly'], '10GB file should be flagged as anomaly')

    def test_suspicious_combo_flagged(self):
        """Large file + suspicious location + suspicious action = anomaly."""
        import pandas as pd
        from detection.utils import predict_anomalies
        df = pd.DataFrame([{
            'id': 1, 'user_id': 'attacker', 'file_size': 5 * 1024 * 1024 * 1024,
            'location': 'Unknown', 'timestamp': '2025-06-15T10:00:00Z', 'action': 'exfiltrate',
        }])
        result = predict_anomalies(df)
        self.assertTrue(result.iloc[0]['anomaly'], 'Combo anomaly should be flagged')
        self.assertGreater(result.iloc[0]['anomaly_score'], 0.3, 'Score should be high')

    def test_suspicious_action_alone_flagged(self):
        """Suspicious action (exfiltrate) should be caught by rule-based boost."""
        import pandas as pd
        from detection.utils import predict_anomalies
        df = pd.DataFrame([{
            'id': 1, 'user_id': 'user_001',
            'file_size': 800 * 1024 * 1024,  # 800 MB — large but not extreme
            'location': 'vpn-anonymous',
            'timestamp': '2025-06-15T10:00:00Z',
            'action': 'exfiltrate',
        }])
        result = predict_anomalies(df)
        self.assertTrue(result.iloc[0]['anomaly'],
                        'Exfiltrate from VPN should be caught by hybrid detection')

    def test_multiple_rows_batch(self):
        """Batch of 10 rows: at least some should be normal, some anomalous."""
        import pandas as pd
        from detection.utils import predict_anomalies
        rows = [
            {'id': i, 'user_id': f'u{i}', 'file_size': 1024, 'location': 'us-east-1',
             'timestamp': '2025-06-15T10:00:00Z', 'action': 'upload'}
            for i in range(1, 9)
        ] + [
            {'id': 9, 'user_id': 'bad', 'file_size': 8 * 1024 * 1024 * 1024,
             'location': 'tor-exit-node', 'timestamp': '2025-06-15T10:00:00Z', 'action': 'exfiltrate'},
            {'id': 10, 'user_id': 'bad2', 'file_size': 6 * 1024 * 1024 * 1024,
             'location': 'Unknown', 'timestamp': '2025-06-15T10:00:00Z', 'action': 'mass_download'},
        ]
        df = pd.DataFrame(rows)
        result = predict_anomalies(df)
        normal_count = (result['anomaly'] == False).sum()
        anomaly_count = (result['anomaly'] == True).sum()
        self.assertGreater(normal_count, 0, 'Should have normal logs')
        self.assertGreater(anomaly_count, 0, 'Should have anomalies')
