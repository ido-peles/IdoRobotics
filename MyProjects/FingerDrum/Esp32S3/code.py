import time
import digitalio
import microcontroller
import usb_midi
import adafruit_midi
from adafruit_midi.note_on import NoteOn
from adafruit_midi.note_off import NoteOff
from adafruit_midi.control_change import ControlChange
from adafruit_midi.system_exclusive import SystemExclusive

import ip_device
from esp32s3_display import Esp32S3_Display
from esp32s3_piezo import Esp32S3_Piezo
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

display = Esp32S3_Display()
display.print("Hello 1\nLine2")

piezo = Esp32S3_Piezo(sensor_number=1)

def on_button_boot_clicked():
    global mode

    mode = mode = TestMode.next(mode)
    print("on_button_boot_clicked new mode=",mode)
    time.sleep(0.3)

MIDI_CHANNEL = 0

midi = adafruit_midi.MIDI(
    midi_in=usb_midi.ports[0],
    in_channel=MIDI_CHANNEL,
    midi_out=usb_midi.ports[1],
    out_channel=MIDI_CHANNEL
)

def on_drum_hit(sensor_number):
    print("Drum hit callback received sensor", sensor_number)
    midi_note = 59 + sensor_number
    midi.send(NoteOn(midi_note, 100))
    time.sleep(0.1)
    midi.send(NoteOff(midi_note, 0))

piezo.register_drum_hit_handler(on_drum_hit)

# מענה ל-Universal Device Inquiry כדי ש-Reason תזהה את המקלדת בסריקה
IDENTITY_REPLY = SystemExclusive(
    [0x7E, 0x00, 0x06, 0x02],
    [0x00, 0x01, 0x05, 0x00, 0x00, 0x00, 0x01, 0x00, 0x01, 0x00]
)

print("MIDI Ready - Listening for Reason 5.0...")

last_ping = time.monotonic()
last_button_boot_state = btn_boot.value

while True:
    current_button_boot_state = btn_boot.value
    if last_button_boot_state and not current_button_boot_state:
        on_button_boot_clicked()
    # קליטת הודעות מ-Reason (בדיקת זיהוי)
    msg = midi.receive()
    if isinstance(msg, SystemExclusive):
        # אם Reason שלחה בקשת זיהוי (0x7E ... 0x06 0x01)
        if len(msg.data) >= 2 and msg.data[0] == 0x06 and msg.data[1] == 0x01:
            midi.send(IDENTITY_REPLY)
            print("Replied to Reason Auto-Detect Inquiry!")

    if mode == TestMode.ON:
        # שליחת פקודת תו לבדיקה פעם ב-2 שניות (כדי שפונקציית ה-Find של Reason תתפוס אותו מיד)
        # ניתן למחוק את הבלוק הזה לאחר ש-Reason זיהתה ושמרה את ההתקן!
        if time.monotonic() - last_ping > 2.0:
            midi.send(NoteOn(60, 100))
            time.sleep(0.1)
            midi.send(NoteOff(60, 0))
            last_ping = time.monotonic()
            print("Sent test note C4")

    piezo.update()

    time.sleep(0.005)


