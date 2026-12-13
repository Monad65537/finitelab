import json

import pytest

from finitelab import MAX_CARRIER_SIZE

pytest.importorskip("streamlit")


@pytest.fixture
def app_test():
    from streamlit.testing.v1 import AppTest

    from finitelab import app

    return AppTest.from_file(app.__file__).run()


def test_preset_analysis_is_explicit_and_clears_on_input_change(app_test):
    app = app_test
    assert not app.get("download_button")
    app.button[0].click().run()
    assert not app.exception
    assert app.get("download_button")
    assert "Abelian group" in app.text[0].value

    app.number_input[0].set_value(17).run()
    assert not app.get("download_button")
    app.button[0].click().run()
    assert not app.exception
    assert any("Subgroup enumeration skipped" in info.value for info in app.info)


def test_custom_grid_edits_literal_labels_and_invalid_input_hides_results(app_test):
    app = app_test
    app.selectbox[0].select("Custom table").run()
    labels = ["<b>", "**x**"]
    app.text_area[0].set_value(json.dumps(labels)).run()
    grid_key = f"grid:{json.dumps(labels)}"
    app.session_state[grid_key] = {
        "edited_rows": {0: {"column_1": "**x**"}, 1: {"column_1": "<b>"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    app.button[0].click().run()
    assert not app.exception
    assert app.get("download_button")
    assert "Abelian group" in app.text[0].value
    assert app.dataframe[1].value.iloc[0].tolist() == ["<b>", "<b>", "**x**"]

    app.session_state[grid_key] = {
        "edited_rows": {0: {"column_0": "outside the carrier"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    app.run()
    assert not app.exception
    assert "row 1, column 1" in app.error[0].value
    assert not app.get("download_button")

    oversized = json.dumps([str(i) for i in range(MAX_CARRIER_SIZE + 1)])
    app.text_area[0].set_value(oversized).run()
    assert f"at most {MAX_CARRIER_SIZE}" in app.error[0].value
    assert app.button[0].proto.disabled
    assert not app.dataframe
    assert not app.get("download_button")


def test_oversized_json_integer_clears_previous_result(app_test):
    app = app_test
    app.selectbox[0].select("Custom table").run()
    app.button[0].click().run()
    assert app.get("download_button")

    app.text_area[0].set_value("[" + "9" * 5000 + "]").run()
    assert not app.exception
    assert app.error[0].value == "Enter a valid JSON array of strings for the carrier."
    assert app.button[0].proto.disabled
    assert "last_analysis" not in app.session_state
    assert not app.get("download_button")
