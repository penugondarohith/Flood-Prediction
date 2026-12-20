from pathlib import Path

from src.data_collection.download_utils import download_file, sha256_file


def test_missing_url_is_reported(tmp_path):
    destination = tmp_path / "missing.bin"
    result = download_file("", destination)
    assert result["status"] == "FAILED"
    assert not destination.exists()


def test_duplicate_prevention(tmp_path):
    destination = tmp_path / "existing.bin"
    destination.write_bytes(b"existing")
    before = destination.stat().st_size
    result = download_file("https://example.com/would-not-be-used", destination)
    assert result["status"] == "DUPLICATE"
    assert destination.stat().st_size == before
    assert result["sha256"] == sha256_file(destination)
