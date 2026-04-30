# Visão geral

Este projeto documenta a construção de um ambiente de observabilidade completo com foco em **métricas** e **logs**: um cluster Kubernetes executa Prometheus, Loki, Grafana Alloy e Grafana, enquanto uma aplicação de demonstração expõe métricas no endpoint `/metrics` no formato esperado pelo Prometheus. O fluxo principal combina dois pipelines: **métricas** (aplicação → Prometheus → Grafana) e **logs** (pods → Alloy → Loki → Grafana).

## Objetivos

- Praticar a criação manual de recursos Kubernetes como `Deployment`, `Service`, `PersistentVolumeClaim`, `ConfigMap`, `ServiceAccount`, `ClusterRole` e `ClusterRoleBinding`.
- Entender como o Prometheus coleta métricas via HTTP/HTTPS a partir de endpoints compatíveis com o formato de exposição de métricas.
- Aprender a configurar o Grafana Alloy para coletar logs de pods Kubernetes e enviá-los ao Loki.
- Compreender a diferença entre coleta **pull-based** (Prometheus) e **push-based** (Alloy → Loki).
- Aprender a montar dashboards no Grafana a partir de métricas reais (PromQL) e logs (LogQL) coletados em laboratório.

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
        Pods (stdout/stderr)                          | dashboards/painéis|
                |                                     +-------------------+
                | descobre e lê logs                            ^
                v                                               |
        +-------------------+         push logs         +-------+--------+
        |  Grafana Alloy    | -----------------------> |      Loki       |
        | coletor de logs   |                          | armazena logs   |
        +-------------------+                          +-----------------+
                                                                |
                                                                | LogQL
                                                                |
                                                       (Grafana consulta)
```

**Pipeline de Métricas:** A aplicação de demonstração expõe métricas em texto simples, o Prometheus coleta essas métricas em intervalos configurados (pull) e o Grafana usa o Prometheus como data source para consultas e visualização.

**Pipeline de Logs:** O Grafana Alloy descobre pods automaticamente via API do Kubernetes, lê seus logs (stdout/stderr), adiciona labels (namespace, pod, container) e envia (push) para o Loki. O Grafana consulta o Loki usando LogQL para visualizar e filtrar logs.

## Stack utilizada

| Componente | Papel no projeto                                                                                              |
|---|---------------------------------------------------------------------------------------------------------------|
| Kubernetes | Orquestra os recursos do laboratório, como Pods, Deployments, Services, Persistent Volume Claim, ConfigMaps, ServiceAccounts e RBAC. |
| Prometheus | Faz scrape dos endpoints de métricas, armazena séries temporais e disponibiliza consultas via PromQL.         |
| Loki | Recebe logs do Alloy (push), indexa apenas labels (não o conteúdo completo) e armazena logs compactados.     |
| Grafana Alloy | Coletor que descobre pods, lê logs dos containers e envia para o Loki com labels automáticas.                 |
| Grafana | Cria dashboards e painéis a partir das métricas (Prometheus) e logs (Loki), centralizando a visualização.     |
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
│   ├── pvc-prometheus.yaml
│   └── service-prometheus.yaml
├── loki/
│   ├── config-map-loki.yaml
│   ├── deployment-loki.yaml
│   ├── pvc-loki.yaml
│   └── service-loki.yaml
├── alloy/
│   ├── config-map-alloy.yaml
│   ├── deployment-alloy.yaml
│   ├── pvc-alloy.yaml
│   ├── service-account-alloy.yaml
│   ├── cluster-role-alloy.yaml
│   └── cluster-role-binding-alloy.yaml
└── Namespace.yaml
```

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

## RBAC para coleta de logs

Para que o Alloy consiga descobrir pods e ler logs de containers em todo o cluster, é necessário configurar RBAC (Role-Based Access Control). O projeto utiliza:

- **ServiceAccount** `alloy` no namespace `observer-tools`
- **ClusterRole** com permissões para `list`, `get`, `watch` de pods e `get` de `pods/log`
- **ClusterRoleBinding** vinculando a ServiceAccount ao ClusterRole

Sem essas permissões, o Alloy não consegue acessar os logs dos pods e gera erros como `pods is forbidden` ou `pods/log is forbidden`.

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

Exemplos de consultas LogQL usadas no Grafana Explore:

```logql
{namespace="observer-tools"}
```

```logql
{namespace="observer-tools", pod=~"grafana.*"}
```

```logql
{namespace="observer-tools"} |= "error"
```

```logql
sum(count_over_time({namespace="observer-tools"} |= "error" [5m])) by (container)
```

O Grafana permite criar esses painéis manualmente a partir da UI de dashboards, adicionando painéis, escolhendo o data source Prometheus ou Loki e configurando visualizações como `Stat`, `Time series`, `Gauge` e `Logs`.

## Como executar

### 1. Aplicar os manifests

```bash
kubectl apply -f Namespace.yaml
kubectl apply -f prometheus/
kubectl apply -f loki/
kubectl apply -f alloy/
kubectl apply -f grafana/
kubectl apply -f app/
```

Os recursos podem ser organizados por pasta e aplicados em lote, o que facilita a repetição do laboratório em ambientes locais como Kind ou outros clusters Kubernetes de estudo.

### 2. Verificar os Pods

```bash
kubectl get pods -n observer-tools
```

O esperado é que Grafana, Prometheus, Loki, Alloy e a aplicação demo estejam com status `Running`.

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

### 5. Validar labels do Loki

Verificar se o Loki está recebendo logs do Alloy:

```bash
kubectl port-forward -n observer-tools svc/loki-logs-service 3100:3100
```

Em outro terminal:

```bash
curl http://localhost:3100/loki/api/v1/labels
```

O esperado é receber um JSON com labels como `namespace`, `pod`, `container`, `app`, `job`, `cluster`, `instance` e `service_name`.

### 6. Verificar logs do Alloy

Para debugar problemas de coleta de logs:

```bash
kubectl logs -f deployment/alloy-logs -n observer-tools
```

Procure por mensagens como `tailer running` (sucesso) ou erros de permissão RBAC como `pods is forbidden` ou `pods/log is forbidden`.

### 7. Criar dashboards no Grafana

No Grafana, o fluxo básico é:

**Para métricas:**
1. Criar dashboard
2. Adicionar painel
3. Selecionar Prometheus como data source
4. Escrever a query PromQL
5. Salvar

**Para logs:**
1. Acessar **Explore**
2. Selecionar Loki como data source
3. Escrever query LogQL (ex: `{namespace="observer-tools"}`)
4. Filtrar logs com `|=`, `!=`, `|~`, `!~`
5. Criar dashboards a partir das queries validadas

## Diferença entre Prometheus e Loki

| Aspecto | Prometheus | Loki + Alloy |
|---------|------------|--------------|
| **Tipo de dado** | Métricas (números) | Logs (texto) |
| **Coleta** | Pull (Prometheus busca) | Push (Alloy envia) |
| **Query Language** | PromQL | LogQL |
| **O que monitora** | Performance, recursos, contadores | Eventos, erros, debug, stack traces |
| **Quando usar** | "Como está funcionando?" | "O que aconteceu?" |
| **Indexação** | Dados completos | Apenas labels (economia de storage) |

Para observabilidade completa, ambos são necessários: **Prometheus** responde perguntas sobre desempenho e recursos, enquanto **Loki** permite investigar o contexto e causa raiz de problemas através dos logs.

## Aprendizados do projeto

- Como configurar RBAC no Kubernetes para permitir acesso a recursos do cluster
- Diferença entre coleta pull-based (Prometheus scraping) e push-based (Alloy sending)
- Como o Loki indexa apenas labels para economia de armazenamento
- Debugging de permissões RBAC através de logs (`pods is forbidden`, `cannot get resource pods/log`)
- Uso de `kubectl port-forward` para testar serviços internos do cluster
- Consultas básicas com PromQL e LogQL para criar dashboards efetivos