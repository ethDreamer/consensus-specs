class XMSSSignatures(ByteList):
    """
    The XMSS signatures of the participants of an attestation, concatenated.
    """

    LIMIT = MAX_VALIDATORS_PER_COMMITTEE * MAX_COMMITTEES_PER_SLOT * XMSS_SIGNATURE_SIZE
