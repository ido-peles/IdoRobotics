import time
import digitalio
import microcontroller


class Esp32S3_Button_KY040(object):
    _ROTATION_TRANSITIONS = {
        0b0001: 1,
        0b0111: 1,
        0b1110: 1,
        0b1000: 1,
        0b0010: -1,
        0b1011: -1,
        0b1101: -1,
        0b0100: -1,
    }

    def __init__(self, clk_pin=None, dt_pin=None, sw_pin=None,
                 button_debounce=0.03):
        if clk_pin is None:
            clk_pin = microcontroller.pin.GPIO4
        if dt_pin is None:
            dt_pin = microcontroller.pin.GPIO5
        if sw_pin is None:
            sw_pin = microcontroller.pin.GPIO6

        self.clk = self._make_input(clk_pin)
        self.dt = self._make_input(dt_pin)
        self.sw = self._make_input(sw_pin)
        self.button_debounce = button_debounce
        self.click_handler = None
        self.rotate_handler = None

        self._encoder_state = self._read_encoder_state()
        self._rotation_steps = 0
        self._button_raw = self.sw.value
        self._button_stable = self._button_raw
        self._button_changed_at = time.monotonic()

    @staticmethod
    def _make_input(pin):
        input_pin = digitalio.DigitalInOut(pin)
        input_pin.direction = digitalio.Direction.INPUT
        input_pin.pull = digitalio.Pull.UP
        return input_pin

    def on_click(self, handler):
        if not callable(handler):
            raise TypeError("Click handler must be callable")
        self.click_handler = handler

    def on_rotate(self, handler):
        if not callable(handler):
            raise TypeError("Rotation handler must be callable")
        self.rotate_handler = handler

    def _read_encoder_state(self):
        return (int(self.clk.value) << 1) | int(self.dt.value)

    def update(self):
        self._update_rotation()
        self._update_button()

    def _update_rotation(self):
        state = self._read_encoder_state()
        transition = (self._encoder_state << 2) | state
        self._encoder_state = state
        self._rotation_steps += self._ROTATION_TRANSITIONS.get(transition, 0)

        if self._rotation_steps >= 4:
            self._rotation_steps = 0
            if self.rotate_handler is not None:
                self.rotate_handler(1)
        elif self._rotation_steps <= -4:
            self._rotation_steps = 0
            if self.rotate_handler is not None:
                self.rotate_handler(-1)

    def _update_button(self):
        raw_state = self.sw.value
        now = time.monotonic()
        if raw_state != self._button_raw:
            self._button_raw = raw_state
            self._button_changed_at = now
            return

        if (raw_state != self._button_stable and
                now - self._button_changed_at >= self.button_debounce):
            self._button_stable = raw_state
            if not raw_state and self.click_handler is not None:
                self.click_handler()

    def deinit(self):
        self.clk.deinit()
        self.dt.deinit()
        self.sw.deinit()
