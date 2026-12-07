def is_pending_validator(
    pending_deposits: Sequence[PendingDeposit],
    # [Modified in PQ:EIP8530]
    pubkey: XMSSPubkey,
) -> bool:
    """
    Check if a pending deposit is in the queue for the given pubkey.
    """
    for pending_deposit in pending_deposits:
        # [Modified in PQ:EIP8530]
        if compute_deposit_pubkey(pending_deposit.pubkey) == pubkey:
            return True
    return False
