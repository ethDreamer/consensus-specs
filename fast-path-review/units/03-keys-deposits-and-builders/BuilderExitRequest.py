class BuilderExitRequest(Container):
    source_address: ExecutionAddress
    # [Modified in PQ:EIP8530]
    pubkey: Bytes48
