#!/usr/bin/env python3
"""Calculadora didática de disponibilidade; não acessa serviços externos."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys


def parse_instant(value: str, field: str) -> datetime:
    if not isinstance(value, str):
        raise ValueError(f"{field}: esperado texto ISO 8601 com fuso")
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field}: data/hora ISO 8601 inválida: {value!r}") from exc
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError(f"{field}: informe fuso explícito (por exemplo -03:00 ou Z)")
    return dt.astimezone(timezone.utc)


def calculate(data: dict) -> dict:
    if not isinstance(data, dict):
        raise ValueError("A raiz do JSON deve ser um objeto")
    try:
        name = data["service"]
        window = data["window"]
        incidents = data["downtimes"]
    except (KeyError, TypeError) as exc:
        raise ValueError("Campos obrigatórios: service, window e downtimes") from exc
    if not isinstance(name, str) or not name.strip():
        raise ValueError("service deve ser texto não vazio")
    if not isinstance(window, dict) or not isinstance(incidents, list):
        raise ValueError("window deve ser objeto e downtimes deve ser lista")
    try:
        start = parse_instant(window["start"], "window.start")
        end = parse_instant(window["end"], "window.end")
    except KeyError as exc:
        raise ValueError("window requer start e end") from exc
    if end <= start:
        raise ValueError("window.end deve ser posterior a window.start")
    period = (end - start).total_seconds()
    clipped = []
    for i, item in enumerate(incidents):
        if not isinstance(item, dict):
            raise ValueError(f"downtimes[{i}] deve ser objeto")
        try:
            a = parse_instant(item["start"], f"downtimes[{i}].start")
            b = parse_instant(item["end"], f"downtimes[{i}].end")
        except KeyError as exc:
            raise ValueError(f"downtimes[{i}] requer start e end") from exc
        if b <= a:
            raise ValueError(f"downtimes[{i}].end deve ser posterior ao start")
        left, right = max(a, start), min(b, end)
        if right > left:
            clipped.append((left, right))
    clipped.sort()
    merged = []
    for a, b in clipped:
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    outage = sum((b-a).total_seconds() for a,b in merged)
    uptime = period - outage
    availability = uptime / period * 100
    slo = data.get("slo_percent")
    if slo is not None:
        if isinstance(slo, bool) or not isinstance(slo, (int, float)) or not 0 <= slo <= 100:
            raise ValueError("slo_percent deve ser número entre 0 e 100")
    return {
        "service": name.strip(), "window_start_utc": start.isoformat(), "window_end_utc": end.isoformat(),
        "window_seconds": period, "downtime_seconds": outage, "uptime_seconds": uptime,
        "availability_percent": availability, "slo_percent": slo,
        "slo_met": None if slo is None else availability >= slo,
        "merged_downtime_intervals": len(merged),
    }


def render(result: dict) -> str:
    lines = [f"Serviço: {result['service']}", f"Janela (s): {result['window_seconds']:.0f}",
             f"Indisponibilidade (s): {result['downtime_seconds']:.0f}", f"Disponibilidade: {result['availability_percent']:.5f}%"]
    if result["slo_percent"] is not None:
        lines.append(f"SLO: {result['slo_percent']:.5f}% — {'ATINGIDO' if result['slo_met'] else 'NÃO ATINGIDO'}")
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Calcula disponibilidade com intervalos fictícios, sem conexão externa.")
    parser.add_argument("arquivo", type=Path, help="JSON de entrada")
    parser.add_argument("--json", action="store_true", help="imprime resultado em JSON")
    args = parser.parse_args(argv)
    try:
        data = json.loads(args.arquivo.read_text(encoding="utf-8"))
        result = calculate(data)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else render(result))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
