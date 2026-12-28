"""配置字段从环境变量取值的测试。"""

import json
from typing import Any

import pytest

from maibot_sdk import Field, MaiBotPlugin, PluginConfigBase
from maibot_sdk.config import apply_plugin_config_env, generate_plugin_config_schema

_ENV_NAME = "DEMO_SERVICE_API_KEY"


class PluginSection(PluginConfigBase):
    config_version: str = Field(default="1.0.0")


class ServiceSection(PluginConfigBase):
    api_key: str = Field(default="", json_schema_extra={"x-widget": "password", "env": _ENV_NAME})
    region: str = Field(default="")


class DemoConfig(PluginConfigBase):
    plugin: PluginSection = Field(default_factory=PluginSection)
    service: ServiceSection = Field(default_factory=ServiceSection)


class DemoPlugin(MaiBotPlugin):
    config_model = DemoConfig

    async def on_load(self) -> None:
        return None

    async def on_unload(self) -> None:
        return None

    async def on_config_update(self, scope: str, config_data: dict[str, object], version: str) -> None:
        return None


def _load(api_key: str) -> DemoPlugin:
    plugin = DemoPlugin()
    plugin.set_plugin_config({"plugin": {"config_version": "1.0.0"}, "service": {"api_key": api_key}})
    return plugin


def _api_key(plugin: DemoPlugin) -> str:
    config = plugin.config
    assert isinstance(config, DemoConfig)
    return config.service.api_key


@pytest.mark.parametrize(
    ("configured", "env_value", "expected"),
    [
        ("from-config", "from-env", "from-config"),
        ("", " from-env ", "from-env"),
        ("  ", "from-env", "from-env"),
        ("", None, ""),
    ],
)
def test_config_wins_and_env_fills_blank(
    configured: str, env_value: str | None, expected: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(_ENV_NAME, raising=False)
    if env_value is not None:
        monkeypatch.setenv(_ENV_NAME, env_value)
    assert _api_key(_load(configured)) == expected


def test_env_value_stays_out_of_persisted_config(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(_ENV_NAME, "from-env")
    plugin = _load("")
    assert _api_key(plugin) == "from-env"
    assert plugin.get_plugin_config_data()["service"]["api_key"] == ""
    normalized, _ = plugin.normalize_plugin_config(plugin.get_plugin_config_data())
    assert "from-env" not in json.dumps([normalized, plugin.get_default_config()])


@pytest.mark.parametrize(("env_value", "available"), [("from-env", True), ("", False)])
def test_schema_exposes_name_but_not_value(env_value: str, available: bool, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(_ENV_NAME, env_value)
    schema = generate_plugin_config_schema(DemoConfig)
    fields = schema["sections"]["service"]["fields"]
    assert fields["api_key"]["env"] == _ENV_NAME
    assert fields["api_key"]["env_available"] is available
    assert "env" not in fields["region"]
    assert "from-env" not in json.dumps(schema)


def _config_with(annotation: Any, default: Any, env: Any) -> type[PluginConfigBase]:
    namespace = {
        "__annotations__": {"value": annotation},
        "value": Field(default=default, json_schema_extra={"env": env}),
        "__module__": __name__,
    }
    return type("InvalidConfig", (PluginConfigBase,), namespace)


@pytest.mark.parametrize(
    ("annotation", "default", "env", "message"),
    [
        (str, "", "MAIBOT_DEMO", "留给主程序"),
        (str, "", " ", "非空"),
        (str, "https://example.com", "DEMO_URL", "默认值必须是空字符串"),
        (int, 0, "DEMO_COUNT", "类型必须是 str"),
    ],
)
def test_invalid_declaration_is_rejected(annotation: Any, default: Any, env: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        generate_plugin_config_schema(_config_with(annotation, default, env))


def test_list_item_field_cannot_declare_env() -> None:
    class ListConfig(PluginConfigBase):
        services: list[ServiceSection] = Field(default_factory=list)

    with pytest.raises(ValueError, match="列表元素"):
        generate_plugin_config_schema(ListConfig)
    with pytest.raises(ValueError, match="列表元素"):
        apply_plugin_config_env(ListConfig, {"services": []})


@pytest.mark.parametrize("configured", [False, 0, []])
def test_wrong_type_is_not_treated_as_blank(configured: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(_ENV_NAME, "from-env")
    resolved = apply_plugin_config_env(DemoConfig, {"service": {"api_key": configured}})
    assert resolved["service"]["api_key"] == configured
