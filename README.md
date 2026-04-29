# Projeto Observer

Laboratório prático de observabilidade com Kubernetes, Prometheus e Grafana, criado para estudar os fundamentos de coleta, armazenamento e visualização de métricas em um ambiente simples, reproduzível e didático.

## Visão geral

Este projeto documenta a construção de um ambiente de observabilidade com foco em métricas: um cluster Kubernetes executa Prometheus e Grafana, enquanto uma aplicação de demonstração expõe métricas no endpoint `/metrics` no formato esperado pelo Prometheus. O fluxo principal é direto: a aplicação publica métricas, o Prometheus faz o scrape periódico desses dados e o Grafana consulta o Prometheus para montar dashboards e painéis.

## Objetivos

- Praticar a criação manual de recursos Kubernetes como `Deployment`, `Service`, `Persistent` e `ConfigMap`.
- Entender como o Prometheus coleta métricas via HTTP/HTTPS a partir de endpoints compatíveis com o formato de exposição de métricas.
- Aprender a montar dashboards no Grafana a partir de métricas reais coletadas em laboratório.

## Arquitetura

```text
+-------------------+        scrape /metrics        +-----------------------+
| demo-observer-app | ----------------------------> |      Prometheus       |
|   Kubernetes Pod  |                               | coleta e armazena TS  |
+-------------------+                               +-----------+-----------+
                                                                |
                                                                | PromQL
                                                                v
                                                      +-------------------+
                                                      |      Grafana      |
                                                      | dashboards/painéis|
                                                      +-------------------+
```

A aplicação de demonstração expõe métricas em texto simples, o Prometheus coleta essas métricas em intervalos configurados e o Grafana usa o Prometheus como data source para consultas e visualização.

## Stack utilizada

| Componente | Papel no projeto                                                                                              |
|---|---------------------------------------------------------------------------------------------------------------|
| Kubernetes | Orquestra os recursos do laboratório, como Pods, Deployments, Services, Persistent Volume Claim e ConfigMaps. |
| Prometheus | Faz scrape dos endpoints de métricas, armazena séries temporais e disponibiliza consultas via PromQL.         |
| Grafana | Cria dashboards e painéis a partir das métricas coletadas pelo Prometheus.                                    |
| Python simples via ConfigMap | Simula uma aplicação mínima com `/`, `/health` e `/metrics`, sem exigir build de imagem customizada.          |

## Estrutura esperada

```text
projeto-observer/
├── app/
│   ├── app.py
│   ├── config-map-app.yaml
│   ├── deployment-app.yaml
│   └── service-app.yaml
├── grafana/
│   ├── deployment-grafana.yaml
│   ├── pvc-grafana.yaml
│   └── service-grafana.yaml
├── prometheus/
│   ├── config-map-prometheus.yaml
│   ├── deployment-prometheus.yaml
│   └── service-prometheus.yaml
└── Namespace.yaml
```

A separação por diretórios ajuda a manter o projeto didático e facilita a evolução futura para novos componentes, como alerting, logs e traces.

### Aplicação demo

A aplicação de demonstração foi propositalmente mantida simples: um script Python montado via `ConfigMap` dentro do container publica respostas em `/`, healthcheck em `/health` e métricas em `/metrics`. Essa abordagem reduz complexidade de build e deixa o foco do laboratório na observabilidade, não na aplicação em si.

## Formato das métricas

O endpoint `/metrics` segue o formato de exposição do Prometheus, que usa linhas com `# HELP`, `# TYPE` e o par `nome_da_metrica valor`. O campo `# HELP` aceita uma descrição textual livre, enquanto `# TYPE` deve usar um dos tipos reconhecidos pelo Prometheus, como `counter`, `gauge`, `histogram` ou `summary`.

Exemplo:

```text
# HELP demo_requests_total Total de requisicoes recebidas
# TYPE demo_requests_total counter
demo_requests_total 42
```

## Exemplo de métricas usadas

| Métrica | Tipo | Objetivo |
|---|---|---|
| `demo_requests_total` | `counter` | Contar o total acumulado de requisições recebidas pela aplicação. |
| `demo_uptime_seconds` | `gauge` | Mostrar há quanto tempo a aplicação está em execução. |
| `demo_random_value` | `gauge` | Simular um valor variável para testes visuais no Grafana. |
| `up{job="demo-observer-app"}` | série padrão do Prometheus | Validar se o alvo está saudável e sendo raspado com sucesso. |

## Dashboards criados

Os primeiros painéis do projeto foram pensados para validar rapidamente o pipeline de observabilidade. Entre eles estão painéis para quantidade de targets ativos, status do Prometheus, uptime do processo e métricas da aplicação de demonstração, como total de requisições, taxa de requisições por segundo e uptime da app.

Exemplos de consultas PromQL usadas no laboratório:

```promql
sum(up)
```

```promql
up{job="demo-observer-app"}
```

```promql
demo_requests_total
```

```promql
rate(demo_requests_total[1m])
```

```promql
demo_uptime_seconds / 60
```

O Grafana permite criar esses painéis manualmente a partir da UI de dashboards, adicionando painéis, escolhendo o data source Prometheus e configurando visualizações como `Stat`, `Time series` e `Gauge`.

## Como executar

### 1. Aplicar os manifests

```bash
kubectl apply -f grafana/
kubectl apply -f prometheus/
kubectl apply -f app/
```

Os recursos podem ser organizados por pasta e aplicados em lote, o que facilita a repetição do laboratório em ambientes locais como Kind ou outros clusters Kubernetes de estudo.

### 2. Verificar os Pods

```bash
kubectl get pods -n observer-tools
```

O esperado é que Grafana, Prometheus e a aplicação demo estejam com status `Running`.

### 3. Testar a aplicação demo

```bash
kubectl port-forward -n observer-tools svc/demo-observer-app-service 8000:8000
```

Em outro terminal:

```bash
curl http://localhost:8000/
curl http://localhost:8000/health
curl http://localhost:8000/metrics
```

Esse teste valida tanto a disponibilidade da aplicação quanto o formato de saída das métricas antes de depender do scrape do Prometheus.

### 4. Validar os targets no Prometheus

Depois de configurar o `scrape_config`, é possível verificar em **Status > Targets** se os alvos estão `UP`. Um alvo saudável também aparece em consultas como `up` e contribui para o resultado de `sum(up)`.

### 5. Criar dashboards no Grafana

No Grafana, o fluxo básico é: criar dashboard, adicionar painel, selecionar Prometheus como data source, escrever a query e salvar.

