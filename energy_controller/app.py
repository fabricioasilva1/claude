"""
Aplicação Web Flask para Controle de Fontes de Energia
Interface web e API REST para monitoramento e controle.
"""

from flask import Flask, render_template, jsonify, request
from flask_cors import CORS
import json
import os
import threading
import time

from controller import energy_controller
from energy_sources import (
    SolarSource, BatterySource, DieselGeneratorSource, GridSource
)
from logger import energy_logger


# Inicializa aplicação Flask
app = Flask(__name__)
CORS(app)

# Configurações
CONFIG_FILE = 'config.json'
control_thread = None
thread_running = False


def load_config():
    """Carrega configuração do arquivo JSON."""
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r') as f:
            return json.load(f)
    return None


def save_config(config):
    """Salva configuração no arquivo JSON."""
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=2)


def initialize_system(config):
    """Inicializa o sistema com a configuração fornecida."""
    # Remove fontes existentes
    energy_controller.sources.clear()

    # Cria fontes
    solar = SolarSource(config['sources']['solar']['max_power'])
    battery = BatterySource(
        config['sources']['battery']['max_power'],
        config['sources']['battery']['capacity']
    )
    battery.soc = config['sources']['battery']['initial_soc']
    battery.min_soc = config['sources']['battery']['min_soc']

    diesel = DieselGeneratorSource(
        config['sources']['diesel']['max_power'],
        config['sources']['diesel']['fuel_cost']
    )

    grid = GridSource(config['sources']['grid']['max_power'])
    grid.set_tariff_table(config['sources']['grid']['tariff_table'])

    # Adiciona fontes ao controlador
    energy_controller.add_source(solar)
    energy_controller.add_source(battery)
    energy_controller.add_source(diesel)
    energy_controller.add_source(grid)

    # Define prioridades
    energy_controller.set_priorities(config['priorities'])

    # Configurações de carregamento
    energy_controller.charge_battery_from_solar = config['battery_charging']['from_solar']
    energy_controller.charge_battery_from_grid = config['battery_charging']['from_grid']
    energy_controller.grid_charge_threshold = config['battery_charging']['grid_threshold']


def control_loop():
    """Loop de controle principal (roda em thread separada)."""
    global thread_running

    while thread_running:
        try:
            energy_controller.control_step()
            time.sleep(energy_controller.update_interval)
        except Exception as e:
            energy_logger.log_alert('error', f'Erro no loop de controle: {str(e)}')
            time.sleep(1)


# ==================== ROTAS HTML ====================

@app.route('/')
def index():
    """Página principal."""
    return render_template('index.html')


# ==================== ROTAS API ====================

@app.route('/api/status')
def get_status():
    """Retorna status completo do sistema."""
    try:
        status = energy_controller.get_system_status()
        return jsonify(status)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/config', methods=['GET'])
def get_config():
    """Retorna configuração atual."""
    config = load_config()
    if config:
        return jsonify(config)
    return jsonify({'error': 'Configuração não encontrada'}), 404


@app.route('/api/config', methods=['POST'])
def update_config():
    """Atualiza configuração do sistema."""
    try:
        config = request.json
        save_config(config)
        initialize_system(config)
        return jsonify({'message': 'Configuração atualizada com sucesso'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/priorities', methods=['POST'])
def update_priorities():
    """Atualiza prioridades das fontes."""
    try:
        priorities = request.json
        energy_controller.set_priorities(priorities)
        return jsonify({'message': 'Prioridades atualizadas'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/start', methods=['POST'])
def start_system():
    """Inicia o sistema de controle."""
    global control_thread, thread_running

    try:
        if not thread_running:
            energy_controller.start()
            thread_running = True
            control_thread = threading.Thread(target=control_loop, daemon=True)
            control_thread.start()
            return jsonify({'message': 'Sistema iniciado'})
        return jsonify({'message': 'Sistema já está rodando'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/stop', methods=['POST'])
def stop_system():
    """Para o sistema de controle."""
    global thread_running

    try:
        thread_running = False
        energy_controller.stop()
        return jsonify({'message': 'Sistema parado'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/report')
def get_report():
    """Retorna relatório completo."""
    try:
        report = energy_controller.get_report()
        return jsonify(report)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/logs')
def get_logs():
    """Retorna logs recentes."""
    try:
        count = request.args.get('count', 50, type=int)
        logs = energy_logger.get_recent_logs(count)
        return jsonify(logs)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/export-report', methods=['POST'])
def export_report():
    """Exporta relatório para arquivo JSON."""
    try:
        filename = energy_logger.export_to_json()
        return jsonify({
            'message': 'Relatório exportado com sucesso',
            'filename': filename
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/source/<source_name>/toggle', methods=['POST'])
def toggle_source(source_name):
    """Ativa/desativa uma fonte manualmente."""
    try:
        if source_name in energy_controller.sources:
            source = energy_controller.sources[source_name]

            if source.is_active:
                source.deactivate()
                message = f'{source_name} desativada'
            else:
                if source.activate():
                    message = f'{source_name} ativada'
                else:
                    message = f'{source_name} não disponível'

            return jsonify({'message': message, 'is_active': source.is_active})
        return jsonify({'error': 'Fonte não encontrada'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/battery/charge', methods=['POST'])
def charge_battery():
    """Carrega a bateria manualmente."""
    try:
        data = request.json
        power = data.get('power', 5.0)
        duration = data.get('duration', 0.1)

        if 'Bateria' in energy_controller.sources:
            battery = energy_controller.sources['Bateria']
            energy = battery.charge(power, duration)
            return jsonify({
                'message': 'Bateria carregada',
                'energy_added': round(energy, 3),
                'new_soc': round(battery.soc, 2)
            })
        return jsonify({'error': 'Bateria não encontrada'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/sensors/update', methods=['POST'])
def update_sensors():
    """Atualiza leituras dos sensores manualmente."""
    try:
        energy_controller.update_sensor_readings()
        return jsonify({'message': 'Sensores atualizados'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/tariff', methods=['POST'])
def update_tariff():
    """Atualiza tabela de tarifas da concessionária."""
    try:
        tariff_table = request.json
        if 'Concessionária' in energy_controller.sources:
            grid = energy_controller.sources['Concessionária']
            grid.set_tariff_table(tariff_table)
            return jsonify({'message': 'Tarifas atualizadas'})
        return jsonify({'error': 'Concessionária não encontrada'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/health')
def health_check():
    """Verifica saúde da aplicação."""
    return jsonify({
        'status': 'healthy',
        'is_running': energy_controller.is_running,
        'sources_count': len(energy_controller.sources)
    })


# ==================== INICIALIZAÇÃO ====================

def create_default_config():
    """Cria configuração padrão."""
    default_config = {
        "sources": {
            "solar": {
                "max_power": 10.0
            },
            "battery": {
                "max_power": 8.0,
                "capacity": 20.0,
                "initial_soc": 80.0,
                "min_soc": 20.0
            },
            "diesel": {
                "max_power": 15.0,
                "fuel_cost": 2.50
            },
            "grid": {
                "max_power": 20.0,
                "tariff_table": {
                    "0": 0.40, "1": 0.40, "2": 0.40, "3": 0.40, "4": 0.40, "5": 0.40,
                    "6": 0.50, "7": 0.60, "8": 0.70, "9": 0.70, "10": 0.70, "11": 0.70,
                    "12": 0.70, "13": 0.70, "14": 0.70, "15": 0.70, "16": 0.70, "17": 0.80,
                    "18": 0.90, "19": 0.90, "20": 0.80, "21": 0.70, "22": 0.60, "23": 0.50
                }
            }
        },
        "priorities": {
            "Solar": 1,
            "Bateria": 2,
            "Concessionária": 3,
            "Diesel": 4
        },
        "battery_charging": {
            "from_solar": True,
            "from_grid": True,
            "grid_threshold": 0.50
        }
    }

    save_config(default_config)
    return default_config


if __name__ == '__main__':
    # Carrega ou cria configuração
    config = load_config()
    if not config:
        print("Criando configuração padrão...")
        config = create_default_config()

    # Inicializa sistema
    print("Inicializando sistema...")
    initialize_system(config)

    # Inicia servidor Flask
    print("Iniciando servidor web em http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000, use_reloader=False)
