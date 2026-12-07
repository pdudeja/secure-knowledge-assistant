from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    ska_api_key_hr: str = "hr_key"
    ska_api_key_finance: str = "finance_key"
    ska_api_key_general: str = "general_key"
    ska_revoked_keys: str = "revoked_key"

    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"

    ska_data_dir: Path = Path("./data")
    ska_corpus_dir: Path = Path("./data/sample_docs")
    ska_chroma_dir: Path = Path("./data/chroma")
    ska_audit_log: Path = Path("./data/audit.log")
    ska_host: str = "0.0.0.0"
    ska_port: int = 8000

    handbook_chunk_level: str = "subsection"  # subsection | chapter (Part G experiment)

    def key_to_team(self) -> dict[str, str]:
        return {
            self.ska_api_key_hr: "hr",
            self.ska_api_key_finance: "finance",
            self.ska_api_key_general: "general",
        }

    def revoked_key_set(self) -> set[str]:
        keys = {k.strip() for k in self.ska_revoked_keys.split(",") if k.strip()}
        return keys


settings = Settings()