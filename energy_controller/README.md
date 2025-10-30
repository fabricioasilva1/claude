# Sistema de Controle de Fontes de Energia

Sistema inteligente de gerenciamento e controle de múltiplas fontes de energia (Solar, Bateria, Diesel e Concessionária) com interface web, monitoramento em tempo real e análise de custos.

## Características Principais

- **4 Fontes de Energia**: Solar, Bateria, Gerador Diesel e Concessionária
- **Operação em Paralelo**: Múltiplas fontes podem operar simultaneamente
- **Priorização Configurável**: Defina a ordem de prioridade das fontes
- **Análise de Custos**: Cálculo em tempo real e economia acumulada
- **Tabela Horária de Tarifas**: Configure preços diferentes por hora do dia
- **Carregamento Inteligente**: Bateria carrega automaticamente em horários baratos
- **Interface Web Moderna**: Dashboard responsivo e intuitivo
- **Logs e Relatórios**: Sistema completo de registro e exportação de dados
- **Simulação Realística**: Sensores simulados com padrões de consumo realistas

## Estrutura do Projeto

```
energy_controller/
├── app.py                 # Aplicação Flask principal
├── controller.py          # Lógica de controle e decisão
├── energy_sources.py      # Classes das fontes de energia
├── sensors.py             # Simulador de sensores
├── logger.py              # Sistema de logging
├── config.json           # Configurações (gerado automaticamente)
├── requirements.txt       # Dependências Python
├── static/
│   ├── css/
│   │   └── style.css     # Estilos da interface
│   └── js/
│       └── app.js        # JavaScript da interface
├── templates/
│   └── index.html        # Interface web
└── logs/                 # Diretório de logs (gerado automaticamente)
```

## Instalação

### Pré-requisitos

- Python 3.8 ou superior
- pip (gerenciador de pacotes Python)

### Passo a Passo

1. **Clone ou baixe o projeto**

2. **Navegue até o diretório do projeto**
   ```bash
   cd energy_controller
   ```

3. **Crie um ambiente virtual (recomendado)**
   ```bash
   python -m venv venv

   # Linux/Mac
   source venv/bin/activate

   # Windows
   venv\Scripts\activate
   ```

4. **Instale as dependências**
   ```bash
   pip install -r requirements.txt
   ```

## Uso

### Iniciar o Sistema

```bash
python app.py
```

O servidor iniciará em: **http://localhost:5000**

### Acessar a Interface Web

Abra seu navegador e acesse: **http://localhost:5000**

## Funcionalidades

### Dashboard Principal

- **Consumo da Carga**: Visualização em tempo real da potência consumida
- **Resumo da Sessão**: Consumo total, custo, duração e potência média
- **Análise de Economia**: Economia comparada com uso apenas da rede elétrica

### Monitoramento de Fontes

Cada fonte exibe:
- Tensão (V)
- Corrente (A)
- Potência (kW)
- Status (Ativa/Inativa)
- Custo por kWh
- Prioridade
- Métricas específicas (SOC da bateria, irradiância solar, etc.)

### Configurações

#### Prioridades
Define a ordem de uso das fontes (1 = maior prioridade):
- Menor número = acionada primeiro
- Permite customização total da estratégia

#### Tabela de Tarifas
Configure o preço do kWh para cada hora do dia (0h - 23h):
- Simula tarifas horárias da concessionária
- Sistema escolhe automaticamente momentos mais econômicos

### Logs e Relatórios

- **Logs em Tempo Real**: Visualização de eventos do sistema
- **Exportação de Relatórios**: Gera arquivo JSON com análise completa
- **Métricas Detalhadas**: Uso, energia e custo por fonte

## API REST

O sistema expõe uma API REST completa:

### Endpoints Principais

#### Status do Sistema
```http
GET /api/status
```
Retorna status completo de todas as fontes e métricas.

#### Iniciar Sistema
```http
POST /api/start
```

#### Parar Sistema
```http
POST /api/stop
```

#### Relatório
```http
GET /api/report
```
Retorna relatório completo com análise de economia.

#### Atualizar Prioridades
```http
POST /api/priorities
Content-Type: application/json

{
  "Solar": 1,
  "Bateria": 2,
  "Concessionária": 3,
  "Diesel": 4
}
```

#### Atualizar Tarifas
```http
POST /api/tariff
Content-Type: application/json

{
  "0": 0.40,
  "1": 0.40,
  ...
  "23": 0.50
}
```

#### Logs
```http
GET /api/logs?count=50
```

## Lógica de Controle

### Algoritmo de Decisão

1. **Atualiza sensores**: Lê tensão, corrente, SOC, irradiância
2. **Calcula demanda**: Determina potência necessária pela carga
3. **Ordena fontes**: Por prioridade e custo
4. **Aloca potência**:
   - Usa fonte prioritária até seu limite
   - Se insuficiente, adiciona próxima fonte
   - Continua até suprir toda a demanda
5. **Gerencia bateria**:
   - Carrega com excesso solar
   - Carrega da rede em horários baratos
   - Descarrega quando em uso
6. **Registra operação**: Logs, custos e consumo

### Carregamento da Bateria

- **Via Solar**: Automático quando há excesso de energia solar
- **Via Rede**: Em horários com tarifa abaixo do limiar configurado
- **Proteções**: Não carrega acima de 100%, não descarrega abaixo do mínimo

### Distribuição de Carga

Tipo "b" - Prioriza uma fonte até o limite:
1. Tenta usar apenas a fonte de maior prioridade
2. Se insuficiente, adiciona segunda fonte
3. Continua até suprir toda a demanda ou esgotar fontes

## Simulação

### Sensores Simulados

- **Solar**: Irradiância varia com hora do dia (padrão senoidal)
- **Bateria**: SOC muda com carga/descarga
- **Consumo**: Padrão residencial/comercial realista
- **Rede**: Sempre disponível com pequenas variações

### Padrão de Consumo

O simulador cria um padrão realista:
- **Madrugada (0h-5h)**: 20-40% da carga base
- **Manhã (6h-11h)**: 60-90% da carga base
- **Almoço (12h-14h)**: 85-100% da carga base (pico)
- **Tarde (15h-17h)**: 80-90% da carga base
- **Noite (18h-21h)**: 90-100% da carga base (pico)
- **Fim de noite (22h-23h)**: 40-60% da carga base

## Configuração Padrão

```json
{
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
        "0-5": 0.40,
        "6-16": 0.70,
        "17-20": 0.85,
        "21-23": 0.60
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
    "from_solar": true,
    "from_grid": true,
    "grid_threshold": 0.50
  }
}
```

## Exemplos de Uso

### Cenário 1: Uso Residencial Diurno

**Configuração**:
- Prioridade: Solar > Bateria > Rede > Diesel
- Carga: 5 kW

**Comportamento**:
- **Dia**: Usa solar (custo zero)
- **Excesso solar**: Carrega bateria
- **Noite**: Usa bateria até SOC mínimo
- **Bateria baixa**: Usa rede (horário barato)
- **Pico (18h-20h)**: Usa rede (necessário)

### Cenário 2: Economia Máxima

**Configuração**:
- Prioridade: Solar > Bateria > Diesel > Rede
- Tarifa rede alta
- Diesel barato

**Comportamento**:
- Evita rede ao máximo
- Usa diesel quando solar/bateria insuficientes
- Carrega bateria no horário barato da rede

### Cenário 3: Sustentabilidade

**Configuração**:
- Prioridade: Solar > Bateria > Rede > Diesel
- Diesel última opção
- Carrega bateria da rede à noite

**Comportamento**:
- Maximiza uso de renovável (solar)
- Usa rede como backup
- Diesel apenas emergências

## Troubleshooting

### Servidor não inicia
- Verifique se a porta 5000 está disponível
- Confirme instalação das dependências
- Verifique versão do Python (3.8+)

### Interface não atualiza
- Verifique console do navegador (F12)
- Confirme que sistema foi iniciado (botão "Iniciar")
- Limpe cache do navegador

### Logs não aparecem
- Sistema precisa estar rodando
- Aguarde alguns segundos para gerar eventos
- Verifique diretório `logs/`

## Desenvolvimento

### Adicionar Nova Fonte

1. Crie classe herdando de `EnergySource` em `energy_sources.py`
2. Adicione simulação em `sensors.py`
3. Registre no controlador em `controller.py`
4. Atualize interface HTML e JavaScript

### Customizar Lógica

Edite `controller.py`:
- `_get_sorted_sources_by_priority()`: Ordenação das fontes
- `_allocate_power()`: Algoritmo de alocação
- `_manage_battery_charging()`: Regras de carregamento

## Licença

Este projeto é fornecido como está, para fins educacionais e de demonstração.

## Autor

Sistema desenvolvido para controle inteligente de múltiplas fontes de energia.

## Suporte

Para dúvidas ou problemas, consulte o código-fonte ou abra uma issue no repositório do projeto.
