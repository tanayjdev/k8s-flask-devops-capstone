# KV version 2 stores values under secret/data/<path>. Read-only, one application prefix.
path "secret/data/flask-app/*" {
  capabilities = ["read"]
}
