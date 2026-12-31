"""Unit tests for Cloudinary upload service."""

import pytest
from unittest.mock import patch
from pathlib import Path
from utils.storage.cloudinary_service import (
    is_cloudinary_configured,
    upload_audio_to_cloudinary,
)


# Checks that the Cloudinary config check returns a True or False value
def test_is_cloudinary_configured():
    # In test environment, if env variables aren't set, returns False
    res = is_cloudinary_configured()
    assert isinstance(res, bool)


# Checks that uploading a file returns the Cloudinary URL and keeps the local file
@patch("utils.storage.cloudinary_service.is_cloudinary_configured")
@patch("cloudinary.uploader.upload")
def test_upload_audio_to_cloudinary(mock_upload, mock_is_conf, tmp_path):
    mock_is_conf.return_value = True
    mock_upload.return_value = {
        "secure_url": "https://res.cloudinary.com/demo/video/upload/sample_podcast.mp3"
    }

    dummy_file = tmp_path / "sample.mp3"
    dummy_file.write_bytes(b"mock audio bytes")

    url = upload_audio_to_cloudinary(dummy_file, cleanup_local=False)
    assert url == "https://res.cloudinary.com/demo/video/upload/sample_podcast.mp3"
    assert dummy_file.exists()
