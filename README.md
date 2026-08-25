# Backend — Monitoramento Ambiental de Armazém (IoT)

Backend do Capstone IoT para receber telemetria de um ESP32 (sensor DHT22) via MQTT seguro, validar as mensagens, armazená-las no InfluxDB, disparar alertas por e-mail e expor uma API REST protegida. O Grafana consome o banco diretamente para dashboard em tempo real.

---

## Sumário

1. [Arquitetura](#1-arquitetura)
2. [Tecnologias](#2-tecnologias)
3. [Pré-requisitos](#3-pré-requisitos)
4. [Configuração do `.env` (Passo a Passo)](#4-configuração-do-env-passo-a-passo)
5. [Subindo o Projeto com Docker](#5-subindo-o-projeto-com-docker)
6. [Gerando e Configurando os Tokens do InfluxDB](#6-gerando-e-configurando-os-tokens-do-influxdb)
7. [Reiniciando o Backend com os Tokens](#7-reiniciando-o-backend-com-os-tokens)
8. [Endpoints da API](#8-endpoints-da-api)
9. [Testando Manualmente via cURL](#9-testando-manualmente-via-curl)
10. [Formato JSON e Tópicos MQTT](#10-formato-json-e-tópicos-mqtt)
11. [Grafana — Dashboard em Tempo Real](#11-grafana--dashboard-em-tempo-real)
12. [Rodando os Testes Automatizados](#12-rodando-os-testes-automatizados)
13. [Segurança Implementada](#13-segurança-implementada)

---

## 1. Arquitetura

```text
Wokwi (ESP32 + DHT22)
  ↓  MQTT TLS (porta 8883)
broker.hivemq.com
  ↓
Backend FastAPI  →  InfluxDB 2.x  →  Grafana (porta 3000)
       ↓
   E-mail (Gmail SMTP) — alertas de temperatura/umidade
       ↓
  API REST protegida por X-API-Key
    GET /health  (público)
    GET /latest  (protegido)
    GET /status  (protegido)
```

---

## 2. Estrutura de Pastas

```text
backend-capstone-iot/
├── app/
│   ├── __init__.py
│   ├── main.py                   # FastAPI, lifespan e rotas
│   ├── config.py                 # variáveis de ambiente (.env)
│   ├── models.py                 # modelos Pydantic
│   ├── auth.py                   # autenticação via X-API-Key
│   ├── mqtt_client.py            # subscriber MQTT com TLS
│   ├── influx_client.py          # escrita no InfluxDB
│   └── services/
│       ├── __init__.py
│       ├── telemetry_service.py  # validação, persistência e debounce
│       └── email_service.py      # alertas via SMTP Gmail
├── tests/
│   ├── unit/
│   │   ├── test_auth.py
│   │   ├── test_email_service.py
│   │   └── test_telemetry_service.py
│   ├── integration/
│   │   └── test_integration.py
│   └── e2e/
│       └── test_e2e.py
├── grafana/
│   └── provisioning/             # datasource e dashboard automáticos
├── .env.example
├── .gitignore
├── pytest.ini
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```

---

## 3. Tecnologias

| Tecnologia | Uso |
|---|---|
| Python 3.11+ | Linguagem do backend |
| FastAPI + Uvicorn | API REST |
| paho-mqtt | Cliente MQTT subscriber com TLS |
| influxdb-client | Escrita no InfluxDB 2.x |
| Pydantic / pydantic-settings | Validação de payload e configuração |
| python-dotenv | Carregamento do `.env` |
| python-json-logger | Logs estruturados em JSON |
| Docker / Compose | Backend + InfluxDB + Grafana |
| pytest | Testes unitários, integração e E2E |

---

## 3. Pré-requisitos

- [Docker](https://docs.docker.com/get-docker/) e [Docker Compose](https://docs.docker.com/compose/) instalados
- Python 3.11+ instalado (para rodar os testes localmente)
- Uma conta do Google com Verificação em Duas Etapas ativada (para os alertas por e-mail)

---

## 4. Configuração do `.env` (Passo a Passo)

### 4.1 Criar o arquivo

```bash
cp .env.example .env
```

### 4.2 Preencher o `.env`

Abra o arquivo `.env` no seu editor. Ele deve ter o seguinte conteúdo (substitua os valores marcados):

```env
# ================================
# MQTT — Broker seguro HiveMQ
# ================================
MQTT_BROKER=broker.hivemq.com
MQTT_PORT=8883
MQTT_TOPIC_TELEMETRY=armazem/01/telemetria
MQTT_TOPIC_STATUS=armazem/01/status
MQTT_CLIENT_ID=backend-armazem-01
MQTT_USERNAME=
MQTT_PASSWORD=
MQTT_USE_TLS=true
MQTT_KEEPALIVE=60

# ================================
# InfluxDB — Preencher após subir o projeto (veja Seção 6)
# ================================
INFLUXDB_URL=http://influxdb:8086
INFLUXDB_TOKEN=PREENCHER_TOKEN_ADMIN_INFLUXDB
INFLUXDB_WRITE_TOKEN=PREENCHER_APOS_SUBIR    # ← será gerado no passo 6
INFLUXDB_READ_TOKEN=PREENCHER_APOS_SUBIR     # ← será gerado no passo 6
INFLUXDB_ORG=armazem
INFLUXDB_BUCKET=monitoramento
INFLUXDB_USERNAME=admin
INFLUXDB_PASSWORD=PREENCHER_INFLUXDB_PASSWORD

# ================================
# API — Gere com o comando abaixo e cole aqui
# python -c "import secrets; print(secrets.token_hex(32))"
# ================================
API_KEY=COLE_AQUI_O_TOKEN_GERADO

# ================================
# E-mail (Gmail) — Alertas automáticos
# SMTP_PASSWORD: gere em https://myaccount.google.com/apppasswords
# (precisa ter 2FA ativado na conta Google)
# ================================
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=seuemail@gmail.com
SMTP_PASSWORD=senhaDeAppSem Espaços
SMTP_FROM=seuemail@gmail.com
ALERT_RECIPIENTS=destino@gmail.com

# ================================
# Dispositivo
# ================================
DEVICE_ID=esp32-armazem-01
LOCATION=armazem-01

# ================================
# Grafana
# ================================
GRAFANA_PASSWORD=PREENCHER_SENHA_GRAFANA
```

### 4.3 Gerar a API Key

Execute o comando abaixo no terminal para gerar uma chave segura e cole o resultado em `API_KEY` no `.env`:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

---

## 5. Subindo o Projeto com Docker

```bash
docker compose up --build -d
```

Isso irá iniciar três containers:

| Container | Porta | Descrição |
|---|---|---|
| `armazem-backend` | 8000 | FastAPI + MQTT Subscriber |
| `armazem-influxdb` | 8086 | Banco de dados de séries temporais |
| `armazem-grafana` | 3000 | Dashboard de visualização |

Aguarde até ver `armazem-influxdb Healthy` na saída do comando.

> **Atenção:** Neste primeiro `up`, o backend ainda não consegue salvar dados no InfluxDB porque os tokens ainda não foram gerados. Isso é esperado. Continue para o passo 6.

---

## 6. Gerando e Configurando os Tokens do InfluxDB

O InfluxDB foi configurado com o **Princípio de Menor Privilégio**: dois tokens separados — um apenas para escrita (backend) e outro apenas para leitura (Grafana).

### 6.1 Descobrir o ID do bucket

```bash
docker compose exec influxdb influx bucket list --org armazem
```

Copie o ID da linha `monitoramento` (a coluna `ID`, ex: `ea4f403d651f82f6`).

### 6.2 Gerar o Token de Escrita (para o backend)

Substitua `SEU_BUCKET_ID` pelo ID copiado acima:

```bash
docker compose exec influxdb influx auth create \
  --org armazem \
  --write-bucket SEU_BUCKET_ID \
  --description "backend-write"
```

Copie o valor da coluna **Token** gerado (string longa terminando em `==`).

### 6.3 Gerar o Token de Leitura (para o Grafana)

```bash
docker compose exec influxdb influx auth create \
  --org armazem \
  --read-bucket SEU_BUCKET_ID \
  --description "grafana-read"
```

Copie o valor da coluna **Token** gerado.

### 6.4 Colar os tokens no `.env`

Abra o `.env` e substitua os placeholders:

```env
INFLUXDB_WRITE_TOKEN=<token gerado no passo 6.2>
INFLUXDB_READ_TOKEN=<token gerado no passo 6.3>
```

---

## 7. Reiniciando o Backend com os Tokens

Após salvar o `.env`, force o Docker a recriar o container do backend para ele ler as novas variáveis:

```bash
docker compose up --build -d --force-recreate backend
```

Verifique os logs para confirmar que tudo está funcionando:

```bash
docker compose logs -f backend
```

Você deverá ver mensagens como:

```json
{"message": "Aplicação iniciada"}
{"message": "MQTT conectado"}
{"message": "Inscrito no tópico armazem/01/telemetria"}
{"message": "Telemetria recebida", "temperatura": 25.7, "umidade": 61.3}
{"message": "Dados salvos no InfluxDB"}
```

---

## 8. Endpoints da API

| Método | Rota | Autenticação | Descrição |
|---|---|---|---|
| GET | `/` | Pública | Identifica o serviço |
| GET | `/health` | Pública | Saúde do MQTT e do InfluxDB |
| GET | `/latest` | **X-API-Key** | Última telemetria recebida |
| GET | `/status` | **X-API-Key** | Estado resumido + `device_id` |
| GET | `/docs` | Pública | Documentação Swagger |

`GET /latest` responde **404** enquanto nenhuma leitura válida tiver chegado.  
`GET /latest` e `GET /status` respondem **403 Forbidden** se o header `X-API-Key` estiver ausente ou inválido.

---

## 9. Testando Manualmente via cURL

### Verificar saúde (sem autenticação)

```bash
curl http://localhost:8000/health
```

### Buscar última telemetria (com API Key)

Substitua `SUA_API_KEY` pelo valor do `API_KEY` no seu `.env`:

```bash
curl -H "X-API-Key: SUA_API_KEY" http://localhost:8000/latest
```

### Testar proteção (deve retornar 403)

```bash
curl http://localhost:8000/latest
```

### Enviar payload inválido (teste de validação)

```bash
.venv/bin/python -c "
import paho.mqtt.client as mqtt
c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
c.tls_set()
c.connect('broker.hivemq.com', 8883)
c.loop_start()
c.publish('armazem/01/telemetria', '{\"temperatura\": \"fogo\", \"alerta\": true}')
c.loop_stop()
c.disconnect()
print('Enviado')
"
```

Observe nos logs do backend a mensagem `"Payload MQTT inválido"` sem nenhum crash.

---

## 10. Formato JSON e Tópicos MQTT

### Tópicos

| Tópico | Função |
|---|---|
| `armazem/01/telemetria` | Telemetria do DHT22 (subscriber do backend) |
| `armazem/01/status` | Reservado para status do dispositivo |

Broker: `broker.hivemq.com:8883` (público, TLS, sem senha).

### Payload esperado

```json
{
  "temperatura": 25.7,
  "umidade": 61.3,
  "alerta": false
}
```

O backend acrescenta automaticamente `timestamp` (UTC) e `device_id`. Mensagens com tipos incorretos (ex: temperatura como texto) são descartadas e logadas sem derrubar a aplicação.

### Limiares de alerta

| Campo | Limite crítico |
|---|---|
| Temperatura | > 37 °C |
| Umidade | > 70 % |

---

## 11. Grafana — Dashboard em Tempo Real

1. Acesse [http://localhost:3000](http://localhost:3000)
2. Login: usuário `admin`, senha configurada no `.env` (ou o valor de `GRAFANA_PASSWORD` no `.env`)
3. No menu lateral: **Dashboards** → pasta **Capstone IoT**

O Grafana usa o `INFLUXDB_READ_TOKEN` (somente leitura) para consultar o bucket `monitoramento` via linguagem Flux.

Os painéis ficam **vermelhos** automaticamente quando os limiares são violados.

---

## 12. Rodando os Testes Automatizados

### Preparar o ambiente virtual

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Rodar todos os testes

```bash
.venv/bin/pytest tests/ -v
```

### Por categoria

```bash
# Apenas unitários (sem Docker, rápidos)
.venv/bin/pytest tests/unit/ -v

# Apenas integração (requer backend no ar)
.venv/bin/pytest tests/integration/ -v

# Apenas E2E (requer backend + broker no ar)
.venv/bin/pytest tests/e2e/ -m e2e -v
```

Resultado esperado: **27 testes, 100% aprovados.**

---

## 13. Segurança Implementada

| Camada | Mecanismo | Status |
|---|---|---|
| Rede (MQTT) | TLS 1.2/1.3 na porta 8883 | ✅ Implementado |
| API REST | Header `X-API-Key` obrigatório | ✅ Implementado |
| Banco de Dados | Tokens separados (leitura / escrita) | ✅ Implementado |
| Payload | Validação de Schema via Pydantic | ✅ Implementado |
| Alertas | Debounce por transição de estado | ✅ Implementado |
| Resiliência | Backend não crasha se InfluxDB cair | ✅ Implementado |

Para o relatório completo de segurança com evidências dos testes, consulte [SECURITY_REPORT.md](../SECURITY_REPORT.md).
