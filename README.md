# Laifen for Home Assistant

The **Laifen** integration lets you monitor and control your [Laifen](https://www.laifentech.com/) Wave electric toothbrush in Home Assistant.
It shows the battery level of the toothbrush and how long you brush, fires an event when a brushing session finishes, and lets you change the mode and its settings.
For example, you can get a notification when the battery runs low, or follow how long each brushing session lasts.

Home Assistant connects to the toothbrush over Bluetooth.
The toothbrush only shows up over Bluetooth while it is awake: after you press its button and while it stays on its charger.
Off the charger, it falls asleep again about a minute after the last button press or after it stops brushing.
Home Assistant connects as soon as the toothbrush wakes up and keeps the connection while it is awake.

The integration is built on the [laifen-ble](https://github.com/bzumik1/laifen-ble) library.

## Supported devices

The following devices are known to be supported by the integration:

- Laifen Wave (`LFTB01-P`), tested with firmware V2.0.93

The following devices are not supported by the integration:

- Other Laifen toothbrushes

## Prerequisites

- Home Assistant 2026.11 or newer.
- [Bluetooth](https://www.home-assistant.io/integrations/bluetooth/) set up in Home Assistant, with a Bluetooth adapter or proxy within range of the toothbrush. The adapter or proxy must support [active connections](https://www.home-assistant.io/connectivity/bluetooth/#connection). An adapter or proxy that can only listen for advertisements cannot connect to the toothbrush. [ESPHome Bluetooth proxies](https://esphome.io/projects/?type=bluetooth) work well for a toothbrush in the bathroom.

<!-- ha-marketplace:exclude-start -->
## Installation

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=bzumik1&repository=Laifen&category=integration)

1. Select the button above to open this repository in the Marketplace of your Home Assistant. If the Marketplace does not know the repository yet, it offers to add it as a custom repository first, which needs a GitHub connection.
2. Select **Install**.
3. Restart Home Assistant if the Marketplace asks you to.
<!-- ha-marketplace:exclude-end -->

## Setup

1. Close the Laifen app on your phone, or turn off Bluetooth on your phone. The toothbrush accepts only one connection, and the app can keep it connected in the background.
2. If you set up the toothbrush in another integration before, delete it from that integration, for the same reason.
3. Press the button of the toothbrush to wake it up.

While the toothbrush is awake, Home Assistant discovers it automatically.
It then shows up under **Settings** > **Devices & services** as **Discovered**, and you can set it up right away.

You can also add it yourself:

[![Open your Home Assistant instance and start setting up the Laifen integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=laifen)

| Option | Description |
| --- | --- |
| Device | The toothbrush to set up. This field only appears when you add the integration yourself, and it lists the toothbrushes that Home Assistant has found over Bluetooth. |

## Entities

### Sensors

| Sensor | Description |
| --- | --- |
| Battery | The battery level of the toothbrush, in percent. |
| Current brushing duration | How long the brushing session in progress has lasted, updated every second. Shows 0 while the toothbrush is not brushing. |
| Last brushing duration | The duration of the last brushing session. The integration ignores runs of the motor shorter than five seconds, such as the short vibrations that confirm a button press. |

The **Battery** and **Last brushing duration** sensors keep their last value while the toothbrush is asleep.

### Event

| Event | Description |
| --- | --- |
| Brushing session | Fires **Brushing finished** when a brushing session finishes, with its `duration` in seconds. |

### Controls

| Entity | Description |
| --- | --- |
| Mode | The brushing mode: Mode 1, Mode 2, Mode 3, or High frequency while **High frequency** is turned on. |
| Strength, Range, Speed | The settings of the active mode. |
| Brushing time | How long the toothbrush brushes, from 60 to 300 seconds, in steps of 30 seconds. |
| Brushing | Starts and stops the motor. |
| High frequency | Adds the high frequency mode. |
| 30-second reminder | Reminds you every 30 seconds to move to the next part of your mouth. |

The controls are only available while the toothbrush is awake.

## Automation example

### Get a notification when the battery is low

Get a message on your phone when the battery of the toothbrush drops below 20%, so you can put it on its charger in time.
Replace the entity IDs in the example with the entity IDs of your own toothbrush and mobile device.

```yaml
alias: "Notify when the toothbrush battery is low"
triggers:
  - trigger: battery.level_crossed_threshold
    target:
      entity_id: sensor.lftb01_p_1234_battery
    options:
      threshold:
        type: below
        value:
          number: 20
actions:
  - action: notify.send_message
    target:
      entity_id: notify.my_device
    data:
      message: >
        Charge the toothbrush, its battery is at
        {{ states('sensor.lftb01_p_1234_battery') }}%.
```

## Data updates

Home Assistant connects when the toothbrush wakes up, and the toothbrush then pushes every change of its state over the connection.
The toothbrush does not push changes of its battery level, so while it stays connected, for example on its charger, the integration polls its state every minute.

## Known limitations

- The toothbrush accepts only one connection at a time. While Home Assistant is connected, which is the whole time the toothbrush sits on its charger, the Laifen app cannot connect, and the other way around.
- While the toothbrush sits on its charger, it permanently uses one of the few connection slots of the Bluetooth adapter or proxy that reaches it.
- Home Assistant measures brushing sessions while it is connected. If a session started before Home Assistant connected, Home Assistant measures it from the moment it connected, so the recorded duration can be shorter than the actual session. Home Assistant does not record sessions while it is not connected.
- If the connection drops during a session and comes back within a minute while the toothbrush still runs, the session continues. If the continued session would then last longer than five minutes, the toothbrush was stopped and started again in between, so Home Assistant records it from the reconnection. If the connection comes back later, Home Assistant only records the rest of the session. If the toothbrush has stopped by the time Home Assistant reconnects, Home Assistant does not record the session.
- Home Assistant does not read the brushing history stored in the toothbrush, because reading it may remove it from the toothbrush before the Laifen app collects it.
- The toothbrush does not report whether it is charging.
- Home Assistant only shows the firmware version on the device page when the toothbrush reports it in a known format.

## Troubleshooting

### The toothbrush does not show up as discovered

Home Assistant does not show the toothbrush as **Discovered**, or when you add it, the setup stops with the message "No devices found on the network".

Home Assistant only finds the toothbrush while it is awake and within range of a Bluetooth adapter or proxy that supports active connections.
The toothbrush does not show up over Bluetooth while the Laifen app is connected to it.

1. Close the Laifen app on your phone, or turn off Bluetooth on your phone.
2. Press the button of the toothbrush to wake it up.
3. Make sure the toothbrush is within range of a Bluetooth adapter or proxy that supports active connections.

### "Failed to connect. Press the button of the toothbrush to wake it up and try again."

Home Assistant could not connect to the toothbrush.
The toothbrush might have fallen asleep, or another device, like your phone, might be connected to it.

1. Close the Laifen app on your phone, or turn off Bluetooth on your phone.
2. Press the button of the toothbrush to wake it up.
3. Try to add the toothbrush again.

### "The firmware of this toothbrush is not supported."

When you add the toothbrush, the setup stops with this message.
For a toothbrush that is already set up, Home Assistant logs a warning like "LFTB01-P-1234 sends a state that is not supported".

The toothbrush reports its state in a format that the integration does not know.
This can happen after a firmware update of the toothbrush.

A newer version of the integration might support the firmware.
Update the integration, and then add the toothbrush again, or press the button of a toothbrush that is already set up to wake it up.
If the newest version does not support it either, [open an issue](https://github.com/bzumik1/Laifen/issues) with the firmware version of your toothbrush.

## Removal

1. Go to **Settings** > **Devices & services** and select **Laifen**.
2. Next to the toothbrush, select the three dots menu, and then select **Delete**.
3. When Home Assistant asks whether to also uninstall Laifen, select **Uninstall**.

## Credits

The protocol is documented by
[marc-alexis-com/laifen-toolbox](https://github.com/marc-alexis-com/laifen-toolbox) and was
first explored by [UrbanTechIO/Laifen](https://github.com/UrbanTechIO/Laifen), from which this
repository is forked.
