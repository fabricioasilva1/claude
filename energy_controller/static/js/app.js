// Configuração da Aplicação
const API_URL = window.location.origin;
let updateInterval = null;
let isRunning = false;

// Elementos DOM
const elements = {
    // Controles
    startBtn: document.getElementById('startBtn'),
    stopBtn: document.getElementById('stopBtn'),
    refreshBtn: document.getElementById('refreshBtn'),
    systemStatus: document.getElementById('systemStatus'),

    // Métricas principais
    loadPower: document.getElementById('loadPower'),
    currentCost: document.getElementById('currentCost'),
    totalConsumption: document.getElementById('totalConsumption'),
    totalCost: document.getElementById('totalCost'),
    sessionDuration: document.getElementById('sessionDuration'),
    avgPower: document.getElementById('avgPower'),
    savings: document.getElementById('savings'),
    savingsPercent: document.getElementById('savingsPercent'),

    // Solar
    solarCard: document.getElementById('solarCard'),
    solarStatus: document.getElementById('solarStatus'),
    solarVoltage: document.getElementById('solarVoltage'),
    solarCurrent: document.getElementById('solarCurrent'),
    solarPower: document.getElementById('solarPower'),
    solarIrradiance: document.getElementById('solarIrradiance'),
    solarPriority: document.getElementById('solarPriority'),

    // Bateria
    batteryCard: document.getElementById('batteryCard'),
    batteryStatus: document.getElementById('batteryStatus'),
    batterySoc: document.getElementById('batterySoc'),
    batteryFill: document.getElementById('batteryFill'),
    batteryVoltage: document.getElementById('batteryVoltage'),
    batteryCurrent: document.getElementById('batteryCurrent'),
    batteryPower: document.getElementById('batteryPower'),
    batteryCharging: document.getElementById('batteryCharging'),
    batteryPriority: document.getElementById('batteryPriority'),

    // Diesel
    dieselCard: document.getElementById('dieselCard'),
    dieselStatus: document.getElementById('dieselStatus'),
    dieselVoltage: document.getElementById('dieselVoltage'),
    dieselCurrent: document.getElementById('dieselCurrent'),
    dieselPower: document.getElementById('dieselPower'),
    dieselFuelCost: document.getElementById('dieselFuelCost'),
    dieselCost: document.getElementById('dieselCost'),
    dieselPriority: document.getElementById('dieselPriority'),

    // Concessionária
    gridCard: document.getElementById('gridCard'),
    gridStatus: document.getElementById('gridStatus'),
    gridVoltage: document.getElementById('gridVoltage'),
    gridCurrent: document.getElementById('gridCurrent'),
    gridPower: document.getElementById('gridPower'),
    gridHour: document.getElementById('gridHour'),
    gridTariff: document.getElementById('gridTariff'),
    gridPriority: document.getElementById('gridPriority'),

    // Configurações
    prioritySolar: document.getElementById('prioritySolar'),
    priorityBattery: document.getElementById('priorityBattery'),
    priorityGrid: document.getElementById('priorityGrid'),
    priorityDiesel: document.getElementById('priorityDiesel'),
    savePrioritiesBtn: document.getElementById('savePrioritiesBtn'),
    saveTariffBtn: document.getElementById('saveTariffBtn'),
    tariffGrid: document.getElementById('tariffGrid'),

    // Logs
    logsContainer: document.getElementById('logsContainer'),
    exportReportBtn: document.getElementById('exportReportBtn')
};

// Funções Auxiliares
function formatNumber(num, decimals = 2) {
    return parseFloat(num).toFixed(decimals);
}

function formatCurrency(value) {
    return `R$ ${formatNumber(value, 2)}`;
}

function updateSourceCard(card, status, isActive) {
    if (isActive) {
        card.classList.add('active');
        status.classList.add('active');
        status.textContent = 'Ativa';
    } else {
        card.classList.remove('active');
        status.classList.remove('active');
        status.textContent = 'Inativa';
    }
}

// API Calls
async function apiCall(endpoint, method = 'GET', data = null) {
    const options = {
        method,
        headers: {
            'Content-Type': 'application/json'
        }
    };

    if (data) {
        options.body = JSON.stringify(data);
    }

    try {
        const response = await fetch(`${API_URL}${endpoint}`, options);
        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || 'Erro na requisição');
        }

        return result;
    } catch (error) {
        console.error('API Error:', error);
        alert(`Erro: ${error.message}`);
        throw error;
    }
}

// Atualizar Status
async function updateStatus() {
    try {
        const status = await apiCall('/api/status');

        // Atualiza métricas principais
        elements.loadPower.textContent = formatNumber(status.load_power);

        // Atualiza resumo da sessão
        const summary = status.session_summary;
        elements.totalConsumption.textContent = `${formatNumber(summary.total_consumption_kwh, 3)} kWh`;
        elements.totalCost.textContent = formatCurrency(summary.total_cost_brl);
        elements.sessionDuration.textContent = `${formatNumber(summary.duration_hours)} h`;
        elements.avgPower.textContent = `${formatNumber(summary.average_power_kw)} kW`;

        // Atualiza fontes
        const sources = status.sources;

        // Solar
        if (sources.Solar) {
            const solar = sources.Solar;
            elements.solarVoltage.textContent = `${formatNumber(solar.voltage)} V`;
            elements.solarCurrent.textContent = `${formatNumber(solar.current)} A`;
            elements.solarPower.textContent = `${formatNumber(solar.power)} kW`;
            elements.solarIrradiance.textContent = `${formatNumber(solar.irradiance)} W/m²`;
            elements.solarPriority.textContent = solar.priority;
            updateSourceCard(elements.solarCard, elements.solarStatus, solar.is_active);
        }

        // Bateria
        if (sources.Bateria) {
            const battery = sources.Bateria;
            elements.batterySoc.textContent = `${formatNumber(battery.soc)}%`;
            elements.batteryFill.style.width = `${battery.soc}%`;
            elements.batteryVoltage.textContent = `${formatNumber(battery.voltage)} V`;
            elements.batteryCurrent.textContent = `${formatNumber(battery.current)} A`;
            elements.batteryPower.textContent = `${formatNumber(battery.power)} kW`;
            elements.batteryCharging.textContent = battery.is_charging ? 'Carregando' : 'Descarregando';
            elements.batteryPriority.textContent = battery.priority;

            updateSourceCard(elements.batteryCard, elements.batteryStatus, battery.is_active);

            if (battery.is_charging) {
                elements.batteryStatus.classList.add('charging');
                elements.batteryStatus.textContent = 'Carregando';
            } else if (battery.is_active) {
                elements.batteryStatus.classList.remove('charging');
            }
        }

        // Diesel
        if (sources.Diesel) {
            const diesel = sources.Diesel;
            elements.dieselVoltage.textContent = `${formatNumber(diesel.voltage)} V`;
            elements.dieselCurrent.textContent = `${formatNumber(diesel.current)} A`;
            elements.dieselPower.textContent = `${formatNumber(diesel.power)} kW`;
            elements.dieselFuelCost.textContent = `${formatCurrency(diesel.fuel_cost)}/L`;
            elements.dieselCost.textContent = `${formatCurrency(diesel.cost_per_kwh)}/kWh`;
            elements.dieselPriority.textContent = diesel.priority;
            updateSourceCard(elements.dieselCard, elements.dieselStatus, diesel.is_active);
        }

        // Concessionária
        if (sources['Concessionária']) {
            const grid = sources['Concessionária'];
            elements.gridVoltage.textContent = `${formatNumber(grid.voltage)} V`;
            elements.gridCurrent.textContent = `${formatNumber(grid.current)} A`;
            elements.gridPower.textContent = `${formatNumber(grid.power)} kW`;
            elements.gridHour.textContent = `${grid.current_hour}h`;
            elements.gridTariff.textContent = `${formatCurrency(grid.current_tariff)}/kWh`;
            elements.gridPriority.textContent = grid.priority;
            updateSourceCard(elements.gridCard, elements.gridStatus, grid.is_active);
        }

        // Atualiza status do sistema
        isRunning = status.is_running;
        if (isRunning) {
            elements.systemStatus.textContent = 'Sistema Rodando';
            elements.systemStatus.classList.add('running');
            elements.startBtn.disabled = true;
            elements.stopBtn.disabled = false;
        } else {
            elements.systemStatus.textContent = 'Sistema Parado';
            elements.systemStatus.classList.remove('running');
            elements.startBtn.disabled = false;
            elements.stopBtn.disabled = true;
        }

    } catch (error) {
        console.error('Erro ao atualizar status:', error);
    }
}

// Atualizar Relatório
async function updateReport() {
    try {
        const report = await apiCall('/api/report');

        const savings = report.savings_analysis;
        elements.savings.textContent = formatCurrency(savings.savings_brl);
        elements.savingsPercent.textContent = `${formatNumber(savings.savings_percentage)}%`;

    } catch (error) {
        console.error('Erro ao atualizar relatório:', error);
    }
}

// Atualizar Logs
async function updateLogs() {
    try {
        const logs = await apiCall('/api/logs?count=20');

        if (logs.length === 0) {
            elements.logsContainer.innerHTML = '<p class="text-muted">Nenhum log disponível</p>';
            return;
        }

        elements.logsContainer.innerHTML = logs.map(log => {
            const timestamp = new Date(log.timestamp).toLocaleTimeString('pt-BR');
            const type = log.event_type;
            const data = JSON.stringify(log.data, null, 2);

            return `
                <div class="log-entry">
                    <span class="log-timestamp">${timestamp}</span>
                    <span class="log-type">${type}</span>
                    <span class="log-message">${data}</span>
                </div>
            `;
        }).reverse().join('');

    } catch (error) {
        console.error('Erro ao atualizar logs:', error);
    }
}

// Criar Grade de Tarifas
function createTariffGrid() {
    const hours = Array.from({length: 24}, (_, i) => i);

    elements.tariffGrid.innerHTML = hours.map(hour => `
        <div class="tariff-item">
            <label>${hour}h</label>
            <input type="number" id="tariff${hour}" step="0.01" min="0" value="0.60">
        </div>
    `).join('');
}

// Carregar Configuração
async function loadConfig() {
    try {
        const config = await apiCall('/api/config');

        // Prioridades
        elements.prioritySolar.value = config.priorities.Solar || 1;
        elements.priorityBattery.value = config.priorities.Bateria || 2;
        elements.priorityGrid.value = config.priorities['Concessionária'] || 3;
        elements.priorityDiesel.value = config.priorities.Diesel || 4;

        // Tarifas
        const tariffs = config.sources.grid.tariff_table;
        for (let hour = 0; hour < 24; hour++) {
            const input = document.getElementById(`tariff${hour}`);
            if (input) {
                input.value = tariffs[hour.toString()] || 0.60;
            }
        }

    } catch (error) {
        console.error('Erro ao carregar configuração:', error);
    }
}

// Salvar Prioridades
async function savePriorities() {
    const priorities = {
        'Solar': parseInt(elements.prioritySolar.value),
        'Bateria': parseInt(elements.priorityBattery.value),
        'Concessionária': parseInt(elements.priorityGrid.value),
        'Diesel': parseInt(elements.priorityDiesel.value)
    };

    try {
        await apiCall('/api/priorities', 'POST', priorities);
        alert('Prioridades salvas com sucesso!');
        await updateStatus();
    } catch (error) {
        console.error('Erro ao salvar prioridades:', error);
    }
}

// Salvar Tarifas
async function saveTariff() {
    const tariffs = {};

    for (let hour = 0; hour < 24; hour++) {
        const input = document.getElementById(`tariff${hour}`);
        if (input) {
            tariffs[hour] = parseFloat(input.value);
        }
    }

    try {
        await apiCall('/api/tariff', 'POST', tariffs);
        alert('Tarifas salvas com sucesso!');
    } catch (error) {
        console.error('Erro ao salvar tarifas:', error);
    }
}

// Iniciar Sistema
async function startSystem() {
    try {
        await apiCall('/api/start', 'POST');
        startAutoUpdate();
    } catch (error) {
        console.error('Erro ao iniciar sistema:', error);
    }
}

// Parar Sistema
async function stopSystem() {
    try {
        await apiCall('/api/stop', 'POST');
        stopAutoUpdate();
    } catch (error) {
        console.error('Erro ao parar sistema:', error);
    }
}

// Exportar Relatório
async function exportReport() {
    try {
        const result = await apiCall('/api/export-report', 'POST');
        alert(`Relatório exportado: ${result.filename}`);
    } catch (error) {
        console.error('Erro ao exportar relatório:', error);
    }
}

// Auto Update
function startAutoUpdate() {
    if (updateInterval) return;

    updateInterval = setInterval(async () => {
        await updateStatus();
        await updateReport();
        await updateLogs();
    }, 2000); // Atualiza a cada 2 segundos
}

function stopAutoUpdate() {
    if (updateInterval) {
        clearInterval(updateInterval);
        updateInterval = null;
    }
}

// Event Listeners
elements.startBtn.addEventListener('click', startSystem);
elements.stopBtn.addEventListener('click', stopSystem);
elements.refreshBtn.addEventListener('click', async () => {
    await updateStatus();
    await updateReport();
    await updateLogs();
});
elements.savePrioritiesBtn.addEventListener('click', savePriorities);
elements.saveTariffBtn.addEventListener('click', saveTariff);
elements.exportReportBtn.addEventListener('click', exportReport);

// Inicialização
async function init() {
    console.log('Inicializando aplicação...');

    // Cria grade de tarifas
    createTariffGrid();

    // Carrega configuração
    await loadConfig();

    // Atualiza status inicial
    await updateStatus();
    await updateReport();
    await updateLogs();

    // Inicia auto-update se sistema estiver rodando
    if (isRunning) {
        startAutoUpdate();
    }

    console.log('Aplicação inicializada!');
}

// Inicia quando DOM estiver pronto
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
} else {
    init();
}
