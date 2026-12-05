# Contributing to Faro

Thanks for your interest in improving Faro. Issues and pull requests are welcome, in English or Spanish.

## Getting started

You do not need a Raspberry Pi or an LED strip: the server has a simulated mode.

```sh
python3 -m venv server/.venv
server/.venv/bin/pip install -r server/requirements-dev.txt

cp server/config.json /tmp/faro-config.json
LED_SIMULAR=1 PORT=8080 FARO_CONFIG=/tmp/faro-config.json server/.venv/bin/python server/app.py
```

Then open `http://localhost:8080`.

## Before opening a pull request

- Run the tests: `server/.venv/bin/pytest server/tests`.
- If you change the API, the validation rules or the timers, add or update a test in `server/tests/`.
- If you change the web page, check it at phone width (about 375 px) and at desktop width.
- If you change behavior that is described in `docs/faro.md` or in the README, update them in the same pull request.

## Project conventions

- **Language:** code identifiers, API fields, comments and the user interface are in Spanish. Documentation is in English.
- **No external resources in the web page.** `server/static/index.html` is a single file with no CDN fonts, scripts or stylesheets, because the Pi usually runs on a network without reliable internet access.
- **No build step and few dependencies.** The server only needs Flask (and `rpi_ws281x` on the Pi).
- **User-provided text is never inserted as HTML.** Use `textContent` or the `esc()` helper in the page.
- **Timers live on the server.** The light must never depend on a browser staying open.

## Reporting bugs and proposing changes

Open an issue using the templates. For hardware problems, include the strip model, the number of LEDs, the power supply and the `hardware` section of your `config.json`.

For security problems, follow [SECURITY.md](SECURITY.md) instead of opening a public issue.

## License

By contributing, you agree that your contributions are licensed under the [MIT License](LICENSE).
