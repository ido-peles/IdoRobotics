import time
import analogio
import usb_midi
import adafruit_midi
from adafruit_midi.note_on import NoteOn
from adafruit_midi.note_off import NoteOff
from adafruit_midi.system_exclusive import SystemExclusive


class MidiManager(object):
    def __init__(self, channel=0, test_note_interval=2.0,
                 note_duration=0.1):
        self.midi = adafruit_midi.MIDI(
            midi_in=usb_midi.ports[0],
            in_channel=channel,
            midi_out=usb_midi.ports[1],
            out_channel=channel
        )
        self.drum_midi = adafruit_midi.MIDI(
            midi_out=usb_midi.ports[1],
            out_channel=9
        )
        self.test_note_interval = test_note_interval
        self.note_duration = note_duration
        self.pending_note_offs = []
        self.drum_sample_start = None
        self.drum_sample_step = 0
        self.last_test_note = time.monotonic()
        self.identity_reply = SystemExclusive(
            [0x7E, 0x00, 0x06, 0x02],
            [0x00, 0x01, 0x05, 0x00, 0x00, 0x00, 0x01, 0x00, 0x01, 0x00]
        )
        print("MIDI Ready - Listening for Reason 5.0...")

    def scan_input_pin(self, pin, timeout):
        """Print a pin's analog input value every 0.1 seconds for timeout seconds."""
        input_pin = analogio.AnalogIn(pin)
        try:
            deadline = time.monotonic() + timeout
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                print(input_pin.value)
                time.sleep(min(0.1, remaining))
        finally:
            input_pin.deinit()

    def send_note_for_duration(self, note, velocity, duration=None):
        if duration is None:
            duration = self.note_duration
        self.midi.send(NoteOn(note, velocity))
        self.pending_note_offs.append(
            (self.midi, note, time.monotonic() + duration)
        )

    def on_drum_hit(self, sensor_number):
        print("Drum hit callback received sensor", sensor_number)
        midi_note = 59 + sensor_number
        self.send_note_for_duration(midi_note, 100)

    def drum_sample_01(self):
        """Start a nonblocking 10-second, 120 BPM drum groove."""
        self.drum_sample_start = time.monotonic()
        self.drum_sample_step = 0
        print("Drum sample 01 started")

    def _play_drum_note(self, note, velocity=100):
        self.drum_midi.send(NoteOn(note, velocity))
        self.pending_note_offs.append(
            (self.drum_midi, note, time.monotonic() + 0.06)
        )

    def _update_drum_sample(self, now):
        if self.drum_sample_start is None:
            return

        elapsed = now - self.drum_sample_start
        if elapsed >= 10.0:
            self.drum_sample_start = None
            print("Drum sample 01 complete")
            return

        due_step = int(elapsed / 0.25)
        if due_step < self.drum_sample_step:
            return

        self.drum_sample_step = due_step + 1
        beat_in_bar = due_step % 8
        if beat_in_bar in (0, 4):
            self._play_drum_note(36, 110)
        if beat_in_bar in (2, 6):
            self._play_drum_note(38, 100)
        if due_step % 2 == 0:
            self._play_drum_note(42, 70)

    def _process_pending_note_offs(self, now):
        remaining = []
        for output, note, deadline in self.pending_note_offs:
            if now >= deadline:
                output.send(NoteOff(note, 0))
            else:
                remaining.append((output, note, deadline))
        self.pending_note_offs[:] = remaining

    def _process_incoming_messages(self):
        message = self.midi.receive()
        if isinstance(message, SystemExclusive):
            if (len(message.data) >= 2 and message.data[0] == 0x06 and
                    message.data[1] == 0x01):
                self.midi.send(self.identity_reply)
                print("Replied to Reason Auto-Detect Inquiry!")

    def update(self, test_mode=False):
        now = time.monotonic()
        self._process_incoming_messages()

        if test_mode and now - self.last_test_note > self.test_note_interval:
            self.send_note_for_duration(60, 100)
            self.last_test_note = now
            print("Sent test note C4")

        self._update_drum_sample(now)
        self._process_pending_note_offs(now)
