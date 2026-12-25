import time
import analogio
import microcontroller


class Esp32S3_Piezo(object):
    def __init__(self, sensor_number, pin=None, threshold=40000, samples=50,
                 cooldown=0.08):
        if pin is None:
            pin = microcontroller.pin.GPIO1

        self.sensor_number = sensor_number
        self.pin = analogio.AnalogIn(pin)
        self.threshold = threshold
        self.samples = samples
        self.cooldown = cooldown
        self.hit_handler = None
        self.armed = True
        self.last_hit_time = 0
        print("Piezo sensor", sensor_number, "ready")

    def register_drum_hit_handler(self, handler):
        if not callable(handler):
            raise TypeError("Drum-hit handler must be callable")
        self.hit_handler = handler

    def _read_peak(self):
        peak = 0
        for _ in range(self.samples):
            value = self.pin.value
            if value > peak:
                peak = value
        return peak

    def update(self):
        raw_value = self.pin.value
        if raw_value < self.threshold:
            self.armed = True
            time.sleep(0.001)
            return False

        if not self.armed:
            return False

        now = time.monotonic()
        if now - self.last_hit_time < self.cooldown:
            return False

        self.armed = False
        peak_value = self._read_peak()
        voltage = (peak_value * self.pin.reference_voltage) / 65535
        velocity = int((peak_value / 65535) * 127)
        velocity = max(1, min(127, velocity))
        self.last_hit_time = now

        print("Drum hit sensor", self.sensor_number,
              "peak", peak_value, "voltage", voltage, "velocity", velocity)
        if self.hit_handler is not None:
            self.hit_handler(self.sensor_number)
        return True

    def deinit(self):
        self.pin.deinit()
