import unittest

from tools import freeze_core


class CoreFrozen(unittest.TestCase):
    def test_core_matches_manifest_and_pin(self):
        self.assertEqual(freeze_core.problems(), [])


if __name__ == "__main__":
    unittest.main()
