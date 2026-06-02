"""USB relay light control via pyserial."""
import logging
import serial

logger = logging.getLogger(__name__)


class HardwareController:
    def __init__(self, port: str, channel: int):
        self._port = port
        self._channel = channel
        self._serial: serial.Serial | None = None
        self._available: bool | None = None  # None = not tried yet

    def _ensure_connected(self) -> serial.Serial | None:
        if self._available is False:
            return None
        if self._serial is None or not self._serial.is_open:
            try:
                self._serial = serial.Serial(self._port, timeout=1)
                self._available = True
            except serial.SerialException as e:
                self._available = False
                logger.warning(
                    "Hardware relay not available on %s (channel %d): %s",
                    self._port, self._channel, e,
                )
                return None
        return self._serial

    def light_on(self) -> None:
        ser = self._ensure_connected()
        if ser is None:
            return
        ser.write(self._build_command(True))

    def light_off(self) -> None:
        ser = self._ensure_connected()
        if ser is None:
            return
        ser.write(self._build_command(False))

    def _build_command(self, on: bool) -> bytes:
        state = 0x01 if on else 0x00
        checksum = (0xA0 + 0x01 + self._channel + state) & 0xFF
        return bytes([0xA0, 0x01, self._channel, state, checksum])

    def close(self) -> None:
        if self._serial and self._serial.is_open:
            self._serial.close()
