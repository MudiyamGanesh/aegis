import sys

with open("tests/test_provider_browser.py", "r") as f:
    content = f.read()

new_tests = """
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
"""

if "test_detect_default_browser_resolves" not in content:
    with open("tests/test_provider_browser.py", "a") as f:
        f.write("\n" + new_tests)
