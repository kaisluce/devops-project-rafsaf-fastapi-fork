# Contributions

## Kaïs Luce Laurent (kaisluce)

I wrote the Kubernetes manifests and the Terraform that creates the kind cluster, the namespace and the Secret. I added the ephemeral preview on pull requests and the job that deploys the image on every push to `dev` and `main`. I wrote the runbook, injected the PostgreSQL outage and wrote the timeline and the postmortem.

## Ruben Bensais (Ruban-Adhesif)

I wrote the image the cluster runs: multi-stage Dockerfile, user `app`, pinned versions, `/health` and `/live` with their tests. I added the CI jobs that build it, scan it with Trivy and push it to GHCR under the commit SHA, for `linux/amd64` and `linux/arm64`. I wrote the root README, so the project can be run, deployed and destroyed from it. I reviewed the Terraform, runbook and incident pull requests.

## Sami Semlali (issonotakashi)

I added JSON logs, HTTP metrics and a health check that queries PostgreSQL. Those metrics feed the dashboard, the two SLOs and the alerts that fired during the incident. I set up Prometheus, Grafana, Loki and Alloy, with `promtool` tests in the CI, `monitoring/install.sh`, a load generator and the log queries. I reviewed the Kubernetes, deploy and multi-arch pull requests.

# GenAI

An AI assistant helped draft the image, the image CI, the root README and this file. Ruben checked them before committing. An AI assistant also helped write the incident report. The outage and the screenshots come from the cluster.
