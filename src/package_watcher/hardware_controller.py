"""USB relay light control via pyserial."""
import serial


class HardwareController:
    def __init__(self, port: str, channel: int):
        self._port = port
        self._channel = channel
        self._serial: serial.Serial | None = None

    def _ensure_connected(self) -> serial.Serial:
        if self._serial is None or not self._serial.is_open:
            self._serial = serial.Serial(self._port, timeout=1)
        return self._serial

    def light_on(self) -> None:
        ser = self._ensure_connected()
        ser.write(self._build_command(True))

    def light_off(self) -> None:
        ser = self._ensure_connected()
        ser.write(self._build_command(False))

    def _build_command(self, on: bool) -> bytes:
        state = 0x01 if on else 0x00
        checksum = (0xA0 + 0x01 + self._channel + state) & 0xFF
        return bytes([0xA0, 0x01, self._channel, state, checksum])

    def close(self) -> None:
        if self._serial and self._serial.is_open:
            self._serial.close()