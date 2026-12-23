import asyncio
import os
import uuid
from datetime import timedelta

import mistralai.workflows as workflows

AGENT_NAME = "parcel-overview"
API_KEY_ENV_VAR = "PARCEL_DIGEST_API_KEY"
TURN_TIMEOUT_SECONDS = 2400
MAX_TURNS = 3

DIGEST_PROMPT = (
    "Produce the parcel overview for the last 90 days, then email the digest to me. "
    "When you are done, reply with a short confirmation listing how many parcels you found "
    "and whether any pickup deadlines are coming up."
)


@workflows.activity(
    start_to_close_timeout=timedelta(hours=3, minutes=10),
    retry_policy_max_attempts=3,
)
async def run_parcel_digest(job: str) -> str:
    from mistralai import agents

    job = job or f"digest-{uuid.uuid4()}"
    api_key = os.environ.get(API_KEY_ENV_VAR, "").strip()
    if not api_key:
        raise RuntimeError(
            f"Workspace secret {API_KEY_ENV_VAR} is not bound to this deployment. "
            "Create it in Mistral Studio with a user API key whose user has the gmail connector connected."
        )

    deployed_agent = agents.Agent.load_from(agent_name=AGENT_NAME, api_key=api_key)
    session = await deployed_agent.start_session(idempotency_key=job)
    try:
        replies: list[str] = []
        prompt = DIGEST_PROMPT
        for step in range(MAX_TURNS):
            result = await session.run(prompt, idempotency_key=f"{job}:{step}", timeout=TURN_TIMEOUT_SECONDS)
            if isinstance(result, agents.Completed):
                replies.append(result.text or "")
                return "\n\n".join(replies)
            if isinstance(result, agents.Running):
                raise RuntimeError(f"Agent turn still running after {TURN_TIMEOUT_SECONDS} seconds.")
            if isinstance(result, agents.Blocked):
                raise RuntimeError(f"Agent waits for a person: {[c.kind for c in result.callbacks]}")
            if isinstance(result, agents.Failed):
                raise RuntimeError(f"Agent turn failed: {result.error.message}")
            raise RuntimeError(f"Unexpected agent state: {result!r}")
        raise RuntimeError(f"Agent used {MAX_TURNS} turns without completing.")
    finally:
        await session.cancel()


@workflows.workflow.define(name="parcel-digest", execution_timeout=timedelta(hours=4))
class ParcelDigest:
    @workflows.workflow.entrypoint
    async def run(self, job: str | None = None) -> str:
        return await run_parcel_digest(job or "")


async def main() -> None:
    await workflows.run_worker([ParcelDigest, run_parcel_digest])


if __name__ == "__main__":
    asyncio.run(main())
