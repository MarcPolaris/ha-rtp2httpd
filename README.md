<div align="center">

# rtp2httpd

**A first-class Home Assistant integration for rtp2httpd IPTV gateways**<br>
**rtp2httpd · Home Assistant 深度集成**

*Local-first · Multicast to HTTP unicast · Live channels · Per-client monitoring*

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2024.1%2B-41BDF5.svg)](https://www.home-assistant.io/)
[![Version](https://img.shields.io/github/v/release/MarcPolaris/rtp2httpd)](https://github.com/MarcPolaris/rtp2httpd/releases)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=MarcPolaris&repository=rtp2httpd&category=integration)


**English** | [简体中文](README.zh-Hans.md)
</div>

---

Connect [rtp2httpd](https://github.com/stackia/rtp2httpd) — an IPTV gateway that converts multicast RTP/RTSP/HLS into HTTP unicast, typically running on an iStoreOS / OpenWrt side router — into Home Assistant: monitor service health in real time, control the service, see every connected playback device, and optionally watch live channels right from your dashboard.

The status and control APIs were verified against the rtp2httpd source (`src/status.c`, `src/connection.c`): `GET /status/sse` for state, `POST /status/api/*` for control, default port **5140**.

### Contents

| <div align="center">Section</div> | <div align="center">What you'll find</div> |
| :-- | :-- |
| [Features](#features) | Entities: sensors, buttons, select, optional media players & cameras |
| [Installation](#installation) | HACS or manual install |
| [Configuration](#configuration) | Connection settings and options |
| [Usage examples](#usage-examples) | Dashboard cards, automations, voice control |
| [Control API mapping](#control-api-mapping) | HA entities ↔ rtp2httpd native endpoints |
| [Troubleshooting](#troubleshooting) | Common symptoms and fixes |
| [Data flow](#data-flow) | How data travels from multicast to HA |
| [Verification](#verification) | Real-world test environment |

### Features

| Type | Entity | Description |
|---|---|---|
| sensor | `Service status` | Running/offline (**always available**); attributes include version, log level, start time, worker details, last error |
| sensor | `Uptime` | Service uptime shown as `X天 X小时` (coarse-grained, no per-second churn); exact seconds kept as attributes |
| sensor | `Max clients` | Configured client limit |
| sensor | `Workers` | Worker count (attributes list each worker's PID, connections and bandwidth) |
| sensor | `Online clients` | Number of active streaming sessions |
| sensor | `Total bandwidth` | Aggregated streaming bandwidth (**Mbps**; MB/s kept as an attribute) |
| sensor | `Total traffic` | Total bytes sent since start (**GB**; raw bytes and a human-readable value as attributes) |
| sensor | `Client <IP>` (dynamic) | One per **connected device** (aggregated by IP — stable across port changes): state (streaming/connecting/…; multiple flows show "N flows"), channel, bandwidth, queue, drops; `sessions` attribute lists every session |
| sensor | `Client <IP> channel` (dynamic) | One per connected device: channel currently playing; catch-up/HLS shows "Catch-up"; multiple channels show "N flows" |
| binary_sensor | `Service online` | Always available — ideal for offline automations |
| button | `Reload config` / `Restart workers` / `Clear logs` | Equivalent to SIGHUP / SIGUSR1 / log cleanup |
| button | `Disconnect <IP>` (dynamic) | Force-disconnect all connections of that device (IP is banned for 5 s) |
| select | `Log level` | Fatal (0) ~ Debug (4), applied at runtime |
| media_player | One per channel (optional) | Logical player for services, automations and voice |
| camera | One per channel (optional) | Watch live TV on your dashboard (via HA `stream`) |

Dynamic entities are created automatically as clients connect and **fully removed** when they leave (entity registry entries included) — no zombie "unavailable" entities left on the device page.

### Installation

**HACS (recommended)**

1. HACS → ⋮ menu → **Custom repositories** → add `https://github.com/MarcPolaris/rtp2httpd`, category **Integration**
2. Search for `rtp2httpd`, install, restart HA

**Manual**

Copy the whole `custom_components/rtp2httpd/` directory into `<config>/custom_components/rtp2httpd/`, then restart HA.

> Requires Home Assistant ≥ 2024.1. The `stream` integration is loaded automatically as a dependency.

### Configuration

Settings → Devices & Services → Add Integration → search `rtp2httpd`:

| Field | Value |
|---|---|
| Instance name | e.g. `rtp2httpd` |
| Host | `192.168.2.2` (your iStoreOS side router) |
| Port | `5140` (or your custom port) |
| r2h-token | Required only if rtp2httpd has `r2h-token` configured |

After adding, status/control/client entities appear immediately. For live channels enable `Create media player entities` / `Create camera entities` in **Options** and pick the channels to import.

#### Options

| Option | Default | Description |
|---|---|---|
| Playlist URL | `http://<host>:<port>/playlist.m3u` | Channel source — usually leave as is |
| Status URL | `http://<host>:<port>/status/sse` | Status polling URL (adjust if you changed `status-page-path`) |
| Channel name source | empty | An M3U that **contains the raw `rtp://` / `udp://` multicast addresses**, used to resolve in-flight URLs like `/rtp/238.1.78.210:7552` into channel names. Without it, `Client <IP> channel` shows the multicast address instead. **Read once at startup** (the mapping lives in memory — no polling, no disk writes); re-save the options after editing the list to rebuild it |
| Channel list refresh | 3600 s | Applies after channel changes |
| Status polling interval | 10 s | How often clients/bandwidth refresh |
| Create media player entities | off | One media_player per channel |
| Create camera entities | off | One camera per channel (live view on the dashboard) |
| Camera snapshot | off | Thumbnails via `?snapshot=1` — **requires `ffmpeg-path` on rtp2httpd**; heavy CPU on OpenWrt, keep off with many channels |

> "Channel name source" is **not** the same as "Playlist URL": `/playlist.m3u` is rtp2httpd's **rewritten** list (URLs become `/group/channel name`), so it carries no multicast addresses. To resolve channel names you need rtp2httpd's raw `external-m3u` file. On iStoreOS a common practice is to put the raw list in the web root, e.g. `http://192.168.2.2/iptv.m3u`.

Saving the options reloads the integration automatically.

### Usage examples

**Dashboard: client monitoring card**

```yaml
type: entities
entities:
  - sensor.rtp2httpd_service_status
  - sensor.rtp2httpd_client_count
  - sensor.rtp2httpd_bandwidth
  - sensor.rtp2httpd_total_bytes
  - button.rtp2httpd_reload_config
  - select.rtp2httpd_log_level
```

(Actual entity IDs may differ — check **Settings → Entities**.)

**Automation: notify when a client disconnects**

```yaml
trigger:
  - platform: state
    entity_id: sensor.rtp2httpd_client_count
notification:
  message: "rtp2httpd online clients: {{ states('sensor.rtp2httpd_client_count') }}"
```

**Automation: reload config every 6 hours (e.g. external M3U updates)**

```yaml
trigger:
  - platform: time_pattern
    hours: "/6"
action:
  - service: button.press
    target:
      entity_id: button.rtp2httpd_reload_config
```

**Voice channel switching (requires media player entities)**

Expose `media_player.rtp2httpd_cctv_1` and friends to Assist, set the alias to the channel name, and say "play CCTV-1".

### Control API mapping

| HA entity | rtp2httpd API | Equivalent |
|---|---|---|
| Reload config | `POST /status/api/reload-config` | SIGHUP |
| Restart workers | `POST /status/api/restart-workers` | SIGUSR1 |
| Clear logs | `POST /status/api/clear-logs` | — |
| Disconnect \<IP\> | `POST /status/api/disconnect` (body `client_id=`) | Disconnect + 5 s IP ban |
| Log level | `PUT /status/api/log-level` (body `level=0~4`) | Applied at runtime |

> rtp2httpd's HTTP API has **no** start/stop-service endpoint (that's OpenWrt service management via SSH/init.d). All "switch-like" entities here are runtime controls; for full service start/stop pair this integration with HA's SSH integration or a router scheduled task.

### Troubleshooting

| Symptom | Fix |
|---|---|
| "Failed to connect" when adding | Check the side-router IP/port and that HA can reach it (`ping`, `curl http://192.168.2.2:5140/status/sse`) |
| "Invalid r2h-token" | The `r2h-token` in rtp2httpd config must match the one entered in HA |
| Status shows "Offline" but the web UI works | `status-page-path` was changed → update the Status URL in Options |
| All data entities "unavailable" | Usually the old version's SSE long-connection timeout → update to 1.1.0+ (snapshot polling via `/status/sse?snapshot=1`); if it persists, check the r2h-token |
| Sensors stuck at "unknown" | Versions before 1.1.2 missed the `SensorEntity` base class — fixed, update to 1.3.0+ and restart |
| Channel list empty | rtp2httpd has no M3U configured (`external-m3u` / `[services]`), so `/playlist.m3u` is empty |
| Camera shows no picture | Ensure the camera option is on and `stream` is loaded; the channel URL must be reachable from HA |
| Camera snapshot missing | `video-snapshot` disabled or `ffmpeg-path` not set (on rtp2httpd) |

### Data flow

```
IPTV multicast RTP ──► rtp2httpd (192.168.2.2:5140)
                        │  /status/sse ──► HA sensors (10 s polling)
                        │  /status/api/* ──► HA buttons/select (control)
                        │  /playlist.m3u ──► HA channel entities (optional)
                        └─ multicast → HTTP unicast ──► playback devices
```

### Verification

Long-term verified in a real deployment (HAOS 2026.10.4 + rtp2httpd 3.16.0 on an iStoreOS side router):

- Status polling succeeds every 10 s; all 7 static sensors report correct values
- Client entities are created and cleaned up as devices connect/leave — no "unavailable" leftovers
- All control entities tested: reload / restart / clear logs / log level / disconnect
- Parser unit tests: `python tests/test_parsers.py` (M3U + status SSE parsing)

### Disclaimer

Community third-party integration, not affiliated with Home Assistant or the rtp2httpd author. Released under the MIT license. You are responsible for the legality of your IPTV sources and channels.
