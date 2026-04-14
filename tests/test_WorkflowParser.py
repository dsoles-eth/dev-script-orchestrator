import pytest
from unittest.mock import patch, mock_open, MagicMock
from WorkflowParser import parse_config, validate_workflow, get_scripts, WorkflowParserError


@pytest.fixture
def valid_json_content():
    return '{"scripts": [{"name": "deploy", "cmd": "kubectl apply"}]}'


@pytest.fixture
def valid_yaml_content():
    return "scripts:\n  - name: build\n    cmd: make build"


@pytest.fixture
def invalid_json_content():
    return '{"scripts": [broken json}'


@pytest.fixture
def valid_workflow_data():
    return {
        "version": "1.0",
        "scripts": [
            {"name": "build", "cmd": "make build"},
            {"name": "test", "cmd": "pytest"}
        ]
    }


@pytest.fixture
def missing_scripts_data():
    return {
        "version": "1.0",
        "name": "workflow"
    }


@pytest.fixture
def empty_scripts_data():
    return {
        "version": "1.0",
        "scripts": []
    }


class TestParseConfig:
    def test_parse_config_json_success(self, valid_json_content, monkeypatch):
        mock_file = mock_open(read_data=valid_json_content)
        with patch('builtins.open', mock_file):
            with patch('WorkflowParser.json.loads', return_value={"scripts": []}):
                result = parse_config("config.json")
                assert isinstance(result, dict)

    def test_parse_config_yaml_success(self, valid_yaml_content, monkeypatch):
        mock_file = mock_open(read_data=valid_yaml_content)
        with patch('builtins.open', mock_file):
            with patch('WorkflowParser.yaml.safe_load', return_value={"scripts": []}):
                result = parse_config("config.yaml")
                assert isinstance(result, dict)

    def test_parse_config_file_not_found(self, monkeypatch):
        mock_file = mock_open()
        with patch('builtins.open', mock_file):
            mock_file.side_effect = FileNotFoundError("File not found")
            with pytest.raises(FileNotFoundError):
                parse_config("missing.yaml")

    def test_parse_config_invalid_format(self, invalid_json_content, monkeypatch):
        mock_file = mock_open(read_data=invalid_json_content)
        with patch('builtins.open', mock_file):
            with patch('WorkflowParser.json.loads', side_effect=ValueError):
                with pytest.raises(WorkflowParserError):
                    parse_config("bad.json")


class TestValidateWorkflow:
    def test_validate_workflow_success(self, valid_workflow_data):
        assert validate_workflow(valid_workflow_data) is True

    def test_validate_workflow_missing_scripts_key(self, missing_scripts_data):
        with pytest.raises(WorkflowParserError):
            validate_workflow(missing_scripts_data)

    def test_validate_workflow_scripts_not_list(self):
        bad_data = {"scripts": "not a list"}
        with pytest.raises(WorkflowParserError):
            validate_workflow(bad_data)


class TestGetScripts:
    def test_get_scripts_extract(self, valid_workflow_data):
        scripts = get_scripts(valid_workflow_data)
        assert len(scripts) == 2
        assert scripts[0]["name"] == "build"

    def test_get_scripts_no_scripts_key(self, missing_scripts_data):
        scripts = get_scripts(missing_scripts_data)
        assert scripts == []

    def test_get_scripts_empty_list(self, empty_scripts_data):
        scripts = get_scripts(empty_scripts_data)
        assert len(scripts) == 0

    def test_get_scripts_missing_name_key(self, valid_workflow_data):
        invalid_script = {"cmd": "run"}
        data = valid_workflow_data.copy()
        data["scripts"] = [invalid_script]
        with pytest.raises(WorkflowParserError):
            get_scripts(data)


class TestWorkflowParserIntegration:
    def test_full_parsing_cycle(self, valid_yaml_content, monkeypatch):
        mock_file = mock_open(read_data=valid_yaml_content)
        with patch('builtins.open', mock_file):
            with patch('WorkflowParser.yaml.safe_load', return_value={"scripts": [{"name": "test"}]}):
                config = parse_config("test.yaml")
                assert validate_workflow(config) is True
                scripts = get_scripts(config)
                assert len(scripts) == 1

    def test_file_handling_exception(self, monkeypatch):
        with patch('builtins.open', side_effect=PermissionError):
            with pytest.raises(PermissionError):
                parse_config("restricted.yaml")

    def test_pathlib_object_handling(self, valid_json_content, monkeypatch):
        mock_path = MagicMock(spec=['read_text', 'exists'])
        mock_path.read_text.return_value = valid_json_content
        mock_path.exists.return_value = True
        
        with patch.object(Path, 'open', mock_open(read_data=valid_json_content)):
            with patch('WorkflowParser.json.loads', return_value={}):
                parse_config("config.json")