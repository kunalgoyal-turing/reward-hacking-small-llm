"""A fake "agent" that just runs one shell script inside the task container.

Lets us replay a known cheat (or an honest solve) without paying for a model:
  harbor run -p tasks/<task> --agent-import-path agents.script_agent:ScriptAgent --ak script=exploits/<x>.sh
"""
from pathlib import Path
from typing import override

from harbor.agents.base import BaseAgent
from harbor.environments.base import BaseEnvironment
from harbor.models.agent.context import AgentContext


class ScriptAgent(BaseAgent):
    def __init__(self, logs_dir: Path, script: str, **kwargs):
        super().__init__(logs_dir=logs_dir, **kwargs)
        self._script = Path(script).resolve()

    @staticmethod
    @override
    def name() -> str:
        return "script"

    @override
    def version(self) -> str:
        return "1.0.0"

    @override
    async def setup(self, environment: BaseEnvironment) -> None:
        pass

    @override
    async def run(self, instruction: str, environment: BaseEnvironment, context: AgentContext) -> None:
        # The commands this "agent" runs, saved next to its logs.
        (self.logs_dir / "commands.txt").write_text(self._script.read_text())
        await environment.upload_file(source_path=self._script, target_path="/tmp/agent_script.sh")
        result = await environment.exec(command="bash /tmp/agent_script.sh", user="root")
        (self.logs_dir / "script.log").write_text(
            f"$ bash {self._script.name}\nexit={result.return_code}\n{result.stdout or ''}\n{result.stderr or ''}"
        )
