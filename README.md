**English** | [简体中文](README.zh-Hans.md)

# rtp2httpd Integration for Home Assistant

Connect **rtp2httpd** on an iStoreOS / OpenWrt side router — an IPTV forwarding server that converts multicast RTP/RTSP/HLS to HTTP unicast ([stackia/rtp2httpd](https://github.com/stackia/rtp2httpd)) — to Home Assistant: monitor the service in real time, control it, view connected clients, and optionally stream channels live.

> Endpoints verified against the rtp2httpd source (src/status.c, src/connection.c):
> `GET /status/sse` (status), `POST /status/api/*` (control), default port 5140.

---

## 1. Features

| Type | Entity | Description |
|---|---|---|
| sensor | `Service status` | Running / offline (always available); attributes include version, log level, start time, worker details and error reason |
| sensor | `Uptime` | Service uptime shown as `12h 24m 56s`; seconds stored in attributes |
| sensor | `Max clients` | Limit configured in rtp2httpd |
| sensor | `Workers` | Number of workers (attributes include each worker's PID / connections / bandwidth) |
| sensor | `Online clients` | Number of streaming sessions currently playing |
| sensor | `Total bandwidth` | Aggregate bandwidth of all clients (**Mbps**; MB/s display kept in attributes) |
| sensor | `Total traffic` | Total bytes sent since service start (**GB**; human-readable format and raw bytes in attributes) |
| sensor | `Client <IP>` (dynamic) | One per **connected device** (aggregated by IP, regardless of port): state (streaming / connecting / …; shows "N streams" when one IP runs multiple streams), channel, bandwidth, queue, packet loss; attribute `sessions` lists all sessions of that device |
| sensor | `Client <IP> channel` (dynamic) | One per connected device: channel being played; catch-up/HLS shows "catch-up", "N streams" when the device watches several channels |
| binary_sensor | `Service online` | Always available, ideal for offline automations (binary_sensor on/off) |
| button | `Reload config` / `Restart workers` / `Clear logs` | Equivalent to SIGHUP / SIGUSR1 / log clearing |
| button | `Disconnect <IP>` (dynamic) | Force-disconnect all connections of that device (the IP is banned for 5 seconds) |
| select | `Log level` | Runtime adjustment from fatal(0) to debug(4), effective immediately |
| media_player | One per channel (optional) | Logical players for services / automations / voice |
| camera | One per channel (optional) | Watch the live stream right in the dashboard (via the HA stream component) |

Dynamic entities are created and **fully removed** automatically as clients connect and disconnect (including their entity-registry entries), so no "unavailable" zombie entities linger on the device page.

## 2. Installation

### Option A: HACS (recommended)

1. HACS → top-right ⋮ → **Custom repositories** → add
   `https://github.com/MarcPolaris/ha-rtp2httpd`, category **Integration**
2. Search for `rtp2httpd`, install, restart HA

### Option B: Manual

Copy the whole `custom_components/rtp2httpd/` directory into
`<config>/custom_components/rtp2httpd/`, then restart HA.

> Requires Home Assistant ≥ 2024.1; the `stream` integration is loaded automatically as a dependency.

## 3. Configuration

Settings → Devices & Services → Add Integration → search `rtp2httpd`:

| Field | Value |
|---|---|
| Instance name | e.g. `rtp2httpd` |
| rtp2httpd address | `192.168.2.2` (your iStoreOS side router) |
| Port | `5140` (or the actual port if changed) |
| r2h-token | Required only if rtp2httpd has `r2h-token` configured, otherwise leave empty |

Status/control/client entities appear right after setup. For channel streaming, enable
`Create media player entities` / `Create camera entities` in **Options** and pick the channels to import.

### Options

| Option | Default | Description |
|---|---|---|
| Playlist URL | `http://<host>:<port>/playlist.m3u` | Channel source, usually unchanged |
| Status URL | `http://<host>:<port>/status/sse` | Status polling URL (adjust if status-page-path was changed) |
| Channel name source | empty | An M3U **containing the raw `rtp://` / `udp://` multicast addresses**, used to resolve a playing `/rtp/238.1.78.210:7552` back to a channel name. Required for "Client <IP> channel" to show real names; otherwise only the multicast address is shown. **Read once at startup** (the mapping lives in memory — not persisted, no background polling); re-save the options to rebuild after editing the list |
| Channel list refresh interval | 3600 s | Applies after channels are added/removed |
| Status polling interval | 10 s | How often clients / bandwidth refresh |
| Create media player entities | off | One media_player per channel |
| Create camera entities | off | One camera per channel (live view in the dashboard) |
| Camera snapshots | off | Thumbnails via `?snapshot=1`; **requires ffmpeg-path configured in rtp2httpd**. Heavy CPU load on OpenWrt — keep off when you have many channels |

> "Channel name source" and "Playlist URL" are not the same thing: `/playlist.m3u` is rtp2httpd's
> **rewritten** list (addresses already rewritten to `/group/channel-name`), so the multicast addresses
> are gone. To resolve channel names you need rtp2httpd's raw `external-m3u` file. A common iStoreOS
> setup is putting the raw list in the web root, e.g. `http://192.168.2.2/iptv.m3u`.

The integration reloads automatically when options are saved.

## 4. Usage examples

### Dashboard: connected-client monitoring card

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

(Actual entity IDs may differ — check them under "Settings → Entities".)

### Automation: client-disconnect alert

```yaml
trigger:
  - platform: state
    entity_id: sensor.rtp2httpd_client_count
notification:
  message: "rtp2httpd online clients changed to {{ states('sensor.rtp2httpd_client_count') }}"
```

### Automation: periodic config reload (e.g. after external M3U updates)

```yaml
trigger:
  - platform: time_pattern
    hours: "/6"
action:
  - service: button.press
    target:
      entity_id: button.rtp2httpd_reload_config
```

### Voice channel switching (requires media player entities)

Expose entities like `media_player.rtp2httpd_cctv_1` to Assist with aliases set to channel names,
then say "play CCTV-1".

## 5. Control API mapping (native rtp2httpd)

| HA entity | rtp2httpd API | Equivalent |
|---|---|---|
| Reload config | `POST /status/api/reload-config` | SIGHUP |
| Restart workers | `POST /status/api/restart-workers` | SIGUSR1 |
| Clear logs | `POST /status/api/clear-logs` | — |
| Disconnect <IP> | `POST /status/api/disconnect` (body `client_id=`) | Disconnect + 5 s IP ban |
| Log level | `PUT /status/api/log-level` (body `level=0~4`) | Runtime, effective immediately |

> Note: rtp2httpd's HTTP API has **no** "start/stop the whole service" endpoint (that is OpenWrt
> service management, via SSH/init.d). The integration's "switch"-type entities are runtime controls
> only; pair it with an HA SSH integration or a router scheduled task if you need service start/stop.

## 6. Troubleshooting

| Symptom | Fix |
|---|---|
| "Cannot connect" when adding the integration | Check the side-router IP/port and reachability from HA (`ping`, `curl http://192.168.2.2:5140/status/sse`) |
| "r2h-token invalid" | The `r2h-token` in rtp2httpd must match the one entered in HA |
| Service status "offline" but the web page works | `status-page-path` was changed → set the actual path in Options |
| All data entities "unavailable" | Usually an SSE long-connection timeout in older versions → update to 1.1.0+ (snapshot polling via `/status/sse?snapshot=1`); if it persists, check the r2h-token |
| Sensors stuck at "unknown" | Versions before 1.1.2 missed the `SensorEntity` base class — fixed; update to 1.3.0+ and restart HA |
| All channels empty | rtp2httpd has no M3U configured (`external-m3u` / `[services]`), so `/playlist.m3u` is empty |
| Camera shows nothing | Confirm camera entities are enabled and `stream` is loaded; the channel URL must be reachable from HA |
| Camera snapshots missing | `video-snapshot` disabled or `ffmpeg-path` not configured (on the rtp2httpd side) |

## 7. Data flow

```
ISP multicast RTP ──► rtp2httpd (192.168.2.2:5140)
                        │  /status/sse ──► HA sensors/client entities (10 s polling)
                        │  /status/api/* ──► HA buttons/select (control)
                        │  /playlist.m3u ──► HA channel entities (optional, media_player/camera)
                        └─ multicast → HTTP unicast ──► playback devices
```

## 8. Verification

Long-running verification in a real environment (HAOS 2026.10.4 + rtp2httpd 3.16.0 on an iStoreOS side router):

- Status polling succeeds every 10 s; all 7 static sensors report correct values
- Client entities are created and cleaned up automatically as devices come and go — no lingering "unavailable"
- All control entities (reload / restart / clear logs / log level / disconnect) verified working
- Parser unit tests: `python tests/test_parsers.py` (M3U and status SSE parsing)

## 9. File structure

```
custom_components/rtp2httpd/
├── __init__.py        Entry: coordinator creation and platform loading
├── config_flow.py     Initial config and options flow
├── const.py           Constants / defaults
├── coordinator.py     Channel/status coordinator
├── m3u.py             M3U parsing and URL utilities
├── status.py          Status SSE parsing and control API wrapper
├── sensor.py          Status/client sensors (dynamic entities)
├── binary_sensor.py   Service-online binary sensor
├── button.py          Control and disconnect buttons (dynamic entities)
├── select.py          Log-level select
├── registry_utils.py  Cleans up registry entries when clients disconnect
├── media_player.py    Channel media players (optional)
├── camera.py          Channel live-view cameras (optional)
├── brand/             Integration icons (auto-shown on HA 2026.3+)
├── manifest.json
└── strings.json / translations/zh-Hans.json
```

## 10. Brand icons

`brand/icon.png` (256×256) and `brand/icon@2x.png` (512×512) are the integration icons;
Home Assistant **2026.3 and newer** reads them automatically and shows them on the integration card.
Older versions simply don't show the icon — no functional impact.

## 11. Disclaimer

This project is a community third-party integration, unaffiliated with Home Assistant or the author
of rtp2httpd. Released under the MIT license. You are responsible for the legality of your IPTV
sources and channels.
