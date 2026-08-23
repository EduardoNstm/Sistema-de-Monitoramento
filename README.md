# Backend — Monitoramento Ambiental de Armazém (IoT)

Backend acadêmico para receber telemetria de um ESP32 (sensor DHT22) via MQTT, validar as mensagens e armazená-las no InfluxDB. O Grafana, configurado posteriormente, consulta o InfluxDB diretamente. Este projeto **não possui frontend**.

## 1. Objetivo

O backend atua como **subscriber MQTT**:

1. conecta a um broker MQTT;
2. recebe JSON de temperatura, umidade e alerta;
3. valida o payload com Pydantic;
4. guarda a última leitura em memória;
5. persiste cada leitura no InfluxDB 2.x;
6. expõe rotas REST simples para saúde e última telemetria.

## 2. Arquitetura

```text
DHT22
  ↓
ESP32
  ↓ MQTT
Broker MQTT
  ↓
Backend FastAPI  →  GET /latest, /health, /status
  ↓
InfluxDB 2.x
  ↓
Grafana (posterior)
```

O FastAPI sobe o cliente MQTT em uma thread de fundo (`loop_start`). As rotas REST não bloqueiam a recepção das mensagens.

## 3. Estrutura de pastas

```text
backend-capstone-iot/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI, lifespan e rotas
│   ├── config.py            # variáveis de ambiente (.env)
│   ├── models.py            # modelos Pydantic
│   ├── mqtt_client.py       # subscriber MQTT
│   ├── influx_client.py     # escrita no InfluxDB
│   └── services/
│       ├── __init__.py
│       └── telemetry_service.py  # validação + persistência
├── .env.example
├── .gitignore
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## 4. Tecnologias

| Tecnologia | Uso |
|---|---|
| Python 3.11+ | linguagem do backend |
| FastAPI + Uvicorn | API REST |
| paho-mqtt | cliente MQTT (subscriber) |
| influxdb-client | escrita no InfluxDB 2.x |
| Pydantic / pydantic-settings | validação e configuração |
| python-dotenv | carregamento do `.env` |
| Docker / Compose | execução do backend + InfluxDB |

## 5. Configuração do `.env`

Copie o exemplo e ajuste se necessário:

```bash
cp .env.example .env
```

Variáveis principais:

```env
MQTT_BROKER=broker.hivemq.com
MQTT_PORT=1883
MQTT_TOPIC_TELEMETRY=armazem/01/telemetria
MQTT_TOPIC_STATUS=armazem/01/status
MQTT_CLIENT_ID=backend-armazem-01
MQTT_USERNAME=
MQTT_PASSWORD=
MQTT_USE_TLS=false

INFLUXDB_URL=http://influxdb:8086
INFLUXDB_TOKEN=PREENCHER_TOKEN_INFLUXDB
INFLUXDB_ORG=armazem
INFLUXDB_BUCKET=monitoramento

DEVICE_ID=esp32-armazem-01
LOCATION=armazem-01
```

- Se `MQTT_USERNAME` estiver vazio, a conexão MQTT é feita **sem autenticação**.
- Se `MQTT_USERNAME` estiver preenchido, username/password são enviados ao broker.
- `MQTT_USE_TLS=true` habilita TLS com os certificados padrão do sistema (sem certificados customizados neste momento).
- `MQTT_TOPIC_STATUS` fica reservado para um possível tópico de status do ESP32.
- No Docker Compose, `INFLUXDB_URL` é forçado para `http://influxdb:8086`.
- Em execução local (sem Docker para o backend), use `INFLUXDB_URL=http://localhost:8086`.

Os valores `PREENCHER_TOKEN_INFLUXDB` / `PREENCHER_INFLUXDB_PASSWORD` servem só para o laboratório. Troque-os antes de qualquer uso fora da disciplina.

## 6. Executar localmente

É preciso ter o InfluxDB acessível (por exemplo, subindo só o banco com Docker).

```bash
docker compose up -d influxdb

python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# ajuste INFLUXDB_URL=http://localhost:8086

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API: [http://localhost:8000/docs](http://localhost:8000/docs)

## 7. Executar com Docker Compose

```bash
cp .env.example .env
docker compose up --build
```

Serviços:

| Serviço | URL |
|---|---|
| FastAPI | http://localhost:8000 |
| Swagger | http://localhost:8000/docs |
| InfluxDB UI | http://localhost:8086 |

Para encerrar:

```bash
docker compose down
```

Os dados do InfluxDB ficam no volume `influxdb-data`. Para apagá-los:

```bash
docker compose down -v
```

## 8. Tópicos MQTT

| Tópico | Função |
|---|---|
| `armazem/01/telemetria` | telemetria do DHT22 (subscriber do backend) |
| `armazem/01/status` | reservado para status do dispositivo |

Broker padrão de desenvolvimento: `broker.hivemq.com:1883` (público, sem senha).

## 9. Formato JSON esperado

```json
{
  "temperatura": 25.7,
  "umidade": 61.3,
  "alerta": false
}
```

Situação crítica:

```json
{
  "temperatura": 39.2,
  "umidade": 74.1,
  "alerta": true
}
```

O backend acrescenta automaticamente:

- `timestamp` da recepção (UTC)
- `device_id` (padrão: `esp32-armazem-01`)

Mensagens inválidas são registradas em log e **não derrubam** a aplicação.

## 10. Endpoints

| Método | Rota | Descrição |
|---|---|---|
| GET | `/` | identifica o serviço |
| GET | `/health` | saúde do MQTT e do InfluxDB |
| GET | `/latest` | última telemetria válida |
| GET | `/status` | estado resumido + `device_id` |
| GET | `/docs` | documentação Swagger |

`GET /latest` responde **404** enquanto nenhuma leitura válida tiver chegado.

## 11. Testar o MQTT manualmente

Com [Mosquitto clients](https://mosquitto.org/download/):

```bash
mosquitto_pub -h broker.hivemq.com -p 1883 \
  -t "armazem/01/telemetria" \
  -m '{"temperatura": 26.5, "umidade": 65.0, "alerta": false}'
```

Depois:

```bash
curl http://localhost:8000/latest
```

Alternativa no Python:

```bash
python - <<'PY'
import json
import paho.mqtt.publish as publish

payload = {"temperatura": 26.5, "umidade": 65.0, "alerta": False}
publish.single(
    "armazem/01/telemetria",
    json.dumps(payload),
    hostname="broker.hivemq.com",
    port=1883,
)
print("publicado")
PY
```

Também é possível usar o cliente web do HiveMQ: [https://www.hivemq.com/demos/websocket-client/](https://www.hivemq.com/demos/websocket-client/) (conexão por WebSocket; o tópico e o JSON são os mesmos).

## 12. Verificar os dados no InfluxDB

1. Abra http://localhost:8086
2. Entre com `admin` / `PREENCHER_INFLUXDB_PASSWORD` (ou os valores do `.env`)
3. Organization: `armazem`
4. Bucket: `monitoramento`
5. Measurement: `environment`

Consulta Flux de exemplo:

```flux
from(bucket: "monitoramento")
  |> range(start: -1h)
  |> filter(fn: (r) => r._measurement == "environment")
```

Via CLI no container:

```bash
docker compose exec influxdb influx query \
  'from(bucket:"monitoramento") |> range(start: -1h) |> filter(fn: (r) => r._measurement == "environment")' \
  --org armazem \
  --token PREENCHER_TOKEN_INFLUXDB
```

Modelo gravado:

```text
measurement: environment
tags:    device_id, location
fields:  temperature, humidity, alert
time:    UTC
```

## 13. Acesso e Visualização no Grafana (Dashboard Automático)

Para visualizar os dados em tempo real:

1. **Acesse o Grafana:** Abra o navegador e acesse [http://localhost:3000](http://localhost:3000)
2. **Faça o Login:**
   * **Usuário:** `admin`
   * **Senha:** `admin` *(ou o valor definido em `GRAFANA_PASSWORD` no `.env`)*
3. **Abra o Dashboard:**
   * No menu lateral esquerdo, clique no ícone de **Dashboards** (quatro quadradinhos).
   * Você verá uma pasta chamada **Capstone IoT**.

### O que você verá no Dashboard:
O painel consome os dados do bucket `monitoramento` em tempo real via linguagem **Flux**. Os painéis contam com inteligência visual (Thresholds) para acionar um alerta vermelho absoluto imediato caso os limites estabelecidos pela regra de negócio sejam violados:
- **Painel de Temperatura:** Fica vermelho se a medição ultrapassar **37°C**.
- **Painel de Umidade:** Fica vermelho se a medição exceder **70%**.


## Logs esperados

```text
[INFO] Aplicação iniciada
[INFO] Conectando ao broker MQTT...
[INFO] MQTT conectado
[INFO] Inscrito no tópico armazem/01/telemetria
[INFO] Telemetria recebida: temperatura=25.7 umidade=61.3
[INFO] Dados salvos no InfluxDB
[WARNING] Payload MQTT inválido
[ERROR] Falha ao salvar no InfluxDB
```

## Segurança (próximos passos)

Este backend já aceita username/password MQTT e um flag `MQTT_USE_TLS`. Ainda **não** implementa:

- certificados MQTT customizados
- autenticação JWT nas rotas
- controle de acesso

Esses itens podem ser adicionados sem mudar a arquitetura atual.
