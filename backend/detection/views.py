"""
Detection App Views – All API endpoints
"""
import io
import logging
from datetime import datetime

import pandas as pd
from django.contrib.auth import authenticate
from django.shortcuts import render
from django.utils import timezone
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import MigrationLog, BlockchainRecord
from .serializers import MigrationLogSerializer, BlockchainRecordSerializer
from .utils import (
    predict_anomalies,
    generate_sha256,
    store_hash_on_blockchain,
    get_hashes_from_blockchain,
    is_blockchain_connected,
)

logger = logging.getLogger(__name__)


# =============================================
# PAGE VIEWS — serve HTML templates
# =============================================

def dashboard_page(request):
    return render(request, 'index.html')

def login_page(request):
    return render(request, 'login.html')

def upload_page(request):
    return render(request, 'upload.html')

def results_page(request):
    return render(request, 'results.html')

def blockchain_page(request):
    return render(request, 'blockchain.html')

def settings_page(request):
    return render(request, 'settings.html')


# =============================================
# AUTH
# =============================================

@api_view(['POST'])
@permission_classes([AllowAny])
def login_view(request):
    """POST /api/auth/login/ — Returns DRF token."""
    username = request.data.get('username', '').strip()
    password = request.data.get('password', '').strip()

    if not username or not password:
        return Response({'error': 'Username and password required.'}, status=400)

    user = authenticate(username=username, password=password)
    if user is None:
        return Response({'error': 'Invalid credentials.'}, status=401)

    token, _ = Token.objects.get_or_create(user=user)
    return Response({
        'token': token.key,
        'username': user.username,
        'message': f'Welcome, {user.username}!'
    })


# =============================================
# UPLOAD
# =============================================

@api_view(['POST'])
def upload_logs(request):
    """
    POST /api/upload/
    Accepts a CSV file and bulk-creates MigrationLog records.
    """
    file_obj = request.FILES.get('file')
    if file_obj is None:
        return Response({'error': 'No file provided. Send a CSV with key "file".'}, status=400)

    if not file_obj.name.endswith('.csv'):
        return Response({'error': 'Only CSV files are accepted.'}, status=400)

    try:
        content = file_obj.read()
        df = pd.read_csv(io.BytesIO(content))
    except Exception as e:
        return Response({'error': f'Could not parse CSV: {e}'}, status=400)

    # Normalise column names
    df.columns = [c.strip().lower() for c in df.columns]

    required = ['user_id', 'file_size', 'location', 'timestamp', 'action']
    missing = [c for c in required if c not in df.columns]
    if missing:
        return Response({
            'error': f'Missing columns: {missing}',
            'hint': 'CSV must have: user_id, file_size, location, timestamp, action'
        }, status=400)

    logs = []
    errors = 0
    
    # Simple Deduplication: store existing composite keys
    # Filter out None values since hash_value can be blank before detection
    existing_hashes = set(
        h for h in MigrationLog.objects.values_list('hash_value', flat=True)
        if h is not None and h != ''
    )
    
    for _, row in df.iterrows():
        try:
            ts = row['timestamp']
            if not isinstance(ts, datetime):
                ts = pd.to_datetime(ts, utc=True)
            if ts.tzinfo is None:
                ts = timezone.make_aware(ts)

            # Creating an instance just to hash it without saving yet
            log = MigrationLog(
                user_id=str(row['user_id']),
                file_size=int(row['file_size']),
                location=str(row['location']),
                timestamp=ts,
                action=str(row['action']),
            )
            
            # Compute hash for dedup AND persist it on the record
            content_hash = generate_sha256(log)
            if content_hash in existing_hashes:
                continue  # Skip duplicates
            
            log.hash_value = content_hash  # Store hash so future dedup works
            logs.append(log)
            existing_hashes.add(content_hash)  # prevent intra-csv duplicates
        except Exception as e:
            logger.warning(f"Skipping malformed row: {e}")
            errors += 1

    if logs:
        MigrationLog.objects.bulk_create(logs)
        
    return Response({
        'message': f'Successfully imported {len(logs)} logs.',
        'count': len(logs),
        'skipped': errors,
    }, status=200)


# =============================================
# DETECT
# =============================================

@api_view(['GET'])
def detect_anomalies(request):
    """
    GET /api/detect/
    Run trained Isolation Forest + rule-based hybrid on all logs.
    Generates SHA-256 hashes for suspicious logs and stores them on blockchain.

    PERFORMANCE:
      - Single DB query to fetch all logs
      - Dict lookup instead of per-row DB query (O(1) vs N+1)
      - bulk_update for batch saving
    """
    logs_qs = MigrationLog.objects.all()
    if not logs_qs.exists():
        return Response({'error': 'No logs found. Upload a CSV first.'}, status=404)

    # Build DataFrame from all logs
    rows = list(logs_qs.values('id', 'user_id', 'file_size', 'location', 'timestamp', 'action'))
    df = pd.DataFrame(rows)

    # Run AI detection (hybrid: trained model + rule-based boost)
    df = predict_anomalies(df)

    # Build a dict of log objects for O(1) lookup (avoids N+1 queries)
    logs_by_id = {log.id: log for log in logs_qs}

    # Existing blockchain records (one query instead of N)
    existing_bc_log_ids = set(
        BlockchainRecord.objects.values_list('log_id', flat=True)
    )

    normal_count = 0
    suspicious_count = 0
    new_blockchain = 0
    logs_to_update = []
    bc_records_to_create = []

    for _, row in df.iterrows():
        log = logs_by_id[row['id']]
        log.anomaly = bool(row['anomaly'])
        log.anomaly_score = float(row['anomaly_score'])

        if log.anomaly:
            suspicious_count += 1
            # Generate SHA-256 hash
            h = generate_sha256(log)
            log.hash_value = h

            # Queue blockchain record if not already exists
            if log.id not in existing_bc_log_ids:
                bc_result = store_hash_on_blockchain(h)
                block_index = BlockchainRecord.objects.count() + len(bc_records_to_create)
                bc_records_to_create.append(BlockchainRecord(
                    log=log,
                    hash_value=h,
                    block_index=block_index,
                    transaction_hash=bc_result.get('tx_hash'),
                    on_chain=bc_result.get('on_chain', False),
                ))
                new_blockchain += 1
        else:
            normal_count += 1

        logs_to_update.append(log)

    # Batch update all logs at once (instead of N individual saves)
    MigrationLog.objects.bulk_update(
        logs_to_update,
        fields=['anomaly', 'anomaly_score', 'hash_value'],
        batch_size=500,
    )

    # Batch create blockchain records
    if bc_records_to_create:
        BlockchainRecord.objects.bulk_create(bc_records_to_create, batch_size=500)

    return Response({
        'message': 'Detection complete.',
        'total': len(df),
        'suspicious_count': suspicious_count,
        'normal_count': normal_count,
        'new_blockchain_records': new_blockchain,
        'blockchain_connected': is_blockchain_connected(),
    })


# =============================================
# RESULTS
# =============================================

@api_view(['GET'])
def get_results(request):
    """
    GET /api/results/
    Optional query params: anomaly=1|0, limit=N, offset=N
    """
    qs = MigrationLog.objects.all()

    anomaly_param = request.GET.get('anomaly')
    if anomaly_param is not None:
        qs = qs.filter(anomaly=anomaly_param == '1')
        
    total_count = qs.count()

    offset = request.GET.get('offset', 0)
    limit = request.GET.get('limit')
    
    try:
        offset = int(offset)
    except ValueError:
        offset = 0

    if limit:
        try:
            limit = int(limit)
            qs = qs[offset:offset+limit]
        except ValueError:
            qs = qs[offset:]
    else:
        qs = qs[offset:offset+1000] # Default limit to prevent loading millions

    serializer = MigrationLogSerializer(qs, many=True)
    return Response({
        'logs': serializer.data, 
        'count': len(serializer.data),
        'total': total_count
    })


# =============================================
# BLOCKCHAIN
# =============================================

@api_view(['GET'])
def get_blockchain_logs(request):
    """
    GET /api/blockchain/
    Returns hashes from DB (with on-chain flag) plus Ganache hashes if available.
    """
    connected = is_blockchain_connected()
    contract_address = ''
    network = 'Local DB'

    on_chain_hashes = []
    if connected:
        on_chain_hashes = get_hashes_from_blockchain()
        network = 'Ganache (Local)'
        from django.conf import settings
        contract_address = getattr(settings, 'CONTRACT_ADDRESS', '')

    # DB records (fallback / merged)
    db_records = BlockchainRecord.objects.all()
    serializer = BlockchainRecordSerializer(db_records, many=True)
    db_hashes = serializer.data

    # Merge: prefer DB records (have metadata), supplement with on-chain only hashes
    result_hashes = db_hashes

    # Add any on-chain hashes not in DB
    db_hash_set = {r['hash_value'] for r in db_hashes}
    for i, h in enumerate(on_chain_hashes):
        if h not in db_hash_set:
            result_hashes.append({
                'hash_value': h,
                'block_index': i,
                'transaction_hash': None,
                'stored_at': None,
                'on_chain': True,
                'user_id': None,
                'action': None,
            })

    # Rename for frontend compatibility
    frontend_hashes = []
    for r in result_hashes:
        frontend_hashes.append({
            'hash': r['hash_value'],
            'index': r.get('block_index', 0),
            'timestamp': r.get('stored_at'),
            'user_id': r.get('user_id'),
            'action': r.get('action'),
            'on_chain': r.get('on_chain', False),
            'tx_hash': r.get('transaction_hash'),
        })

    return Response({
        'hashes': frontend_hashes,
        'count': len(frontend_hashes),
        'blockchain_connected': connected,
        'contract_address': contract_address,
        'network': network,
    })


# =============================================
# STATS
# =============================================

@api_view(['GET'])
def get_stats(request):
    """GET /api/stats/ — Dashboard summary numbers."""
    total = MigrationLog.objects.count()
    suspicious = MigrationLog.objects.filter(anomaly=True).count()
    normal = total - suspicious
    bc_count = BlockchainRecord.objects.count()

    # Get last activity timestamp
    last_log = MigrationLog.objects.order_by('-timestamp').first()
    last_activity = last_log.timestamp.isoformat() if last_log else None

    return Response({
        'total': total,
        'suspicious': suspicious,
        'normal': normal,
        'blockchain_count': bc_count,
        'last_activity': last_activity,
        'blockchain_connected': is_blockchain_connected(),
    })
