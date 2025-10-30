"""
Módulo de Simulação de Sensores
Simula leituras de sensores de tensão, corrente, SOC e irradiância solar.
"""

import random
import math
from datetime import datetime
from typing import Dict


class SensorSimulator:
    """Simula leituras de sensores para o sistema de energia."""

    def __init__(self):
        self.base_voltage = 220.0  # V
        self.time_offset = 0  # Para simulação de tempo

    def get_solar_readings(self, irradiance: float = None) -> Dict:
        """
        Simula leituras do sistema solar.
        Se irradiance não for fornecida, calcula baseado na hora do dia.
        """
        if irradiance is None:
            irradiance = self._calculate_solar_irradiance()

        # Potência solar depende da irradiância
        max_current = 45.0  # A
        current = (irradiance / 1000.0) * max_current
        voltage = self.base_voltage + random.uniform(-5, 5)

        return {
            'voltage': voltage,
            'current': current,
            'irradiance': irradiance
        }

    def get_battery_readings(self, current_soc: float = 80.0) -> Dict:
        """Simula leituras da bateria."""
        # Tensão da bateria varia com SOC
        # SOC 100% = 54V, SOC 0% = 42V (sistema 48V nominal)
        voltage_48v = 42.0 + (current_soc / 100.0) * 12.0

        # Corrente varia (positiva = descarga, negativa = carga)
        current = random.uniform(-30, 30)  # A

        return {
            'voltage': voltage_48v,
            'current': abs(current),
            'soc': current_soc
        }

    def get_diesel_readings(self, is_active: bool = False) -> Dict:
        """Simula leituras do gerador diesel."""
        if is_active:
            voltage = self.base_voltage + random.uniform(-3, 3)
            current = random.uniform(30, 60)  # A
        else:
            voltage = 0.0
            current = 0.0

        return {
            'voltage': voltage,
            'current': current
        }

    def get_grid_readings(self) -> Dict:
        """Simula leituras da rede elétrica (concessionária)."""
        # Rede geralmente estável
        voltage = self.base_voltage + random.uniform(-2, 2)
        current = random.uniform(20, 80)  # A

        return {
            'voltage': voltage,
            'current': current
        }

    def get_load_consumption(self, base_load: float = 5.0) -> float:
        """
        Simula consumo da carga em kW.
        Varia ao longo do dia com padrão realístico.
        """
        hour = datetime.now().hour

        # Padrão de consumo residencial/comercial
        consumption_pattern = {
            0: 0.3, 1: 0.2, 2: 0.2, 3: 0.2, 4: 0.3, 5: 0.4,
            6: 0.6, 7: 0.8, 8: 0.9, 9: 0.85, 10: 0.8, 11: 0.85,
            12: 1.0, 13: 0.95, 14: 0.85, 15: 0.8, 16: 0.85, 17: 0.9,
            18: 1.0, 19: 0.95, 20: 0.9, 21: 0.8, 22: 0.6, 23: 0.4
        }

        multiplier = consumption_pattern.get(hour, 0.5)
        consumption = base_load * multiplier * random.uniform(0.9, 1.1)

        return round(consumption, 2)

    def _calculate_solar_irradiance(self) -> float:
        """
        Calcula irradiância solar baseada na hora do dia.
        Simula um dia ensolarado típico.
        """
        hour = datetime.now().hour
        minute = datetime.now().minute

        # Horas de sol: 6h às 18h
        if hour < 6 or hour >= 18:
            return 0.0

        # Calcula posição do sol (0 a 1, onde 0.5 é meio-dia)
        time_fraction = (hour - 6 + minute / 60) / 12.0

        # Curva senoidal para simular intensidade solar
        sun_angle = math.sin(time_fraction * math.pi)
        max_irradiance = 1000.0  # W/m²

        # Adiciona variação aleatória (nuvens)
        irradiance = max_irradiance * sun_angle * random.uniform(0.85, 1.0)

        return round(irradiance, 2)

    def simulate_all_sources(self, config: Dict) -> Dict:
        """
        Simula leituras de todas as fontes simultaneamente.

        Args:
            config: Dicionário com configurações das fontes
                {
                    'solar_irradiance': float (opcional),
                    'battery_soc': float,
                    'diesel_active': bool,
                    'base_load': float
                }
        """
        solar = self.get_solar_readings(config.get('solar_irradiance'))
        battery = self.get_battery_readings(config.get('battery_soc', 80.0))
        diesel = self.get_diesel_readings(config.get('diesel_active', False))
        grid = self.get_grid_readings()
        load = self.get_load_consumption(config.get('base_load', 5.0))

        return {
            'solar': solar,
            'battery': battery,
            'diesel': diesel,
            'grid': grid,
            'load_consumption': load,
            'timestamp': datetime.now().isoformat()
        }


class ManualSensorInput:
    """Permite entrada manual de valores de sensores (para testes)."""

    def __init__(self):
        self.manual_values = {}

    def set_values(self, source: str, voltage: float, current: float, **kwargs):
        """Define valores manuais para uma fonte."""
        self.manual_values[source] = {
            'voltage': voltage,
            'current': current,
            **kwargs
        }

    def get_values(self, source: str) -> Dict:
        """Retorna valores manuais ou None se não definido."""
        return self.manual_values.get(source)

    def clear_values(self):
        """Limpa todos os valores manuais."""
        self.manual_values.clear()


# Instância global do simulador
sensor_simulator = SensorSimulator()
manual_input = ManualSensorInput()
