import pytest
from nexelpy.mediator.registerations.run_decorator import RunRegistry, Run


@pytest.fixture(autouse=True)
def clear_registry():
    """Clear the registry before and after each test."""
    RunRegistry().clear()
    yield
    RunRegistry().clear()


def test_run_register_before():
    @Run("before")
    def dummy_func():
        pass

    registry = RunRegistry()
    assert len(registry.get_before()) == 1
    assert len(registry.get_after()) == 0
    assert registry.get_before()[0].__name__ == "dummy_func"


def test_run_register_after():
    @Run("after")
    def dummy_func():
        pass

    registry = RunRegistry()
    assert len(registry.get_before()) == 0
    assert len(registry.get_after()) == 1
    assert registry.get_after()[0].__name__ == "dummy_func"


def test_run_invalid_when_raises_error():
    with pytest.raises(ValueError, match="when must be 'before' or 'after'"):
        @Run("invalid")
        def dummy_func():
            pass


def test_run_registry_is_singleton():
    reg1 = RunRegistry()
    reg2 = RunRegistry()
    assert reg1 is reg2


def test_run_clear():
    @Run("before")
    def dummy1(): pass

    @Run("after")
    def dummy2(): pass

    registry = RunRegistry()
    assert len(registry.get_before()) == 1
    assert len(registry.get_after()) == 1

    registry.clear()
    assert len(registry.get_before()) == 0
    assert len(registry.get_after()) == 0