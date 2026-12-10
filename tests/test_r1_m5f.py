"""Brief M5f of r1-runner-core, session's rulings, each red at the commit before its fix.

M5f-R7 (F5, second half): `deliver` reads the eight names a landing drops from where M5 left
`DROPPED`, the core's `land`, through session's re-export; no written-out copy.
"""

import sys

import pytest

from agentik_runner import land as core_land
from claude_session import deliver, land


def test_m5f_r7_deliver_reads_dropped():
    assert deliver.DROP is core_land.DROPPED
    assert land.DROPPED is core_land.DROPPED
    assert len(core_land.DROPPED) == 8


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
