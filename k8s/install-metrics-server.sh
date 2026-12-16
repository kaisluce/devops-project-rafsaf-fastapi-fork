#!/bin/sh
# kind does not ship metrics-server. The HPA needs it for CPU.
set -eu

VERSION="v0.8.0"
kubectl apply -f "https://github.com/kubernetes-sigs/metrics-server/releases/download/${VERSION}/components.yaml"

args="$(kubectl get deployment metrics-server -n kube-system -o jsonpath='{.spec.template.spec.containers[0].args}')"
case "$args" in
  *kubelet-insecure-tls*) ;;
  *)
    kubectl patch deployment metrics-server -n kube-system --type json \
      -p '[{"op":"add","path":"/spec/template/spec/containers/0/args/-","value":"--kubelet-insecure-tls"}]'
    ;;
esac

kubectl rollout status -n kube-system deployment/metrics-server --timeout=180s
