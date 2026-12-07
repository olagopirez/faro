import copy
import json

import pytest


def _acciones(cliente):
    return cliente.get("/api/acciones").get_json()


def _archivo(cliente):
    return cliente.config_path.read_text(encoding="utf-8")


def test_get_acciones(cliente):
    r = cliente.get("/api/acciones")
    assert r.status_code == 200
    assert [a["id"] for a in r.get_json()] == ["gente", "urgente"]


def test_disparar_y_estado(cliente):
    r = cliente.post("/api/disparar/gente")
    assert r.get_json()["activa"]["id"] == "gente"
    assert cliente.get("/api/estado").get_json()["activa"]["id"] == "gente"


def test_disparar_inexistente(cliente):
    assert cliente.post("/api/disparar/nada").status_code == 404


def test_apagar(cliente):
    cliente.post("/api/disparar/gente")
    assert cliente.post("/api/apagar").get_json() == {"activa": None}


def test_put_guarda_en_archivo(cliente):
    nuevas = _acciones(cliente)[:2]
    nuevas[0]["nombre"] = "Cambiado"
    assert cliente.put("/api/acciones", json=nuevas).status_code == 200
    guardado = json.loads(_archivo(cliente))
    assert guardado["acciones"] == nuevas
    assert guardado["hardware"]["num_leds"] == 10


def _mut(**cambios):
    def f(acciones):
        acciones[0].update(cambios)
        return acciones
    return f


def _repetidos(acciones):
    acciones[1]["id"] = acciones[0]["id"]
    return acciones


@pytest.mark.parametrize("mutar", [
    _mut(color="#12"),
    _mut(id="Con Mayus"),
    _repetidos,
    _mut(brillo=1.5),
    _mut(apagar_en_min=241),
    _mut(escalar_a="gente"),
    _mut(escalar_a="inexistente"),
    _mut(efecto="x"),
    lambda acciones: [],
], ids=["color", "id", "ids_repetidos", "brillo", "apagar_en_min",
        "escalar_a_si_misma", "escalar_a_inexistente", "efecto", "lista_vacia"])
def test_put_rechaza(cliente, mutar):
    antes = _archivo(cliente)
    cuerpo = mutar(copy.deepcopy(_acciones(cliente)))
    assert cliente.put("/api/acciones", json=cuerpo).status_code == 400
    assert _archivo(cliente) == antes


def test_put_elementos_no_objeto(cliente):
    antes = _archivo(cliente)
    assert cliente.put("/api/acciones", json=[1, "x"]).status_code == 400
    assert _archivo(cliente) == antes


@pytest.mark.parametrize("cuerpo", ["hola", {}])
def test_put_cuerpo_no_lista(cliente, cuerpo):
    antes = _archivo(cliente)
    assert cliente.put("/api/acciones", json=cuerpo).status_code == 400
    assert _archivo(cliente) == antes


@pytest.mark.parametrize("caso", [
    {"id": []},
    {"efecto": []},
    {"escalar_a": {}},
    {"color": 5},
    {"nombre": None},
    {"nombre": []},
], ids=["id_lista", "efecto_lista", "escalar_a_dict", "color_numero", "nombre_null", "nombre_lista"])
def test_put_campos_de_tipo_incorrecto(cliente, caso):
    antes = _archivo(cliente)
    cuerpo = copy.deepcopy(_acciones(cliente))
    cuerpo[0].update(caso)
    assert cliente.put("/api/acciones", json=cuerpo).status_code == 400
    assert _archivo(cliente) == antes


def test_probar_dura_10s(cliente):
    accion = _acciones(cliente)[0]
    assert cliente.post("/api/probar", json=accion).status_code == 200
    assert cliente.get("/api/estado").get_json()["apaga_en_seg"] == 10


def test_probar_cuerpo_no_objeto(cliente):
    assert cliente.post("/api/probar", json=[1]).status_code == 400


def test_probar_invalida(cliente):
    accion = {**_acciones(cliente)[0], "color": "rojo"}
    assert cliente.post("/api/probar", json=accion).status_code == 400


def test_probar_efecto_de_tipo_incorrecto(cliente):
    accion = {**_acciones(cliente)[0], "efecto": []}
    assert cliente.post("/api/probar", json=accion).status_code == 400
