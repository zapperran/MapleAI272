"""Rune (arrow puzzle) solving. Fully local: no internet, API key or .env needed."""

from src.detection import local_solver


class RuneSolver:
    """Reads the four rune arrows straight from a screenshot of the game."""

    def solve(self, frame):
        """
        :param frame:   The full game frame (BGR or BGRA numpy array).
        :return:        A list of four directions, e.g. ['left', 'up', 'up', 'right'],
                        or None if the arrows could not be found.
        """

        try:
            return local_solver.solve(frame)
        except Exception as e:
            print(f"[Rune solver] Failed to read arrows: {e}")
            return None
