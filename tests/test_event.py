"""Test the Laifen brushing event."""

from dataclasses import replace
from unittest.mock import MagicMock

import pytest
from pytest_homeassistant.common import MockConfigEntry, snapshot_platform
from syrupy.assertion import SnapshotAssertion

from homeassistant.components.event import ATTR_EVENT_TYPE
from homeassistant.const import STATE_UNKNOWN, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .conftest import SESSION, STATE

EVENT_ENTITY_ID = "event.lftb01_p_1234_brushing_session"


@pytest.fixture
def platforms() -> list[Platform]:
    """Only set up the event platform."""
    return [Platform.EVENT]


@pytest.mark.usefixtures("init_integration")
async def test_event(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
    snapshot: SnapshotAssertion,
) -> None:
    """Test the brushing event before any session finished."""
    await snapshot_platform(hass, entity_registry, snapshot, mock_config_entry.entry_id)


@pytest.mark.usefixtures("init_integration")
async def test_brushing_finished(
    hass: HomeAssistant, mock_toothbrush: MagicMock
) -> None:
    """Test that a finished session fires the event once."""
    mock_toothbrush.last_session = SESSION
    mock_toothbrush.notify()
    await hass.async_block_till_done()

    state = hass.states.get(EVENT_ENTITY_ID)
    assert state.state != STATE_UNKNOWN
    assert state.attributes[ATTR_EVENT_TYPE] == "brushing_finished"
    assert state.attributes["duration"] == 124
    fired_at = state.state

    mock_toothbrush.state = replace(STATE, battery_level=90)
    mock_toothbrush.notify()
    await hass.async_block_till_done()

    assert hass.states.get(EVENT_ENTITY_ID).state == fired_at

    mock_toothbrush.last_session = replace(SESSION, duration=95)
    mock_toothbrush.notify()
    await hass.async_block_till_done()

    assert hass.states.get(EVENT_ENTITY_ID).attributes["duration"] == 95
