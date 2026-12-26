import time


class MenuManager(object):
    ROOT_ITEMS = ("Test", "Config", "Reset")
    TEST_ITEMS = ("Test Once", "Test Loop Start", "Test Loop End",
                  "Test Notes", "Go Back")

    def __init__(self, display, button, midi_manager, startup_seconds=5,
                 idle_seconds=5, message_seconds=2):
        self.display = display
        self.button = button
        self.midi_manager = midi_manager
        self.startup_seconds = startup_seconds
        self.idle_seconds = idle_seconds
        self.message_seconds = message_seconds

        now = time.monotonic()
        self.startup_deadline = now + startup_seconds
        self.last_activity = now
        self.return_deadline = None
        self.return_menu = None
        self.backlight_on = True
        self.menu_visible = False
        self.current_menu = "root"
        self.root_index = 0
        self.test_index = 0

        self.display.print("Drum Base - Idop")
        self.button.on_click(self._on_click)
        self.button.on_rotate(self._on_rotate)

    def update(self):
        now = time.monotonic()

        if self.startup_deadline is not None and now >= self.startup_deadline:
            self.startup_deadline = None
            self._turn_off()

        if self.return_deadline is not None and now >= self.return_deadline:
            self.return_deadline = None
            self.current_menu = self.return_menu
            self.return_menu = None
            self.menu_visible = True
            self.last_activity = now
            self._render_menu()

        if (self.backlight_on and self.menu_visible and
                now - self.last_activity >= self.idle_seconds):
            self._turn_off()

    def _wake_or_continue(self):
        now = time.monotonic()
        if not self.backlight_on:
            self.display.set_backlight(True)
            self.backlight_on = True
            self.menu_visible = True
            self.last_activity = now
            self._render_menu()
            return False

        if not self.menu_visible:
            self.startup_deadline = None
            self.menu_visible = True
            self.last_activity = now
            self._render_menu()
            return False

        self.last_activity = now
        return True

    def _on_rotate(self, direction):
        if not self._wake_or_continue():
            return

        if self.return_deadline is not None:
            self.return_deadline = None
            self.return_menu = None

        if self.current_menu == "root":
            self.root_index = (self.root_index + direction) % len(self.ROOT_ITEMS)
        else:
            self.test_index = (self.test_index + direction) % len(self.TEST_ITEMS)
        self._render_menu()

    def _on_click(self):
        if not self._wake_or_continue():
            return

        if self.return_deadline is not None:
            self.return_deadline = None
            self.return_menu = None
            self._render_menu()
            return

        if self.current_menu == "root":
            item = self.ROOT_ITEMS[self.root_index]
            if item == "Test":
                self.init_test()
            elif item == "Config":
                self.init_config()
            else:
                self.init_reset()
            return

        item = self.TEST_ITEMS[self.test_index]
        if item == "Go Back":
            self.current_menu = "root"
            self.root_index = 0
            self._render_menu()
        elif item == "Test Once":
            self.init_test_once()
        elif item == "Test Loop Start":
            self.init_test_loop_start()
        elif item == "Test Loop End":
            self.init_test_loop_end()
        else:
            self.init_test_notes()

    def _show_not_implemented(self, return_menu):
        self.display.print("Not implemented")
        self.return_menu = return_menu
        self.return_deadline = time.monotonic() + self.message_seconds

    def init_test(self):
        self.current_menu = "test"
        self.test_index = 0
        self._render_menu()

    def init_test_once(self):
        self.midi_manager.send_note_for_duration(60, 100)
        self.display.print("Test note sent")
        self.return_menu = "test"
        self.return_deadline = time.monotonic() + self.message_seconds

    def init_test_loop_start(self):
        self.midi_manager.drum_sample_01()
        self.display.print("Drum sample 01")
        self.return_menu = "test"
        self.return_deadline = time.monotonic() + self.message_seconds

    def init_test_loop_end(self):
        self._show_not_implemented("test")

    def init_test_notes(self):
        self._show_not_implemented("test")

    def init_config(self):
        self._show_not_implemented("root")

    def init_reset(self):
        self._show_not_implemented("root")

    def _render_menu(self):
        if self.current_menu == "root":
            items = self.ROOT_ITEMS
            selected = self.root_index
        else:
            items = self.TEST_ITEMS
            selected = self.test_index

        current_line = ">" + items[selected]
        next_line = items[(selected + 1) % len(items)]
        self.display.print(current_line[:16] + "\n" + next_line[:16])

    def _turn_off(self):
        if self.backlight_on:
            self.display.set_backlight(False)
            self.backlight_on = False
