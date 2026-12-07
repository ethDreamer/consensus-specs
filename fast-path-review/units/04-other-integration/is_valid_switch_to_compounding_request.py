def is_valid_switch_to_compounding_request(
    state: BeaconState,
    consolidation_request: ConsolidationRequest,
) -> bool:
    if consolidation_request.source_pubkey != consolidation_request.target_pubkey:
        return False

    # [Modified in PQ:EIP8530]
    source_pubkey = XMSSPubkey(consolidation_request.source_pubkey[16:])
    validator_pubkeys = [validator.pubkey for validator in state.validators]
    if source_pubkey not in validator_pubkeys:
        return False

    source_validator = state.validators[ValidatorIndex(validator_pubkeys.index(source_pubkey))]

    if source_validator.withdrawal_credentials[12:] != consolidation_request.source_address:
        return False

    if not has_eth1_withdrawal_credential(source_validator):
        return False

    current_epoch = get_current_epoch(state)
    if not is_active_validator(source_validator, current_epoch):
        return False

    if source_validator.exit_epoch != FAR_FUTURE_EPOCH:
        return False

    return True
