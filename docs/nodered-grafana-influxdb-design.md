# Stack Node-RED, InfluxDB e Grafana

## Intenção

Adicionar uma stack de automação visual e observabilidade ao Home Assistant
Container existente, mantendo tudo no Docker Compose e sem depender do
Supervisor/Apps do Home Assistant OS.

## Abordagens consideradas

1. **Node-RED + Grafana sem base temporal** — simples e com menor consumo, mas
   o Grafana arrancaria sem uma fonte de dados útil para histórico.
2. **Node-RED + InfluxDB 2.x + Grafana** — escolhida. Dá ao Home Assistant uma
   saída de histórico dedicada e permite ao Grafana usar o InfluxDB por rede
   interna, com dados persistentes e configuração repetível.
3. **Migrar para Home Assistant OS e usar Apps/Add-ons** — rejeitada: muda o
   modelo de instalação atual, aumenta o risco operacional e não é necessária
   para este projeto Container.

## Resultado pretendido

- `homeassistant`: serviço existente, preservado.
- `nodered`: porta local `1880`, volume persistente para `/data` e rede interna
  partilhada com o Home Assistant.
- `influxdb`: InfluxDB OSS 2.x, sem porta publicada para a LAN, volumes
  persistentes para dados/configuração e bucket `home_assistant`.
- `grafana`: porta local `3000`, volume persistente para `/var/lib/grafana` e
  provisioning versionado da fonte InfluxDB.
- Todos os serviços com `TZ=Europe/Lisbon` e `restart: unless-stopped`.

## Segurança e segredos

- Não versionar passwords, tokens ou credenciais de Node-RED.
- Criar um `.env` local ignorado para o bootstrap do Compose e um token de
  leitura do InfluxDB para o Grafana.
- Guardar o token de escrita do Home Assistant em `secrets.yaml` através de
  `!secret influxdb_token`.
- Não publicar a porta `8086` do InfluxDB; apenas os containers precisam dela.
- Node-RED e Grafana ficam publicados apenas nas portas locais escolhidas,
  sem reverse proxy ou exposição externa nesta alteração.

## Home Assistant → InfluxDB

Adicionar uma configuração `influxdb:` versionada com API v2, host interno
`influxdb`, organização `homeassistant`, bucket `home_assistant`, precisão em
segundos e filtros iniciais para os domínios de sensores/estado relevantes.
Esta integração corre em paralelo à base de dados normal do Home Assistant;
não substitui o recorder local.

## Fora do escopo

- Não migrar automações existentes para Node-RED.
- Não instalar flows, palettes adicionais ou credenciais Home Assistant
  automaticamente.
- Não desenhar dashboards Grafana nesta primeira alteração; apenas provisionar
  a fonte de dados e deixar a criação de painéis para depois de confirmar a
  ingestão.
- Não expor Grafana/Node-RED à Internet.

## Validação

1. Validar Compose, YAML e provisioning sem iniciar aparelhos.
2. Fazer pull/recriação dos três containers novos com volumes persistentes.
3. Confirmar os endpoints locais de Node-RED, InfluxDB e Grafana.
4. Confirmar que o Home Assistant passa `check_config`, carrega a integração
   InfluxDB e não cria erros de arranque.
5. Confirmar no InfluxDB que chegam pontos do Home Assistant e no Grafana que a
   fonte provisionada responde.

## Referências

- https://nodered.org/docs/getting-started/docker
- https://docs.influxdata.com/influxdb/v2/install/use-docker-compose/
- https://www.home-assistant.io/integrations/influxdb/
- https://grafana.com/docs/grafana/latest/administration/provisioning/
