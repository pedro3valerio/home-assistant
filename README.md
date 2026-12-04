# Home Assistant — Casa

Configuração pessoal do Home Assistant, versionada sem estado runtime nem credenciais.

## Conteúdo versionado

- Configuração YAML, automações, scripts, cenas e tema.
- Integrações personalizadas em `custom_components/`.
- Export do dashboard Lovelace em `dashboards/casa.json`.

## Ficheiros locais não versionados

O `.gitignore` exclui `.storage/`, base de dados, logs, locks, metadados gerados e `secrets.yaml`. Estes ficheiros pertencem à instância em execução e podem conter tokens, utilizadores, IDs de dispositivos e histórico.

Para preparar uma cópia local:

```sh
cp secrets.example.yaml secrets.yaml
```

Depois, preencher `secrets.yaml` com os valores reais da instalação.

O dashboard foi exportado a partir do estado gerido pela UI. Depois de alterações feitas na UI, atualizar `dashboards/casa.json` a partir do conteúdo `data.config` correspondente em `.storage/lovelace.dashboard_casa`; o diretório `.storage/` continua deliberadamente fora do Git.

## Docker

O `docker-compose.yml` deste repositório monta a própria pasta como `/config`:

```sh
docker compose up -d
```

Os ficheiros ignorados são dados locais da instalação e devem ter um backup separado do Git.

## Node-RED, InfluxDB e Grafana

Esta instalação usa Home Assistant Container, por isso Node-RED, InfluxDB e Grafana são serviços Docker no mesmo Compose, não Apps/Add-ons do Supervisor.

Antes de iniciar a stack de observabilidade:

```sh
cp .env.example .env
```

Preencher todos os valores de `.env` e acrescentar `influxdb_token` ao `secrets.yaml` local. Não versionar nenhum destes ficheiros. O Compose publica Node-RED em `http://<host>:1880` e Grafana em `http://<host>:3000`; o InfluxDB fica apenas na rede interna Docker.

Validar antes do primeiro arranque:

```sh
docker compose config --quiet
```

Arrancar a stack apenas depois de preencher os segredos:

```sh
docker compose up -d --wait
```

Depois de arrancar, abrir Node-RED em `http://<host>:1880`, instalar/configurar os nós Home Assistant e criar o token de acesso do Home Assistant no servidor Node-RED. Abrir Grafana em `http://<host>:3000` e entrar com `GRAFANA_ADMIN_USER`/`GRAFANA_ADMIN_PASSWORD`; confirmar em **Connections → Data sources** que `Home Assistant InfluxDB` está saudável. O datasource InfluxDB do Grafana é provisionado automaticamente; flows Node-RED e dashboards Grafana continuam a ser dados runtime e não são versionados nesta fase.

### Awesome HA — baseline local

O dashboard exportado inclui uma vista `Awesome HA` com mapa do Roborock, estado das baterias e gráficos de potência/energia. Os assets são cópias locais pinadas em `www/custom_lovelace/`, sem CDN ou HACS em runtime.

Depois de atualizar o checkout de deploy, sincronizar a vista exportada para o dashboard gerido pela UI e reiniciar o Home Assistant:

```sh
ruby scripts/sync_awesome_ha_dashboard.rb .storage/lovelace.dashboard_casa
docker compose restart homeassistant
```

O sincronizador atualiza a coleção global `.storage/lovelace_resources`, substitui apenas a vista `Awesome HA` e faz merge da configuração kiosk mobile; preserva as restantes vistas/configurações e é seguro repetir.
