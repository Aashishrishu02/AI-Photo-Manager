import pytest
from unittest.mock import mock_open, patch
from PIL import Image
import io

from core.ai.hashing import compute_sha256, compute_phash_from_image, hamming_distance

def test_compute_sha256():
    file_data = b"test photo data bytes"
    mock_file = mock_open(read_data=file_data)
    
    with patch("builtins.open", mock_file):
        sha = compute_sha256("dummy_path.jpg")
        # SHA256 of "test photo data bytes" is known
        assert isinstance(sha, str)
        assert len(sha) == 64

def test_compute_phash():
    # Create a simple synthetic image in memory
    img = Image.new("RGB", (100, 100), color="blue")
    ph = compute_phash_from_image(img)
    
    assert isinstance(ph, str)
    assert len(ph) > 0

def test_hamming_distance():
    # Test identical hashes
    h1 = "1f1f1f1f1f1f1f1f"
    h2 = "1f1f1f1f1f1f1f1f"
    assert hamming_distance(h1, h2) == 0
    
    # Test completely different hashes
    h3 = "ffffffffffffffff"
    assert hamming_distance(h1, h3) > 0
    
    # Test empty hashes handling
    assert hamming_distance("", h1) == 999
