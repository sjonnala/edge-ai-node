import asyncio
from unittest.mock import AsyncMock, patch

import pytest
from core.bus import bus
from core.events import AudioEvent, BoundingBox, VisionEvent
from core.hardware import get_speaker
from phase_3_orchestration.agent_framework.langgraph_agent import build_agent
from phase_3_orchestration.main_orchestrator import _audio_to_agent, _vision_to_agent
from core.events import LLMResponse

@pytest.fixture
def mock_llm():
    # Mock query_model to avoid real LLM calls
    with patch("phase_3_orchestration.agent_framework.langgraph_agent.query_model") as mock:
        # Return a fake LLMResponse
        mock.return_value = LLMResponse(
            request_id="test",
            model="test-model",
            text="I see a person. Hello person!",
            eval_count=10,
            eval_duration_ns=1000,
            total_duration_ns=2000
        )
        yield mock

@pytest.mark.asyncio
async def test_end_to_end_pipeline_events(mock_llm):
    """Integration test that proves events flow from Vision/Audio -> Bus -> Agent -> Speaker."""
    
    # 1. Build the agent
    agent = build_agent()
    
    # 2. Start the subscriber tasks in the background
    vision_task = asyncio.create_task(_vision_to_agent(agent))
    audio_task = asyncio.create_task(_audio_to_agent(agent))

    try:
        # 3. Patch jabra.speak so we can assert it was called
        with patch("phase_3_orchestration.agent_framework.langgraph_agent.speak", new_callable=AsyncMock) as mock_speak:
            # Yield to the event loop to let tasks start and subscribe
            await asyncio.sleep(0.1)

            # 4. Inject a Vision Event (TriggerFilter should allow it since 'person' is interesting)
            vision_event = VisionEvent(
                source="mock_camera",
                detections=[BoundingBox(x1=0, y1=0, x2=10, y2=10, label="person", confidence=0.9)]
            )
            await bus.publish(vision_event)
            
            # 5. Inject an Audio Event
            audio_event = AudioEvent(
                transcript="What do you see?",
                confidence=0.9,
                duration_seconds=1.0
            )
            await bus.publish(audio_event)

            # 6. Yield to the event loop so the tasks can process the events.
            await asyncio.sleep(0.5)
            
            # 7. Assert that the agent processed these events and called speak
            mock_speak.assert_called()
        
    finally:
        vision_task.cancel()
        audio_task.cancel()
        
        # Give tasks time to cancel
        await asyncio.sleep(0.1)
