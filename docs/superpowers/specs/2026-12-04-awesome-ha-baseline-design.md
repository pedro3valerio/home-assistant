# Awesome HA Baseline Design

## Intent

Integrate a small, local-first baseline from the Awesome Home Assistant catalogue into this Home Assistant Container project. The goal is to improve the existing dashboard for the devices already present, without introducing cloud dependencies or requiring a GitHub/HACS login.

## Scope

The baseline adds four frontend capabilities:

- Xiaomi Vacuum Map Card `v2.4.1` for the existing `vacuum.jarbas` Roborock entity and an authenticated `camera.hall_jarbas_map` map camera.
- Battery State Card `v4.3.0`, filtered to entities with Home Assistant's `battery` device class.
- Mini Graph Card `v0.13.0`, used for existing Shelly power and energy sensors.
- Kiosk Mode `v16.0.0`, enabled for mobile dashboard sessions, with explicit view navigation buttons.

The exported dashboard remains the versioned source of truth. A small runtime synchronizer updates the global Lovelace resource collection and UI-managed dashboard config on the deployment checkout, because `.storage/` is intentionally ignored by Git.

## Goals

- Keep frontend assets local under `/config/www/custom_lovelace/`.
- Pin every downloaded asset to an upstream release.
- Add dashboard cards only for entities verified in the current entity registry.
- Preserve existing dashboard cards and controls.
- Make runtime synchronization repeatable and idempotent.
- Record third-party sources and licenses.

## Non-goals

- Installing HACS or requiring GitHub authentication.
- Adding AI, camera/NVR, MQTT/Zigbee, solar, alarm, or media integrations without matching hardware or credentials.
- Changing the existing Home Assistant automations, custom integrations, or secrets.

## Approaches

1. HACS-first: convenient discovery, but requires a separate GitHub authentication/setup flow and leaves runtime downloads outside the repository. Not selected for this local deployment.
2. CDN resources: minimal files in Git, but breaks the local-first/privacy requirement and depends on third-party availability at dashboard load time. Not selected.
3. Manual pinned assets with a runtime synchronizer: deterministic, offline after download, auditable, and compatible with the current UI-managed dashboard. Selected because it matches the project's Container and Git-backed workflow.

## Constraints and decisions

- Assets are downloaded from the upstream GitHub release pages and retained with exact versions.
- The map card uses a local authenticated camera entity for the image and the existing live-map image entity for calibration metadata; no new vacuum integration is introduced.
- Kiosk Mode is scoped to mobile sessions, hiding the header while preserving sidebar access and explicit view navigation.
- Runtime `.storage/` changes are local deployment state and are never committed.

## Acceptance criteria

- All four pinned assets exist and pass the repository validator.
- The exported dashboard contains the new battery, graph, vacuum map, and kiosk configuration.
- The global runtime Lovelace resource collection has all four resources and loads without unknown-card errors after restart.
- Home Assistant `check_config` and the existing stack validation remain green.
