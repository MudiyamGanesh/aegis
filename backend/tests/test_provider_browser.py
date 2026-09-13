import pytest
import uuid
from app.domain.resource import Resource
from app.domain.state import DesiredState, CurrentState
from app.providers.browser import BrowserProvider, _normalize_url

def test_normalize_url():
    # Test identical matches (path casing is preserved, trailing slash removed)
    assert _normalize_url("https://github.com/MudiyamGanesh/") == "https://github.com/MudiyamGanesh"
    assert _normalize_url("https://github.com/MudiyamGanesh") == "https://github.com/MudiyamGanesh"
    
    # Test casing
    assert _normalize_url("HTTP://GITHUB.COM/TEST") == "http://github.com/TEST"
    assert _normalize_url("HTTPS://example.com") == "https://example.com/"
    
    # Test default ports
    assert _normalize_url("http://example.com:80/") == "http://example.com/"
    assert _normalize_url("https://example.com:443/") == "https://example.com/"
    assert _normalize_url("https://example.com:8443/") == "https://example.com:8443/"
    
    # Test query params
    assert _normalize_url("https://example.com/?q=test") == "https://example.com/?q=test"

@pytest.fixture
def provider():
    return BrowserProvider()

@pytest.fixture
def valid_uuid():
    return str(uuid.uuid4())

@pytest.mark.asyncio
async def test_detect_runs_using_window_titles(provider, monkeypatch, valid_uuid):
    resource = Resource(
        id=valid_uuid,
        name="Test",
        resource_type="browser",
        provider_type="browser",
        desired_state=DesiredState.RUNNING,
        config={"url": "https://github.com/MudiyamGanesh/", "browser": "Google Chrome"}
    )
    
    def mock_get_window_titles():
        return [
            "MudiyamGanesh (Ganesh Mudiyam) - Google Chrome"
        ]
        
    monkeypatch.setattr("app.providers.browser._get_window_titles", mock_get_window_titles)
    
    state = await provider.detect(resource)
    assert state == CurrentState.RUNNING.value

@pytest.mark.asyncio
async def test_detect_wrong_url(provider, monkeypatch, valid_uuid):
    resource = Resource(
        id=valid_uuid,
        name="Test",
        resource_type="browser",
        provider_type="browser",
        desired_state=DesiredState.RUNNING,
        config={"url": "https://github.com/MudiyamGanesh/", "browser": "Microsoft Edge"}
    )
    
    def mock_get_window_titles():
        return [
            "Example Domain - Personal - Microsoft Edge"
        ]
        
    monkeypatch.setattr("app.providers.browser._get_window_titles", mock_get_window_titles)
    
    state = await provider.detect(resource)
    assert state == CurrentState.STOPPED.value

@pytest.mark.asyncio
async def test_detect_wrong_browser_identity(provider, monkeypatch, valid_uuid):
    resource = Resource(
        id=valid_uuid,
        name="Test",
        resource_type="browser",
        provider_type="browser",
        desired_state=DesiredState.RUNNING,
        config={"url": "https://example.com/", "browser": "Google Chrome"}
    )
    
    def mock_get_window_titles():
        return [
            "Example Domain - Microsoft Edge"
        ]
        
    monkeypatch.setattr("app.providers.browser._get_window_titles", mock_get_window_titles)
    
    state = await provider.detect(resource)
    # Should be STOPPED because the browser name didn't match the required identity
    assert state == CurrentState.STOPPED.value

@pytest.mark.asyncio
async def test_detect_no_matching_windows(provider, monkeypatch, valid_uuid):
    resource = Resource(
        id=valid_uuid,
        name="Test",
        resource_type="browser",
        provider_type="browser",
        desired_state=DesiredState.RUNNING,
        config={"url": "https://example.com/", "browser": "Google Chrome"}
    )
    
    def mock_get_window_titles():
        return []
        
    monkeypatch.setattr("app.providers.browser._get_window_titles", mock_get_window_titles)
    
    state = await provider.detect(resource)
    assert state == CurrentState.STOPPED.value

@pytest.mark.asyncio
async def test_detect_collision_rejection(provider, monkeypatch, valid_uuid):
    resource = Resource(
        id=valid_uuid,
        name="Test",
        resource_type="browser",
        provider_type="browser",
        desired_state=DesiredState.RUNNING,
        config={"url": "https://github.com/MudiyamGanesh/", "browser": "default"}
    )
    
    # Title has "mudiyamganesh" but it is followed by a slash, indicating a subpath like a repo
    def mock_get_window_titles():
        return [
            "MudiyamGanesh/aegis - GitHub - Google Chrome"
        ]
        
    monkeypatch.setattr("app.providers.browser._get_window_titles", mock_get_window_titles)
    
    state = await provider.detect(resource)
    # Must reject the repository page when the profile page is requested
    assert state == CurrentState.STOPPED.value

@pytest.mark.asyncio
async def test_detect_collision_acceptance(provider, monkeypatch, valid_uuid):
    resource = Resource(
        id=valid_uuid,
        name="Test",
        resource_type="browser",
        provider_type="browser",
        desired_state=DesiredState.RUNNING,
        config={"url": "https://github.com/MudiyamGanesh/aegis", "browser": "default"}
    )
    
    # Title is the repository page
    def mock_get_window_titles():
        return [
            "MudiyamGanesh/aegis - GitHub - Google Chrome"
        ]
        
    monkeypatch.setattr("app.providers.browser._get_window_titles", mock_get_window_titles)
    
    state = await provider.detect(resource)
    # Must accept the repository page when the repository page is explicitly requested
    assert state == CurrentState.RUNNING.value


@pytest.mark.asyncio
async def test_detect_default_browser_resolves(provider, monkeypatch, valid_uuid):
    # 1. default browser resolves to the configured/current Windows default.
    resource = Resource(
        id=valid_uuid, name="Test", resource_type="browser", provider_type="browser",
        desired_state=DesiredState.RUNNING,
        config={"url": "https://github.com/MudiyamGanesh/", "browser": "default"}
    )
    monkeypatch.setattr("app.providers.browser._get_default_browser", lambda: "microsoft edge")
    
    # 3. A matching URL in the resolved default browser DOES satisfy the resource.
    def mock_get_window_titles_edge():
        return ["MudiyamGanesh (Ganesh Mudiyam) - Personal - Microsoft Edge"]
    monkeypatch.setattr("app.providers.browser._get_window_titles", mock_get_window_titles_edge)
    
    assert await provider.detect(resource) == CurrentState.RUNNING.value

    # 2. A matching URL in the wrong browser does NOT satisfy the resource.
    def mock_get_window_titles_chrome():
        return ["MudiyamGanesh (Ganesh Mudiyam) - Google Chrome"]
    monkeypatch.setattr("app.providers.browser._get_window_titles", mock_get_window_titles_chrome)
    
    assert await provider.detect(resource) == CurrentState.STOPPED.value

@pytest.mark.asyncio
async def test_detect_different_browser_targets(provider, monkeypatch, valid_uuid):
    # 4. Same URL + different browser target are treated as different resource states.
    resource_edge = Resource(
        id=valid_uuid, name="Test", resource_type="browser", provider_type="browser",
        desired_state=DesiredState.RUNNING,
        config={"url": "https://github.com/MudiyamGanesh/", "browser": "microsoft edge"}
    )
    resource_default = Resource(
        id=str(uuid.uuid4()), name="Test 2", resource_type="browser", provider_type="browser",
        desired_state=DesiredState.RUNNING,
        config={"url": "https://github.com/MudiyamGanesh/", "browser": "default"}
    )
    
    monkeypatch.setattr("app.providers.browser._get_default_browser", lambda: "google chrome")
    
    # If Edge is open but Chrome is not...
    def mock_get_window_titles():
        return ["MudiyamGanesh (Ganesh Mudiyam) - Personal - Microsoft Edge"]
    monkeypatch.setattr("app.providers.browser._get_window_titles", mock_get_window_titles)
    
    assert await provider.detect(resource_edge) == CurrentState.RUNNING.value
    assert await provider.detect(resource_default) == CurrentState.STOPPED.value

@pytest.mark.asyncio
async def test_detect_explicit_browsers(provider, monkeypatch, valid_uuid):
    # 5. Explicit Chrome still matches Chrome only.
    # 6. Explicit Edge still matches Edge only.
    res_chrome = Resource(
        id=valid_uuid, name="Test", resource_type="browser", provider_type="browser",
        desired_state=DesiredState.RUNNING,
        config={"url": "https://github.com/MudiyamGanesh/", "browser": "google chrome"}
    )
    res_edge = Resource(
        id=str(uuid.uuid4()), name="Test2", resource_type="browser", provider_type="browser",
        desired_state=DesiredState.RUNNING,
        config={"url": "https://github.com/MudiyamGanesh/", "browser": "microsoft edge"}
    )
    
    # Only chrome open
    def mock_get_window_titles_chrome():
        return ["MudiyamGanesh (Ganesh Mudiyam) - Google Chrome"]
    monkeypatch.setattr("app.providers.browser._get_window_titles", mock_get_window_titles_chrome)
    
    assert await provider.detect(res_chrome) == CurrentState.RUNNING.value
    assert await provider.detect(res_edge) == CurrentState.STOPPED.value
    
    # Only edge open
    def mock_get_window_titles_edge():
        return ["MudiyamGanesh (Ganesh Mudiyam) - Microsoft Edge"]
    monkeypatch.setattr("app.providers.browser._get_window_titles", mock_get_window_titles_edge)
    
    assert await provider.detect(res_chrome) == CurrentState.STOPPED.value
    assert await provider.detect(res_edge) == CurrentState.RUNNING.value
