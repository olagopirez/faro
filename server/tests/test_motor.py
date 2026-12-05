import leds

GENTE = {"id": "gente", "nombre": "G", "color": "#00C060", "efecto": "respirar", "brillo": .5,
         "velocidad": .3, "apagar_en_min": 10, "escalar_a": "urgente", "escalar_en_min": 3}
URGENTE = {"id": "urgente", "nombre": "U", "color": "#FF4000", "efecto": "parpadeo", "brillo": .8,
           "velocidad": .5, "apagar_en_min": 5, "escalar_a": None, "escalar_en_min": 0}


def pasar(motor, segundos):
    """Avanza el reloj del motor sin dormir (el hilo de fondo usa el mismo lock)."""
    with motor.lock:
        # el margen evita que el redondeo de punto flotante deje la resta apenas por debajo
        ahora = motor.inicio + segundos + 0.001
        motor._revisar_timers(ahora)
    return ahora


def test_apagada_al_inicio(motor):
    assert motor.estado() == {"activa": None}


def test_estado_con_timers(motor):
    motor.activar(GENTE)
    est = motor.estado()
    assert est["activa"]["id"] == "gente"
    assert est["escala_en_seg"] == 180
    assert est["apaga_en_seg"] == 600


def test_no_escala_antes_de_tiempo(motor):
    motor.resolver = lambda id_: URGENTE
    motor.activar(GENTE)
    pasar(motor, 179)
    with motor.lock:
        assert motor.accion["id"] == "gente"


def test_escala_y_reinicia_timers(motor):
    motor.resolver = lambda id_: URGENTE if id_ == "urgente" else None
    motor.activar(GENTE)
    ahora = pasar(motor, 180)
    with motor.lock:
        assert motor.accion["id"] == "urgente"
        assert motor.inicio == ahora


def test_escalado_gana_si_coinciden(motor):
    motor.resolver = lambda id_: URGENTE
    motor.activar(dict(GENTE, apagar_en_min=3, escalar_en_min=3))
    pasar(motor, 180)
    with motor.lock:
        assert motor.accion is not None
        assert motor.accion["id"] == "urgente"


def test_se_apaga_sola(motor):
    motor.activar(URGENTE)
    pasar(motor, 300)
    with motor.lock:
        assert motor.accion is None


def test_cero_no_se_apaga(motor):
    motor.activar(dict(URGENTE, apagar_en_min=0))
    pasar(motor, 100000)
    with motor.lock:
        assert motor.accion is not None


def test_escalar_a_inexistente_no_rompe(motor):
    motor.resolver = lambda id_: None
    motor.activar(GENTE)
    pasar(motor, 180)
    with motor.lock:
        assert motor.accion["id"] == "gente"
    pasar(motor, 600)
    with motor.lock:
        assert motor.accion is None


def test_cada_efecto_devuelve_n_valores():
    for nombre, efecto in leds.EFECTOS.items():
        assert len(efecto(10, 1.23, (255, 0, 0), 0.5)) == 10, nombre
