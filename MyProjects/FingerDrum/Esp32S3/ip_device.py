import time
import board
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
pixel = neopixel.NeoPixel(board.NEOPIXEL, 1, brightness=0.2) # board rgb led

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


