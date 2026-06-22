import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    AWS_REGION = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
    MODEL_ID = os.getenv("BEDROCK_MODEL_ID",
                         "anthropic.claude-3-5-sonnet-20240620-v1:0")
    TEMPERATURE = 0.1          # low = deterministic, reduces ambiguity
    MAX_TOKENS = 8192
    CHUNK_SIZE = 6000
    CHUNK_OVERLAP = 400

    # Gate: only generate stories if completeness >= threshold
    COMPLETENESS_THRESHOLD = 0.75

settings = Settings()