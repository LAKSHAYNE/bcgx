from dotenv import load_dotenv
import os

load_dotenv()

class Settings:
    DATABASE_URL: str = os.getenv("DATABASE_URL")

    # ClickHouse holds the analytics data (sales history). Two users: the loader writes,
    # prompt-generated SQL only ever runs as the read-only reader.
    CLICKHOUSE_HOST: str = os.getenv("CLICKHOUSE_HOST", "localhost")
    CLICKHOUSE_PORT: int = int(os.getenv("CLICKHOUSE_PORT", "8123"))
    CLICKHOUSE_DB: str = os.getenv("CLICKHOUSE_DB", "shelfprice")
    CLICKHOUSE_WRITER_USER: str = os.getenv("CLICKHOUSE_WRITER_USER", "shelfprice_writer")
    CLICKHOUSE_WRITER_PASSWORD: str = os.getenv("CLICKHOUSE_WRITER_PASSWORD", "")
    CLICKHOUSE_READER_USER: str = os.getenv("CLICKHOUSE_READER_USER", "shelfprice_reader")
    CLICKHOUSE_READER_PASSWORD: str = os.getenv("CLICKHOUSE_READER_PASSWORD", "")

    # Prompt -> dashboard. The Anthropic SDK reads ANTHROPIC_API_KEY itself.
    ANTHROPIC_MODEL: str = os.getenv("ANTHROPIC_MODEL", "claude-opus-5-5")

settings = Settings()
