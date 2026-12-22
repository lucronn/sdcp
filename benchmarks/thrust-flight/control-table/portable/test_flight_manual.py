import unittest


class FlightControlTableTests(unittest.TestCase):
    goal = "fly the aircraft through the gaps."
    table = "| input | action |\n| --- | --- |\n| `space` / `w` | thrust upward (hold) |\n| space or tap | start / restart |"

    def bindings(self, text=None, goal=None):
        from thrust_flight import flight_key_table
        return flight_key_table(self.table if text is None else text, self.goal if goal is None else goal)

    def test_uses_the_first_documented_keyboard_alternative(self):
        from thrust_flight import FlightKeys
        self.assertEqual(self.bindings(), FlightKeys("Space", "Space", "Space"))
        reverse = "Action | Keys\n:--- | ---:\nHold to climb | Up arrow / W\nStart | Enter\nRetry | Space"
        self.assertEqual(self.bindings(reverse), FlightKeys("ArrowUp", "Enter", "Space"))

    def test_ignores_pointer_inputs_and_preserves_unrelated_keys(self):
        from thrust_flight import FlightKeys
        self.assertEqual(self.bindings(self.table + "\n| click | thrust (mobile) |\n| p | pause |"),
                         FlightKeys("Space", "Space", "Space"))
        self.assertIsNone(self.bindings("Input | Action\nclick / tap | climb (hold)"))
        self.assertEqual(self.bindings("Keys|Action\nW|Rise (hold)"), FlightKeys("w", None, None))

    def test_nonflight_or_negated_objectives_do_not_activate_the_table(self):
        for goal in ("match two birds in the gaps", "do not fly through the gates"):
            with self.subTest(goal=goal):
                self.assertIsNone(self.bindings(goal=goal))

    def test_rejects_conflicting_or_simultaneous_bindings(self):
        for text in (self.table+"\n| x | hold to climb |", self.table+"\n| w | pause |",
                     self.table.replace("`space` / `w`", "Space + W"),
                     self.table.replace("thrust upward (hold)", "do not hold to climb"),
                     self.table.replace("input | action", "score | position"),
                     self.table+"\nunrelated prose forbids pressing space"):
            with self.subTest(text=text):
                self.assertIsNone(self.bindings(text))

    def test_reconfiguring_from_table_to_prose_refreshes_all_controls(self):
        from agent import UnfamiliarGame
        game = UnfamiliarGame()
        game.configure(self.table, self.goal)
        self.assertEqual((game.thrust.key, game.opening, game.flight_retry), ("Space", ("press_key", "Space"), "Space"))
        game.configure("press enter to start. hold w to climb. release w to fall.", self.goal)
        self.assertEqual((game.thrust.key, game.opening, game.flight_retry), ("w", ("press_key", "Enter"), None))


    def test_player_paragraph_and_section_heading(self):
        from thrust_flight import FlightKeys
        text = "3. Press `Space` or tap the screen to start.\n\nThat's it.\n---\n## Controls\n" + self.table
        self.assertEqual(self.bindings(text), FlightKeys("Space","Space","Space"))

    def test_device_column_can_separate_the_same_action(self):
        from thrust_flight import FlightKeys
        text = ("Action | Device | Binding\n---|---|---\nStart | Controller | A\n"
                "Hold to climb | Controller | B\nHold to climb | Keyboard | ↑ / W\n"
                "Start / retry | Keyboard | Space\nThrust | Touch | Tap")
        self.assertEqual(self.bindings(text), FlightKeys("ArrowUp","Space","Space"))
        self.assertIsNone(self.bindings(text.replace("Keyboard | ↑ / W","Pointer | click")))
        self.assertIsNone(self.bindings(text.replace("Keyboard | ↑ / W","Unknown | W")))

    def test_explicit_prose_conflict_or_a_second_table_does_not_drive(self):
        from agent import UnfamiliarGame
        for note in ("Press Enter to start.", "Avoid holding Space.", "Hold w to climb. Release w to fall."):
            with self.subTest(note=note):
                game = UnfamiliarGame()
                game.configure(self.table+"\n"+note.lower(),self.goal)
                self.assertIsNone(game.thrust)
                self.assertIsNone(game.opening)
        self.assertIsNone(self.bindings(self.table+"\n\n"+self.table))

    def test_table_width_and_duplicate_headers(self):
        self.assertIsNone(self.bindings("Action | Keys | Key\nHold to climb | W | Space"))
        self.assertIsNone(self.bindings(self.table+"\n| p | pause | controller |"))
