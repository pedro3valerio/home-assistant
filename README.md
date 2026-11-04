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
