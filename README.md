<p align="center">
  <img src="docs/img/faro.jpg" alt="Faro: light signals for classrooms" width="220">
</p>

# Faro

Faro ("lighthouse" in Spanish) is a silent signal light for classrooms. From any PC or phone on the network, the front office turns on an LED strip on the back wall of the classroom to tell the teacher that someone is waiting, without interrupting the class.

- **Nothing to install on the PCs:** it runs in the browser, at `http://faro.local`.
- **Configurable actions:** each alert has a name, a color, an effect (solid, breathe, blink, sweep, rainbow), a brightness and a speed. They are created and edited from the web page, with no code changes.
- **Timers live in the classroom:** an alert can turn itself off and can escalate to another one if nobody attends to it. The timers run on the Raspberry Pi, not on the PC that triggered the alert.
- **Runs without hardware:** the server has a simulated mode that works on any computer.

> The web interface and the API field names are in Spanish, since the project was built for a Spanish-speaking school.

## How it works

```
 PC or phone (browser)                 Raspberry Pi Zero 2 W (in the classroom)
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

## Repository layout

- `server/`: Flask server, effects engine and web page.
- `docs/faro.md`: full documentation: functional definition, bill of materials, wiring, Raspberry Pi setup and troubleshooting.

## Try it without hardware

You need Python 3. From the repository root, once:

```sh
python3 -m venv server/.venv
server/.venv/bin/pip install -r server/requirements-dev.txt
```

Then start the simulated server:

```sh
cp server/config.json /tmp/faro-config.json
LED_SIMULAR=1 PORT=8080 FARO_CONFIG=/tmp/faro-config.json server/.venv/bin/python server/app.py
```

It is served at `http://localhost:8080`. Working on a copy of `config.json` keeps the factory configuration untouched.

## Tests

```sh
server/.venv/bin/pytest server/tests
```

## API

| Method and route | What it does |
|---|---|
| `GET /api/estado` | Current alert and remaining times |
| `GET /api/acciones` | List of actions |
| `PUT /api/acciones` | Replaces the list of actions (validated before saving) |
| `POST /api/disparar/<id>` | Turns an action on |
| `POST /api/probar` | Shows an action for 10 seconds without saving it |
| `POST /api/apagar` | Turns the light off |

## Hardware and installation

The bill of materials, the wiring and the installation steps are in [`docs/faro.md`](docs/faro.md). In short: a Raspberry Pi Zero 2 W, a 5 V addressable LED strip with its power supply, and the strip's data line on GPIO18.

To install, copy the files in `server/` (`app.py`, `leds.py`, `config.json`, `prueba.py` and the `static/` folder) to `/opt/faro` on the Raspberry Pi and register the service as described in section 6.6 of the document.

## Contributing

Issues and pull requests are welcome, in English or Spanish. See [CONTRIBUTING.md](CONTRIBUTING.md) and the [Code of Conduct](CODE_OF_CONDUCT.md).

## Security

Faro has no authentication by design and is meant for a trusted local network: do not expose it to the internet. See [SECURITY.md](SECURITY.md) for the threat model and how to report a vulnerability.

## License

[MIT](LICENSE)
