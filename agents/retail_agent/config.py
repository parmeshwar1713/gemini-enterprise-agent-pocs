from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    google_cloud_project: str = ""
    google_cloud_location: str = "us-central1"

    orchestrator_model: str = "gemini-2.5-pro"
    worker_model: str = "gemini-2.5-flash"
    embedding_model: str = "text-embedding-004"

    retrieval_backend: str = "local"
    local_vector_index_dir: str = "build/vector_index"
    vector_index_endpoint: str = ""
    vector_deployed_index_id: str = "catalog_v1"

    bq_dataset: str = "retail"
    bq_orders_table: str = "orders"
    bq_catalog_table: str = "products"

    tools_server_url: str = "http://localhost:8080"
    agent_engine_id: str = ""


settings = Settings()
