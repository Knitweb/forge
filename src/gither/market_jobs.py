"""Knitfield classes for deterministic BT and Vank release verification."""
from knitweb_knitfield import VERIFICATION_UNIFORM, register_job_class

BT_FRAME_VERIFICATION = "gither-bt-frame"
VANK_MARKET_RELEASE_VERIFICATION = "gither-vank-market-release"
for _job in (BT_FRAME_VERIFICATION, VANK_MARKET_RELEASE_VERIFICATION):
    register_job_class(_job, VERIFICATION_UNIFORM)
