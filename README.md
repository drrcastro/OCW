<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/banner_dark.png">
  <source media="(prefers-color-scheme: light)" srcset=".github/assets/banner_light.png">
  <img alt="OpenCarWings — Home Assistant Integration" src=".github/assets/banner_light.png" width="760">
</picture>

<br />
<br />

[![GitHub Release](https://img.shields.io/github/v/release/drrcastro/OCW?style=for-the-badge&logo=github)](https://github.com/drrcastro/OCW/releases)
[![GitHub Activity](https://img.shields.io/github/commit-activity/y/drrcastro/OCW?style=for-the-badge&logo=git)](https://github.com/drrcastro/OCW/commits/main)
[![Marketplace Custom](https://img.shields.io/badge/Marketplace-Custom-18BCF2.svg?style=for-the-badge&logo=homeassistant&logoColor=white)](https://www.home-assistant.io/integrations/marketplace/)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2026.3%2B-18BCF2?style=for-the-badge&logo=homeassistant&logoColor=white)](https://www.home-assistant.io/)

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=drrcastro&repository=OCW&category=integration)

</div>

---

## ✨ Highlights

- **🚗 Remote Vehicle Control:** Start/stop charging, control climate (A/C), lock/unlock doors, flash lights, sound the horn, and remote start/stop.
- **📊 Rich Telemetry & Diagnostics:** State of Charge (SoC), State of Health (SoH), GIDs, remaining energy (kWh), range estimates, TPMS tyre pressures, and Diagnostic Trouble Codes (DTCs).
- **⏰ Native Timer Management:** View active vehicle timers via a `select` entity and create, update, pause, or delete schedules through Home Assistant services.
- **📍 GPS Tracking:** Real-time vehicle location tracking on your Home Assistant map.
- **🔑 Simple UI Setup:** Quick authentication using your Personal API Token with configurable polling intervals.

---

## 📦 Supported Entities

### 📊 Sensors (`sensor`)
- **🔋 Battery & Range:** State of Charge (SoC), State of Charge Display, Range (A/C on / A/C off), Remaining Energy (kWh), Battery Health (SoH), Charge Bars, Capacity Bars, Available GIDs, Maximum GIDs, Battery Counter, Battery Parameter 21, Forced SOC Display, and Battery Lease Contract.
- **⚡ Charging:** Charge Cable (`plugged` / `unplugged`), Charging status, Quick Charging, Charge Finish, Full Charge Time, Limit Charge Time, OBC 6kW time, OBC 6kW Available, Total AC Charges, Total Quick Charges, and Last Charge Energy (kWh, with session details in attributes).
- **❄️ Climate & Thermal:** Cabin Temperature (°C), AC Status, AC Last Started, Battery Heater Available, and Battery Heater Active.
- **🚘 Vehicle State:** Status (`charging`, `running`, `ac_on`, `idle`), Running, Eco Mode, Gear (`Parked`, `Drive`, `Reverse`), Odometer (km), Owner, Last Updated, and Last Requested.
- **📈 Lifetime & Monthly Probe Telemetry:** Lifetime Energy Consumed (kWh), Lifetime Energy Regenerated (kWh), Lifetime Mileage (km), Lifetime Average Speed (km/h), Lifetime Running Time (s), Lifetime A/C Usage (s), Lifetime Headlight Usage (s), Monthly Distance (km, with monthly breakdown in attributes), Monthly Trips, Monthly Drive Time (s), and Monthly Average Speed (km/h).
- **🛣️ Last Trip Telemetry:** Last Trip Distance (km, with full trip summary in attributes), Last Trip Average Speed (km/h), Last Trip Outside Temperature (°C), and Last Trip Battery Temperature (°C).
- **🛞 Health & TPMS:** Tyre Pressure for all four wheels (FL, FR, RL, RR in kPa), TPMS Warning, Maintenance Alert, Health Report Mileage, and Diagnostic Trouble Codes (`DTCs`, with full trouble code details in attributes).
- **📡 TCU & Connectivity:** Signal Level, Mobile Carrier, TCU Model, TCU Serial, TCU Firmware, TCU Type, TCU Version, Navigation Version, Map Version, Probe Odometer, Phone Contacts, Saved Navigation Points, and Probe Last Updated.
### 🔌 Binary Sensors (`binary_sensor`)
- **⚡ Power Available:** Indicates whether external charging power is available to the vehicle.
- **⚠️ Charging Interrupted:** Alerts when an active charging session has been unexpectedly interrupted.
- **👥 Shared Access:** Diagnostic indicator showing whether the vehicle is accessed via shared access (with permissions and window details in attributes).

### 📍 Location (`device_tracker`)
- **🗺️ Car Location:** Tracks the vehicle's physical GPS coordinates (`latitude` / `longitude`), movement state, speed, and heading.

### 🎛️ Controls (`switch`, `button`, `select`)
- **❄️ Climate (`switch`):** Turn A/C On or Off (automatically polls for vehicle confirmation).
- **⏰ Timer Selector (`select`):** Select an active vehicle timer (`Timer ID`) and view all configured timers in its state attributes.
- **🔄 Refresh (`button`):**
  - **OpenCARWINGS Refresh:** Immediately refresh coordinator data from the OpenCARWINGS server.
  - **Refresh Data:** Request an immediate wakeup and data sync directly from the vehicle TCU.
- **🔋 Charging (`button`):** Start Charge (100%), Start Charge 80%.
- **🔊 Horn & Lights (`button`):** Horn, Lights, Horn & Lights, Stop Horn & Lights.
- **🚪 Doors (`button`):** Unlock Doors, Lock Doors *(Requires PIN 🔒)*.
- **🚗 Engine (`button`):** Remote Start, Remote Stop *(Requires PIN 🔒)*.

> [!IMPORTANT]
> Commands marked with *(Requires PIN 🔒)* require a **Command PIN** configured in your OpenCARWINGS account portal and entered in the integration settings.

---

## 🔧 Installation

### Option 1: Home Assistant Marketplace (Recommended)

1. Click the button below, or open **Settings → Marketplace** in Home Assistant *(2026.11+, with your GitHub account connected)* and add `https://github.com/drrcastro/OCW` as a custom repository (Category: **Integration**) via **Add from link** (or the **⋮** menu → **Custom repositories**):

   [![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=drrcastro&repository=OCW&category=integration)

2. Open **OpenCarWings** in the Marketplace and click **Install**.
3. **Restart Home Assistant**.
4. Go to **Settings → Devices & Services → Add Integration** and search for **OpenCarWings**.

> [!NOTE]
> On Home Assistant **2026.10 or earlier**, use **HACS** to add `https://github.com/drrcastro/OCW` as a **Custom Repository** (Category: **Integration**) and click **Download** instead.

### Option 2: Manual Installation

1. Download or clone this repository.
2. Copy the `custom_components/ocw_integration` folder into your Home Assistant `<config>/custom_components/` directory.
3. **Restart Home Assistant**.
4. Go to **Settings → Devices & Services → Add Integration** and search for **OpenCarWings**.

---

## ⚙️ Configuration

Configuration is managed entirely through the Home Assistant UI (and can be updated anytime via the **Configure** button on the integration entry):

- **🔑 API Key** *(Required)*: Your personal API token from the [OpenCARWINGS Portal](https://opencarwings.viaaq.eu) → *Account Settings* → *API Token* (copy the full string in the format `Token xxxxxxxxxxxxxx`).
- **🔒 Command PIN** *(Optional)*: Required only for security-sensitive commands (Doors Lock/Unlock and Remote Start/Stop).
- **⏱️ Scan Interval** *(Default: `15 minutes`)*: Cloud polling interval (`1 min`, `5 min`, `10 min`, `15 min`, `30 min`, `1 h`, `3 h`, `6 h`, `12 h`, or `1 day`).
- **🌐 API Base URL** *(Default: `https://opencarwings.viaaq.eu`)*: Base URL of your OpenCARWINGS server instance.

> [!NOTE]
> All sensors report native metric units (`km`, `kWh`, `°C`, `kPa`) and Home Assistant automatically converts them to match your profile's unit system.

---

## ⏰ Services & Timers

The integration provides four services under the `ocw_integration` domain:

- `ocw_integration.refresh` — Force an immediate refresh of the integration coordinator.
- `ocw_integration.create_timer` — Create a one-time or recurring weekly vehicle timer.
- `ocw_integration.update_timer` — Modify an existing timer or pause/resume it (`enabled: false` / `true`).
- `ocw_integration.delete_timer` — Permanently delete a timer by its `timer_id`.

<details>
<summary><b>📄 View YAML Service Examples</b></summary>

### Create a Weekly Climate Timer (Mon–Fri at 07:30)
```yaml
action: ocw_integration.create_timer
data:
  name: "Morning Cabin Pre-heat"
  time: "07:30:00"
  command_type: "3"       # 3 = Turn A/C on, 2 = Start charging, 6 = Charge to 80%
  timer_type: "1"         # 0 = One time, 1 = Weekly
  enabled: true
  weekday_mon: true
  weekday_tue: true
  weekday_wed: true
  weekday_thu: true
  weekday_fri: true
```

### Pause an Existing Timer Without Deleting It
```yaml
action: ocw_integration.update_timer
data:
  timer_id: 12
  enabled: false
```

### Delete a Timer
```yaml
action: ocw_integration.delete_timer
data:
  timer_id: 12
```

</details>

---

## 🙏 Credits & Acknowledgements

- Original integration base by **@czapeczek** and **@tomeczko**.
- Special thanks to the [OpenCARWINGS](https://github.com/developerfromjokela/opencarwings) project by **@developerfromjokela** for reverse-engineering and maintaining the API that makes this integration possible.
