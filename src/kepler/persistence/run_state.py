"""Per-run state manager."""

import json
from pathlib import Path
from typing import Optional

from kepler.models.state import RunState


class RunStateManager:
    """Manages per-run state.json files."""

    def __init__(self, run_dir: Path):
        """Initialize manager.

        Args:
            run_dir: Path to run directory.
        """
        self.run_dir = run_dir
        self.state_path = run_dir / "state.json"

    def load(self) -> Optional[RunState]:
        """Load state from disk.

        Returns:
            RunState or None if not found.
        """
        if not self.state_path.exists():
            return None

        data = json.loads(self.state_path.read_text())
        return RunState.model_validate(data)

    def save(self, state: RunState) -> None:
        """Save state to disk.

        Args:
            state: State to save.
        """
        self.state_path.write_text(
            json.dumps(state.model_dump(mode="json"), indent=2)
        )

    def create_initial(self, run_id: str) -> RunState:
        """Create and save initial state.

        Args:
            run_id: Run identifier.

        Returns:
            New RunState.
        """
        state = RunState(run_id=run_id)
        self.save(state)
        return state

    def exists(self) -> bool:
        """Check if state file exists.

        Returns:
            True if state file exists.
        """
        return self.state_path.exists()
