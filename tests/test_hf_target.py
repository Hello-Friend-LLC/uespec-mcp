"""HF target keys (HF_UISpecCompiler, WI-1832 p3-us2): schema accepts hf, relaxes the id rule only under hf, compile uses hf.outputDir."""
from __future__ import annotations

import json

from uespec_mcp.tools import compile as compile_tool
from uespec_mcp.tools import validate


def _spec(hf: dict | None, widget_id: str = "Frame") -> dict:
    spec = {
        "apiVersion": "0.2",
        "kind": "Component",
        "name": "HfProbe",
        "root": {"type": "Overlay", "id": "root" if hf is None else "Root", "children": [
            {"type": "CommonBorder", "id": widget_id, "hf": {"props": {"Padding": "(Left=4.0,Top=4.0,Right=4.0,Bottom=4.0)"}, "slot": {"HorizontalAlignment": "HAlign_Fill"}, "isVariable": True}}
        ]},
    }
    if hf is not None:
        spec["hf"] = hf
    return spec


def _schema_errors(spec: dict) -> list[str]:
    return [error.message for error in validate._get_validator(validate.is_hf_spec(spec)).iter_errors(spec)]


def test_hf_spec_accepts_pascal_case_ids_and_hf_keys() -> None:
    assert _schema_errors(_spec({"parentClass": "/Script/Angelscript.LHJobCard", "outputDir": "/Game/Dev/UiSpike"}, "Chip_0")) == []


def test_without_hf_the_camel_case_rule_stays() -> None:
    assert any("does not match" in message for message in _schema_errors(_spec(None, "Frame")))


def test_hf_rejects_unknown_keys_and_non_string_props() -> None:
    spec = _spec({"parentClass": "X", "bogus": 1})
    spec["root"]["children"][0]["hf"]["props"]["Padding"] = 4
    messages = _schema_errors(spec)
    assert any("bogus" in message for message in messages)
    assert any("is not of type 'string'" in message for message in messages)


def test_compile_defaults_output_dir_from_hf(tmp_path) -> None:
    path = tmp_path / "WBP_HfProbe.uispec.json"
    path.write_text(json.dumps(_spec({"parentClass": "X", "outputDir": "/Game/Dev/UiSpike"})), encoding="utf-8")
    assert compile_tool._hf_output_dir(path) == "/Game/Dev/UiSpike"
    path.write_text(json.dumps(_spec(None)), encoding="utf-8")
    assert compile_tool._hf_output_dir(path) is None


def test_hf_bindings_and_preview_schema() -> None:
    hf = {
        "parentClass": "/Script/Angelscript.X",
        "bindings": {"viewModel": "/Script/Angelscript.Vm", "items": [{"field": "Title", "widget": "TitleText", "property": "Text", "mode": "OneWay"}]},
        "preview": {"screen": "dev.x", "mockTable": "/Game/DT_X", "states": [{"state": "normal", "row": "normal"}]},
    }
    assert _schema_errors(_spec(hf)) == []
    hf["bindings"]["items"][0]["mode"] = "Tick"
    hf["preview"]["states"][0]["state"] = "bogus"
    messages = _schema_errors(_spec(hf))
    assert any("'Tick' is not one of" in message for message in messages)
    assert any("'bogus' is not one of" in message for message in messages)
