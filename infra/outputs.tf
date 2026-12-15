output "cluster_name" {
  description = "Name of the kind cluster"
  value       = kind_cluster.this.name
}

output "namespace" {
  description = "Namespace of the application"
  value       = kubernetes_namespace_v1.app.metadata[0].name
}

output "kubeconfig_path" {
  description = "Kubeconfig file of the cluster"
  value       = kind_cluster.this.kubeconfig_path
}