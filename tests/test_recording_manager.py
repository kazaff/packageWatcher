import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock
from package_watcher.recording_manager import RecordingManager


@patch("package_watcher.recording_manager.subprocess.Popen")
def test_start_launches_ffmpeg(mock_popen):
    mock_process = MagicMock()
    mock_process.stdin = MagicMock()
    mock_process.poll.return_value = None
    mock_popen.return_value = mock_process
    with tempfile.TemporaryDirectory() as tmp:
        rec = RecordingManager("rtsp://localhost/stream", output_dir=tmp)
        rec.start("SF123")
        mock_popen.assert_called_once()
        args = mock_popen.call_args[0][0]
        assert "ffmpeg" in args[0]
        assert rec.is_recording is True


@patch("package_watcher.recording_manager.subprocess.Popen")
def test_stop_sends_q_to_stdin(mock_popen):
    mock_process = MagicMock()
    mock_process.stdin = MagicMock()
    mock_process.poll.return_value = None
    mock_popen.return_value = mock_process
    with tempfile.TemporaryDirectory() as tmp:
        rec = RecordingManager("rtsp://localhost/stream", output_dir=tmp)
        rec.start("SF123")
        rec.stop()
        mock_process.stdin.write.assert_any_call(b"q\n")
        mock_process.wait.assert_called()


@patch("package_watcher.recording_manager.subprocess.Popen")
def test_is_recording_returns_false_when_stopped(mock_popen):
    mock_process = MagicMock()
    mock_process.stdin = MagicMock()
    mock_process.poll.return_value = None
    mock_popen.return_value = mock_process
    with tempfile.TemporaryDirectory() as tmp:
        rec = RecordingManager("rtsp://localhost/stream", output_dir=tmp)
        rec.start("SF123")
        assert rec.is_recording is True
        rec.stop()
        assert rec.is_recording is False


def test_stop_without_start_raises():
    rec = RecordingManager("rtsp://localhost/stream")
    try:
        rec.stop()
        assert False, "Expected RuntimeError"
    except RuntimeError:
        pass