# Security Policy

## Threat model

Faro is designed for a **trusted local network**. Please read this before deploying it:

- **There is no authentication, on purpose.** Anyone who can reach the Raspberry Pi over the network can trigger alerts and change the configuration.
- **Do not expose Faro to the internet.** No port forwarding, no public reverse proxy. The server speaks plain HTTP.
- **The service runs as root** on the Raspberry Pi, because `rpi_ws281x` needs direct hardware access and the server listens on port 80. Keep the Pi's operating system up to date and do not run other services on it.
- On a shared or untrusted network (guest Wi-Fi, a network students can join), put the Pi on a separate VLAN or network that only the front-office PCs can reach.

Being able to turn the light on or off, or to edit actions, from the local network **is expected behavior, not a vulnerability**.

## What counts as a vulnerability

Examples of issues we do want to hear about:

- Anything that lets a network client run code or read or write files on the Raspberry Pi beyond `config.json`.
- Input that crashes the server or leaves it unable to start (for example, a request that corrupts `config.json`).
- Script injection in the web page through action names or other stored fields.

## Supported versions

Only the latest version on the `main` branch receives security fixes.

## Reporting a vulnerability

Please **do not open a public issue** for security problems.

Use GitHub's private reporting instead: on this repository, go to **Security → Report a vulnerability**. Include the steps to reproduce it and the version or commit you tested.

This is a small volunteer-maintained project, so there is no guaranteed response time; reports are handled on a best-effort basis. Once a fix is released, the report will be credited unless you prefer otherwise.
