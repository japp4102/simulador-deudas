import json
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from simulador import Deuda, Plan, cargar, extra_para, main, mensual, simular  # noqa: E402


def plan(ingreso, gastos, *deudas, **k):
    return Plan(ingreso, gastos, tuple(deudas), **k)


class Pruebas(unittest.TestCase):
    def test_tasa_mensual_equivale_a_la_anual(self):
        self.assertAlmostEqual((1 + mensual(0.28)) ** 12, 1.28)

    def test_sin_intereses_es_una_division(self):
        r = simular(plan(100, 0, Deuda("A", 1000, 0, 100)))
        self.assertEqual((r["meses"], r["intereses"]), (10, 0))

    def test_cuota_fija_coincide_con_la_formula_de_anualidad(self):
        saldo, tasa, n = 1_000_000, 0.02, 24
        cuota = saldo * tasa / (1 - (1 + tasa) ** -n)
        r = simular(plan(cuota, 0, Deuda("A", saldo, tasa, cuota)))
        self.assertEqual(r["meses"], n)
        self.assertAlmostEqual(r["intereses"], cuota * n - saldo, delta=1)

    def test_se_conserva_la_plata(self):
        # Todo lo que entra se va en gastos, capital o intereses; sobra algo solo en el último mes.
        p = plan(500, 200, Deuda("A", 2000, 0.03, 50), Deuda("B", 1000, 0.01, 50))
        r = simular(p)
        pagado = 3000 + r["intereses"]
        self.assertLessEqual(pagado, 300 * r["meses"] + 1)
        self.assertGreater(pagado, 300 * (r["meses"] - 1))

    def test_avalancha_nunca_paga_mas_intereses(self):
        p = cargar(RAIZ / "ejemplos" / "hogar.json")
        self.assertLessEqual(simular(p, estrategia="avalancha")["intereses"], simular(p, estrategia="bola_de_nieve")["intereses"])

    def test_lo_que_no_alcanza_se_vuelve_atraso(self):
        r = simular(plan(50, 0, Deuda("A", 1000, 0, 100)), meses=3)
        self.assertGreater(r["filas"][-1]["atraso"], 150)
        self.assertFalse(r["terminado"])

    def test_el_extra_calculado_cumple_y_es_el_minimo(self):
        p = cargar(RAIZ / "ejemplos" / "hogar.json")
        x = extra_para(p, 12)
        self.assertTrue(simular(p, x, meses=12)["terminado"])
        self.assertFalse(simular(p, x - 5, meses=12)["terminado"])

    def test_si_ya_cumple_no_pide_extra(self):
        self.assertEqual(extra_para(plan(1000, 0, Deuda("A", 500, 0, 100)), 2), 0)

    def test_dos_eventos_en_el_mismo_mes_se_suman(self):
        r = simular(plan(0, 0, Deuda("A", 300, 0, 0), eventos=((1, 100), (1, 200))))
        self.assertEqual(r["meses"], 1)

    def test_rechaza_valores_negativos(self):
        with self.assertRaises(ValueError):
            Deuda("A", -1, 0, 0)

    def cargar_texto(self, **cambios):
        base = {"ingreso_mensual": 100, "gastos_mensuales": 0, "deudas": [{"nombre": "A", "saldo": 1000, "tasa_ea": 0.1, "cuota": 50}]}
        base["deudas"][0].update(cambios.pop("deuda", {}))
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "p.json"
            f.write_text(json.dumps({**base, **cambios}), encoding="utf-8")
            return cargar(f)

    def test_acepta_numeros_entre_comillas(self):
        self.assertEqual(self.cargar_texto(deuda={"saldo": "1000"}, ingreso_mensual="100").deudas[0].saldo, 1000)

    def test_rechaza_datos_que_cambiarian_el_resultado_en_silencio(self):
        for malo in ({"deuda": {"tasa_ea": 28}}, {"deuda": {"nombre": "atraso"}},
                     {"eventos": [{"mes": "2", "valor": 5}]}, {"eventos": [{"mes": 0, "valor": 5}]}):
            with self.subTest(malo), self.assertRaises(ValueError):
                self.cargar_texto(**malo)

    def test_linea_de_comandos(self):
        with tempfile.TemporaryDirectory() as d:
            salida = Path(d) / "r.csv"
            self.assertEqual(main([str(RAIZ / "ejemplos" / "hogar.json"), "--csv", str(salida)]), 0)
            self.assertIn("total", salida.read_text(encoding="utf-8-sig").splitlines()[0])
        self.assertEqual(main(["no-existe.json"]), 2)


if __name__ == "__main__":
    unittest.main()
