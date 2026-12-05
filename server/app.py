"""Faro - servidor del sistema de aviso: API REST + página web para la secretaría."""
import json
import os
import re
import threading
import time

from flask import Flask, jsonify, request, send_from_directory

from leds import EFECTOS, Motor, Tira

BASE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.environ.get("FARO_CONFIG") or os.path.join(BASE, "config.json")
_lock = threading.Lock()


def cargar():
    with open(CONFIG, encoding="utf-8") as f:
        return json.load(f)


def guardar(cfg):
    tmp = CONFIG + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    os.replace(tmp, CONFIG)          # escritura atómica: no se corrompe si se corta la luz


def validar_accion(a, ids):
    err = []
    if not isinstance(a.get("id"), str) or not re.fullmatch(r"[a-z0-9_-]{1,30}", a["id"]):
        err.append("id inválido (minúsculas, números, - o _)")
    if not isinstance(a.get("nombre"), str) or not a["nombre"].strip():
        err.append("falta nombre")
    if not isinstance(a.get("color"), str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", a["color"]):
        err.append("color debe ser #RRGGBB")
    if not isinstance(a.get("efecto"), str) or a["efecto"] not in EFECTOS:
        err.append("efecto desconocido")
    for k in ("brillo", "velocidad"):
        if not isinstance(a.get(k), (int, float)) or not 0 <= a[k] <= 1:
            err.append(f"{k} debe estar entre 0 y 1")
    for k in ("apagar_en_min", "escalar_en_min"):
        if not isinstance(a.get(k, 0), (int, float)) or not 0 <= a.get(k, 0) <= 240:
            err.append(f"{k} debe estar entre 0 y 240")
    esc = a.get("escalar_a")
    if esc not in (None, "") and (not isinstance(esc, str) or esc not in ids or esc == a.get("id")):
        err.append("escalar_a debe ser otra acción existente")
    return err


cfg = cargar()
hw = cfg["hardware"]
motor = Motor(Tira(hw["num_leds"], hw["gpio"], hw["orden_color"]), hw["brillo_max"])


def buscar(id_):
    with _lock:
        return next((a for a in cfg["acciones"] if a["id"] == id_), None)


motor.resolver = buscar
app = Flask(__name__, static_folder="static")


@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/api/acciones")
def get_acciones():
    with _lock:
        return jsonify(cfg["acciones"])


@app.put("/api/acciones")
def put_acciones():
    nuevas = request.get_json(silent=True)
    if not isinstance(nuevas, list) or not nuevas:
        return jsonify(error="se espera una lista no vacía de acciones"), 400
    if not all(isinstance(a, dict) for a in nuevas):
        return jsonify(error="cada acción debe ser un objeto"), 400
    ids = [a.get("id") for a in nuevas if isinstance(a.get("id"), str)]
    if len(set(ids)) != len(ids):
        return jsonify(error="hay ids repetidos"), 400
    errores = {}
    for a in nuevas:
        e = validar_accion(a, ids)
        if e:
            errores[str(a.get("nombre") or a.get("id") or "?")] = e
    if errores:
        return jsonify(error="validación", detalle=errores), 400
    with _lock:
        cfg["acciones"] = nuevas
        guardar(cfg)
    return jsonify(ok=True)


@app.post("/api/disparar/<id_>")
def disparar(id_):
    a = buscar(id_)
    if not a:
        return jsonify(error="acción no encontrada"), 404
    motor.activar(a)
    return jsonify(motor.estado())


@app.post("/api/probar")
def probar():
    a = request.get_json(silent=True)
    if not isinstance(a, dict):
        return jsonify(error="se espera un objeto"), 400
    a = {**a, "id": a.get("id") or "prueba", "escalar_a": None,
         "apagar_en_min": 10 / 60}           # la prueba dura 10 segundos
    e = validar_accion({**a, "nombre": a.get("nombre") or "prueba"}, [a["id"]])
    if e:
        return jsonify(error="validación", detalle=e), 400
    motor.activar(a)
    return jsonify(ok=True)


@app.post("/api/apagar")
def apagar():
    motor.apagar()
    return jsonify(motor.estado())


@app.get("/api/estado")
def estado():
    return jsonify(motor.estado())


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 80)), threaded=True)
