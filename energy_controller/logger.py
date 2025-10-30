"""
Sistema de Logging e Análise de Dados
Registra operações, consumo, custos e gera relatórios.
"""

import json
import os
from datetime import datetime, timedelta
from typing import Dict, List
from collections import defaultdict


class EnergyLogger:
    """Gerencia logs do sistema de energia."""

    def __init__(self, log_dir: str = "logs"):
        self.log_dir = log_dir
        self.current_log_file = None
        self.session_start = datetime.now()
        self.total_consumption = 0.0  # kWh
        self.total_cost = 0.0  # R$
        self.source_usage = defaultdict(float)  # Tempo de uso por fonte
        self.source_energy = defaultdict(float)  # Energia fornecida por fonte
        self.source_cost = defaultdict(float)  # Custo por fonte
        self._ensure_log_dir()
        self._create_new_log_file()

    def _ensure_log_dir(self):
        """Garante que o diretório de logs existe."""
        if not os.path.exists(self.log_dir):
            os.makedirs(self.log_dir)

    def _create_new_log_file(self):
        """Cria um novo arquivo de log."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.current_log_file = os.path.join(
            self.log_dir,
            f"energy_log_{timestamp}.jsonl"
        )

    def log_event(self, event_type: str, data: Dict):
        """
        Registra um evento no log.

        Args:
            event_type: Tipo do evento (source_change, consumption, alert, etc.)
            data: Dados do evento
        """
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'event_type': event_type,
            'data': data
        }

        with open(self.current_log_file, 'a') as f:
            f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')

    def log_source_activation(self, source_name: str, reason: str):
        """Registra ativação de uma fonte."""
        self.log_event('source_activation', {
            'source': source_name,
            'reason': reason
        })

    def log_source_deactivation(self, source_name: str, reason: str):
        """Registra desativação de uma fonte."""
        self.log_event('source_deactivation', {
            'source': source_name,
            'reason': reason
        })

    def log_consumption(self, sources_active: List[str], power: float,
                       cost: float, duration_seconds: float = 1.0):
        """
        Registra consumo de energia.

        Args:
            sources_active: Lista de fontes ativas
            power: Potência consumida (kW)
            cost: Custo do consumo (R$)
            duration_seconds: Duração em segundos
        """
        duration_hours = duration_seconds / 3600.0
        energy = power * duration_hours  # kWh

        # Atualiza totais
        self.total_consumption += energy
        self.total_cost += cost

        # Atualiza uso por fonte
        for source in sources_active:
            self.source_usage[source] += duration_seconds
            self.source_energy[source] += energy / len(sources_active)
            self.source_cost[source] += cost / len(sources_active)

        self.log_event('consumption', {
            'sources': sources_active,
            'power_kw': round(power, 3),
            'energy_kwh': round(energy, 6),
            'cost_brl': round(cost, 4)
        })

    def log_battery_charge(self, energy: float, source: str):
        """Registra carregamento da bateria."""
        self.log_event('battery_charge', {
            'energy_kwh': round(energy, 3),
            'source': source
        })

    def log_alert(self, alert_type: str, message: str):
        """Registra um alerta do sistema."""
        self.log_event('alert', {
            'type': alert_type,
            'message': message
        })

    def get_session_summary(self) -> Dict:
        """Retorna resumo da sessão atual."""
        session_duration = datetime.now() - self.session_start
        hours = session_duration.total_seconds() / 3600.0

        avg_power = self.total_consumption / hours if hours > 0 else 0

        return {
            'session_start': self.session_start.isoformat(),
            'duration_hours': round(hours, 2),
            'total_consumption_kwh': round(self.total_consumption, 3),
            'total_cost_brl': round(self.total_cost, 2),
            'average_power_kw': round(avg_power, 2),
            'source_usage_seconds': dict(self.source_usage),
            'source_energy_kwh': {k: round(v, 3) for k, v in self.source_energy.items()},
            'source_cost_brl': {k: round(v, 2) for k, v in self.source_cost.items()}
        }

    def get_recent_logs(self, count: int = 50) -> List[Dict]:
        """
        Retorna os logs mais recentes.

        Args:
            count: Número de logs a retornar
        """
        if not os.path.exists(self.current_log_file):
            return []

        logs = []
        with open(self.current_log_file, 'r') as f:
            logs = [json.loads(line) for line in f]

        return logs[-count:]

    def calculate_savings(self, grid_cost_per_kwh: float) -> Dict:
        """
        Calcula economia usando fontes alternativas vs usar apenas rede.

        Args:
            grid_cost_per_kwh: Custo médio da rede elétrica (R$/kWh)
        """
        cost_if_only_grid = self.total_consumption * grid_cost_per_kwh
        actual_cost = self.total_cost
        savings = cost_if_only_grid - actual_cost
        savings_percentage = (savings / cost_if_only_grid * 100) if cost_if_only_grid > 0 else 0

        return {
            'total_consumption_kwh': round(self.total_consumption, 3),
            'cost_if_only_grid_brl': round(cost_if_only_grid, 2),
            'actual_cost_brl': round(actual_cost, 2),
            'savings_brl': round(savings, 2),
            'savings_percentage': round(savings_percentage, 2)
        }

    def generate_report(self, grid_cost_per_kwh: float = 0.60) -> Dict:
        """Gera relatório completo do sistema."""
        summary = self.get_session_summary()
        savings = self.calculate_savings(grid_cost_per_kwh)

        return {
            'report_generated': datetime.now().isoformat(),
            'session_summary': summary,
            'savings_analysis': savings,
            'source_breakdown': {
                source: {
                    'usage_hours': round(seconds / 3600, 2),
                    'energy_kwh': round(self.source_energy[source], 3),
                    'cost_brl': round(self.source_cost[source], 2),
                    'percentage': round(
                        (self.source_energy[source] / self.total_consumption * 100)
                        if self.total_consumption > 0 else 0, 2
                    )
                }
                for source, seconds in self.source_usage.items()
            }
        }

    def export_to_json(self, filename: str = None) -> str:
        """Exporta relatório para arquivo JSON."""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = os.path.join(self.log_dir, f"report_{timestamp}.json")

        report = self.generate_report()

        with open(filename, 'w') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        return filename


# Instância global do logger
energy_logger = EnergyLogger()
