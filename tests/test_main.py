from app.main import APP_VERSION, app


def test_application_version():
    assert APP_VERSION == "1.1.0"


def test_application_title():
    assert app.title == "DevOps Hands-on Lab"


def test_application_metadata_version():
    assert app.version == APP_VERSION