from pysetup.constants import YEETBLS

from .base import BaseSpecBuilder


class YeetBLSSpecBuilder(BaseSpecBuilder):
    fork: str = YEETBLS

    @classmethod
    def imports(cls, preset_name: str) -> str:
        return f"from eth_consensus_specs.izar import {preset_name} as izar"

    @classmethod
    def deprecate_containers(cls) -> set[str]:
        return {
            "BLSToExecutionChange",
            "BLSToExecutionChanges",
            "LegacyWithdrawalCredential",
            "LegacyWithdrawalCredentials",
            "SignedBLSToExecutionChange",
        }

    @classmethod
    def deprecate_functions(cls) -> set[str]:
        return {
            "is_valid_bls_to_execution_change",
            "process_bls_to_execution_change",
            "upgrade_to_izar",
            "validate_bls_to_execution_change_gossip",
        }

    @classmethod
    def deprecate_constants(cls) -> set[str]:
        return {"DOMAIN_BLS_TO_EXECUTION_CHANGE"}

    @classmethod
    def deprecate_presets(cls) -> set[str]:
        return {"MAX_BLS_TO_EXECUTION_CHANGES"}
