import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.getenv('AGENT_DATA_DIR', ROOT_DIR / 'data'))
LOCAL_DIR = DATA_DIR / 'local'

PROVIDER = os.getenv('AGENT_PROVIDER', 'openai')
MODEL = os.getenv('AGENT_MODEL', '')
CHECKPOINT_DB = LOCAL_DIR / 'checkpoints.sqlite'

SYSTEM_PROMPT = (
    'You are a helpful assistant with access to tools. '
    'Use the calculator for any arithmetic, summarize_readings to answer '
    'questions about the sensor readings dataset and save_note only when '
    'the user asks you to store something. Answer concisely.')
