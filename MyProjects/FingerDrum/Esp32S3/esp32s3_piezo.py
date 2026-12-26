import time
import analogio
import microcontroller


class Esp32S3_Piezo(object):
    def __init__(self, sensor_number, pin=None, threshold=8000, samples=50,
                 cooldown=0.08):
        if pin is None:
            pin = microcontroller.pin.GPIO1

        self.sensor_number = sensor_number
        self.pin = analogio.AnalogIn(pin)
        self.threshold = threshold
        self.samples = samples
        self.baseline = self.pin.value
        self.cooldown = cooldown
        self.hit_handler = None
        self.armed = True
        self.last_hit_time = 0
        print("Piezo sensor", sensor_number, "ready")

    def register_drum_hit_handler(self, handler):
        if not callable(handler):
            raise TypeError("Drum-hit handler must be callable")
        self.hit_handler = handler

    def _read_minimum(self, initial_value):
        minimum = initial_value
        for _ in range(self.samples):
            value = self.pin.value
            if value < minimum:
                minimum = value
        return minimum

    def update(self):
        raw_value = self.pin.value
        rearm_threshold = self.baseline - (self.threshold * 0.5)

        if not self.armed:
            if raw_value >= rearm_threshold:
                self.armed = True
            return False

        amplitude = self.baseline - raw_value
        if amplitude < self.threshold:
            self.baseline += (raw_value - self.baseline) * 0.01
            time.sleep(0.001)
            return False

        now = time.monotonic()
        self.armed = False
        if now - self.last_hit_time < self.cooldown:
            return False

        minimum_value = self._read_minimum(raw_value)
        amplitude = max(0, self.baseline - minimum_value)
        voltage = (minimum_value * self.pin.reference_voltage) / 65535
        velocity = int((amplitude / max(1, self.baseline)) * 127)
        velocity = max(1, min(127, velocity))
        self.last_hit_time = now

        print("Drum hit sensor", self.sensor_number,
              "minimum", minimum_value, "drop", amplitude,
              "voltage", voltage, "velocity", velocity)
        if self.hit_handler is not None:
            self.hit_handler(self.sensor_number)
        return True

    def deinit(self):
        self.pin.deinit()
