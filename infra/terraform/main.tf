terraform {
  required_version = ">= 1.7"
  required_providers {
    google = { source = "hashicorp/google", version = "~> 6.10" }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

variable "project_id" { type = string }
variable "region"     { type = string, default = "us-central1" }

# --- APIs ---
resource "google_project_service" "apis" {
  for_each = toset([
    "aiplatform.googleapis.com",
    "discoveryengine.googleapis.com",
    "run.googleapis.com",
    "bigquery.googleapis.com",
    "storage.googleapis.com",
    "secretmanager.googleapis.com",
    "cloudkms.googleapis.com",
    "logging.googleapis.com",
    "cloudtrace.googleapis.com",
  ])
  service            = each.value
  disable_on_destroy = false
}

# --- KMS (CMEK) ---
resource "google_kms_key_ring" "kr" {
  name     = "retail-agent"
  location = var.region
}

resource "google_kms_crypto_key" "ck" {
  name            = "retail-agent-key"
  key_ring        = google_kms_key_ring.kr.id
  rotation_period = "7776000s"
}

# --- GCS staging ---
resource "google_storage_bucket" "rag_staging" {
  name                        = "${var.project_id}-rag-staging"
  location                    = var.region
  uniform_bucket_level_access = true
  force_destroy               = false
  encryption { default_kms_key_name = google_kms_crypto_key.ck.id }
}

resource "google_storage_bucket" "adk_staging" {
  name                        = "${var.project_id}-adk-staging"
  location                    = var.region
  uniform_bucket_level_access = true
  force_destroy               = false
}

# --- BigQuery ---
resource "google_bigquery_dataset" "retail" {
  dataset_id    = "retail"
  location      = var.region
  default_table_expiration_ms = null
  default_encryption_configuration { kms_key_name = google_kms_crypto_key.ck.id }
}

# --- Service Accounts (per-agent identity) ---
resource "google_service_account" "agent_runtime" {
  account_id   = "retail-agent-runtime"
  display_name = "Retail Agent Runtime"
}

resource "google_service_account" "tools_server" {
  account_id   = "retail-tools-server"
  display_name = "Retail Tools Server (Cloud Run)"
}

# Least-priv role bindings (BQ read, AI Platform user, RAG user)
resource "google_project_iam_member" "agent_aiplatform" {
  project = var.project_id
  role    = "roles/aiplatform.user"
  member  = "serviceAccount:${google_service_account.agent_runtime.email}"
}

resource "google_project_iam_member" "agent_bq_data_viewer" {
  project = var.project_id
  role    = "roles/bigquery.dataViewer"
  member  = "serviceAccount:${google_service_account.agent_runtime.email}"
}

# NOTE: Vertex RAG Corpus + Vector Index Endpoint creation is currently done
# via the Python SDK / gcloud (see ingestion/catalog_to_vector.py and
# scripts/bootstrap_rag.sh) since first-class TF resources are GA-pending.

output "agent_runtime_sa" { value = google_service_account.agent_runtime.email }
output "tools_server_sa"  { value = google_service_account.tools_server.email }
output "rag_staging_bucket" { value = google_storage_bucket.rag_staging.name }
