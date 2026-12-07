class WithdrawalRequest(Container):
    source_address: ExecutionAddress
    # [Modified in PQ:EIP8530]
    validator_pubkey: Bytes48
    amount: Gwei
