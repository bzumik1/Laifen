"""Test the Laifen switches."""

from dataclasses import replace
from unittest.mock import MagicMock

from laifen_ble import (
    LaifenCommandError,
    LaifenConnectionError,
    LaifenError,
    LaifenMotorError,
    LaifenValueError,
    MotorStatus,
)
import pytest
from pytest_homeassistant.common import MockConfigEntry, snapshot_platform
from syrupy.assertion import SnapshotAssertion

from homeassistant.components.switch import DOMAIN as SWITCH_DOMAIN
from homeassistant.const import (
    ATTR_ENTITY_ID,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_ON,
    STATE_UNAVAILABLE,
    Platform,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er

from . import setup_integration
from .conftest import STATE

BRUSHING_ENTITY_ID = "switch.lftb01_p_1234_brushing"
HIGH_FREQUENCY_ENTITY_ID = "switch.lftb01_p_1234_high_frequency"
REMINDER_ENTITY_ID = "switch.lftb01_p_1234_30_second_reminder"


@pytest.fixture
def platforms() -> list[Platform]:
    """Only set up the switch platform."""
    return [Platform.SWITCH]


@pytest.mark.usefixtures("init_integration")
async def test_switches(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
    snapshot: SnapshotAssertion,
) -> None:
    """Test the switches of a connected toothbrush."""
    await snapshot_platform(hass, entity_registry, snapshot, mock_config_entry.entry_id)


@pytest.mark.parametrize(
    ("entity_id", "service", "method", "args"),
    [
        pytest.param(BRUSHING_ENTITY_ID, SERVICE_TURN_ON, "start", (), id="start"),
        pytest.param(BRUSHING_ENTITY_ID, SERVICE_TURN_OFF, "stop", (), id="stop"),
        pytest.param(
            HIGH_FREQUENCY_ENTITY_ID,
            SERVICE_TURN_ON,
            "set_high_frequency",
            (True,),
            id="high_frequency_on",
        ),
        pytest.param(
            HIGH_FREQUENCY_ENTITY_ID,
            SERVICE_TURN_OFF,
            "set_high_frequency",
            (False,),
            id="high_frequency_off",
        ),
        pytest.param(
            REMINDER_ENTITY_ID,
            SERVICE_TURN_ON,
            "set_reminder_30s",
            (True,),
            id="reminder_on",
        ),
        pytest.param(
            REMINDER_ENTITY_ID,
            SERVICE_TURN_OFF,
            "set_reminder_30s",
            (False,),
            id="reminder_off",
        ),
    ],
)
@pytest.mark.usefixtures("init_integration")
async def test_switch_actions(
    hass: HomeAssistant,
    mock_toothbrush: MagicMock,
    entity_id: str,
    service: str,
    method: str,
    args: tuple[bool, ...],
) -> None:
    """Test turning the switches on and off."""
    await hass.services.async_call(
        SWITCH_DOMAIN, service, {ATTR_ENTITY_ID: entity_id}, blocking=True
    )

    getattr(mock_toothbrush, method).assert_awaited_once_with(*args)


@pytest.mark.parametrize(
    ("service", "method"),
    [
        pytest.param(SERVICE_TURN_ON, "start", id="turn_on"),
        pytest.param(SERVICE_TURN_OFF, "stop", id="turn_off"),
    ],
)
@pytest.mark.parametrize(
    ("error", "error_type", "translation_key"),
    [
        pytest.param(
            LaifenMotorError(0x0F, MotorStatus.CHARGING),
            HomeAssistantError,
            "charging",
            id="charging",
        ),
        pytest.param(
            LaifenMotorError(0x0F, MotorStatus.LOW_BATTERY),
            HomeAssistantError,
            "low_battery",
            id="low_battery",
        ),
        pytest.param(
            LaifenMotorError(0x0F, MotorStatus.MALFUNCTION),
            HomeAssistantError,
            "malfunction",
            id="malfunction",
        ),
        pytest.param(
            LaifenMotorError(0x0F, 0x09),
            HomeAssistantError,
            "command_refused",
            id="unknown_reason",
        ),
        pytest.param(
            LaifenCommandError(0x0F, 0x01),
            HomeAssistantError,
            "command_refused",
            id="command_refused",
        ),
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
async def test_command_errors(
    hass: HomeAssistant,
    mock_toothbrush: MagicMock,
    service: str,
    method: str,
    error: LaifenError,
    error_type: type[HomeAssistantError],
    translation_key: str,
) -> None:
    """Test that refused commands raise translated errors."""
    getattr(mock_toothbrush, method).side_effect = error

    with pytest.raises(HomeAssistantError) as err:
        await hass.services.async_call(
            SWITCH_DOMAIN, service, {ATTR_ENTITY_ID: BRUSHING_ENTITY_ID}, blocking=True
        )

    assert type(err.value) is error_type
    assert err.value.translation_key == translation_key


@pytest.mark.usefixtures("init_integration")
async def test_brushing_switch_on_while_running(
    hass: HomeAssistant, mock_toothbrush: MagicMock
) -> None:
    """Test that the brushing switch is on while the motor runs."""
    mock_toothbrush.state = replace(STATE, running=True)
    mock_toothbrush.notify()
    await hass.async_block_till_done()

    assert hass.states.get(BRUSHING_ENTITY_ID).state == STATE_ON


@pytest.mark.usefixtures("mock_toothbrush")
async def test_switches_unavailable_while_asleep(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    """Test that the switches are unavailable while the toothbrush is asleep."""
    await setup_integration(hass, mock_config_entry)

    assert hass.states.get(BRUSHING_ENTITY_ID).state == STATE_UNAVAILABLE
