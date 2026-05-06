"""trustmark-score — reference scoring service for the Elephant Accountability Trustmark.

The canonical Trustmark spec lives at https://github.com/elephant-accountability/trustmark.
This package mirrors the gate logic used by Elephant Accountability's issuance pipeline,
exposed as a pip-installable library for self-audits and CI gating.

Pre-release status. Public API is the ``issue`` function and the dataclasses in
``trustmark_score.types``. Internal modules may change without notice until v0.1.0.
"""

from trustmark_score.issuer import issue
from trustmark_score.types import GateDecision, IssuanceResult, IssuedTier

__version__ = "0.1.0"
__all__ = ["issue", "GateDecision", "IssuanceResult", "IssuedTier"]
