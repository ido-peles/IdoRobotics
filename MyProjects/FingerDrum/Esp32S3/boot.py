import usb_hid
import usb_midi
import supervisor

# שינוי ה-PID מאלץ את Windows לזהות את הלוח מחדש כהתקן MIDI תקני
supervisor.set_usb_identification(
    manufacturer="Propellerhead",
    product="ESP32S3 MIDI",
    vid=0x239A,  # Adafruit VID
    pid=0x8124   # PID חדש כדי לאלץ רענון דרייבר ב-Windows
)

usb_hid.disable()
usb_midi.enable()