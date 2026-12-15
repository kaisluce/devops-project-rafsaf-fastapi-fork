#!/usr/bin/env bash
# Installs (or removes) the monitoring stack on the cluster of the current
# kubectl context: Prometheus + Alertmanager + Grafana, Loki, Alloy, then the
# myapp ServiceMonitor, alert rules and dashboard.
#
#   monitoring/install.sh            install or upgrade (idempotent)
#   monitoring/install.sh uninstall  remove everything
#
# Requires kubectl and helm >= 3.13. With the Terraform kind cluster:
#   export KUBECONFIG="$(terraform -chdir=infra output -raw kubeconfig_path)"
set -euo pipefail

cd "$(dirname "$0")"

NAMESPACE=monitoring
KUBE_PROMETHEUS_STACK_VERSION=96.2.2
LOKI_VERSION=22.1.1
ALLOY_VERSION=1.17.0

install() {
  helm repo add prometheus-community https://prometheus-community.github.io/helm-charts --force-update
  helm repo add grafana https://grafana.github.io/helm-charts --force-update
  helm repo update prometheus-community grafana

  # Prometheus first: it installs the ServiceMonitor and PrometheusRule CRDs.
  helm upgrade --install kps prometheus-community/kube-prometheus-stack \
    --version "$KUBE_PROMETHEUS_STACK_VERSION" \
    --namespace "$NAMESPACE" --create-namespace \
    --values values/kube-prometheus-stack.yaml \
    --wait --timeout 10m

  # The OSS Loki chart moved to grafana-community in March 2026.
  helm upgrade --install loki oci://ghcr.io/grafana-community/helm-charts/loki \
    --version "$LOKI_VERSION" \
    --namespace "$NAMESPACE" \
    --values values/loki.yaml \
    --wait --timeout 10m

  helm upgrade --install alloy grafana/alloy \
    --version "$ALLOY_VERSION" \
    --namespace "$NAMESPACE" \
    --values values/alloy.yaml \
    --wait --timeout 5m

  kubectl apply -k .

  cat <<EOF

Monitoring stack ready in namespace "$NAMESPACE".

Grafana      kubectl -n $NAMESPACE port-forward svc/kps-grafana 3000:80
             http://localhost:3000  user: admin  password:
             kubectl -n $NAMESPACE get secret kps-grafana -o jsonpath='{.data.admin-password}' | base64 -d; echo
             Dashboard: "myapp - overview"
Prometheus   kubectl -n $NAMESPACE port-forward svc/kps-prometheus 9091:9090   -> http://localhost:9091/alerts
Alertmanager kubectl -n $NAMESPACE port-forward svc/kps-alertmanager 9093:9093 -> http://localhost:9093
EOF
}

uninstall() {
  kubectl delete -k . --ignore-not-found
  helm uninstall alloy loki kps --namespace "$NAMESPACE" --ignore-not-found
  kubectl delete namespace "$NAMESPACE" --ignore-not-found
  echo "Note: the Prometheus Operator CRDs are kept; delete them with"
  echo "  kubectl get crd -o name | grep monitoring.coreos.com | xargs kubectl delete"
}

case "${1:-install}" in
  install) install ;;
  uninstall) uninstall ;;
  *)
    echo "usage: $0 [install|uninstall]" >&2
    exit 1
    ;;
esac
