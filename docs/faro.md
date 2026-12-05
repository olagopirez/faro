# Faro: front-office-to-classroom signal system

Functional, hardware and implementation documentation.
Version 1.1 · December 2026

> The web interface, the API routes and the field names are in Spanish. This document keeps those names as they appear in the code and explains each one.

---

## 1. Goal

**Faro** ("lighthouse" in Spanish) is a signal light: just as a lighthouse warns from a distance and without noise, this system tells the teacher that someone is waiting.

It lets the front office tell the teacher, without interrupting the class, that there are people waiting at reception. The signal is an LED strip on the **back wall of the classroom**, facing the teacher. Students look toward the front, so only the teacher sees the light.

The alert is triggered from **any PC on the network** (Windows or Mac), with a browser. **Anyone can use and configure the system**, with no username or password.

---

## 2. Functional definition

### 2.1 Actors

| Actor | What they do |
|---|---|
| Front office (any PC on the network) | Triggers alerts, turns them off and edits the configuration |
| Teacher | Sees the light. Does not interact with the system: there is no button in the classroom |
| System (Raspberry Pi) | Shows the effect, runs the timers and stores the configuration |

### 2.2 Core concept: actions

An **action** is a predefined alert that is triggered with a single click. Each action has these fields:

| Field | Description | Values |
|---|---|---|
| `id` | Internal identifier | lowercase letters, digits, `-` or `_` (max. 30) |
| `nombre` | Name shown on the button | free text |
| `color` | Color of the light | `#RRGGBB` |
| `efecto` | How the light behaves | `fijo`, `respirar`, `parpadeo`, `barrido`, `arcoiris` |
| `brillo` | Relative brightness | 0 to 1 (multiplied by the hardware `brillo_max`) |
| `velocidad` | Speed of the effect | 0 (slow) to 1 (fast) |
| `apagar_en_min` | Automatic turn-off | minutes; `0` = never turns off by itself |
| `escalar_a` | Action it escalates to if it stays on | id of another action, or empty |
| `escalar_en_min` | When it escalates | minutes; `0` = does not escalate |

**Available effects**

| Effect | Behavior | Suggested use |
|---|---|---|
| `fijo` (solid) | Constant color | Calm alert |
| `respirar` (breathe) | Fades up and down smoothly (period from 4 s to 1 s depending on speed) | **Recommended during class**: noticeable without being distracting |
| `parpadeo` (blink) | On and off (period from 1.5 s to 0.3 s) | Urgent |
| `barrido` (sweep) | A band of light travels along the strip | Phone call or a different kind of alert |
| `arcoiris` (rainbow) | Moving colors; ignores the chosen color | Special use |

### 2.3 Business rules

1. **Only one action is active at a time.** Triggering another one replaces the current one and resets its timers.
2. **Manual turn-off:** any PC can turn the light off at any time with "Apagar luz" (turn off the light).
3. **Automatic turn-off:** if the action has `apagar_en_min > 0`, it turns itself off when that time is up.
4. **Escalation:** if the action has `escalar_a` and `escalar_en_min > 0`, it switches to the other action when that time is up. On escalation, **the new action's timers start from zero**. Escalation is checked before turn-off, so if both times coincide, escalation wins.
5. **Test:** from the configuration screen an action can be shown on the strip **for 10 seconds** without saving it.
6. **Shared state:** every PC sees the same state (what is on, for how long, when it escalates and when it turns off). It refreshes every 2 seconds.
7. **Shared configuration:** the configuration lives on the Raspberry Pi. If someone changes it, the other PCs see the new buttons within 10 seconds at most, unless they have unsaved edits of their own.
8. **No authentication:** anyone on the network can use and configure the system. This is a design decision; see section 9.
9. **Persistence:** the configuration is saved to `config.json` with an atomic write, so it does not get corrupted by a power cut. The active state is **not** persisted: if the Pi restarts, it comes back with the light off.
10. **Validation:** the system does not save an invalid configuration (malformed colors, duplicate ids, out-of-range values, escalation to an action that does not exist or to itself). It shows the error on screen.

### 2.4 Factory actions

| Action | Color | Effect | Escalates | Turns off |
|---|---|---|---|---|
| Hay gente en recepción (people at reception) | Green | Slow breathe | After 3 min switches to "Urgente" | After 10 min |
| Urgente (urgent) | Amber/red | Blink | — | After 5 min |

### 2.5 Interface (web page)

The page has two screens and adapts to phones and desktops:

- **Avisar (alert):**
  - A dial with the current state: name of the active alert, countdown to turn-off, how long it has been on and how long until it escalates. The ring around the dial mimics the effect and color of the strip.
  - Buttons to **turn the light off** and to **restart** the alert.
  - **One card per action**, in its color. Tapping it turns it on; tapping the active one turns it off.
- **Acciones (actions):**
  - Edit the name, color (palette or picker), effect, brightness and speed (sliders), timers and escalation. The identifier of a new action is generated automatically from its name.
  - **Test for 10 s** on the strip without saving, add or delete actions, and save or discard the changes.
- An indicator shows whether there is a connection to Faro.

---

## 3. Architecture

```
 Windows / Mac PC (browser)            Raspberry Pi Zero 2 W (in the classroom)
 ┌──────────────────────────┐  Wi-Fi   ┌─────────────────────────────────────┐
 │  http://faro.local       │ ───────► │  app.py (Flask, port 80)            │
 │  web page (index.html)   │ ◄─────── │   ├─ REST API /api/...              │
 └──────────────────────────┘   JSON   │   ├─ config.json (actions)          │
                                       │   └─ leds.py (engine, 50 fps thread)│
                                       │          │ GPIO18 (data)            │
                                       └──────────┼──────────────────────────┘
                                                  ▼
                                       5 V RGBIC LED strip (back wall)
```

- **A single server:** the Pi serves both the page and the API. Nothing needs to be installed on the PCs.
- **Effects engine:** runs in a separate thread at 50 frames per second and checks the timers on every frame.
- **Simulated mode:** with `LED_SIMULAR=1`, the server runs on any PC without hardware. Useful for developing and testing the interface.

### 3.1 REST API

| Method | Route | Body | Response |
|---|---|---|---|
| GET | `/` | — | Web page |
| GET | `/api/acciones` | — | List of actions |
| PUT | `/api/acciones` | Full list of actions | `{ok:true}`, or `400` with the error details |
| POST | `/api/disparar/<id>` | — | State (`404` if the action does not exist) |
| POST | `/api/probar` | One action, not saved | `{ok:true}`; lasts 10 s |
| POST | `/api/apagar` | — | State |
| GET | `/api/estado` | — | `{activa, segundos_activa, apaga_en_seg, escala_en_seg}` |

Example state:

```json
{"activa": {"id": "gente", "nombre": "Hay gente en recepción", "color": "#00C060", "efecto": "respirar"},
 "segundos_activa": 42, "escala_en_seg": 138, "apaga_en_seg": 558}
```

`segundos_activa` is the number of seconds the action has been on; `escala_en_seg` and `apaga_en_seg` are the seconds left until escalation and turn-off (`null` when they do not apply).

The API can also be used for future integrations, such as an Electron app in the system tray (see section 10) or a keyboard shortcut.

---

## 4. Hardware

### 4.1 Bill of materials

| Component | Detail | Notes |
|---|---|---|
| Raspberry Pi Zero 2 W | With Wi-Fi | The plain Zero has no Wi-Fi |
| microSD card | 8 GB or more, class 10 | |
| LED strip | BENPAOZ RGBIC, model SKS-BT-10, **5 V**, 15 m | Addressable. A **1 to 2 m** section is used |
| Power supply | **5 V, 3 A** | Check with a multimeter that it outputs 5 V |
| Resistor | **330 Ω, 1/4 W** | In series with the data line |
| Electrolytic capacitor | **1000 µF, 10 V or more** | Between 5V and GND, at the strip input |
| Wires | Female Dupont for the Pi pins, plus thin wire | |
| Heat-shrink tubing | To insulate the solder joints | |
| Case for the Pi | | Mounted on the same wall, next to the strip |
| Aluminum profile with diffuser | **Optional** | The light looks like an even bar |

> **Ruled out: Sonoff Mini DIY.** It is a mains relay: it could only switch the power supply on and off, with no control over color or effects. Besides, its low-voltage terminals are **not isolated from mains**, so they must not be connected to the strip.

### 4.2 About the strip

- **RGBIC** means the strip is addressable: it has a WS2811/WS2812-type chip that controls each LED or group of LEDs.
- It has 3 connections: **5V, DIN (data) and GND**. Identify them by the **letters printed on the strip**, not by the wire colors.
- **The original Bluetooth controller is not used:** its cable is cut and the Pi sends the data instead.
- **Direction:** the strip has **printed arrows**. DIN is the end the arrows **point away from**.
- **Cutting:** only along the marked cut lines.
- **Pixel count:** count how many LEDs (or groups that change together) the section has and write that number in `num_leds` (section 6.4). On some RGBIC strips each chip drives a group of 3 LEDs; in that case, count the groups.

---

## 5. Wiring

### 5.1 Pi pin table

| Physical pin | Function | Connects to |
|---|---|---|
| 2 | 5V | +5V from the power supply (option A) |
| 6 | GND | GND of the power supply and GND of the strip (**common ground**) |
| 12 | GPIO18 (PWM) | DIN of the strip, through the 330 Ω resistor |

```
40-pin header. Pin 1 = the one with the SQUARE solder pad (at the microSD end).
EVEN pins are in the row at the EDGE of the board; odd pins are in the inner row.

  edge  →  pin 2 (5V)   pin 4 (5V)   pin 6 (GND)   pin 8   pin 10   pin 12 (GPIO18) ...
  inner    pin 1 (3V3)  pin 3        pin 5         pin 7   pin 9    pin 11          ...
```

### 5.2 Option 1: direct test, no extra components

Used to check that the strip responds. Use **a short section of 5 to 10 LEDs** at **low brightness**, powered from the Pi itself.

```
 5V USB charger ──micro-USB "PWR"──► [ Raspberry Pi Zero 2 W ]
                                          pin 2 (5V)     ──────── 5V  ┐
                                          pin 6 (GND)    ──────── GND ├ Section of 5–10 LEDs
                                          pin 12 (GPIO18)──────── DIN ┘
```

- **Do not connect more than about 10 LEDs this way.** The Pi's 5V pin cannot supply more, and the Pi may restart.
- The test script (section 6.3) uses a brightness of 50/255, which is safe for this setup.

### 5.3 Option 2: permanent installation

```
                 ┌─────────────────┐
  Mains ────────►│ 5V 3A supply    │
                 └──┬──────────┬───┘
                 +5V│          │GND
       ┌────────────┼──────────┼───────────────────────────┐
       │            │          │                           │
       │   pin 2 (5V)◄──┘      └──►pin 6 (GND)             │
       │   [ Raspberry Pi Zero 2 W ]                       │
       │   pin 12 (GPIO18)──[ 330 Ω ]──┐                   │
       │                               │                   │
       │            ┌──[1000µF]──┐     │                   │
       │            │ +        − │     │                   │
       ▼            ▼            ▼     ▼                   │
     ┌───────────────────────────────────────────────────┐ │
     │  5V          ...          GND   DIN  STRIP (1–2 m) │◄┘
     └───────────────────────────────────────────────────┘
```

In words:

1. **5V from the supply** → 5V of the strip **and** pin 2 of the Pi. Alternatively, power the Pi through micro-USB from the same supply: this is safer, because it goes through the Pi's protection.
2. **GND from the supply** → GND of the strip **and** pin 6 of the Pi. **The common ground is mandatory.**
3. **Pin 12 (GPIO18)** → **330 Ω resistor** → DIN of the strip. The resistor is soldered **at the strip end**.
4. **1000 µF capacitor** soldered directly across the 5V and GND pads at the strip input. The leg marked with the **"−" stripe goes to GND**. Soldered backwards, it can burst.

### 5.4 Soldering and checks

1. Cut the strip section (1 to 2 m) along a cut line, at the DIN end.
2. Tin the pads and solder the wires. Solder the capacitor and the resistor, and cover them with heat-shrink tubing.
3. **Before connecting the Pi**, with a multimeter:
   - Check that the supply outputs **5 V** and not 12 V. At 12 V the strip burns out.
   - Check that there is no continuity between 5V and GND (no short circuit).
4. Keep the data wire **short** (under 30 cm). That is why the Pi sits next to the strip.

### 5.5 Physical installation

- The strip is mounted horizontally on the back wall, at the teacher's eye level or slightly above.
- The Pi goes in its case, on the same wall, right next to the strip input.
- The power cable can be long; the data wire must be short.

---

## 6. Raspberry Pi software

### 6.1 Operating system

1. On the PC, open **Raspberry Pi Imager** → choose *Raspberry Pi Zero 2 W* → **Raspberry Pi OS Lite (64-bit)**.
2. Under **Edit settings**:
   - Hostname: **`faro`**. The page will be at `http://faro.local`.
   - Username and password.
   - The institution's **Wi-Fi** network.
   - On the Services tab: **enable SSH**.
3. Write the card, insert it in the Pi and power it on.
4. From the PC, connect with `ssh user@faro.local`.

### 6.2 Configuration and dependencies

```bash
sudo apt update && sudo apt full-upgrade -y
sudo apt install -y python3-flask python3-pip git
sudo pip3 install --break-system-packages rpi_ws281x

# Disable audio: it shares the PWM used by GPIO18
sudo sed -i 's/^dtparam=audio=on/dtparam=audio=off/' /boot/firmware/config.txt
grep -q '^dtparam=audio=off' /boot/firmware/config.txt || echo 'dtparam=audio=off' | sudo tee -a /boot/firmware/config.txt
sudo reboot
```

### 6.3 Testing the strip

Copy [`prueba.py`](../server/prueba.py) to the Pi and run it with the number of LEDs and the color order:

```bash
sudo python3 prueba.py 10 GRB
```

You should see **RED, GREEN, BLUE and WHITE**, in that order, 2 seconds each. The script prints the expected color in Spanish (`ROJO`, `VERDE`, `AZUL`, `BLANCO`).

- If the colors come out swapped (for example, green when it says ROJO), try other orders: `RGB`, `BRG`, `GBR`, etc. The order that works goes in `orden_color` (section 6.4).
- If nothing lights up, see section 8.

### 6.4 Project layout

```
/opt/faro/
├── app.py          # Flask server: API + page
├── leds.py         # effects engine and strip driver
├── config.json     # hardware + actions (edited by the web page)
├── prueba.py       # quick color test
└── static/
    ├── index.html  # interface for the front office
    └── icono.png   # tab icon
```

The `hardware` section of `config.json` is **edited by hand, once**, with the values of the installation:

| Field | Meaning |
|---|---|
| `num_leds` | Number of pixels (LEDs or groups) in the installed section |
| `gpio` | 18 (do not change) |
| `orden_color` | The color order that worked in the test (`GRB`, `RGB`, ...) |
| `brillo_max` | Global brightness cap, from 0 to 1. Limits power draw and glare. 0.6 is a good starting point |

### 6.5 Source code

The code is in the [`server/`](../server) folder of the repository:

| File | What it does |
|---|---|
| [`app.py`](../server/app.py) | Flask server: REST API, validation and saving of `config.json` |
| [`leds.py`](../server/leds.py) | Effects engine, timers and strip driver (or its simulation) |
| [`config.json`](../server/config.json) | Initial configuration: hardware and factory actions |
| [`prueba.py`](../server/prueba.py) | Quick color test for the strip |
| [`static/index.html`](../server/static/index.html) | Web page, in a single file with no external resources |
| [`tests/`](../server/tests) | Automated tests for the API and the engine |

### 6.6 Installing as a service (start on boot)

```bash
sudo mkdir -p /opt/faro/static
# copy app.py, leds.py, config.json and prueba.py from the repository's server/ folder to /opt/faro,
# and the contents of server/static/ to /opt/faro/static

sudo tee /etc/systemd/system/faro.service > /dev/null <<'EOF'
[Unit]
Description=Faro - classroom signal light (LED strip)
After=network-online.target
Wants=network-online.target

[Service]
WorkingDirectory=/opt/faro
ExecStart=/usr/bin/python3 /opt/faro/app.py
Restart=always
RestartSec=3
User=root

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now faro
sudo systemctl status faro       # must say "active (running)"
journalctl -u faro -f            # follow the logs
```

The service runs as **root** for two reasons: `rpi_ws281x` needs direct hardware access, and port 80 requires it.

### 6.7 Developing on a PC, without hardware

```bash
pip install flask
LED_SIMULAR=1 PORT=8080 python3 app.py
# open http://localhost:8080
```

---

## 7. Access from the PCs (Windows and Mac)

1. Open **`http://faro.local`** in Chrome or Edge.
2. To have it as an "app", with its own icon and a window without the browser bar:
   - **Chrome:** ⋮ menu → *Cast, save, and share* → **Create shortcut…** → tick **"Open as window"**.
   - **Edge:** … menu → *Apps* → **Install this site as an app**. If the option is missing, use Chrome.
   - On a Mac, the shortcut ends up in *Chrome Apps*; it can be dragged to the Dock.
3. If a PC **cannot find `faro.local`** (it happens on some Windows machines or networks):
   - Reserve a **fixed IP** for the Pi on the router (DHCP reservation), for example `192.168.1.50`.
   - Use `http://192.168.1.50` on that PC.

> The browsers' full "install as app" option (PWA) requires HTTPS. With HTTP on the local network, the windowed shortcut gives the same practical result.

---

## 8. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| The strip does not light up at all | Missing common ground; DIN and DOUT swapped; audio enabled | Check that GND is joined; feed the end the arrows point away from; `dtparam=audio=off` |
| Wrong colors | Incorrect color order | Try the orders with `prueba.py` and set `orden_color` |
| Odd flicker or random LEDs | Long data wire or missing resistor | Shorten the wire, place the 330 Ω resistor next to the strip, add a 74AHCT125 level shifter |
| Only part of the strip lights up | `num_leds` is smaller than the section | Count the pixels and fix `num_leds` |
| The Pi restarts when the strip turns on | Undersized supply, or power taken from the Pi's pin | 5 V 3 A supply; lower `brillo_max` |
| "Sin conexión con Faro" (no connection) | The Pi is off or out of Wi-Fi range | `ping faro.local`; check the Wi-Fi; `systemctl status faro` |
| `faro.local` does not open | No mDNS on that PC | Use the fixed IP |
| Error when saving the configuration | Validation (color, id, ranges) | Read the red message and fix it |

---

## 9. Security and design decisions

- **No authentication, on purpose:** anyone on the network can trigger alerts and change the configuration. This is acceptable because the system is low-risk and lives only on the local network.
- **Do not expose the Pi to the internet** (no port forwarding).
- If the configuration ever needs to be restricted, adding a PIN to `PUT /api/acciones` is enough, without touching the rest.
- **Backup:** `config.json` can be copied with `scp` before making large changes.

---

## 10. Future improvements (optional)

| Improvement | How |
|---|---|
| System tray icon with global keyboard shortcuts | An **Electron** app: `Tray` + `globalShortcut`, calling the same API (`/api/disparar/<id>`). Packaged with `electron-builder` (`.exe` / `.dmg`). On a Mac, without an Apple signature, it has to be allowed once under *Privacy & Security* |
| Alert log | Save each trigger and turn-off to a CSV; add `GET /api/historial` |
| Several classrooms | One Pi per classroom; the page can list several hosts |
| Sound at the front office | Notify on the page when an action escalates |

---

## 11. Commissioning checklist

- [ ] The supply measures 5 V with the multimeter
- [ ] Direct test (option 1) OK: red, green, blue and white in the right order
- [ ] `orden_color` and `num_leds` set in `config.json`
- [ ] Option 2 soldering done; capacitor with the right polarity; heat-shrink in place
- [ ] No short circuit between 5V and GND
- [ ] `faro` service active and enabled on boot
- [ ] `http://faro.local` opens from every PC (or the fixed IP)
- [ ] "Open as window" shortcut created on every front-office PC
- [ ] Tested: trigger, turn off, escalation (lower the times to test) and automatic turn-off
- [ ] Tested: edit an action on one PC and see it on another
- [ ] Tested: cut the power and check that it comes back by itself, with the light off and the configuration intact
