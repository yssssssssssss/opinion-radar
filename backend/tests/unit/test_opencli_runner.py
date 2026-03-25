from app.collectors.opencli_runner import OpenCLIRunner


def test_opencli_runner_can_read_help() -> None:
    runner = OpenCLIRunner()
    result = runner.run(["--help"], timeout=10)
    assert result.exit_code == 0
    assert "Usage: opencli" in result.stdout

