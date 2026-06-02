from unittest.mock import patch, MagicMock
from package_watcher.hardware_controller import HardwareController


@patch("package_watcher.hardware_controller.serial.Serial")
def test_light_on_sends_correct_bytes(mock_serial_class):
    mock_ser = MagicMock()
    mock_serial_class.return_value = mock_ser
    hw = HardwareController(port="COM3", channel=1)
    hw.light_on()
    mock_ser.write.assert_called_once_with(b"\xa0\x01\x01\x01\xa3")


@patch("package_watcher.hardware_controller.serial.Serial")
def test_light_off_sends_correct_bytes(mock_serial_class):
    mock_ser = MagicMock()
    mock_serial_class.return_value = mock_ser
    hw = HardwareController(port="COM3", channel=1)
    hw.light_off()
    mock_ser.write.assert_called_once_with(b"\xa0\x01\x01\x00\xa2")


@patch("package_watcher.hardware_controller.serial.Serial")
def test_close_closes_serial(mock_serial_class):
    mock_ser = MagicMock()
    mock_serial_class.return_value = mock_ser
    hw = HardwareController(port="COM3", channel=1)
    hw.light_on()
    hw.close()
    mock_ser.close.assert_called_once()