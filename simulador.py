"""Simulador de pago de deudas, mes a mes.

Autor: John Alejandro Pérez Pérez

Lee un presupuesto y una lista de deudas en JSON y responde tres preguntas:
cuándo queda cada deuda en cero, cuánto se paga en intereses y cuánto ingreso
extra hace falta para terminar en un plazo dado. Solo usa la biblioteca estándar.

Uso:
    python simulador.py ejemplos/hogar.json
    python simulador.py ejemplos/hogar.json --extra 500000 --estrategia bola_de_nieve
    python simulador.py ejemplos/hogar.json --plazo 24
    python simulador.py ejemplos/hogar.json --csv resultado.csv
"""
import argparse
import csv
import json
import sys
from dataclasses import dataclass
from pathlib import Path

CERO = 0.5            # por debajo de medio peso, la deuda se da por pagada
MESES_MAXIMOS = 600
COLUMNAS = {"mes", "atraso", "total"}


@dataclass(frozen=True)
class Deuda:
    nombre: str
    saldo: float
    tasa_mensual: float
    cuota: float

    def __post_init__(self):
        if self.saldo < 0 or self.tasa_mensual < 0 or self.cuota < 0:
            raise ValueError(f"{self.nombre}: saldo, tasa y cuota no pueden ser negativos.")


@dataclass(frozen=True)
class Plan:
    ingreso: float
    gastos: float
    deudas: tuple
    recargo_atraso: float = 0.02
    eventos: tuple = ()          # (mes, valor): primas, matrículas, impuestos


def mensual(tasa_ea):
    """Convierte una tasa efectiva anual en mensual."""
    return (1 + tasa_ea) ** (1 / 12) - 1


def _tasa(nombre, valor):
    if not 0 <= valor <= 10:
        raise ValueError(f"{nombre}: la tasa va en decimal; 28 % se escribe 0.28.")
    return valor


def _evento(e):
    if type(e["mes"]) is not int or e["mes"] < 1:
        raise ValueError(f"Evento con mes no válido: {e['mes']!r}. Usa un entero desde 1.")
    return e["mes"], float(e["valor"])


def cargar(ruta):
    d = json.loads(Path(ruta).read_text(encoding="utf-8"))
    deudas = []
    for x in d["deudas"]:
        if ("tasa_ea" in x) == ("tasa_mensual" in x):
            raise ValueError(f"{x['nombre']}: escribe tasa_ea o tasa_mensual, solo una.")
        if x["nombre"] in COLUMNAS:
            raise ValueError(f"'{x['nombre']}' es una columna del resultado; usa otro nombre.")
        anual = "tasa_ea" in x
        tasa = _tasa(x["nombre"], float(x["tasa_ea" if anual else "tasa_mensual"]))
        deudas.append(Deuda(x["nombre"], float(x["saldo"]), mensual(tasa) if anual else tasa, float(x["cuota"])))
    if len({x.nombre for x in deudas}) != len(deudas):
        raise ValueError("Hay dos deudas con el mismo nombre.")
    eventos = tuple(_evento(e) for e in d.get("eventos", []))
    return Plan(float(d["ingreso_mensual"]), float(d["gastos_mensuales"]), tuple(deudas),
                _tasa("recargo_atraso", float(d.get("recargo_atraso", 0.02))), eventos)


def ordenar(deudas, estrategia):
    """Orden en que se reparte lo que sobra cada mes."""
    if estrategia == "avalancha":           # primero la tasa más alta: menos intereses
        return sorted(deudas, key=lambda x: (-x.tasa_mensual, x.saldo))
    if estrategia == "bola_de_nieve":       # primero la más pequeña: resultados más pronto
        return sorted(deudas, key=lambda x: (x.saldo, -x.tasa_mensual))
    if estrategia == "lista":               # el orden del archivo
        return list(deudas)
    raise ValueError(f"Estrategia no reconocida: {estrategia}")


def simular(plan, extra=0, estrategia="avalancha", meses=MESES_MAXIMOS):
    """Corre el plan. Lo que no alcanza un mes se vuelve atraso, cobra recargo y se paga primero."""
    deudas = ordenar(plan.deudas, estrategia)
    saldos = {x.nombre: float(x.saldo) for x in deudas}
    eventos = {}
    for mes, valor in plan.eventos:
        eventos[mes] = eventos.get(mes, 0) + valor
    en_cero = {n: 0 for n, s in saldos.items() if s < CERO}
    atraso = intereses = 0.0
    filas = []
    for mes in range(1, meses + 1):
        disponible = plan.ingreso + extra + eventos.get(mes, 0) - plan.gastos
        recargo = atraso * plan.recargo_atraso
        atraso += recargo
        intereses += recargo
        for x in deudas:
            interes = saldos[x.nombre] * x.tasa_mensual
            intereses += interes
            saldos[x.nombre] += interes
            cuota = min(saldos[x.nombre], x.cuota)
            saldos[x.nombre] -= cuota
            disponible -= cuota
        if disponible < 0:
            atraso -= disponible
        else:
            pago = min(atraso, disponible)
            atraso -= pago
            disponible -= pago
            for x in deudas:
                abono = min(saldos[x.nombre], disponible)
                saldos[x.nombre] -= abono
                disponible -= abono
        for n, s in saldos.items():
            if s < CERO and n not in en_cero:
                en_cero[n] = mes
        total = sum(saldos.values()) + atraso
        filas.append({"mes": mes, **{n: round(s) for n, s in saldos.items()}, "atraso": round(atraso), "total": round(total)})
        if total < CERO:
            break
    return {"filas": filas, "en_cero": en_cero, "intereses": intereses,
            "terminado": bool(filas) and filas[-1]["total"] < 1, "meses": len(filas)}


def extra_para(plan, plazo, estrategia="avalancha"):
    """Ingreso extra mensual mínimo para quedar en cero en `plazo` meses, por bisección."""
    def cumple(x):
        return simular(plan, x, estrategia, plazo)["terminado"]
    if cumple(0):
        return 0.0
    alto = 1.0
    while not cumple(alto):
        alto *= 2
        if alto > 1e15:
            raise ValueError("No hay un ingreso extra razonable que cumpla ese plazo.")
    bajo = alto / 2
    while alto - bajo > 1:
        medio = (alto + bajo) / 2
        bajo, alto = (bajo, medio) if cumple(medio) else (medio, alto)
    return alto


def pesos(x):
    return ("-" if x < 0 else "") + "$" + f"{abs(round(x)):,}".replace(",", ".")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan", help="Archivo JSON con el presupuesto y las deudas")
    ap.add_argument("--extra", type=float, default=0, help="Ingreso extra al mes")
    ap.add_argument("--estrategia", choices=["avalancha", "bola_de_nieve", "lista"], default="avalancha")
    ap.add_argument("--plazo", type=int, help="Calcula el ingreso extra para terminar en estos meses")
    ap.add_argument("--csv", type=Path, help="Guarda el detalle mes a mes")
    a = ap.parse_args(argv)
    if a.plazo is not None and a.plazo < 1:
        ap.error("--plazo debe ser 1 o más.")
    if a.plazo and (a.csv or a.extra):
        ap.error("--plazo calcula el extra: no se combina con --extra ni con --csv.")
    try:
        plan = cargar(a.plan)
    except (OSError, KeyError, TypeError, ValueError) as e:
        falta = "falta el campo " if isinstance(e, KeyError) else ""
        print(f"No pude leer el plan: {falta}{e}", file=sys.stderr)
        return 2
    if a.plazo:
        try:
            x = extra_para(plan, a.plazo, a.estrategia)
        except ValueError as e:
            print(e, file=sys.stderr)
            return 2
        print(f"Para quedar en cero en {a.plazo} meses hacen falta {pesos(x)} más al mes.")
        return 0
    r = simular(plan, a.extra, a.estrategia)
    print(f"Deuda inicial: {pesos(sum(x.saldo for x in plan.deudas))}  |  Estrategia: {a.estrategia}  |  Extra: {pesos(a.extra)} al mes")
    if r["terminado"]:
        print(f"Todo en cero en el mes {r['meses']}. Intereses pagados: {pesos(r['intereses'])}")
    else:
        print(f"Con este presupuesto la deuda no se termina en {MESES_MAXIMOS // 12} años.")
    for n, m in sorted(r["en_cero"].items(), key=lambda z: z[1]):
        print(f"  mes {m:>3}  {n}")
    if a.csv:
        try:
            with a.csv.open("w", newline="", encoding="utf-8-sig") as f:
                w = csv.DictWriter(f, fieldnames=r["filas"][0].keys())
                w.writeheader()
                w.writerows(r["filas"])
        except OSError as e:
            print(f"No pude guardar el detalle: {e}", file=sys.stderr)
            return 2
        print(f"Detalle guardado en {a.csv}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
