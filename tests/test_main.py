from app.main import get_application_version, main


def test_application_version():
    assert get_application_version() == "1.1.0"


def test_main_output(capsys):
    # Execute the main function
    main()

    # Capture printed output
    captured = capsys.readouterr()

    # Verify the expected application output
    expected_output = (
        "Hello Praveen!\n"
        "Welcome to my DevOps learning journey.\n"
        "Running Python in GitHub Codespaces.\n"
        "Application Version: 1.1.0\n"
    )

    assert captured.out == expected_output
    assert captured.err == ""