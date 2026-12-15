resource "kind_cluster" "this" {
  name           = var.cluster_name
  wait_for_ready = true
}

resource "kubernetes_namespace_v1" "app" {
  metadata {
    name = var.environment
    labels = {
      owner   = var.owner
      expires = var.expires
      purpose = var.environment
    }
  }
}

resource "random_password" "database" {
  length  = 32
  special = false
}

resource "random_password" "jwt" {
  length  = 64
  special = false
}

resource "kubernetes_secret_v1" "app" {
  metadata {
    name      = "myapp-secret"
    namespace = kubernetes_namespace_v1.app.metadata[0].name
  }

  data = {
    DATABASE__USERNAME       = "app_user"
    DATABASE__PASSWORD       = random_password.database.result
    SECURITY__JWT_SECRET_KEY = random_password.jwt.result
  }
}