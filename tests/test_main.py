from app.main import get_application_version


def test_application_version():
    assert get_application_version() == "1.1.0"
