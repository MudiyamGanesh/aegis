import pytest
import uuid
from app.domain.resource import Resource
from app.domain.state import CurrentState, DesiredState
from app.state.detector import StateDetectionError
from app.state.verifier import ResourceVerifier, VerificationStatus, StateVerificationError


class MockDetector:
    def __init__(self):
        self.return_state = CurrentState.READY
        self.raise_error = False
        self.call_count = 0
        
    async def detect_state(self, resource: Resource) -> CurrentState:
        self.call_count += 1
        if self.raise_error:
            raise StateDetectionError("mock detection error")
        return self.return_state


@pytest.fixture
def mock_detector():
    return MockDetector()


@pytest.fixture
def verifier(mock_detector):
    return ResourceVerifier(detector=mock_detector)


@pytest.fixture
def resource():
    return Resource(
        id=uuid.uuid4(),
        name="test-resource",
        resource_type="dummy",
        provider_type="dummy",
        config={},
        desired_state=DesiredState.READY
    )


@pytest.mark.asyncio
async def test_verification_success_when_states_equal(verifier, mock_detector, resource):
    resource.desired_state = DesiredState.READY
    mock_detector.return_state = CurrentState.READY
    
    result = await verifier.verify(resource)
    
    assert mock_detector.call_count == 1
    assert result.status == VerificationStatus.VERIFIED
    assert result.is_verified
    assert result.current_state == CurrentState.READY
    assert result.desired_state == DesiredState.READY


@pytest.mark.asyncio
async def test_verification_success_when_present_satisfies_present(verifier, mock_detector, resource):
    resource.desired_state = DesiredState.PRESENT
    mock_detector.return_state = CurrentState.PRESENT
    
    result = await verifier.verify(resource)
    assert result.is_verified


@pytest.mark.asyncio
async def test_verification_success_when_active_states_satisfy_present(verifier, mock_detector, resource):
    resource.desired_state = DesiredState.PRESENT
    
    active_states = [CurrentState.READY, CurrentState.RUNNING, CurrentState.STOPPED]
    for state in active_states:
        mock_detector.return_state = state
        result = await verifier.verify(resource)
        assert result.is_verified, f"Expected {state} to satisfy DesiredState.PRESENT"


@pytest.mark.asyncio
async def test_verification_failure_when_states_differ(verifier, mock_detector, resource):
    resource.desired_state = DesiredState.RUNNING
    mock_detector.return_state = CurrentState.STOPPED
    
    result = await verifier.verify(resource)
    assert not result.is_verified
    assert result.status == VerificationStatus.VERIFICATION_FAILED
    assert result.current_state == CurrentState.STOPPED


@pytest.mark.asyncio
async def test_verification_failure_absent_to_present(verifier, mock_detector, resource):
    resource.desired_state = DesiredState.PRESENT
    mock_detector.return_state = CurrentState.ABSENT
    
    result = await verifier.verify(resource)
    assert not result.is_verified


@pytest.mark.asyncio
async def test_verification_failure_stopped_to_running(verifier, mock_detector, resource):
    resource.desired_state = DesiredState.RUNNING
    mock_detector.return_state = CurrentState.STOPPED
    
    result = await verifier.verify(resource)
    assert not result.is_verified


@pytest.mark.asyncio
async def test_verification_failure_unavailable_to_ready(verifier, mock_detector, resource):
    resource.desired_state = DesiredState.READY
    mock_detector.return_state = CurrentState.UNAVAILABLE
    
    result = await verifier.verify(resource)
    assert not result.is_verified


@pytest.mark.asyncio
async def test_verification_failure_transient_states(verifier, mock_detector, resource):
    # STARTING does not satisfy RUNNING yet
    resource.desired_state = DesiredState.RUNNING
    mock_detector.return_state = CurrentState.STARTING
    result = await verifier.verify(resource)
    assert not result.is_verified

    # STOPPING does not satisfy STOPPED yet
    resource.desired_state = DesiredState.STOPPED
    mock_detector.return_state = CurrentState.STOPPING
    result = await verifier.verify(resource)
    assert not result.is_verified


@pytest.mark.asyncio
async def test_state_detection_error_converts_to_verification_error(verifier, mock_detector, resource):
    mock_detector.raise_error = True
    
    with pytest.raises(StateVerificationError) as exc_info:
        await verifier.verify(resource)
        
    assert "Verification failed due to detection error" in str(exc_info.value)
    assert mock_detector.call_count == 1


@pytest.mark.asyncio
async def test_repeated_verification_produces_deterministic_results(verifier, mock_detector, resource):
    resource.desired_state = DesiredState.READY
    mock_detector.return_state = CurrentState.READY
    
    for _ in range(5):
        result = await verifier.verify(resource)
        assert result.is_verified
        
    assert mock_detector.call_count == 5
