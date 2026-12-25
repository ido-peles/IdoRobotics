import time
import board
import analogio
import microcontroller
import neopixel

#consts
colors = [
        (255, 0, 0),  # Red
        (0, 255, 0),  # Green
        (0, 0, 255),  # Blue
        (0, 0, 0)     # Off
    ]

def printPins():
    pins = [pin for pin in dir(board)]
    print("Available Pins:", pins)
# הגדרת הפין האנלוגי (לדוגמה GPIO 1 או GPIO 2 השייכים ל-ADC1)
# ניתן להשתמש ב-board.IO1 או ישירות דרך microcontroller.pin.GPIO1
piezo_pin = analogio.AnalogIn(microcontroller.pin.GPIO1)
pixel = neopixel.NeoPixel(board.NEOPIXEL, 1, brightness=0.2) # board rgb led
# כוונן את הסף לפי רגישות החיישן ועוצמת המכה הרצויה
TRIGGER_THRESHOLD = 40000

def blink_rgb():
    for color in colors:
        print("Blink color", color)
        pixel.fill(color)
        time.sleep(0.5)

def blink(count):
    for i in range(count):
        print("Blink", i + 1)
        pixel.fill((255, 0, 0))
        time.sleep(0.5)
        pixel.fill((0, 0, 0))
        time.sleep(0.5)

def read_piezo_peak(samples=50):
    """
    דוגם מספר קריאות מהירות רצופות כדי לתפוס את שיא הפולס (Peak) של המכה
    """
    max_val = 0
    for _ in range(samples):
        val = piezo_pin.value
        if val > max_val:
            max_val = val
    return max_val

print("Piezo Sensor Ready. Tap the sensor!")

def read_piezo():
    raw_value = piezo_pin.value

    # אם הקריאה עברה את סף הרעש, נתפוס את שיא המכה
    if raw_value > TRIGGER_THRESHOLD:
        peak_value = read_piezo_peak()

        # המרת המתח לערך שנע בין 0 ל-3.3V
        voltage = (peak_value * piezo_pin.reference_voltage) / 65535

        # מיפוי לערך עוצמה תקני של MIDI Velocity (מ-1 עד 127)
        velocity = int((peak_value / 65535) * 127)
        velocity = max(1, min(127, velocity))  # הגבלה לטווח התקני

        print(f"Hit detected! Peak Raw: {peak_value} | Voltage: {voltage:.2f}V | Velocity: {velocity}")
        return 1
        # השהיית Cooldown קצרה כדי למנוע טריגרים כפולים (Double-triggering) מאותה מכה
        time.sleep(0.08)

    time.sleep(0.001)  # דגימה מהירה במנוחה
    return 0


# LCD
import busio

# Use GPIO 9 (SCL) and GPIO 8 (SDA) to match the wiring above
# (You can also use board.SCL and board.SDA if your board defines them)
#i2c = busio.I2C(board.IO9, board.IO8)
i2c = busio.I2C(microcontroller.pin.GPIO9, microcontroller.pin.GPIO8)

LCD_ADDR = 0x27  # Change to 0x3F if your screen doesn't respond
BACKLIGHT = 0x08
ENABLE = 0x04

def lcd_write_byte(data):
    i2c.writeto(LCD_ADDR, bytes([data | BACKLIGHT]))

def lcd_strobe(data):
    lcd_write_byte(data | ENABLE)
    time.sleep(0.0005)
    lcd_write_byte(data & ~ENABLE)
    time.sleep(0.0001)

def lcd_send(value, mode=0):
    # mode = 0 for command, 1 for character data
    high = mode | (value & 0xF0)
    low = mode | ((value << 4) & 0xF0)
    lcd_strobe(high)
    lcd_strobe(low)

def lcd_init():
    time.sleep(0.05)
    # Initialize in 4-bit mode
    for cmd in (0x30, 0x30, 0x30, 0x20):
        lcd_strobe(cmd)
        time.sleep(0.005)
    lcd_send(0x28)  # 4-bit, 2 lines, 5x8 font
    lcd_send(0x0C)  # Display ON, cursor OFF
    lcd_send(0x06)  # Move cursor right automatically
    lcd_send(0x01)  # Clear display
    time.sleep(0.002)

def lcd_print(text):
    for char in text:
        lcd_send(ord(char), mode=1)


def lcd_print_lock(text):
    print("lcd_print_lock " +  text)
    # Lock the I2C bus and print "Hello"
    while not i2c.try_lock():
        pass

    try:
        print("lcd init")
        lcd_init()
        lcd_print("Hello")
    finally:
        i2c.unlock()
    print("lcd_print_lock end")


import microcontroller
from lcd.lcd import LCD
from lcd.i2c_pcf8574_interface import I2CPCF8574Interface

i2c = busio.I2C(microcontroller.pin.GPIO9, microcontroller.pin.GPIO8)
lcd = LCD(I2CPCF8574Interface(i2c, 0x27), num_rows=2, num_cols=16)

def lcd_test():
    print("lcd test")
    lcd.print("Hello")


