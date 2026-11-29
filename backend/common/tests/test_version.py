from medicore_common import __version__


def test_version_is_set() -> None:
    assert isinstance(__version__, str)
    assert __version__ == "0.1.0"
