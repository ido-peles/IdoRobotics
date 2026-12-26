import time
import digitalio
import microcontroller
import ip_device
from esp32s3_display import Esp32S3_Display
from esp32s3_piezo import Esp32S3_Piezo
from esp32s3_button_ky040 import Esp32S3_Button_KY040
from menu_manager import MenuManager
from midi_manager import MidiManager
print("Idop starting Esp32S3 code.py")

# הגדרת לחצן ה-BOOT המו
class TestMode:
    OFF = 0
    ON = 1
    SCAN = 2

    # All defined modes in cycling order
    _modes = (OFF, ON, SCAN)

    @classmethod
    def next(cls, current):
        idx = cls._modes.index(current)
        return cls._modes[(idx + 1) % len(cls._modes)]

mode = TestMode.OFF

# פנייה ישירה לחומרת ה-ESP32-S3 לפי מספר ה-GPIO (0 = BOOT button)
boot_pin = microcontroller.pin.GPIO0

btn_boot = digitalio.DigitalInOut(boot_pin)
btn_boot.direction = digitalio.Direction.INPUT
btn_boot.pull = digitalio.Pull.UP

# ip_device.blink(3)
ip_device.blink_rgb()

esp_lcd = Esp32S3_Display() 

piezo = Esp32S3_Piezo(sensor_number=2, pin = microcontroller.pin.GPIO2)
midi_manager = MidiManager(channel=0)
#midi_manager.scan_input_pin(microcontroller.pin.GPIO2, 30)

ky040 = Esp32S3_Button_KY040(
    clk_pin=microcontroller.pin.GPIO10,
    dt_pin=microcontroller.pin.GPIO11,
    sw_pin=microcontroller.pin.GPIO12
)
menu = MenuManager(esp_lcd, ky040, midi_manager)

def on_button_boot_clicked():
    global mode, last_button_boot_click

    mode = TestMode.next(mode)
    last_button_boot_click = time.monotonic()
    print("on_button_boot_clicked new mode=", mode)

piezo.register_drum_hit_handler(midi_manager.on_drum_hit)

last_button_boot_state = btn_boot.value
last_button_boot_click = 0

while True:
    ky040.update()
    current_button_boot_state = btn_boot.value
    now = time.monotonic()
    if (last_button_boot_state and not current_button_boot_state and
            now - last_button_boot_click >= 0.3):
        on_button_boot_clicked()
    last_button_boot_state = current_button_boot_state

    midi_manager.update(test_mode=(mode == TestMode.ON))
    piezo.update()
    menu.update()

    time.sleep(0.001)


