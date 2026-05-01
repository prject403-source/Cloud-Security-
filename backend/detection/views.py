"""Detection app views."""

import io
import logging
from datetime import datetime

import pandas as pd
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .bootstrap import ensure_user_bootstrap
from .blockchain_service import add_block, ensure_genesis_block, verify_chain_integrity
from .models import BlockchainLog, MigrationLog
from .serializers import BlockchainLogSerializer, MigrationLogSerializer
from .utils import blockchain_integrity_status, generate_sha256, is_blockchain_connected, predict_anomalies

logger = logging.getLogger(__name__)
User = get_user_model()


# =============================================
# PAGE VIEWS
# =============================================


@login_required(login_url="/login/")
@ensure_csrf_cookie
def dashboard_page(request):
    return render(request, "index.html")


@ensure_csrf_cookie
def login_page(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    return render(request, "login.html")


@login_required(login_url="/login/")
@ensure_csrf_cookie
def upload_page(request):
    return render(request, "upload.html")


@login_required(login_url="/login/")
@ensure_csrf_cookie
def results_page(request):
    return render(request, "results.html")


@login_required(login_url="/login/")
@ensure_csrf_cookie
def blockchain_page(request):
    return render(request, "blockchain.html")


@login_required(login_url="/login/")
@ensure_csrf_cookie
def settings_page(request):
    return render(request, "settings.html")


# =============================================
# AUTH API
# =============================================


@api_view(["GET"])
@permission_classes([AllowAny])
def session_status(request):
    if request.user.is_authenticated:
        ensure_user_bootstrap(request.user)
        response = Response(
            {
                "authenticated": True,
                "username": request.user.username,
                "email": request.user.email,
            }
        )
        response["Cache-Control"] = "no-store"
        return response
    response = Response({"authenticated": False})
    response["Cache-Control"] = "no-store"
    return response


@api_view(["POST"])
@permission_classes([AllowAny])
def register_view(request):
    username = (request.data.get("username") or "").strip()
    email = (request.data.get("email") or "").strip().lower()
    password = request.data.get("password") or ""

    if not username or not email or not password:
        return Response({"error": "Username, email, and password are required."}, status=400)

    if User.objects.filter(username=username).exists():
        return Response({"error": "Username is already taken."}, status=400)

    if User.objects.filter(email__iexact=email).exists():
        return Response({"error": "Email is already registered."}, status=400)

    user = User(username=username, email=email)
    try:
        validate_password(password, user=user)
    except ValidationError as exc:
        return Response({"error": " ".join(exc.messages)}, status=400)

    user.set_password(password)
    user.save()

    login(request, user)
    ensure_user_bootstrap(user)
    return Response(
        {
            "message": "Registration successful.",
            "username": user.username,
            "email": user.email,
        },
        status=201,
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def login_view(request):
    username = (request.data.get("username") or "").strip()
    password = request.data.get("password") or ""

    if not username or not password:
        return Response({"error": "Username and password are required."}, status=400)

    user = authenticate(request, username=username, password=password)
    if user is None:
        return Response({"error": "Invalid credentials."}, status=401)

    login(request, user)
    ensure_user_bootstrap(user)
    return Response(
        {
            "message": "Login successful.",
            "username": user.username,
            "email": user.email,
        }
    )


@api_view(["POST"])
def logout_view(request):
    logout(request)
    return Response({"message": "Logged out successfully."})


# =============================================
# UPLOAD API
# =============================================


@api_view(["POST"])
def upload_logs(request):
    file_obj = request.FILES.get("file")
    if file_obj is None:
        return Response({"error": "No file provided. Send a CSV with key 'file'."}, status=400)

    if not file_obj.name.endswith(".csv"):
        return Response({"error": "Only CSV files are accepted."}, status=400)

    try:
        content = file_obj.read()
        df = pd.read_csv(io.BytesIO(content))
    except Exception as exc:
        return Response({"error": f"Could not parse CSV: {exc}"}, status=400)

    df.columns = [col.strip().lower() for col in df.columns]

    required = ["user_id", "file_size", "location", "timestamp", "action"]
    missing = [col for col in required if col not in df.columns]
    if missing:
        return Response(
            {
                "error": f"Missing columns: {missing}",
                "hint": "CSV must have: user_id, file_size, location, timestamp, action",
            },
            status=400,
        )

    logs = []
    malformed_rows = 0

    existing_hashes = set(
        hash_value
        for hash_value in MigrationLog.objects.filter(user=request.user).values_list("hash_value", flat=True)
        if hash_value
    )

    for _, row in df.iterrows():
        try:
            ts = row["timestamp"]
            if not isinstance(ts, datetime):
                ts = pd.to_datetime(ts, utc=True)
            if ts.tzinfo is None:
                ts = timezone.make_aware(ts)

            log = MigrationLog(
                user=request.user,
                actor_id=str(row["user_id"]),
                file_size=int(row["file_size"]),
                location=str(row["location"]),
                timestamp=ts,
                action=str(row["action"]),
            )
            content_hash = generate_sha256(log)
            if content_hash in existing_hashes:
                continue

            log.hash_value = content_hash
            logs.append(log)
            existing_hashes.add(content_hash)
        except Exception as exc:
            logger.warning("Skipping malformed row: %s", exc)
            malformed_rows += 1

    if logs:
        MigrationLog.objects.bulk_create(logs)

    return Response(
        {
            "message": f"Successfully imported {len(logs)} logs.",
            "count": len(logs),
            "skipped": malformed_rows,
        }
    )


# =============================================
# DETECT API
# =============================================


@api_view(["GET"])
def detect_anomalies(request):
    logs_qs = MigrationLog.objects.filter(user=request.user)
    if not logs_qs.exists():
        return Response({"error": "No logs found for this account. Upload a CSV first."}, status=404)

    ensure_genesis_block()

    rows = list(logs_qs.values("id", "actor_id", "file_size", "location", "timestamp", "action"))
    df = pd.DataFrame(rows)
    df = df.rename(columns={"actor_id": "user_id"})
    df = predict_anomalies(df)

    logs_by_id = {log.id: log for log in logs_qs}

    suspicious_count = 0
    normal_count = 0
    new_blocks = 0
    logs_to_update = []

    for _, row in df.iterrows():
        log = logs_by_id[row["id"]]
        log.anomaly = bool(row["anomaly"])
        log.anomaly_score = float(row["anomaly_score"])

        hash_value = generate_sha256(log)
        log.hash_value = hash_value

        _, created = add_block(hash_value)
        if created:
            new_blocks += 1

        if log.anomaly:
            suspicious_count += 1
        else:
            normal_count += 1

        logs_to_update.append(log)

    MigrationLog.objects.bulk_update(
        logs_to_update,
        fields=["anomaly", "anomaly_score", "hash_value"],
        batch_size=500,
    )

    return Response(
        {
            "message": "Detection complete.",
            "total": len(df),
            "suspicious_count": suspicious_count,
            "normal_count": normal_count,
            "new_blocks": new_blocks,
            "blockchain_connected": is_blockchain_connected(),
            "chain_integrity": verify_chain_integrity(),
        }
    )


# =============================================
# RESULTS API
# =============================================


@api_view(["GET"])
def get_results(request):
    ensure_user_bootstrap(request.user)
    qs = MigrationLog.objects.filter(user=request.user)

    anomaly_param = request.GET.get("anomaly")
    if anomaly_param is not None:
        qs = qs.filter(anomaly=anomaly_param == "1")

    total_count = qs.count()

    offset = request.GET.get("offset", 0)
    limit = request.GET.get("limit")

    try:
        offset = int(offset)
    except ValueError:
        offset = 0

    if limit:
        try:
            limit = int(limit)
            qs = qs[offset : offset + limit]
        except ValueError:
            qs = qs[offset:]
    else:
        qs = qs[offset : offset + 1000]

    serializer = MigrationLogSerializer(qs, many=True)
    return Response({"logs": serializer.data, "count": len(serializer.data), "total": total_count})


# =============================================
# BLOCKCHAIN API
# =============================================


def _user_chain_view(user):
    ensure_genesis_block()
    hashes = set(MigrationLog.objects.filter(user=user).values_list("hash_value", flat=True))
    blocks = BlockchainLog.objects.filter(hash_value__in=hashes).order_by("block_number")
    genesis = BlockchainLog.objects.filter(block_number=0)
    return (genesis | blocks).order_by("block_number")


@api_view(["GET"])
def get_blockchain_logs(request):
    ensure_user_bootstrap(request.user)
    blocks = _user_chain_view(request.user)
    serializer = BlockchainLogSerializer(blocks, many=True)

    frontend_blocks = [
        {
            "hash": block["hash_value"],
            "previous_hash": block["previous_hash"],
            "index": block["block_number"],
            "timestamp": block["timestamp"],
            "transaction_id": block["transaction_id"],
        }
        for block in serializer.data
    ]

    return Response(
        {
            "hashes": frontend_blocks,
            "count": len(frontend_blocks),
            "blockchain_connected": True,
            "contract_address": "SIMULATED-CHAIN-NODE",
            "network": "Simulated Blockchain",
            "integrity_ok": blockchain_integrity_status(),
        }
    )


@api_view(["POST"])
def blockchain_verify(request):
    hash_value = (request.data.get("hash") or "").strip()
    if not hash_value:
        return Response({"error": "hash is required."}, status=400)

    allowed_hashes = set(MigrationLog.objects.filter(user=request.user).values_list("hash_value", flat=True))
    block = BlockchainLog.objects.filter(hash_value=hash_value).first()

    if block is None or (hash_value not in allowed_hashes and block.block_number != 0):
        return Response({"exists": False, "block_number": None, "transaction_id": None})

    return Response(
        {
            "exists": True,
            "block_number": block.block_number,
            "transaction_id": block.transaction_id,
        }
    )


@api_view(["GET"])
def blockchain_status(request):
    ensure_user_bootstrap(request.user)
    ensure_genesis_block()
    user_blocks = _user_chain_view(request.user).count()
    return Response(
        {
            "status": "connected",
            "network": "Simulated Blockchain",
            "blocks": user_blocks,
            "integrity_ok": verify_chain_integrity(),
        }
    )


# =============================================
# STATS API
# =============================================


@api_view(["GET"])
def get_stats(request):
    ensure_user_bootstrap(request.user)
    total = MigrationLog.objects.filter(user=request.user).count()
    suspicious = MigrationLog.objects.filter(user=request.user, anomaly=True).count()
    normal = total - suspicious

    user_hashes = MigrationLog.objects.filter(user=request.user).values_list("hash_value", flat=True)
    bc_count = BlockchainLog.objects.filter(hash_value__in=user_hashes).count()

    last_log = MigrationLog.objects.filter(user=request.user).order_by("-timestamp").first()
    last_activity = last_log.timestamp.isoformat() if last_log else None

    return Response(
        {
            "total": total,
            "suspicious": suspicious,
            "normal": normal,
            "blockchain_count": bc_count,
            "last_activity": last_activity,
            "blockchain_connected": True,
            "chain_integrity": verify_chain_integrity(),
        }
    )
