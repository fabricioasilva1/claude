"""
Controlador Principal do Sistema de Energia
Gerencia a lógica de decisão e controle das fontes de energia.
"""

from typing import Dict, List, Tuple
from datetime import datetime
import time

from energy_sources import (
    EnergySource, SolarSource, BatterySource,
    DieselGeneratorSource, GridSource
)
from sensors import sensor_simulator, manual_input
from logger import energy_logger


class EnergyController:
    """Controlador principal do sistema de energia."""

    def __init__(self):
        self.sources: Dict[str, EnergySource] = {}
        self.load_power = 0.0  # kW
        self.priorities = {}  # {source_name: priority}
        self.is_running = False
        self.update_interval = 1.0  # segundos
        self.last_update = time.time()

        # Configurações de carregamento da bateria
        self.charge_battery_from_solar = True
        self.charge_battery_from_grid = True
        self.grid_charge_threshold = 0.50  # Carrega se tarifa < R$0.50/kWh

    def add_source(self, source: EnergySource):
        """Adiciona uma fonte de energia ao sistema."""
        self.sources[source.name] = source
        energy_logger.log_event('source_added', {'source': source.name})

    def remove_source(self, source_name: str):
        """Remove uma fonte de energia do sistema."""
        if source_name in self.sources:
            del self.sources[source_name]
            energy_logger.log_event('source_removed', {'source': source_name})

    def set_priorities(self, priorities: Dict[str, int]):
        """
        Define prioridades das fontes.
        priorities: {source_name: priority} (1 = maior prioridade)
        """
        self.priorities = priorities
        for source_name, priority in priorities.items():
            if source_name in self.sources:
                self.sources[source_name].priority = priority

        energy_logger.log_event('priorities_updated', priorities)

    def update_sensor_readings(self):
        """Atualiza leituras dos sensores para todas as fontes."""
        # Obtém configuração atual
        config = {
            'battery_soc': self.sources.get('Bateria').soc if 'Bateria' in self.sources else 80.0,
            'diesel_active': self.sources.get('Diesel').is_active if 'Diesel' in self.sources else False,
            'base_load': self.load_power
        }

        # Simula leituras de todos os sensores
        readings = sensor_simulator.simulate_all_sources(config)

        # Atualiza cada fonte com suas leituras
        if 'Solar' in self.sources:
            solar = self.sources['Solar']
            solar_data = readings['solar']
            solar.update_readings(solar_data['voltage'], solar_data['current'])
            if isinstance(solar, SolarSource):
                solar.update_irradiance(solar_data['irradiance'])

        if 'Bateria' in self.sources:
            battery = self.sources['Bateria']
            battery_data = readings['battery']
            battery.update_readings(battery_data['voltage'], battery_data['current'])

        if 'Diesel' in self.sources:
            diesel = self.sources['Diesel']
            diesel_data = readings['diesel']
            diesel.update_readings(diesel_data['voltage'], diesel_data['current'])

        if 'Concessionária' in self.sources:
            grid = self.sources['Concessionária']
            grid_data = readings['grid']
            grid.update_readings(grid_data['voltage'], grid_data['current'])
            if isinstance(grid, GridSource):
                grid.update_current_tariff()

        # Atualiza consumo da carga
        self.load_power = readings['load_consumption']

    def _get_sorted_sources_by_priority(self) -> List[Tuple[str, EnergySource]]:
        """Retorna fontes ordenadas por prioridade (menor número = maior prioridade)."""
        available_sources = [
            (name, source) for name, source in self.sources.items()
            if source.is_available and source.get_available_power() > 0
        ]

        # Ordena por prioridade (menor primeiro) e depois por custo
        return sorted(
            available_sources,
            key=lambda x: (x[1].priority, x[1].cost_per_kwh)
        )

    def _allocate_power(self, required_power: float) -> Dict[str, float]:
        """
        Aloca potência entre as fontes disponíveis.
        Retorna dicionário {source_name: power_allocated}
        """
        allocation = {}
        remaining_power = required_power
        sorted_sources = self._get_sorted_sources_by_priority()

        for source_name, source in sorted_sources:
            if remaining_power <= 0:
                break

            available = source.get_available_power()

            if available >= remaining_power:
                # Fonte pode fornecer toda a potência restante
                allocation[source_name] = remaining_power
                remaining_power = 0
            else:
                # Fonte fornece o máximo possível
                allocation[source_name] = available
                remaining_power -= available

        return allocation, remaining_power

    def _manage_battery_charging(self, allocation: Dict[str, float]):
        """Gerencia o carregamento da bateria quando há excesso de energia."""
        if 'Bateria' not in self.sources:
            return

        battery = self.sources['Bateria']

        # Se bateria está cheia, não carrega
        if battery.soc >= battery.max_soc:
            battery.is_charging = False
            return

        # Carregamento via solar
        if self.charge_battery_from_solar and 'Solar' in allocation:
            solar = self.sources['Solar']
            excess_solar = solar.get_available_power() - allocation.get('Solar', 0)

            if excess_solar > 1.0:  # Mínimo 1kW para carregar
                charge_power = min(excess_solar, battery.max_power)
                duration = self.update_interval / 3600.0  # horas
                energy_charged = battery.charge(charge_power, duration)

                if energy_charged > 0:
                    energy_logger.log_battery_charge(energy_charged, 'Solar')

        # Carregamento via rede (em horários baratos)
        if self.charge_battery_from_grid and 'Concessionária' in self.sources:
            grid = self.sources['Concessionária']

            if isinstance(grid, GridSource) and grid.current_tariff < self.grid_charge_threshold:
                if battery.soc < 80:  # Carrega até 80% em horários baratos
                    charge_power = battery.max_power * 0.5  # 50% da potência máxima
                    duration = self.update_interval / 3600.0
                    energy_charged = battery.charge(charge_power, duration)

                    if energy_charged > 0:
                        energy_logger.log_battery_charge(energy_charged, 'Concessionária')

    def _update_battery_discharge(self, power_used: float):
        """Atualiza descarga da bateria se estiver sendo usada."""
        if 'Bateria' not in self.sources:
            return

        battery = self.sources['Bateria']

        if battery.is_active and power_used > 0:
            duration = self.update_interval / 3600.0  # horas
            battery.discharge(power_used, duration)

    def control_step(self):
        """Executa um ciclo de controle."""
        # Atualiza sensores
        self.update_sensor_readings()

        # Aloca potência entre as fontes
        allocation, deficit = self._allocate_power(self.load_power)

        # Verifica se há déficit de energia
        if deficit > 0.1:  # Tolerância de 0.1 kW
            energy_logger.log_alert(
                'power_deficit',
                f'Déficit de potência: {deficit:.2f} kW. Carga: {self.load_power:.2f} kW'
            )

        # Ativa/desativa fontes baseado na alocação
        for source_name, source in self.sources.items():
            if source_name in allocation and allocation[source_name] > 0:
                if not source.is_active:
                    source.activate()
                    energy_logger.log_source_activation(
                        source_name,
                        f'Necessário para suprir {allocation[source_name]:.2f} kW'
                    )
            else:
                if source.is_active:
                    source.deactivate()
                    energy_logger.log_source_deactivation(
                        source_name,
                        'Não necessária no momento'
                    )

        # Gerencia carregamento da bateria
        self._manage_battery_charging(allocation)

        # Atualiza descarga da bateria
        if 'Bateria' in allocation:
            self._update_battery_discharge(allocation['Bateria'])

        # Calcula custo do consumo
        cost = self._calculate_consumption_cost(allocation)

        # Registra consumo
        active_sources = list(allocation.keys())
        energy_logger.log_consumption(
            active_sources,
            self.load_power,
            cost,
            self.update_interval
        )

        return {
            'load_power': self.load_power,
            'allocation': allocation,
            'deficit': deficit,
            'cost': cost,
            'active_sources': active_sources
        }

    def _calculate_consumption_cost(self, allocation: Dict[str, float]) -> float:
        """Calcula o custo do consumo atual."""
        total_cost = 0.0
        duration_hours = self.update_interval / 3600.0

        for source_name, power in allocation.items():
            if source_name in self.sources:
                source = self.sources[source_name]
                energy = power * duration_hours  # kWh
                cost = energy * source.cost_per_kwh
                total_cost += cost

        return total_cost

    def get_system_status(self) -> Dict:
        """Retorna status completo do sistema."""
        sources_status = {
            name: source.get_status()
            for name, source in self.sources.items()
        }

        summary = energy_logger.get_session_summary()

        return {
            'timestamp': datetime.now().isoformat(),
            'is_running': self.is_running,
            'load_power': round(self.load_power, 2),
            'sources': sources_status,
            'session_summary': summary,
            'priorities': self.priorities
        }

    def get_report(self) -> Dict:
        """Gera relatório completo."""
        # Calcula custo médio da rede para análise de economia
        grid = self.sources.get('Concessionária')
        avg_grid_cost = 0.60  # Padrão

        if grid and isinstance(grid, GridSource):
            if grid.tariff_table:
                avg_grid_cost = sum(grid.tariff_table.values()) / len(grid.tariff_table)

        return energy_logger.generate_report(avg_grid_cost)

    def start(self):
        """Inicia o controlador."""
        self.is_running = True
        energy_logger.log_event('controller_started', {
            'sources': list(self.sources.keys())
        })

    def stop(self):
        """Para o controlador."""
        self.is_running = False

        # Desativa todas as fontes
        for source in self.sources.values():
            source.deactivate()

        energy_logger.log_event('controller_stopped', {})


# Instância global do controlador
energy_controller = EnergyController()
