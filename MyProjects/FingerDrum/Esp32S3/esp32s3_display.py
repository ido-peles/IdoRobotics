import time
import busio
import microcontroller


class Esp32S3_Display(object):
    BACKLIGHT = 0x08
    ENABLE = 0x04

    def __init__(self, scl=None, sda=None, address=None, i2c=None):
        if i2c is None:
            if scl is None:
                scl = microcontroller.pin.GPIO9
            if sda is None:
                sda = microcontroller.pin.GPIO8
            i2c = busio.I2C(scl, sda)

        self.i2c = i2c
        self.address = address
        self.initialized = False
        self.backlight_on = True

    def _find_address(self):
        if self.address is not None:
            return

        addresses = self.i2c.scan()
        for address in addresses:
            if 0x20 <= address <= 0x27 or 0x38 <= address <= 0x3F:
                self.address = address
                print("LCD backpack found at", hex(address))
                return

        found = ", ".join(hex(address) for address in addresses) or "none"
        raise RuntimeError(
            "No I2C LCD backpack found on GPIO9 (SCL)/GPIO8 (SDA). "
            "Scanned addresses: " + found + ". Check wiring and power."
        )

    def _write_byte(self, data):
        backlight = self.BACKLIGHT if self.backlight_on else 0
        self.i2c.writeto(self.address, bytes([data | backlight]))

    def set_backlight(self, enabled):
        while not self.i2c.try_lock():
            time.sleep(0.001)

        try:
            self._find_address()
            self.backlight_on = bool(enabled)
            self._write_byte(0)
        finally:
            self.i2c.unlock()

    def _strobe(self, data):
        self._write_byte(data | self.ENABLE)
        time.sleep(0.0005)
        self._write_byte(data & ~self.ENABLE)
        time.sleep(0.0001)

    def _send(self, value, mode=0):
        self._strobe(mode | (value & 0xF0))
        self._strobe(mode | ((value << 4) & 0xF0))

    def _initialize(self):
        time.sleep(0.05)
        for command in (0x30, 0x30, 0x30, 0x20):
            self._strobe(command)
            time.sleep(0.005)
        self._send(0x28)  # 4-bit, 2-line mode
        self._send(0x0C)  # Display on, cursor off
        self._send(0x06)  # Advance cursor after each character
        self._send(0x01)  # Clear display
        time.sleep(0.002)
        self.initialized = True

    def print(self, text):
        lines = str(text).replace("\r", "").split("\n", 1)
        while not self.i2c.try_lock():
            time.sleep(0.001)

        try:
            self._find_address()
            if not self.initialized:
                self._initialize()
            else:
                self._send(0x01)  # Clear before replacing the current message
                time.sleep(0.002)

            for row, line in enumerate(lines[:2]):
                if row == 1:
                    self._send(0xC0)  # Start of the second LCD row
                for char in line[:16]:
                    self._send(ord(char), mode=1)
        finally:
            self.i2c.unlock()

    def deinit(self):
        self.i2c.deinit()
        self.initialized = False
