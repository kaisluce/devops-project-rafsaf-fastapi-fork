# Infrastructure as Code

Terraform creates a local kind cluster, a labelled namespace and the `myapp-secret` Secret with generated passwords. The application itself is deployed with the manifests in `k8s/`.

## Usage

```bash
cd infra
terraform init
terraform plan
terraform apply
terraform destroy
```

Docker must be running. `terraform output` shows the cluster name, the namespace and the kubeconfig path.

## Variables

| Name | Default | Description |
|---|---|---|
| `cluster_name` | `tf-dev` | Name of the kind cluster |
| `environment` | `dev` | Environment and namespace name |
| `owner` | `kaisluce` | `owner` label |
| `expires` | `2026-12-31` | `expires` label |

## State

The state is local (`terraform.tfstate`). It contains the generated passwords and the cluster keys in clear text, so it is ignored by git and must never be shared. Each developer has their own state and cluster. A team sharing one environment would need a remote backend with encryption and locking.

## Pipeline

On every pull request that changes `infra/` or `k8s/`, `.github/workflows/terraform.yml` runs `fmt`, `validate` and `plan`, then creates a `preview-<PR number>` environment, deploys the application, checks `/probe/health` and destroys everything. Its state lives only for the duration of the job.

## Limits

- kind is a local cluster: there is no cloud resource to provision.
- The `expires` label is informative: nothing deletes an expired environment automatically.