import pytest
from unittest.mock import patch, MagicMock
import numpy as np

from services.quality_service import QualityService

def test_analyze_quality():
    # Mock cv2 methods so we don't need real images on disk
    mock_img = np.zeros((100, 100, 3), dtype=np.uint8)
    
    with patch("cv2.imread", return_value=mock_img), \
         patch("cv2.cvtColor", return_value=np.zeros((100, 100), dtype=np.uint8)), \
         patch("cv2.Laplacian") as mock_laplacian:
         
        # Mock Laplacian return value having variance
        mock_var = MagicMock()
        mock_var.var.return_value = 150.0
        mock_laplacian.return_value = mock_var
        
        blur_score, quality_score = QualityService.analyze_quality("dummy_path.jpg")
        
        assert blur_score == 150.0
        assert isinstance(quality_score, float)
        assert 0.0 <= quality_score <= 1.0
