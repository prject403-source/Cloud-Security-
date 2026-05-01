"""Simulated blockchain service utilities."""

import time
import uuid

from django.db import transaction

from .models import BlockchainLog


GENESIS_HASH = "GENESIS_BLOCK"


def _generate_transaction_id() -> str:
    return uuid.uuid4().hex


def ensure_genesis_block() -> BlockchainLog:
    """Create genesis block if chain is empty."""
    genesis = BlockchainLog.objects.order_by("block_number").first()
    if genesis:
        return genesis

    return BlockchainLog.objects.create(
        block_number=0,
        previous_hash="0",
        hash_value=GENESIS_HASH,
        transaction_id=_generate_transaction_id(),
    )


def get_last_block() -> BlockchainLog:
    ensure_genesis_block()
    return BlockchainLog.objects.order_by("-block_number").first()


@transaction.atomic
def add_block(hash_value: str, delay_seconds: float = 0.0) -> tuple[BlockchainLog, bool]:
    """Append a block while preserving chain linkage integrity."""
    if delay_seconds > 0:
        time.sleep(delay_seconds)

    ensure_genesis_block()

    # Avoid duplicate hash entries on repeated detection runs.
    existing = BlockchainLog.objects.filter(hash_value=hash_value).order_by("block_number").first()
    if existing:
        return existing, False

    last_block = BlockchainLog.objects.select_for_update().order_by("-block_number").first()

    block = BlockchainLog.objects.create(
        hash_value=hash_value,
        previous_hash=last_block.hash_value,
        block_number=last_block.block_number + 1,
        transaction_id=_generate_transaction_id(),
    )
    return block, True


def verify_chain_integrity() -> bool:
    """Validate previous_hash linkage for all blocks after genesis."""
    blocks = list(BlockchainLog.objects.order_by("block_number"))
    if not blocks:
        return True

    prev_hash = blocks[0].hash_value
    for block in blocks[1:]:
        if block.previous_hash != prev_hash:
            return False
        prev_hash = block.hash_value

    return True
