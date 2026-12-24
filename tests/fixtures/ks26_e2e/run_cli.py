"""Chạy CLI thật (`main.py`) trong một bản sao mã nguồn, với LLM, sinh ảnh và mạng bị thay.

    python run_cli.py <cau_hinh.json> <tham số của main.py...>

Thư mục làm việc phải là bản sao mã nguồn: output/, storage/ và dist/ đều nằm trong đó.
"""
import json
import os
import socket
import sys
from pathlib import Path

CONFIG = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
ROOT = Path.cwd()
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]


def _block_network() -> None:
    real_connect = socket.socket.connect
    real_pair = socket.socketpair
    inside_pair = []

    def connect(self, address, *args):
        if inside_pair:  # asyncio trên Windows dựng socketpair qua loopback
            return real_connect(self, address, *args)
        with open(CONFIG["log"], "a", encoding="utf-8") as f:  # kiểm thử đọc lại, kể cả khi pipeline nuốt ngoại lệ
            f.write(json.dumps({"agent": "NETWORK", "session": "", "lesson": "", "system": "", "user": repr(address)}) + "\n")
        raise ConnectionRefusedError(f"Kiểm thử đầu cuối chặn mạng: {address!r}")

    def socketpair(*args, **kwargs):
        inside_pair.append(1)
        try:
            return real_pair(*args, **kwargs)
        finally:
            inside_pair.pop()

    socket.socket.connect = connect
    socket.socket.connect_ex = connect
    socket.socketpair = socketpair


def _fake_environment() -> None:
    import dotenv

    dotenv.load_dotenv = lambda *args, **kwargs: False  # không đọc .env của bất kỳ thư mục cha nào
    for key in list(os.environ):
        if key.endswith(("_API_KEY", "_BASE_URL")) or key.startswith(("GEMINI_", "OPENAI_", "LLM_", "LANGFUSE_", "USE_REAL_", "SEMANTIC_", "SCOPE_AUDIT")):
            del os.environ[key]
    # Khóa giả: nhiều agent chỉ kiểm "có khóa hay không". Địa chỉ loopback khiến kho vector không gọi embedding.
    os.environ.update(GEMINI_API_KEY="khoa-gia", GEMINI_BASE_URL="http://127.0.0.1:9", SEMANTIC_CACHE_ENABLED="false",
                      SANDBOX_PROVIDER="local",  # docker có thể kéo image từ mạng
                      STORAGE_DIR=str(ROOT / "storage"))


def main() -> None:
    _block_network()
    _fake_environment()
    from fake_llm import FakeLLM

    fake = FakeLLM(CONFIG["answers"], CONFIG["log"], CONFIG.get("long_reading", False),
                   CONFIG.get("reject_quiz", False), CONFIG.get("raise_for", ""), CONFIG.get("kill_at", ""),
                   CONFIG.get("reject_reading", ""), CONFIG.get("empty_quiz", ""))
    import core.llm

    # Trước mọi import khác: các module lấy hàm bằng `from core.llm import call_llm`.
    core.llm.call_llm, core.llm.call_llm_with_images = fake.call_llm, fake.call_llm_with_images
    import agents.creators.common_utils as common_utils

    def generate_image(prompt, path):
        Path(path).write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 2000)
        return True

    common_utils.generate_image_api = generate_image
    sys.argv = ["main.py", *sys.argv[2:]]
    import main as cli

    cli.main()


if __name__ == "__main__":
    main()
