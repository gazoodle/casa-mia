"""Sensor Watch's bands against a sensor's own history: the stored form (records/common)
and the evaluator (levels.py), which is given the sensor's usual value."""

import pytest

from sensor_watch_fakes import common, levels

BadRequest, clean = common.BadRequest, common.clean

# A Wi-Fi signal in dBm: barely connected below -85 whatever its usual; a task 6 dB below
# its usual and a warning 10 dB below.
STEPS = [
    {"by": 6, "level": "task", "message": "Wi-Fi weaker than usual"},
    {"by": 10, "level": "warning", "message": "Wi-Fi much weaker than usual"},
]
WIFI = {
    "kind": "numeric",
    "bands": [
        {
            "from": None,
            "to": -85,
            "level": "error",
            "message": "Wi-Fi barely connected",
        },
        {"from": -85, "to": None, "level": "nominal", "message": ""},
    ],
    "usual": {"worse": "lower", "steps": STEPS},
}


def at(state, usual, current=None, record=WIFI):
    return levels.level_of(record, state, current, usual)


@pytest.mark.parametrize(
    ("state", "usual", "level", "message"),
    [
        ("-33", -33, "nominal", None),
        ("-38.9", -33, "nominal", None),
        ("-39", -33, "task", "Wi-Fi weaker than usual"),  # by is inclusive
        ("-43", -33, "warning", "Wi-Fi much weaker than usual"),
        ("-52", -33, "warning", "Wi-Fi much weaker than usual"),
        ("-20", -33, "nominal", None),  # better than usual: worse only
        ("-84", -84, "nominal", None),  # always far from an access point: its normal
        (
            "-86",
            -84,
            "error",
            "Wi-Fi barely connected",
        ),  # the ordinary bands are a floor
        ("-90", -70, "error", "Wi-Fi barely connected"),  # the worse of the two sets
    ],
)
def test_a_reading_is_judged_by_how_far_below_its_usual(state, usual, level, message):
    assert at(state, usual) == (level, message)


def test_with_no_usual_value_only_the_ordinary_bands_apply():
    assert at("-70", None) == ("nominal", None)
    assert at("-86", None) == ("error", "Wi-Fi barely connected")


def test_higher_can_be_the_worse_way():
    freezer = {
        "kind": "numeric",
        "bands": [{"from": None, "to": None, "level": "nominal", "message": ""}],
        "usual": {
            "worse": "higher",
            "steps": [{"by": 4, "level": "warning", "message": "Warmer than usual"}],
        },
    }
    assert at("-14", -18, record=freezer) == ("warning", "Warmer than usual")
    assert at("-25", -18, record=freezer) == ("nominal", None)


def test_accuracy_holds_a_level_near_a_step():
    exact = WIFI | {"accuracy": {"amount": 2, "percent": False}}
    # Worse only once past the step by the accuracy; at the start the doubt goes the
    # better way.
    assert at("-40", -33, None, exact) == ("nominal", None)
    assert at("-40", -33, "nominal", exact) == ("nominal", None)
    assert at("-41", -33, "nominal", exact)[0] == "task"
    # It holds while the reading is within the accuracy of the step, and is better as
    # soon as it is back inside the real one.
    assert at("-40", -33, "task", exact) == ("task", "Wi-Fi weaker than usual")
    assert at("-38", -33, "task", exact) == ("nominal", None)
    # Each step has its own doubt: a warning holds at 11 below, and isn't reached there.
    assert at("-44", -33, "warning", exact)[0] == "warning"
    assert at("-44", -33, "task", exact)[0] == "task"


def test_the_stored_form_is_checked_and_sorted():
    body = WIFI | {"usual": {"worse": "lower", "steps": list(reversed(STEPS))}}
    assert clean("sensor.wifi", body)["usual"] == {"worse": "lower", "steps": STEPS}
    # None, or no steps: the record has no such bands.
    assert "usual" not in clean("sensor.wifi", WIFI | {"usual": None})
    assert "usual" not in clean("sensor.wifi", WIFI | {"usual": {"steps": []}})


@pytest.mark.parametrize(
    ("usual", "said"),
    [
        ("6 dB", "Below its usual"),
        ({"worse": "sideways", "steps": STEPS}, "lower or higher"),
        ({"worse": "lower", "steps": [{"by": 0, "level": "task"}]}, "more than 0"),
        (
            {"worse": "lower", "steps": [{"by": 6, "level": "nominal"}]},
            "worse than nominal",
        ),
        (
            {
                "worse": "lower",
                "steps": [{"by": 6, "level": "warning"}, {"by": 10, "level": "task"}],
            },
            "worse than the one before",
        ),
        (
            {
                "worse": "lower",
                "steps": [{"by": 6, "level": "task"}, {"by": 6, "level": "warning"}],
            },
            "further than the one before",
        ),
    ],
)
def test_a_malformed_form_is_refused(usual, said):
    with pytest.raises(BadRequest, match=said):
        clean("sensor.wifi", WIFI | {"usual": usual})


@pytest.mark.parametrize("extra", [{"attribute": "rssi"}, {"days_until": True}])
def test_only_a_sensors_own_state_has_a_usual_value(extra):
    """Home Assistant keeps long-term statistics of a sensor's state, not of an
    attribute, and the days until a date have no usual."""
    with pytest.raises(BadRequest, match="keeps no statistics"):
        clean("sensor.wifi", WIFI | extra)


def test_the_gauge_is_given_the_steps_and_the_usual_value():
    now = {"sensor.wifi": {"level": "task", "usual": {"value": -33.0, "at": "x"}}}
    watch = levels.watching({"sensor.wifi": WIFI}, now, "sensor.wifi")
    assert watch["usual"] == {
        "worse": "lower",
        "value": -33.0,
        "steps": [{"by": 6, "level": "task"}, {"by": 10, "level": "warning"}],
    }
    # Still learning: the steps, and no value to mark.
    watch = levels.watching({"sensor.wifi": WIFI}, {}, "sensor.wifi")
    assert watch["usual"]["value"] is None
