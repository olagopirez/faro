"""Prueba rápida de la tira: rojo, verde, azul y blanco, 2 segundos cada uno.
Uso: sudo python3 prueba.py [cantidad_de_leds] [orden_color]
Ej.: sudo python3 prueba.py 10 GRB
"""
import sys
import time

from rpi_ws281x import PixelStrip, ws

n = int(sys.argv[1]) if len(sys.argv) > 1 else 10
orden = sys.argv[2] if len(sys.argv) > 2 else "GRB"
tipo = getattr(ws, f"WS2811_STRIP_{orden}")
tira = PixelStrip(n, 18, 800000, 10, False, 50, 0, tipo)   # brillo 50/255: seguro desde el pin 5V del Pi
tira.begin()

for nombre, (r, g, b) in [("ROJO", (255, 0, 0)), ("VERDE", (0, 255, 0)),
                          ("AZUL", (0, 0, 255)), ("BLANCO", (255, 255, 255))]:
    print("Debería verse", nombre)
    for i in range(n):
        tira.setPixelColorRGB(i, r, g, b)
    tira.show()
    time.sleep(2)

for i in range(n):
    tira.setPixelColorRGB(i, 0, 0, 0)
tira.show()
print("Listo.")
