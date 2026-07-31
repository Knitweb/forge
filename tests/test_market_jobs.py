from knitweb_knitfield import VERIFICATION_UNIFORM, job_class

from gither.market_jobs import BT_FRAME_VERIFICATION, VANK_MARKET_RELEASE_VERIFICATION


def test_bt_and_vank_verification_jobs_are_registered():
    assert job_class(BT_FRAME_VERIFICATION).verification == VERIFICATION_UNIFORM
    assert job_class(VANK_MARKET_RELEASE_VERIFICATION).verification == VERIFICATION_UNIFORM
