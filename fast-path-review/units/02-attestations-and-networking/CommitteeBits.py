class CommitteeBits(BitVector):
    """
    Bits marking which committees of a slot participate in an attestation.
    """

    LENGTH = MAX_COMMITTEES_PER_SLOT
