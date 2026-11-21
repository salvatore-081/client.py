from __future__ import annotations

from deebot_client.commands.json.clean import CleanAreaV2, CleanRoomsV2, CleanV2
from deebot_client.commands.json.work_state import GetWorkState
from deebot_client.events import CleanJobEvent
from deebot_client.hardware.k2iwaq import get_device_info
from deebot_client.models import CleanMode


def test_clean_commands() -> None:
    clean = get_device_info().capabilities.clean
    assert clean.action.command is CleanV2
    assert clean.action.area is not None

    rooms = clean.action.area(CleanMode.SPOT_AREA, [1, 4], 2)
    assert isinstance(rooms, CleanRoomsV2)
    assert rooms._args["content"] == {"type": "freeClean", "value": "1,1;1,4"}

    area = clean.action.area(CleanMode.CUSTOM_AREA, [1.0, 2.0, 3.0, 4.0], 1)
    assert isinstance(area, CleanAreaV2)


def test_clean_job() -> None:
    job = get_device_info().capabilities.clean.job
    assert job is not None
    assert job.event is CleanJobEvent
    assert isinstance(job.get[0], GetWorkState)
