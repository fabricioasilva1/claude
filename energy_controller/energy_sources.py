"""
Módulo de Fontes de Energia
Define as classes para cada tipo de fonte de energia do sistema.
"""

from typing import Dict, Optional
from datetime import datetime


class EnergySource:
    """Classe base para todas as fontes de energia."""

    def __init__(self, name: str, max_power: float):
        self.name = name
        self.max_power = max_power  # kW
        self.voltage = 0.0  # V
        self.current = 0.0  # A
        self.power = 0.0  # kW
        self.is_active = False
        self.is_available = True
        self.priority = 0
        self.cost_per_kwh = 0.0  # R$/kWh

    def update_readings(self, voltage: float, current: float):
        """Atualiza as leituras de tensão e corrente."""
        self.voltage = voltage
        self.current = current
        self.power = (voltage * current) / 1000  # Converter para kW

    def activate(self):
        """Ativa a fonte de energia."""
        if self.is_available:
            self.is_active = True
            return True
        return False

    def deactivate(self):
        """Desativa a fonte de energia."""
        self.is_active = False

    def can_supply(self, required_power: float) -> bool:
        """Verifica se a fonte pode fornecer a potência requerida."""
        return self.is_available and self.power >= required_power

    def get_available_power(self) -> float:
        """Retorna a potência disponível da fonte."""
        return self.power if self.is_available else 0.0

    def get_status(self) -> Dict:
        """Retorna o status completo da fonte."""
        return {
            'name': self.name,
            'type': self.__class__.__name__,
            'voltage': round(self.voltage, 2),
            'current': round(self.current, 2),
            'power': round(self.power, 2),
            'max_power': self.max_power,
            'is_active': self.is_active,
            'is_available': self.is_available,
            'priority': self.priority,
            'cost_per_kwh': round(self.cost_per_kwh, 4)
        }


class SolarSource(EnergySource):
    """Fonte de energia solar."""

    def __init__(self, max_power: float = 10.0):
        super().__init__("Solar", max_power)
        self.cost_per_kwh = 0.0  # Custo zero (após investimento inicial)
        self.irradiance = 0.0  # W/m²

    def update_irradiance(self, irradiance: float):
        """Atualiza a irradiância solar."""
        self.irradiance = irradiance
        # Simula disponibilidade baseada na irradiância
        self.is_available = irradiance > 100  # Mínimo de 100 W/m²

    def get_status(self) -> Dict:
        status = super().get_status()
        status['irradiance'] = round(self.irradiance, 2)
        return status


class BatterySource(EnergySource):
    """Fonte de energia da bateria."""

    def __init__(self, max_power: float = 8.0, capacity: float = 20.0):
        super().__init__("Bateria", max_power)
        self.capacity = capacity  # kWh
        self.soc = 100.0  # State of Charge (%)
        self.min_soc = 20.0  # SOC mínimo permitido (%)
        self.max_soc = 100.0  # SOC máximo
        self.is_charging = False
        self.cost_per_kwh = 0.0  # Custo zero (desconsiderando depreciação)

    def update_soc(self, soc: float):
        """Atualiza o estado de carga da bateria."""
        self.soc = max(0.0, min(100.0, soc))
        # Bateria disponível se SOC acima do mínimo
        self.is_available = self.soc > self.min_soc

    def charge(self, power: float, duration_hours: float = 0.01):
        """Carrega a bateria com a potência especificada."""
        if self.soc < self.max_soc:
            energy_added = power * duration_hours  # kWh
            soc_increase = (energy_added / self.capacity) * 100
            self.soc = min(self.max_soc, self.soc + soc_increase)
            self.is_charging = True
            return energy_added
        return 0.0

    def discharge(self, power: float, duration_hours: float = 0.01):
        """Descarrega a bateria com a potência especificada."""
        if self.soc > self.min_soc:
            energy_removed = power * duration_hours  # kWh
            soc_decrease = (energy_removed / self.capacity) * 100
            self.soc = max(self.min_soc, self.soc - soc_decrease)
            self.is_charging = False
            return energy_removed
        return 0.0

    def get_available_power(self) -> float:
        """Retorna a potência disponível baseada no SOC."""
        if not self.is_available:
            return 0.0
        # Reduz potência disponível quando SOC está baixo
        if self.soc < 30:
            return self.power * 0.7
        return self.power

    def get_status(self) -> Dict:
        status = super().get_status()
        status['soc'] = round(self.soc, 2)
        status['capacity'] = self.capacity
        status['min_soc'] = self.min_soc
        status['is_charging'] = self.is_charging
        status['energy_available'] = round((self.soc / 100) * self.capacity, 2)
        return status


class DieselGeneratorSource(EnergySource):
    """Fonte de energia do gerador a diesel."""

    def __init__(self, max_power: float = 15.0, fuel_cost: float = 2.50):
        super().__init__("Diesel", max_power)
        self.fuel_cost = fuel_cost  # R$/litro
        self.fuel_consumption = 0.3  # litros/kWh
        self.cost_per_kwh = fuel_cost * self.fuel_consumption
        self.operating_hours = 0.0
        self.maintenance_cost = 0.05  # R$/kWh adicional

    def update_cost(self, fuel_cost: float):
        """Atualiza o custo do combustível."""
        self.fuel_cost = fuel_cost
        self.cost_per_kwh = (fuel_cost * self.fuel_consumption) + self.maintenance_cost

    def get_status(self) -> Dict:
        status = super().get_status()
        status['fuel_cost'] = round(self.fuel_cost, 2)
        status['operating_hours'] = round(self.operating_hours, 2)
        return status


class GridSource(EnergySource):
    """Fonte de energia da concessionária (rede elétrica)."""

    def __init__(self, max_power: float = 20.0):
        super().__init__("Concessionária", max_power)
        self.tariff_table = {}  # Dicionário hora: tarifa
        self.current_tariff = 0.0
        self.is_available = True  # Sempre disponível

    def set_tariff_table(self, tariff_table: Dict[int, float]):
        """
        Define a tabela de tarifas horárias.
        tariff_table: {hora: tarifa_em_reais_por_kwh}
        Exemplo: {0: 0.40, 1: 0.40, ..., 18: 0.85, ...}
        """
        self.tariff_table = tariff_table
        self.update_current_tariff()

    def update_current_tariff(self):
        """Atualiza a tarifa atual baseada na hora do dia."""
        current_hour = datetime.now().hour
        self.current_tariff = self.tariff_table.get(current_hour, 0.60)
        self.cost_per_kwh = self.current_tariff

    def get_status(self) -> Dict:
        status = super().get_status()
        status['current_hour'] = datetime.now().hour
        status['current_tariff'] = round(self.current_tariff, 4)
        return status


class EnergySourceFactory:
    """Factory para criar fontes de energia."""

    @staticmethod
    def create_source(source_type: str, config: Dict) -> Optional[EnergySource]:
        """Cria uma fonte de energia baseada no tipo especificado."""
        if source_type == "solar":
            return SolarSource(config.get('max_power', 10.0))
        elif source_type == "battery":
            return BatterySource(
                config.get('max_power', 8.0),
                config.get('capacity', 20.0)
            )
        elif source_type == "diesel":
            return DieselGeneratorSource(
                config.get('max_power', 15.0),
                config.get('fuel_cost', 2.50)
            )
        elif source_type == "grid":
            return GridSource(config.get('max_power', 20.0))
        return None
