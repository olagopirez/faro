"""Faro - motor de efectos para la tira LED.

Corre en un hilo propio a ~50 fps. Si la variable de entorno LED_SIMULAR=1
está definida, no toca hardware (sirve para desarrollar en una PC).
"""
import colorsys
import math
import os
import threading
import time

SIMULAR = os.environ.get("LED_SIMULAR") == "1"


def hex_a_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


class Tira:
    """Envoltorio sobre rpi_ws281x (o una tira simulada)."""

    def __init__(self, num_leds, gpio=18, orden_color="GRB"):
        self.n = num_leds
        self.pixels = [(0, 0, 0)] * num_leds
        if SIMULAR:
            self._strip = None
            return
        from rpi_ws281x import PixelStrip, ws
        tipos = {
            "GRB": ws.WS2811_STRIP_GRB, "RGB": ws.WS2811_STRIP_RGB,
            "BRG": ws.WS2811_STRIP_BRG, "RBG": ws.WS2811_STRIP_RBG,
            "GBR": ws.WS2811_STRIP_GBR, "BGR": ws.WS2811_STRIP_BGR,
        }
        self._strip = PixelStrip(num_leds, gpio, 800000, 10, False, 255, 0,
                                 tipos[orden_color])
        self._strip.begin()

    def mostrar(self, pixels):
        self.pixels = pixels
        if self._strip is None:
            return
        for i, (r, g, b) in enumerate(pixels):
            self._strip.setPixelColorRGB(i, r, g, b)
        self._strip.show()


# ---------------------------------------------------------------- efectos
# Cada efecto recibe (n, t, rgb, velocidad) y devuelve una lista de
# intensidades 0..1 por LED, o una lista de colores (arcoíris).

def ef_fijo(n, t, rgb, v):
    return [1.0] * n


def ef_respirar(n, t, rgb, v):
    periodo = 4.0 - 3.0 * v                     # 4 s (lento) .. 1 s (rápido)
    nivel = 0.15 + 0.85 * (0.5 - 0.5 * math.cos(2 * math.pi * t / periodo))
    return [nivel] * n


def ef_parpadeo(n, t, rgb, v):
    periodo = 1.5 - 1.2 * v                     # 1,5 s .. 0,3 s
    return [1.0 if (t % periodo) < periodo / 2 else 0.0] * n


def ef_barrido(n, t, rgb, v):
    pos = (t * (5 + 45 * v)) % n                # LEDs por segundo
    ancho = max(3, n // 10)
    out = []
    for i in range(n):
        d = min(abs(i - pos), n - abs(i - pos))
        out.append(max(0.0, 1 - d / ancho))
    return out


def ef_arcoiris(n, t, rgb, v):
    vel = 0.05 + 0.5 * v
    return [colorsys.hsv_to_rgb((i / n + t * vel) % 1, 1, 1) for i in range(n)]


EFECTOS = {
    "fijo": ef_fijo,
    "respirar": ef_respirar,
    "parpadeo": ef_parpadeo,
    "barrido": ef_barrido,
    "arcoiris": ef_arcoiris,
}


class Motor:
    """Mantiene la acción activa, sus timers y dibuja los cuadros."""

    def __init__(self, tira, brillo_max=0.6, fps=50):
        self.tira = tira
        self.brillo_max = brillo_max
        self.fps = fps
        self.lock = threading.Lock()
        self.accion = None          # dict de la acción activa
        self.inicio = 0.0           # momento en que arrancó la acción activa
        self.resolver = None        # función id -> acción (para escalar)
        threading.Thread(target=self._loop, daemon=True).start()

    # ---- control
    def activar(self, accion):
        with self.lock:
            self.accion = dict(accion)
            self.inicio = time.monotonic()

    def apagar(self):
        with self.lock:
            self.accion = None

    def estado(self):
        with self.lock:
            if not self.accion:
                return {"activa": None}
            a = self.accion
            trans = time.monotonic() - self.inicio
            res = {
                "activa": {k: a.get(k) for k in ("id", "nombre", "color", "efecto")},
                "segundos_activa": round(trans),
                "apaga_en_seg": None,
                "escala_en_seg": None,
            }
            if a.get("apagar_en_min"):
                res["apaga_en_seg"] = max(0, round(a["apagar_en_min"] * 60 - trans))
            if a.get("escalar_a") and a.get("escalar_en_min"):
                res["escala_en_seg"] = max(0, round(a["escalar_en_min"] * 60 - trans))
            return res

    # ---- bucle
    def _revisar_timers(self, ahora):
        a = self.accion
        trans = ahora - self.inicio
        if a.get("escalar_a") and a.get("escalar_en_min") and trans >= a["escalar_en_min"] * 60:
            sig = self.resolver(a["escalar_a"]) if self.resolver else None
            if sig:
                self.accion, self.inicio = dict(sig), ahora
                return
        if a.get("apagar_en_min") and trans >= a["apagar_en_min"] * 60:
            self.accion = None

    def _loop(self):
        negro = [(0, 0, 0)] * self.tira.n
        apagada = False
        while True:
            ahora = time.monotonic()
            with self.lock:
                if self.accion:
                    self._revisar_timers(ahora)
                a = self.accion
                inicio = self.inicio
            if not a:
                if not apagada:
                    self.tira.mostrar(negro)
                    apagada = True
                time.sleep(0.1)
                continue
            apagada = False
            t = ahora - inicio
            rgb = hex_a_rgb(a["color"])
            brillo = a.get("brillo", 0.5) * self.brillo_max
            vals = EFECTOS[a["efecto"]](self.tira.n, t, rgb, a.get("velocidad", 0.5))
            if a["efecto"] == "arcoiris":
                px = [tuple(int(c * 255 * brillo) for c in col) for col in vals]
            else:
                px = [tuple(int(c * k * brillo) for c in rgb) for k in vals]
            self.tira.mostrar(px)
            time.sleep(1 / self.fps)
