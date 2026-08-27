import time
import json
import random
import paho.mqtt.client as mqtt

broker = "broker.hivemq.com"
port = 8883
topic = "armazem/01/telemetria"

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.tls_set()
client.connect(broker, port)
client.loop_start()

print("======================================")
print(" SIMULADOR ESP32 - MONITORAMENTO")
print("======================================")
print("Conectado ao broker MQTT via TLS.")

counter = 0

try:
    while True:
        counter += 1
        
        # A cada 4 leituras (20 segundos), ele intercala entre NORMAL e ALERTA
        if (counter % 8) < 4:
            # Valores normais
            temperatura = round(random.uniform(22.0, 26.0), 1)
            umidade = round(random.uniform(40.0, 60.0), 1)
            alerta = False
            print("[NORMAL] ", end="")
        else:
            # Pico de temperatura (Simula o incêndio/falha)
            temperatura = round(random.uniform(39.0, 45.0), 1)
            umidade = round(random.uniform(65.0, 75.0), 1)
            alerta = True
            print("[ALERTA] ", end="")
        
        payload = {
            "temperatura": temperatura,
            "umidade": umidade,
            "alerta": alerta
        }
        
        print(f"Enviando telemetria: {json.dumps(payload)}")
        client.publish(topic, json.dumps(payload))
        time.sleep(5)

except KeyboardInterrupt:
    print("\nParando o simulador...")
finally:
    client.loop_stop()
    client.disconnect()
