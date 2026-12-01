"""Test the Laifen mode select."""

from dataclasses import replace
from unittest.mock import MagicMock

from laifen_ble import LaifenConnectionError, Mode
import pytest
from pytest_homeassistant.common import MockConfigEntry, snapshot_platform
from syrupy.assertion import SnapshotAssertion

from homeassistant.components.select import (
    ATTR_OPTION,
    ATTR_OPTIONS,
    DOMAIN as SELECT_DOMAIN,
    SERVICE_SELECT_OPTION,
)
from homeassistant.const import ATTR_ENTITY_ID, STATE_UNAVAILABLE, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

from . import setup_integration
from .conftest import STATE

MODE_ENTITY_ID = "select.lftb01_p_1234_mode"


@pytest.fixture
def platforms() -> list[Platform]:
    """Only set up the select platform."""
    return [Platform.SELECT]


@pytest.mark.usefixtures("init_integration")
async def test_select(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
    snapshot: SnapshotAssertion,
) -> None:
    """Test the mode select of a connected toothbrush."""
    await snapshot_platform(hass, entity_registry, snapshot, mock_config_entry.entry_id)


@pytest.mark.usefixtures("init_integration")
async def test_select_mode(hass: HomeAssistant, mock_toothbrush: MagicMock) -> None:
    """Test selecting a mode."""
    await hass.services.async_call(
        SELECT_DOMAIN,
        SERVICE_SELECT_OPTION,
        {ATTR_ENTITY_ID: MODE_ENTITY_ID, ATTR_OPTION: "high_frequency"},
        blocking=True,
    )

    mock_toothbrush.set_mode.assert_awaited_once_with(Mode.HIGH_FREQUENCY)


@pytest.mark.usefixtures("init_integration")
async def test_high_frequency_option_needs_high_frequency(
    hass: HomeAssistant, mock_toothbrush: MagicMock
) -> None:
    """Test that the high frequency mode is only offered when it is turned on."""
    mock_toothbrush.state = replace(STATE, high_frequency=False)
    mock_toothbrush.notify()
    await hass.async_block_till_done()

    assert hass.states.get(MODE_ENTITY_ID).attributes[ATTR_OPTIONS] == [
        "mode_1",
        "mode_2",
        "mode_3",
    ]


@pytest.mark.usefixtures("mock_toothbrush")
async def test_select_unavailable_while_asleep(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    """Test that the mode cannot be selected while the toothbrush is asleep."""
    await setup_integration(hass, mock_config_entry)

    assert hass.states.get(MODE_ENTITY_ID).state == STATE_UNAVAILABLE


@pytest.mark.usefixtures("init_integration")
async def test_select_mode_error(
    hass: HomeAssistant, mock_toothbrush: MagicMock
) -> None:
    """Test that a failed mode change raises a translated error."""
    mock_toothbrush.set_mode.side_effect = LaifenConnectionError

    with pytest.raises(HomeAssistantError) as err:
        await hass.services.async_call(
            SELECT_DOMAIN,
            SERVICE_SELECT_OPTION,
            {ATTR_ENTITY_ID: MODE_ENTITY_ID, ATTR_OPTION: "mode_1"},
            blocking=True,
        )

    assert err.value.translation_key == "communication_error"
