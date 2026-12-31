import json
from pathlib import Path
import subprocess
import sys
import unittest
from calculadora_disponibilidade import calculate


class CalculationTests(unittest.TestCase):
    def base(self):
        return {"service":"teste", "window":{"start":"2026-01-01T00:00:00Z", "end":"2026-01-01T01:00:00Z"}, "downtimes":[]}

    def test_sem_indisponibilidade(self):
        r=calculate(self.base())
        self.assertEqual(r["downtime_seconds"], 0)
        self.assertEqual(r["availability_percent"], 100)

    def test_sobreposicao_e_clip_fora_da_janela(self):
        d=self.base(); d["downtimes"]=[
            {"start":"2025-12-31T23:50:00Z","end":"2026-01-01T00:10:00Z"},
            {"start":"2026-01-01T00:05:00Z","end":"2026-01-01T00:20:00Z"},
            {"start":"2026-01-01T01:01:00Z","end":"2026-01-01T01:02:00Z"}]
        r=calculate(d)
        self.assertEqual(r["downtime_seconds"], 1200)
        self.assertEqual(r["merged_downtime_intervals"], 1)

    def test_offset_equivalente_e_limites(self):
        d=self.base(); d["window"]={"start":"2025-12-31T21:00:00-03:00","end":"2025-12-31T22:00:00-03:00"}
        d["downtimes"]=[{"start":"2025-12-31T21:00:00-03:00","end":"2025-12-31T22:00:00-03:00"}]
        self.assertEqual(calculate(d)["availability_percent"], 0)

    def test_slo(self):
        d=self.base(); d["slo_percent"]=99.99
        self.assertTrue(calculate(d)["slo_met"])
        d["downtimes"]=[{"start":"2026-01-01T00:00:00Z","end":"2026-01-01T00:01:00Z"}]
        self.assertFalse(calculate(d)["slo_met"])

    def test_rejeita_horario_sem_fuso_janela_invertida_e_intervalo_invertido(self):
        for mutate in (
            lambda d: d["window"].update(start="2026-01-01T00:00:00"),
            lambda d: d["window"].update(end="2025-12-31T23:59:00Z"),
            lambda d: d["downtimes"].append({"start":"2026-01-01T00:20:00Z","end":"2026-01-01T00:10:00Z"}),
        ):
            d=self.base(); mutate(d)
            with self.assertRaises(ValueError): calculate(d)

    def test_slo_invalido(self):
        d=self.base(); d["slo_percent"]=101
        with self.assertRaises(ValueError): calculate(d)

    def test_cli_sucesso_e_erro(self):
        root=Path(__file__).resolve().parents[1]
        ok=subprocess.run([sys.executable,str(root/"calculadora_disponibilidade.py"),str(root/"exemplo.json"),"--json"],capture_output=True,text=True)
        self.assertEqual(ok.returncode,0,ok.stderr)
        self.assertIn('"slo_met": false',ok.stdout)
        invalid=subprocess.run([sys.executable,str(root/"calculadora_disponibilidade.py"),str(root/"tests"/"entrada_invalida.json")],capture_output=True,text=True)
        self.assertEqual(invalid.returncode,2)
        bad=subprocess.run([sys.executable,str(root/"calculadora_disponibilidade.py"),str(root/"nao-existe.json")],capture_output=True,text=True)
        self.assertEqual(bad.returncode,2)

if __name__ == "__main__": unittest.main()
