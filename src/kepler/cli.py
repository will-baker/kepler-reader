"""Command-line interface for Kepler."""

import sys


def main() -> None:
    """Main entry point for Kepler CLI."""
    from kepler.tui.app import KeplerApp

    app = KeplerApp()
    app.run()


if __name__ == "__main__":
    main()
