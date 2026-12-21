"""Sensor platform for OpenCARWINGS listing cars."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Optional
import logging

from homeassistant.components.sensor import SensorEntity
from homeassistant.const import ATTR_ATTRIBUTION, PERCENTAGE
from homeassistant.helpers.update_coordinator import CoordinatorEntity

try:
    from homeassistant.helpers.entity import EntityCategory
except Exception:  # pragma: no cover
    class EntityCategory:  # type: ignore
        DIAGNOSTIC = "diagnostic"

try:
    from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
except Exception:  # pragma: no cover
    class SensorDeviceClass:  # type: ignore
        BATTERY = "battery"
        DISTANCE = "distance"
        DURATION = "duration"
        ENERGY = "energy"
        PRESSURE = "pressure"
        SPEED = "speed"
        TEMPERATURE = "temperature"
        TIMESTAMP = "timestamp"
    class SensorStateClass:  # type: ignore
        MEASUREMENT = "measurement"
        TOTAL = "total"
        TOTAL_INCREASING = "total_increasing"

from . import DOMAIN

_LOGGER = logging.getLogger(__name__)


# -----------------------------
# Helpers
# -----------------------------

def _parse_ts(value: str | None):
    if not value:
        return None
    try:
        # support ISO8601 like `2026-01-04T12:00:00Z` or with microseconds `...10.419903Z`
        if value.endswith("Z"):
            try:
                return datetime.strptime(value, "%Y-%m-%dT%H:%M:%S.%fZ").replace(tzinfo=timezone.utc)
            except ValueError:
                return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        return datetime.fromisoformat(value)
    except Exception:
        return None


def _format_dt(dt: datetime | None) -> str | None:
    if not dt:
        return None
    try:
        ts = dt.isoformat()
        if ts.endswith("+00:00"):
            ts = ts.replace("+00:00", "Z")
        return ts
    except Exception:
        return None


def _ev_getter(key: str, fallback: str | None = None) -> Callable[[dict], Any]:
    """Get value from car['ev_info'][key], falling back to car[fallback] or car[key]."""
    def _get(car: dict):
        ev = car.get("ev_info") or {}
        if isinstance(ev, dict) and key in ev:
            return ev.get(key)
        if fallback:
            return car.get(fallback)
        return car.get(key)
    return _get


def _health_getter(key: str) -> Callable[[dict], Any]:
    """Get a value from the vehicle health report."""
    def _get(car: dict):
        health = car.get("veh_health") or {}
        return health.get(key) if isinstance(health, dict) else None
    return _get


def _nested_getter(section: str, key: str) -> Callable[[dict], Any]:
    """Get a value from a nested dictionary section on the car payload."""
    def _get(car: dict):
        block = car.get(section)
        return block.get(key) if isinstance(block, dict) else None
    return _get


def _parse_ts_value(v: Any) -> datetime | None:
    if isinstance(v, datetime):
        return v
    return _parse_ts(v) if isinstance(v, str) else None


def _round_2(v: Any) -> float | None:
    if v is None:
        return None
    try:
        return round(float(v), 2)
    except Exception:
        return None


def _lifetime_attributes(car: dict) -> dict[str, Any]:
    lifetime = car.get("probe_lifetime")
    if not isinstance(lifetime, dict):
        return {}
    return {
        ATTR_ATTRIBUTION: "Data provided by OpenCARWINGS",
        "last_updated": lifetime.get("last_updated"),
    }


def _monthly_attributes(car: dict) -> dict[str, Any]:
    monthly = car.get("probe_monthly")
    if not isinstance(monthly, dict):
        return {}
    return {
        ATTR_ATTRIBUTION: "Data provided by OpenCARWINGS",
        "start": monthly.get("start"),
        "end": monthly.get("end"),
        "consumed_total_wh": monthly.get("consumed_total_wh"),
        "regen_total_wh": monthly.get("regen_total_wh"),
        "average_accel": monthly.get("average_accel"),
        "p_range_freq": monthly.get("p_range_freq"),
        "r_range_freq": monthly.get("r_range_freq"),
        "n_range_freq": monthly.get("n_range_freq"),
        "b_range_freq": monthly.get("b_range_freq"),
    }


def _last_trip_attributes(car: dict) -> dict[str, Any]:
    trip = car.get("probe_last_trip")
    if not isinstance(trip, dict):
        return {}
    return {
        ATTR_ATTRIBUTION: "Data provided by OpenCARWINGS",
        "start_ts": trip.get("start_ts"),
        "end_ts": trip.get("end_ts"),
        "trip_time": trip.get("trip_time"),
        "average_speed": trip.get("average_speed"),
        "max_speed": trip.get("max_speed"),
        "eco_tree_count": trip.get("eco_tree_count"),
        "motor_consumption": trip.get("motor_consumption"),
        "aircon_consumption": trip.get("aircon_consumption"),
        "auxiliary_consumption": trip.get("auxiliary_consumption"),
        "idle_consumption": trip.get("idle_consumption"),
        "regen": trip.get("regen"),
        "outside_temp_start": trip.get("outside_temp_start"),
        "outside_temp_end": trip.get("outside_temp_end"),
        "soh_start": trip.get("soh_start"),
        "soh_end": trip.get("soh_end"),
        "wh_energy_start": trip.get("wh_energy_start"),
        "wh_energy_end": trip.get("wh_energy_end"),
        "bda_avg_temp_start": trip.get("bda_avg_temp_start"),
        "bda_avg_temp_end": trip.get("bda_avg_temp_end"),
        "bda_avg_cell_volt_start": trip.get("bda_avg_cell_volt_start"),
        "bda_min_cell_volt_start": trip.get("bda_min_cell_volt_start"),
        "bda_max_cell_volt_start": trip.get("bda_max_cell_volt_start"),
        "used_preheating": trip.get("used_preheating"),
        "start_odometer": trip.get("start_odometer"),
        "start_latitude": trip.get("start_latitude"),
        "start_longitude": trip.get("start_longitude"),
        "end_latitude": trip.get("end_latitude"),
        "end_longitude": trip.get("end_longitude"),
    }


def _last_charge_attributes(car: dict) -> dict[str, Any]:
    charge = car.get("probe_last_charge")
    if not isinstance(charge, dict):
        return {}
    return {
        ATTR_ATTRIBUTION: "Data provided by OpenCARWINGS",
        "charging_type": charge.get("charging_type"),
        "charging_type_label": charge.get("charging_type_label"),
        "start_time": charge.get("start_time"),
        "end_time": charge.get("end_time"),
        "charge_bars_start": charge.get("charge_bars_start"),
        "charge_bars_end": charge.get("charge_bars_end"),
        "gids_start": charge.get("gids_start"),
        "gids_end": charge.get("gids_end"),
        "batt_avg_cell_volt_start": charge.get("batt_avg_cell_volt_start"),
        "batt_min_cell_volt_start": charge.get("batt_min_cell_volt_start"),
        "batt_max_cell_volt_start": charge.get("batt_max_cell_volt_start"),
        "batt_avg_temp_start": charge.get("batt_avg_temp_start"),
        "batt_min_temp_start": charge.get("batt_min_temp_start"),
        "batt_max_temp_start": charge.get("batt_max_temp_start"),
        "batt_avg_temp_end": charge.get("batt_avg_temp_end"),
        "batt_min_temp_end": charge.get("batt_min_temp_end"),
        "batt_max_temp_end": charge.get("batt_max_temp_end"),
        "latitude": charge.get("latitude"),
        "longitude": charge.get("longitude"),
    }


def _tpms_getter(position: str) -> Callable[[dict], Any]:
    """Get tyre pressure in kPa from API (preferring float over int)."""
    def _get(car: dict):
        health = car.get("veh_health") or {}
        if not isinstance(health, dict):
            return None
        value = health.get(f"tpms_{position}_float")
        if value is not None:
            return value
        value = health.get(f"tpms_{position}")
        try:
            return float(value) if value is not None else None
        except (TypeError, ValueError):
            return None
    return _get

def _to_float(v: Any) -> float | None:
    if v is None:
        return None
    try:
        return float(v)
    except Exception:
        return None


def _round_1(v: Any) -> float | None:
    if v is None:
        return None
    try:
        return round(float(v), 1)
    except Exception:
        return None


def _to_kwh(v: Any) -> float | None:
    value = _to_float(v)
    return round(value / 1000, 2) if value is not None else None


# -----------------------------
# Base per-car entity
# -----------------------------

class OpenCarwingsCarEntity(CoordinatorEntity):
    """Base entity for a single car identified by VIN.

    - merges seed car dict (from initial cars list) with coordinator car dict
      so fields like odometer don't disappear if coordinator payload is missing them
    """

    def __init__(self, coordinator, entry_id: str, vin: str, seed_car: dict | None = None) -> None:
        super().__init__(coordinator)
        self._entry_id = entry_id
        self._vin = vin
        self._seed_car = seed_car or {}

    def _get_car(self) -> dict:
        # Merge: seed -> coordinator (coordinator wins, seed fills missing fields)
        if self.coordinator and getattr(self.coordinator, "data", None):
            for c in self.coordinator.data:
                if c.get("vin") == self._vin:
                    return {**self._seed_car, **(c or {})}
        return self._seed_car or {}

    @property
    def device_info(self) -> dict[str, Any]:
        car = self._get_car()
        return {
            "identifiers": {(DOMAIN, self._vin)},
            "name": car.get("nickname") or car.get("model_name") or "Car",
            "manufacturer": car.get("make") or "Nissan",
            "model": car.get("model_name") or "Leaf",
        }



@dataclass(frozen=True)
class CarSensorSpec:
    key: str
    name: str
    value: Callable[[dict], Any]
    transform: Optional[Callable[[Any], Any]] = None
    device_class: Optional[str] = None
    state_class: Optional[str] = None
    unit_of_measurement: Optional[str] = None
    icon: Optional[str] = None
    entity_category: Optional[str] = None
    attributes: Optional[Callable[[dict], dict[str, Any]]] = None


def _to_int(v: Any) -> int | None:
    if v is None:
        return None
    try:
        return int(v)
    except Exception:
        return None


def _plugged_to_str(v: Any) -> str:
    return "plugged" if bool(v) else "unplugged"


def _gear_to_str(v: Any) -> str | None:
    if v is None:
        return None
    try:
        gear = int(v)
    except (TypeError, ValueError):
        return str(v)
    return {0: "Parked", 1: "Drive", 2: "Reverse"}.get(gear, f"Unknown ({gear})")


SENSOR_ICONS = {
    "range_acon": "mdi:car-speed-limiter",
    "range_acoff": "mdi:car-speed-limiter",
    "soc": "mdi:battery-medium",
    "soc_display": "mdi:battery-medium",
    "charge_bars": "mdi:battery-charging",
    "plugged_in": "mdi:ev-plug-type2",
    "charging": "mdi:battery-charging",
    "charge_finish": "mdi:battery-check",
    "quick_charging": "mdi:flash",
    "ac_status": "mdi:air-conditioner",
    "eco_mode": "mdi:leaf",
    "car_running": "mdi:engine",
    "odometer": "mdi:counter",
    "full_chg_time": "mdi:timer-sand",
    "limit_chg_time": "mdi:timer-cog",
    "obc_6kw": "mdi:ev-station",
    "car_gear": "mdi:car-shift-pattern",
    "soh": "mdi:battery-heart-variant",
    "wh_content": "mdi:lightning-bolt",
    "cap_bars": "mdi:battery-outline",
    "gids": "mdi:battery-arrow-down",
    "counter": "mdi:counter",
    "max_gids": "mdi:battery-arrow-up",
    "param21": "mdi:tune-variant",
    "cabin_temp": "mdi:car-seat-cooler",
    "force_soc_display": "mdi:format-display",
    "obc_6kw_avail": "mdi:ev-station",
    "batt_heater_avail": "mdi:radiator",
    "batt_heater_status": "mdi:radiator",
    "signal_level": "mdi:signal-cellular-3",
    "tcu_model": "mdi:chip",
    "tcu_serial": "mdi:identifier",
    "tcu_ver": "mdi:memory",
    "tcu_type": "mdi:cellphone-cog",
    "tcu_version": "mdi:package-check",
    "navi_version": "mdi:map-marker-path",
    "map_version": "mdi:map",
    "carrier": "mdi:sim",
    "tpms_fl": "mdi:tire",
    "tpms_fr": "mdi:tire",
    "tpms_rl": "mdi:tire",
    "tpms_rr": "mdi:tire",
    "tpms_light": "mdi:tire-alert",
    "maintenance_alert": "mdi:car-wrench",
    "health_mileage": "mdi:clipboard-pulse",
    "ac_last_started": "mdi:air-conditioner",
    "owner_username": "mdi:account",
    "probe_odometer": "mdi:counter",
    "probe_phone_contacts": "mdi:contacts",
    "probe_navi_points_saved": "mdi:map-marker-multiple",
    "probe_last_updated": "mdi:update",
    "probe_lifetime_consumption": "mdi:lightning-bolt",
    "probe_lifetime_regen": "mdi:recycle",
    "probe_lifetime_mileage": "mdi:map-marker-distance",
    "probe_lifetime_average_speed": "mdi:speedometer",
    "probe_lifetime_running_time": "mdi:clock-outline",
    "probe_lifetime_aircon_usage": "mdi:air-conditioner",
    "probe_lifetime_headlight_on_time": "mdi:car-light-high",
    "probe_monthly_distance": "mdi:map-marker-distance",
    "probe_monthly_trips": "mdi:car-multiple",
    "probe_monthly_drive_time": "mdi:timer-outline",
    "probe_monthly_average_speed": "mdi:speedometer",
    "probe_last_trip_distance": "mdi:map-marker-path",
    "probe_last_trip_average_speed": "mdi:speedometer",
    "probe_last_trip_outside_temp": "mdi:thermometer",
    "probe_last_trip_battery_temp": "mdi:thermometer-lines",
    "probe_ac_charge_count": "mdi:ev-plug-type2",
    "probe_qc_charge_count": "mdi:flash",
    "probe_last_charge_energy": "mdi:battery-charging",
}


CAR_SENSORS: list[CarSensorSpec] = [
    CarSensorSpec(
        "range_acon",
        "Range (A/C on)",
        _ev_getter("range_acon"),
        transform=_to_float,
        device_class=SensorDeviceClass.DISTANCE,
        unit_of_measurement="km",
    ),
    CarSensorSpec(
        "range_acoff",
        "Range (A/C off)",
        _ev_getter("range_acoff"),
        transform=_to_float,
        device_class=SensorDeviceClass.DISTANCE,
        unit_of_measurement="km",
    ),
    CarSensorSpec("soc", "State of Charge", _ev_getter("soc"), transform=_round_1, device_class=SensorDeviceClass.BATTERY, unit_of_measurement=PERCENTAGE),
    CarSensorSpec("soc_display", "State of Charge Display", _ev_getter("soc_display"), transform=_round_1, device_class=SensorDeviceClass.BATTERY, unit_of_measurement=PERCENTAGE),
    CarSensorSpec("charge_bars", "Charge Bars", _ev_getter("charge_bars"), transform=_to_int, state_class=SensorStateClass.MEASUREMENT),
    CarSensorSpec("plugged_in", "Charge Cable", _ev_getter("plugged_in"), transform=_plugged_to_str),
    CarSensorSpec("charging", "Charging", _ev_getter("charging")),
    CarSensorSpec("charge_finish", "Charge Finish", _ev_getter("charge_finish")),
    CarSensorSpec("quick_charging", "Quick Charging", _ev_getter("quick_charging")),
    CarSensorSpec("ac_status", "AC Status", _ev_getter("ac_status")),
    CarSensorSpec("eco_mode", "Eco Mode", _ev_getter("eco_mode")),
    CarSensorSpec("car_running", "Running", _ev_getter("car_running")),
    CarSensorSpec("odometer", "Odometer", lambda car: car.get("odometer"), transform=_to_int, device_class=SensorDeviceClass.DISTANCE, unit_of_measurement="km",),
    CarSensorSpec("full_chg_time", "Full Charge Time", _ev_getter("full_chg_time"), transform=_to_int, unit_of_measurement="min"),
    CarSensorSpec("limit_chg_time", "Limit Charge Time", _ev_getter("limit_chg_time"), transform=_to_int, unit_of_measurement="min"),
    CarSensorSpec("obc_6kw", "OBC 6kW", _ev_getter("obc_6kw"), transform=_to_int, unit_of_measurement="min"),
    CarSensorSpec("car_gear", "Gear", _ev_getter("car_gear"), transform=_gear_to_str),
    CarSensorSpec("soh", "Battery Health", _ev_getter("soh"), transform=_round_1, unit_of_measurement=PERCENTAGE),
    CarSensorSpec("wh_content", "Remaining Energy", _ev_getter("wh_content"), transform=_to_kwh, device_class=SensorDeviceClass.ENERGY, unit_of_measurement="kWh"),
    CarSensorSpec("cap_bars", "Capacity Bars", _ev_getter("cap_bars"), transform=_to_int, state_class=SensorStateClass.MEASUREMENT),
    CarSensorSpec("gids", "Available GIDs", _ev_getter("gids"), transform=_to_int, state_class=SensorStateClass.MEASUREMENT),
    CarSensorSpec("counter", "Battery Counter", _ev_getter("counter"), transform=_to_int, state_class=SensorStateClass.MEASUREMENT),
    CarSensorSpec("max_gids", "Maximum GIDs", _ev_getter("max_gids"), transform=_to_int, state_class=SensorStateClass.MEASUREMENT),
    CarSensorSpec("param21", "Battery Parameter 21", _ev_getter("param21"), transform=_to_int),
    CarSensorSpec("cabin_temp", "Cabin Temperature", _ev_getter("cabin_temp"), transform=_to_float, device_class=SensorDeviceClass.TEMPERATURE, unit_of_measurement="°C"),
    CarSensorSpec("force_soc_display", "Forced SOC Display", _ev_getter("force_soc_display")),
    CarSensorSpec("obc_6kw_avail", "OBC 6kW Available", _ev_getter("obc_6kw_avail")),
    CarSensorSpec("batt_heater_avail", "Battery Heater Available", _ev_getter("batt_heater_avail")),
    CarSensorSpec("batt_heater_status", "Battery Heater Active", _ev_getter("batt_heater_status")),
    CarSensorSpec("signal_level", "Signal Level", lambda car: car.get("signal_level"), transform=_to_int),
    CarSensorSpec("tcu_model", "TCU Model", lambda car: car.get("tcu_model")),
    CarSensorSpec("tcu_serial", "TCU Serial", lambda car: car.get("tcu_serial")),
    CarSensorSpec("tcu_ver", "TCU Firmware", lambda car: car.get("tcu_ver")),
    CarSensorSpec("tcu_type", "TCU Type", lambda car: car.get("tcu_type")),
    CarSensorSpec("tcu_version", "TCU Version", lambda car: car.get("tcu_version")),
    CarSensorSpec("navi_version", "Navigation Version", lambda car: car.get("navi_version")),
    CarSensorSpec("map_version", "Map Version", lambda car: car.get("map_version")),
    CarSensorSpec("carrier", "Mobile Carrier", lambda car: car.get("carrier")),
    CarSensorSpec("tpms_fl", "Tyre Pressure Front Left", _tpms_getter("fl"), transform=_to_float, device_class=SensorDeviceClass.PRESSURE, unit_of_measurement="kPa"),
    CarSensorSpec("tpms_fr", "Tyre Pressure Front Right", _tpms_getter("fr"), transform=_to_float, device_class=SensorDeviceClass.PRESSURE, unit_of_measurement="kPa"),
    CarSensorSpec("tpms_rl", "Tyre Pressure Rear Left", _tpms_getter("rl"), transform=_to_float, device_class=SensorDeviceClass.PRESSURE, unit_of_measurement="kPa"),
    CarSensorSpec("tpms_rr", "Tyre Pressure Rear Right", _tpms_getter("rr"), transform=_to_float, device_class=SensorDeviceClass.PRESSURE, unit_of_measurement="kPa"),
    CarSensorSpec("lease_contract", "Battery Lease Contract", _ev_getter("lease_contract")),
    CarSensorSpec("tpms_light", "TPMS Warning", _health_getter("tpms_light")),
    CarSensorSpec("maintenance_alert", "Maintenance Alert", _health_getter("maintenance_alert")),
    CarSensorSpec("health_mileage", "Health Report Mileage", _health_getter("mileage"), transform=_to_float, device_class=SensorDeviceClass.DISTANCE, unit_of_measurement="km"),
    CarSensorSpec(
        "ac_last_started",
        "AC Last Started",
        _ev_getter("ac_last_started"),
        transform=_parse_ts_value,
        device_class=SensorDeviceClass.TIMESTAMP,
    ),
    CarSensorSpec(
        "owner_username",
        "Owner",
        lambda car: car.get("owner_username"),
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    # Probe latest (CRMLatest)
    CarSensorSpec(
        "probe_odometer",
        "Probe Odometer",
        _nested_getter("probe_latest", "odometer"),
        transform=_to_int,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.TOTAL_INCREASING,
        unit_of_measurement="km",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    CarSensorSpec(
        "probe_phone_contacts",
        "Phone Contacts",
        _nested_getter("probe_latest", "phone_contacts"),
        transform=_to_int,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    CarSensorSpec(
        "probe_navi_points_saved",
        "Saved Navigation Points",
        _nested_getter("probe_latest", "navi_points_saved"),
        transform=_to_int,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    CarSensorSpec(
        "probe_last_updated",
        "Probe Last Updated",
        _nested_getter("probe_latest", "last_updated"),
        transform=_parse_ts_value,
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    # Probe lifetime statistics (CRMLifetime)
    CarSensorSpec(
        "probe_lifetime_consumption",
        "Lifetime Energy Consumed",
        _nested_getter("probe_lifetime", "consumption"),
        transform=_to_kwh,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        unit_of_measurement="kWh",
        attributes=_lifetime_attributes,
    ),
    CarSensorSpec(
        "probe_lifetime_regen",
        "Lifetime Energy Regenerated",
        _nested_getter("probe_lifetime", "regen"),
        transform=_to_kwh,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        unit_of_measurement="kWh",
    ),
    CarSensorSpec(
        "probe_lifetime_mileage",
        "Lifetime Mileage",
        _nested_getter("probe_lifetime", "mileage"),
        transform=_round_2,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.TOTAL_INCREASING,
        unit_of_measurement="km",
    ),
    CarSensorSpec(
        "probe_lifetime_average_speed",
        "Lifetime Average Speed",
        _nested_getter("probe_lifetime", "average_speed"),
        transform=_round_1,
        device_class=SensorDeviceClass.SPEED,
        state_class=SensorStateClass.MEASUREMENT,
        unit_of_measurement="km/h",
    ),
    CarSensorSpec(
        "probe_lifetime_running_time",
        "Lifetime Running Time",
        _nested_getter("probe_lifetime", "running_time"),
        transform=_to_int,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.TOTAL_INCREASING,
        unit_of_measurement="s",
    ),
    CarSensorSpec(
        "probe_lifetime_aircon_usage",
        "Lifetime A/C Usage",
        _nested_getter("probe_lifetime", "aircon_usage"),
        transform=_to_int,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.TOTAL_INCREASING,
        unit_of_measurement="s",
    ),
    CarSensorSpec(
        "probe_lifetime_headlight_on_time",
        "Lifetime Headlight Usage",
        _nested_getter("probe_lifetime", "headlight_on_time"),
        transform=_to_int,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.TOTAL_INCREASING,
        unit_of_measurement="s",
    ),
    # Probe latest monthly summary (CRMMonthly)
    CarSensorSpec(
        "probe_monthly_distance",
        "Monthly Distance",
        _nested_getter("probe_monthly", "distance"),
        transform=_round_1,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        unit_of_measurement="km",
        attributes=_monthly_attributes,
    ),
    CarSensorSpec(
        "probe_monthly_trips",
        "Monthly Trips",
        _nested_getter("probe_monthly", "trip_count"),
        transform=_to_int,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    CarSensorSpec(
        "probe_monthly_drive_time",
        "Monthly Drive Time",
        _nested_getter("probe_monthly", "drive_time"),
        transform=_to_int,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        unit_of_measurement="s",
    ),
    CarSensorSpec(
        "probe_monthly_average_speed",
        "Monthly Average Speed",
        _nested_getter("probe_monthly", "average_speed"),
        transform=_round_1,
        device_class=SensorDeviceClass.SPEED,
        state_class=SensorStateClass.MEASUREMENT,
        unit_of_measurement="km/h",
    ),
    # Probe latest trip (CRMTrip)
    CarSensorSpec(
        "probe_last_trip_distance",
        "Last Trip Distance",
        _nested_getter("probe_last_trip", "distance"),
        transform=_round_2,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        unit_of_measurement="km",
        attributes=_last_trip_attributes,
    ),
    CarSensorSpec(
        "probe_last_trip_average_speed",
        "Last Trip Average Speed",
        _nested_getter("probe_last_trip", "average_speed"),
        transform=_round_1,
        device_class=SensorDeviceClass.SPEED,
        state_class=SensorStateClass.MEASUREMENT,
        unit_of_measurement="km/h",
    ),
    CarSensorSpec(
        "probe_last_trip_outside_temp",
        "Last Trip Outside Temperature",
        _nested_getter("probe_last_trip", "outside_temp_end"),
        transform=_round_1,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        unit_of_measurement="°C",
    ),
    CarSensorSpec(
        "probe_last_trip_battery_temp",
        "Last Trip Battery Temperature",
        _nested_getter("probe_last_trip", "bda_avg_temp_end"),
        transform=_round_1,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        unit_of_measurement="°C",
    ),
    CarSensorSpec(
        "probe_ac_charge_count",
        "Total AC Charges",
        _nested_getter("probe_last_trip", "bda_number_ac_charges"),
        transform=_to_int,
        state_class=SensorStateClass.TOTAL_INCREASING,
    ),
    CarSensorSpec(
        "probe_qc_charge_count",
        "Total Quick Charges",
        _nested_getter("probe_last_trip", "bda_number_qc_charges"),
        transform=_to_int,
        state_class=SensorStateClass.TOTAL_INCREASING,
    ),
    # Probe latest charging session (CRMChargeHistory)
    CarSensorSpec(
        "probe_last_charge_energy",
        "Last Charge Energy",
        _nested_getter("probe_last_charge", "power_consumption"),
        transform=_round_1,
        device_class=SensorDeviceClass.ENERGY,
        unit_of_measurement="kWh",
        attributes=_last_charge_attributes,
    ),
]


class CarValueSensor(OpenCarwingsCarEntity, SensorEntity):
    """Generic per-car sensor based on CarSensorSpec."""

    def __init__(self, coordinator, entry_id: str, vin: str, spec: CarSensorSpec, seed_car: dict | None = None) -> None:
        OpenCarwingsCarEntity.__init__(self, coordinator, entry_id, vin, seed_car)
        self._spec = spec
        self._attr_unique_id = f"ocw_integration_{spec.key}_{vin}"
        if spec.device_class:
            self._attr_device_class = spec.device_class
        if spec.state_class:
            self._attr_state_class = spec.state_class
        if spec.unit_of_measurement:
            self._attr_native_unit_of_measurement = spec.unit_of_measurement
        if spec.entity_category:
            self._attr_entity_category = spec.entity_category
        self._attr_icon = spec.icon or SENSOR_ICONS.get(spec.key)

    @property
    def name(self) -> str:
        return self._spec.name

    @property
    def native_value(self):
        car = self._get_car()
        val = self._spec.value(car)

        if self._spec.transform:
            val = self._spec.transform(val)
        return val

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if not self._spec.attributes:
            return None
        return self._spec.attributes(self._get_car())


# -----------------------------
# Status sensor 
# -----------------------------

class CarStatusSensor(OpenCarwingsCarEntity, SensorEntity):
    """High-level status string for the car (charging, running, ac_on, idle)."""

    def __init__(self, coordinator, entry_id: str, vin: str, seed_car: dict | None = None) -> None:
        super().__init__(coordinator, entry_id, vin, seed_car)
        self._attr_unique_id = f"ocw_integration_status_{vin}"
        self._attr_icon = "mdi:car-info"

    @property
    def name(self) -> str:
        return "Status"

    @property
    def native_value(self) -> str:
        car = self._get_car()
        ev = car.get("ev_info", {}) or {}
        if ev.get("charging"):
            return "charging"
        if ev.get("car_running"):
            return "running"
        if ev.get("ac_status"):
            return "ac_on"
        return "idle"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        # Keep this SMALL and SAFE (optional). Remove entirely if you want no attributes.
        car = self._get_car()
        ev = car.get("ev_info", {}) or {}
        return {
            ATTR_ATTRIBUTION: "Data provided by OpenCARWINGS",
            "last_connection": car.get("last_connection"),
            "signal_level": car.get("signal_level"),
            "soc": ev.get("soc"),
            "range_acoff": ev.get("range_acoff"),
        }


class CarDTCStatusSensor(OpenCarwingsCarEntity, SensorEntity):
    """Diagnostic sensor exposing the number and details of reported DTCs."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator, entry_id: str, vin: str, seed_car: dict | None = None) -> None:
        super().__init__(coordinator, entry_id, vin, seed_car)
        self._attr_unique_id = f"ocw_integration_dtc_{vin}"
        self._attr_icon = "mdi:alert-circle"

    @property
    def name(self) -> str:
        return "DTCs"

    @property
    def native_value(self) -> int:
        health = self._get_car().get("veh_health") or {}
        short = health.get("dtc_short") or []
        long = health.get("dtc_long") or []
        return len(short) + len(long) if isinstance(short, list) and isinstance(long, list) else 0

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        health = self._get_car().get("veh_health") or {}
        return {
            ATTR_ATTRIBUTION: "Data provided by OpenCARWINGS",
            "short_codes": health.get("dtc_short") or [],
            "long_codes": health.get("dtc_long") or [],
            "timestamp": health.get("dtc_timestamp"),
        }


# -----------------------------
# Diagnostic sensors
# -----------------------------

class CarVINSensor(OpenCarwingsCarEntity, SensorEntity):
    """Per-car diagnostic sensor reporting the VIN."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator, entry_id: str, vin: str, seed_car: dict | None = None) -> None:
        super().__init__(coordinator, entry_id, vin, seed_car)
        self._attr_unique_id = f"ocw_integration_vin_{vin}"
        self._attr_icon = "mdi:identifier"

    @property
    def name(self) -> str:
        return "VIN"

    @property
    def native_value(self) -> str:
        return self._vin or "unknown"


class CarLastUpdatedSensor(OpenCarwingsCarEntity, SensorEntity):
    """Diagnostic: timestamp provided by the car (ev_info.last_updated or location or last_connection)."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator, entry_id: str, vin: str, seed_car: dict | None = None) -> None:
        super().__init__(coordinator, entry_id, vin, seed_car)
        self._attr_unique_id = f"ocw_integration_last_updated_{vin}"
        self._attr_icon = "mdi:update"

    @property
    def name(self) -> str:
        return "Last Updated"

    @property
    def native_value(self) -> str:
        car = self._get_car()
        ev = car.get("ev_info") or {}
        loc = car.get("location") or {}
        ts = ev.get("last_updated") or loc.get("last_updated") or car.get("last_connection")
        parsed = _parse_ts(ts) if isinstance(ts, str) else None
        if parsed:
            return _format_dt(parsed) or parsed.isoformat()
        return "unknown"


class CarLastRequestedSensor(OpenCarwingsCarEntity, SensorEntity):
    """Diagnostic: last time the integration requested data from the API."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator, entry_id: str, vin: str, seed_car: dict | None = None) -> None:
        super().__init__(coordinator, entry_id, vin, seed_car)
        self._attr_unique_id = f"ocw_integration_last_requested_{vin}"
        self._attr_icon = "mdi:clock-outline"

    @property
    def name(self) -> str:
        return "Last Requested"

    @property
    def native_value(self) -> str:
        coord = self.coordinator
        dt = getattr(coord, "last_update_time", None) if coord else None
        return _format_dt(dt) or "unknown"


# -----------------------------
# Car list sensor
# -----------------------------

class CarListSensor(SensorEntity):
    """Sensor that represents the list of cars for the account."""

    def __init__(self, entry_id: str, cars: list[dict] | None = None, coordinator=None) -> None:
        self._entry_id = entry_id
        self._coordinator = coordinator
        self._cars = cars or []
        self._attr_unique_id = f"ocw_integration_{entry_id}_cars"
        self._attr_icon = "mdi:car-multiple"

    @property
    def name(self) -> str:
        return "OpenCARWINGS Cars"

    @property
    def native_value(self) -> int:
        cars = self._coordinator.data if self._coordinator and self._coordinator.data is not None else self._cars
        return len(cars)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        cars = self._coordinator.data if self._coordinator and self._coordinator.data is not None else self._cars
        return {
            ATTR_ATTRIBUTION: "Data provided by OpenCARWINGS",
            "car_vins": [c.get("vin") for c in cars if c.get("vin")],
        }

    async def async_added_to_hass(self) -> None:
        if self._coordinator:
            unsub = self._coordinator.async_add_listener(self.async_write_ha_state)
            self.async_on_remove(unsub)


# -----------------------------
# Setup
# -----------------------------

async def async_setup_entry(hass, entry, async_add_entities):
    data = hass.data.get(DOMAIN, {}).get(entry.entry_id, {})
    coordinator = data.get("coordinator")
    cars = coordinator.data if coordinator and coordinator.data is not None else data.get("cars", [])

    entities: list[SensorEntity] = []
    entities.append(CarListSensor(entry.entry_id, cars=cars, coordinator=coordinator))

    for car in cars:
        vin = car.get("vin")
        if not vin:
            continue

        # Generic value sensors
        for spec in CAR_SENSORS:
            entities.append(CarValueSensor(coordinator, entry.entry_id, vin, spec, seed_car=car))

        # Status
        entities.append(CarStatusSensor(coordinator, entry.entry_id, vin, seed_car=car))
        entities.append(CarDTCStatusSensor(coordinator, entry.entry_id, vin, seed_car=car))

        # Diagnostics
        entities.append(CarLastUpdatedSensor(coordinator, entry.entry_id, vin, seed_car=car))
        entities.append(CarLastRequestedSensor(coordinator, entry.entry_id, vin, seed_car=car))
        entities.append(CarVINSensor(coordinator, entry.entry_id, vin, seed_car=car))

    async_add_entities(entities)
