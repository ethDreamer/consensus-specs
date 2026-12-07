class CommitteeBits(BitVector):
    """
    Bits marking which committees of a slot participate in an attestation.
    """

    # [Modified in PQ:EIP8530]
    LENGTH = MAX_COMMITTEES_PER_SLOT_PQ
