"""Test the Laifen numbers."""

from dataclasses import replace
from unittest.mock import MagicMock

from laifen_ble import LaifenConnectionError, LaifenError, LaifenValueError, Mode
import pytest
from pytest_homeassistant.common import MockConfigEntry, snapshot_platform
from syrupy.assertion import SnapshotAssertion

from homeassistant.components.number import (
    ATTR_MAX,
    ATTR_MIN,
    ATTR_VALUE,
    DOMAIN as NUMBER_DOMAIN,
    SERVICE_SET_VALUE,
)
from homeassistant.const import ATTR_ENTITY_ID, STATE_UNAVAILABLE, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er

from . import setup_integration
from .conftest import STATE

STRENGTH_ENTITY_ID = "number.lftb01_p_1234_strength"
BRUSHING_TIME_ENTITY_ID = "number.lftb01_p_1234_brushing_time"


@pytest.fixture
def platforms() -> list[Platform]:
    """Only set up the number platform."""
    return [Platform.NUMBER]


@pytest.mark.usefixtures("init_integration")
async def test_numbers(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
    snapshot: SnapshotAssertion,
) -> None:
    """Test the numbers of a connected toothbrush."""
    await snapshot_platform(hass, entity_registry, snapshot, mock_config_entry.entry_id)


@pytest.mark.parametrize(
    ("entity_id", "method", "value", "expected"),
    [
        pytest.param(STRENGTH_ENTITY_ID, "set_strength", 5, 5, id="strength"),
        pytest.param("number.lftb01_p_1234_range", "set_range", 5, 5, id="range"),
        pytest.param("number.lftb01_p_1234_speed", "set_speed", 4.6, 5, id="speed"),
        pytest.param(
            BRUSHING_TIME_ENTITY_ID,
            "set_brushing_time",
            149.6,
            150,
            id="brushing_time",
        ),
    ],
)
@pytest.mark.usefixtures("init_integration")
async def test_set_value(
    hass: HomeAssistant,
    mock_toothbrush: MagicMock,
    entity_id: str,
    method: str,
    value: float,
    expected: int,
) -> None:
    """Test changing a setting of the toothbrush."""
    await hass.services.async_call(
        NUMBER_DOMAIN,
        SERVICE_SET_VALUE,
        {ATTR_ENTITY_ID: entity_id, ATTR_VALUE: value},
        blocking=True,
    )

    set_value = getattr(mock_toothbrush, method)
    set_value.assert_awaited_once_with(expected)
    assert type(set_value.await_args.args[0]) is int


@pytest.mark.parametrize(
    ("error", "error_type", "translation_key"),
    [
        pytest.param(
            LaifenConnectionError(),
            HomeAssistantError,
            "communication_error",
            id="communication_error",
        ),
        pytest.param(
            LaifenValueError(),
            ServiceValidationError,
            "invalid_value",
            id="invalid_value",
        ),
    ],
)
@pytest.mark.usefixtures("init_integration")
async def test_set_value_errors(
    hass: HomeAssistant,
    mock_toothbrush: MagicMock,
    error: LaifenError,
    error_type: type[HomeAssistantError],
    translation_key: str,
) -> None:
    """Test that a refused change raises a translated error."""
    mock_toothbrush.set_brushing_time.side_effect = error

    with pytest.raises(HomeAssistantError) as err:
        await hass.services.async_call(
            NUMBER_DOMAIN,
            SERVICE_SET_VALUE,
            {ATTR_ENTITY_ID: BRUSHING_TIME_ENTITY_ID, ATTR_VALUE: 75},
            blocking=True,
        )

    assert type(err.value) is error_type
    assert err.value.translation_key == translation_key


@pytest.mark.usefixtures("init_integration")
async def test_strength_limits_in_high_frequency(
    hass: HomeAssistant, mock_toothbrush: MagicMock
) -> None:
    """Test that the strength limits follow the active mode."""
    mock_toothbrush.state = replace(STATE, mode=Mode.HIGH_FREQUENCY)
    mock_toothbrush.notify()
    await hass.async_block_till_done()

    state = hass.states.get(STRENGTH_ENTITY_ID)
    assert state.state == "20"
    assert state.attributes[ATTR_MIN] == 11
    assert state.attributes[ATTR_MAX] == 20


@pytest.mark.usefixtures("mock_toothbrush")
async def test_numbers_unavailable_while_asleep(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    """Test that the settings cannot be changed while the toothbrush is asleep."""
    await setup_integration(hass, mock_config_entry)

    state = hass.states.get(STRENGTH_ENTITY_ID)
    assert state.state == STATE_UNAVAILABLE
    assert state.attributes[ATTR_MIN] == 1
    assert state.attributes[ATTR_MAX] == 10
