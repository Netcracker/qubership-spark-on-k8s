# AGENTS.md

This file provides guidance to AI coding agents when working with code in this repository.

## Project Overview

This repository contains Helm charts and Docker images to run Apache Spark on Kubernetes. It wraps the [Kubeflow Spark Operator](https://github.com/kubeflow/spark-operator) with custom enhancements for S3 connectivity, certificate handling, Spark History Server, and Spark Thrift Server.

The deployable artifact is a Helm chart assembled from multiple sub-charts. It is distributed via a Docker transfer image (`qubership-spark-on-k8s-transfer`) or built locally with `create_chart.sh`.

## Building

### Assemble the Helm chart locally

```bash
./create_chart.sh
# Output: ./target/chart/spark-on-k8s/
```

This copies `chart/helm/*`, downloads the upstream spark-operator v2.6.0 chart, and merges in the sub-charts from `spark-history-server/`, `spark-service-integration-tests/`, and `spark-thrift-server/`.

### Build Docker images

Images are built via GitHub Actions using `.github/docker-build-config.json`. For local builds, use the Dockerfiles directly:

- Main Spark image: `spark-customized/Dockerfile` (builds on `apache/spark:4.3.0-scala2.13-java21-ubuntu`, adds AWS SDK, Hadoop AWS, and overrides Netty, Jackson, netty-tcnative, zstd-jni, snappy-java, lz4-java, Vert.x, xmlschema-core and jaxb-core JARs with patched versions)
- Python variant: `spark-customized/py/Dockerfile` (extends the main image, adds Python 3.14)
- Spark Operator image: `spark-operator-image/Dockerfile` (builds on `ghcr.io/kubeflow/spark-operator/controller:2.6.0`, adds AWS SDK, Hadoop AWS, overrides Netty, Jackson, netty-tcnative, zstd-jni, snappy-java, lz4-java, Vert.x, xmlschema-core and jaxb-core JARs with patched versions, replaces the bundled JDK with Temurin 21.0.13.1 on amd64 for CVE fixes, adds gosu and gnupg)
- Test runner image: `spark-service-integration-tests/docker/Dockerfile` (builds on `ghcr.io/netcracker/qubership-docker-integration-tests:0.5.8`, copies Robot Framework suites and requirements)

### Build sample apps (Maven)

Each sample app under `spark-sample-apps/` is a standalone Maven project targeting Java 1.8:

```bash
cd spark-sample-apps/<app-name>
mvn package
```

## Integration Tests

Tests use [Robot Framework](https://robotframework.org/) and run inside a Docker container (`qubership-spark-on-k8s-tests`). Test suites are in `spark-service-integration-tests/robot/tests/`:

- `alerts/alerts.robot` — Prometheus alerting rules
- `image_tests/image_tests.robot` — Image integrity checks
- `test-app/testapp.robot` — SparkApplication CR deployment and execution

The test container inherits from `ghcr.io/netcracker/qubership-docker-integration-tests` and runs Robot Framework against a live Kubernetes cluster.

## CI/CD

All workflows are in `.github/workflows/`:

- **`helm-charts-release.yaml`** — Manual release trigger. Builds Docker images in two stages (stage1: multi-arch amd64+arm64; stage2: Python image amd64 only), then packages and publishes the Helm chart.
- **`super-linter.yaml`** — Runs Checkov (IaC), ESLint, flake8, markdownlint, yamllint, and actionlint.
- **`pr-conventional-commits.yaml`** — Enforces Conventional Commits on all PRs.

Linter configs live in `.github/linters/`.

## Architecture

### Helm chart composition

The main chart `chart/helm/spark-on-k8s/` depends on four sub-charts (assembled by `create_chart.sh`):

| Sub-chart | Source | Condition |
|---|---|---|
| `spark-operator` | Downloaded from kubeflow/spark-operator v2.6.0 | always |
| `spark-history-server` | `spark-history-server/chart/helm/` | `spark-history-server.enabled` |
| `spark-thrift-server` | `spark-thrift-server/chart/helm/` | `spark-thrift-server.enabled` |
| `spark-integration-tests` | `spark-service-integration-tests/chart/helm/` | `spark-integration-tests.enabled` |

### Spark image layering

`spark-customized/Dockerfile` is a multi-stage build:
1. **JDK stages** (`jdk-amd64`, `jdk-arm64`, `jdk`) — select the JDK per architecture: Temurin 21.0.13.1 on amd64, the base image's own JDK on arm64. Remove them once the base image ships Temurin 21.0.13.1 or later
2. **Unpacker stage** (Alpine) — downloads AWS SDK, Hadoop AWS, Netty, Jackson, netty-tcnative, zstd-jni, snappy-java, lz4-java, Vert.x, xmlschema-core and jaxb-core JARs from Maven Central
3. **Main stage** (`apache/spark:4.3.0-scala2.13-java21-ubuntu`) — removes bundled Netty 4.2.13, Jackson 2.21.2, netty-tcnative 2.0.76.Final, zstd-jni 1.5.7-7, snappy-java 1.1.10.8, lz4-java 1.11.0, Vert.x 4.5.26, xmlschema-core 2.3.1 and jaxb-core 4.0.6 JARs and copies in patched versions (Netty 4.2.22, Jackson 2.21.8, netty-tcnative 2.0.84, zstd-jni 1.5.7-25, snappy-java 1.1.10.10, lz4-java 1.11.4, Vert.x 4.5.36, xmlschema-core 2.3.3, jaxb-core 4.0.8) and S3 JARs, replaces the bundled JDK with Temurin 21.0.13.1 on amd64 (CVE fixes), upgrades curl, adds `gosu`, copies `entrypoint.sh`

The custom `entrypoint.sh` handles:
- JCEKS credential file creation for S3 authentication at runtime
- Fake `/etc/passwd` entry injection for arbitrary UIDs (OpenShift compatibility)

### S3 credential flow

S3 credentials can be provided via:
- Kubernetes Secrets mounted as environment variables
- JCEKS keystore files (created at container startup by `entrypoint.sh`)
- AWS V4 Signature via Hadoop configuration properties

### Spark History Server authentication

OAuth2 Proxy runs as a sidecar container in the History Server pod. NGINX ingress is configured with `auth-url`/`auth-signin` annotations pointing to the proxy. Keycloak is the supported identity provider.

### Deployment modes

- **Non-HA** — single operator replica
- **HA** — multiple operator replicas with leader election
- **DR** — independent operator instances per site (Active-Active)
- **Thrift Server cluster mode** — driver + dynamic executor pods
- **Thrift Server local mode** — driver executes queries in local threads, no executor pods

## Key files

| Path | Purpose |
|---|---|
| `chart/helm/spark-on-k8s/values.yaml` | Default Helm values (security contexts, resource limits, OAuth2 config) |
| `chart/helm/spark-on-k8s/values.schema.json` | JSON Schema for values validation |
| `spark-customized/entrypoint.sh` | Container startup: JCEKS creation, fake passwd |
| `spark-customized/thrift-server-entrypoint.sh` | Thrift Server specific startup |
| `spark-operator-image/operator-entrypoint.sh` | Operator initialization |
| `docs/public/installation.md` | Full installation reference |
| `docs/public/architecture.md` | Architecture diagrams |
| `docs/public/security.md` | TLS/certificate configuration |
| `.github/docker-build-config.json` | Defines which Dockerfiles to build per release stage |

## Local CI (Helm precheck)

Run the local CI before reporting any change as done. From the repository root:

```sh
act
```

`act` executes the Helm Precheck workflow (`.github/workflows/precheck.yml`), which assembles the
umbrella chart with `./create_chart.sh` and runs the `platform-ci-toolkit` Helm precheck:
`helm lint`, `helm template` for every profile under `chart/helm/spark-on-k8s/value-profiles/`,
`kubeconform -strict` and the RBAC wildcard check.

- The command must exit with code `0`.
- If it fails because of your change, fix the cause and run it again.
- If it fails for an unrelated reason, or `act` or Docker is unavailable, tell the user what
  failed or was not run. Do not skip it silently.

To run only the precheck without `act`:

```sh
./create_chart.sh
mkdir -p .precheck
cp -R target/chart/spark-on-k8s .precheck/spark-on-k8s
cp -R spark-sample-apps/spark-pi-long-run-oauth2-proxy/chart/helm/sparkpioauth2proxy .precheck/sparkpioauth2proxy
docker run --rm \
  -e HELM_TEMPLATE_EXTRA_ARGS="--api-versions monitoring.coreos.com/v1/PodMonitor --api-versions monitoring.coreos.com/v1/ServiceMonitor --api-versions monitoring.coreos.com/v1/PrometheusRule --api-versions gateway.networking.k8s.io/v1" \
  -v "$PWD/.precheck:/workspace" -w /workspace \
  ghcr.io/netcracker/helm-precheck:main /workspace
```

Value profiles live in `chart/helm/spark-on-k8s/value-profiles/`:
- `values-minimal.yaml` - required parameters only, no resources
- `values-max.yaml` - maximum set of options that covers most cases
- `values-saas.yaml` - SaaS-related parameters
